"""Container reuse ("docker-pool") for the match runner.

Why: starting a container per bot per match dominated wall time (see
results/stage0/container_profile and docs/season2/notes/runner-notes.md). Here each worker keeps
long-lived containers, created ONCE with exactly the official sandbox flags, and each match starts
the official runner (`python3 -u /runner.py`) in them with `docker exec -i` instead of a new container.

Sandbox properties (same as sandbox/match.py:116-134, through the docker->podman shim):
  --network none  --memory 768m --memory-swap 768m  --cpus 0.5  --read-only  --no-new-privileges
  --user 1000:1000 (the shim maps it to 0:0, the only mappable uid)  --tmpfs /tmp:size=20m
  bot tree mounted read-only at /bot, generic seed shim read-only at /shim, PYTHONHASHSEED=0.
No network, no writable mount except the 20 MB /tmp tmpfs. Third-party code only ever runs via
`docker exec` inside such a container.

Reset when a match ends (`release`; nothing runs in a container between release and the next use): kill -9 every process except PID 1, check nothing but PID 1 and the
reset shell is left, empty /tmp, check it is empty. If anything is off, or the container is gone
(e.g. OOM killed it), the container is removed and recreated, so no state survives a match.
PID 1 is a tiny python reaper (so killed processes do not linger as zombies).
"""
import atexit
import json
import os
import signal
import subprocess
import threading
import time
import uuid

IMAGE = os.environ.get("SANDBOX_IMAGE", "fullhouse-sandbox:latest")
MEMORY = os.environ.get("BOT_MEMORY", "768m")
CPUS = os.environ.get("BOT_CPUS", "0.5")
TMPFS = os.environ.get("BOT_TMPFS", "20m")

PID1 = ("import os,time\n"
        "while True:\n"
        "    try: os.waitpid(-1,0)\n"
        "    except ChildProcessError: time.sleep(0.2)\n")

RESET_SH = r'''
kill -9 -1 2>/dev/null
for i in 1 2 3 4 5 6 7 8 9 10 11 12 13 14 15 16 17 18 19 20; do
  S=""
  for d in /proc/[0-9]*; do
    p=${d#/proc/}
    [ "$p" = 1 ] && continue
    [ "$p" = "$$" ] && continue
    st=$(cat /proc/$p/stat 2>/dev/null) || continue
    case "$st" in *") Z "*) continue;; esac
    S="$S $p"
  done
  [ -z "$S" ] && break
  kill -9 -1 2>/dev/null
  sleep 0.1
done
# every place a --read-only container can still write: the /tmp tmpfs plus podman's default tmpfs mounts
for d in /tmp /var/tmp /dev/shm /run; do
  [ -d $d ] && find $d -mindepth 1 ! -name .containerenv -delete 2>/dev/null
done
LEFT=0
for d in /tmp /var/tmp /dev/shm /run; do
  [ -d $d ] && LEFT=$((LEFT + $(ls -A $d 2>/dev/null | grep -vc '^.containerenv$')))
done
echo "SURVIVORS=[$S] TMPLEFT=$LEFT"
'''


CALL_TIMEOUT = float(os.environ.get("BENCH_POOL_CALL_TIMEOUT", "600"))   # podman calls took 3-110 s each on a loaded machine


# -- run ownership, key cap, reaping ------------------------------------------------------------------------------
# Every container carries labels: bench.pool=<unit label> (as before), bench.run=<token> (one per run_specs call), bench.owner=<driver pid>:<its
# start time in clock ticks, from /proc/<pid>/stat> and bench.arm=<arm or run id>. Removal at the end of a run is by token only, so another run of the
# same unit label (other arm, second copy) is never touched. Orphans are reaped at start-up when the owner record says the driver is gone.
KEY_CAP = int(os.environ.get("BENCH_POOL_KEY_CAP", "160"))              # keys of this user (/proc/key-users) the pool may reach
KEY_WAIT_S = float(os.environ.get("BENCH_POOL_KEY_TIMEOUT", "1800"))    # then a clear error
REAP_MIN_AGE_S = float(os.environ.get("BENCH_POOL_REAP_MIN_AGE", "300"))
_KEY_LOCK = threading.Lock()
_PENDING = [0]       # creations of this process that have started but whose key may not show in /proc/key-users yet
_TOKEN = [None]


def proc_start(pid):
    """Start time of process `pid` in clock ticks since boot (field 22 of /proc/<pid>/stat), or None if there is no such process."""
    try:
        with open("/proc/%d/stat" % int(pid)) as f:
            st = f.read()
        return int(st[st.rindex(")") + 2:].split()[19])
    except Exception:
        return None


def owner_record(pid=None):
    pid = os.getpid() if pid is None else pid
    return "%d:%s" % (pid, proc_start(pid))


def owner_alive(rec):
    """False only if the record names a process that is gone or whose start time differs (pid reused). An unreadable record counts as alive."""
    try:
        pid, start = str(rec).split(":")
        if start == "None":
            return True
        cur = proc_start(int(pid))
        return cur is not None and cur == int(start)
    except Exception:
        return True


def new_token():
    return "%d-%x%s" % (os.getpid(), int(time.time()), uuid.uuid4().hex[:4])


def run_token():
    """Token of this run: BENCH_POOL_TOKEN (set by bench.runner.run_specs and passed to the pool worker), else one per process."""
    t = os.environ.get("BENCH_POOL_TOKEN")
    if t:
        return t
    if _TOKEN[0] is None:
        _TOKEN[0] = new_token()
    return _TOKEN[0]


def _owner_pid_of(token):
    try:
        return int(str(token).split("-")[0])
    except Exception:
        return os.getpid()


def my_keys(uid=None):
    """(keys used, key limit) of the user from /proc/key-users, or (None, None) if unreadable."""
    uid = os.getuid() if uid is None else uid
    try:
        with open("/proc/key-users") as f:
            for line in f:
                p = line.split()
                if p and p[0] == "%d:" % uid:
                    used, lim = p[3].split("/")      # fields: uid, usage, nkeys/nikeys, qnkeys/maxkeys
                    return int(used), int(lim)
    except Exception:
        pass
    return None, None


def _reserve_key(cap=None, timeout=None, poll=5.0, log=None):
    """wait_for_keys() counting this process's creations in flight, then reserve one."""
    cap = KEY_CAP if cap is None else cap
    timeout = KEY_WAIT_S if timeout is None else timeout
    t0, warned = time.time(), False
    log = log or (lambda m: print(m, flush=True))
    while True:
        with _KEY_LOCK:
            used, lim = my_keys()
            if used is None or used + _PENDING[0] + 1 <= min(cap, lim or cap):
                _PENDING[0] += 1
                return
        if not warned:
            log("pool: %d of %d kernel keys in use (+%d being created, cap %d): waiting before creating a container" % (used, lim or 0, _PENDING[0], cap))
            warned = True
        if time.time() - t0 > timeout:
            raise RuntimeError("pool: kernel keys stayed above the cap for %.0f s (used %d, cap %d, limit %s); free containers or raise BENCH_POOL_KEY_CAP" % (timeout, used, cap, lim))
        time.sleep(poll)


def _release_key():
    with _KEY_LOCK:
        _PENDING[0] = max(0, _PENDING[0] - 1)


def wait_for_keys(n=1, cap=None, timeout=None, poll=5.0, log=None):
    """Block while creating n more containers would take the user's keys above `cap`; raise RuntimeError after `timeout` seconds."""
    cap = KEY_CAP if cap is None else cap
    timeout = KEY_WAIT_S if timeout is None else timeout
    t0, warned = time.time(), False
    log = log or (lambda m: print(m, flush=True))
    while True:
        used, lim = my_keys()
        if used is None or used + n <= min(cap, lim or cap):
            return
        if not warned:
            log("pool: %d of %d kernel keys in use (cap %d): waiting before creating a container" % (used, lim or 0, cap))
            warned = True
        if time.time() - t0 > timeout:
            raise RuntimeError("pool: kernel keys stayed above the cap for %.0f s (used %d, cap %d, limit %s); free containers or raise BENCH_POOL_KEY_CAP" % (timeout, used, cap, lim))
        time.sleep(poll)


def _run(args, timeout=None, **kw):
    timeout = max(timeout or 0, CALL_TIMEOUT)
    return subprocess.run(["docker"] + args, capture_output=True, text=True, timeout=timeout, **kw)


class ContainerPool:
    def __init__(self, label, max_idle=14, name_prefix="fhpool", token=None, arm=None):
        self.label = label
        self.token = token or run_token()
        self.arm = arm if arm is not None else os.environ.get("BENCH_POOL_ARM", "")
        self.owner = os.environ.get("BENCH_POOL_OWNER") or owner_record(_owner_pid_of(self.token))
        self.prefix = "%s_%d_%s" % (name_prefix, os.getpid(), uuid.uuid4().hex[:4])
        self.idle = {}      # bot_dir -> [names]
        self.live = set()   # every container this pool created and has not removed (idle, in use, or half-made)
        self._lk = threading.Lock()
        self.n = 0
        self.max_idle = max_idle
        self.created = 0
        self.recreated = 0

    # -- container lifecycle -------------------------------------------------
    def _create(self, bot_dir, shim_dir):
        with self._lk:
            self.n += 1
            n = self.n
        name = "%s_%d" % (self.prefix, n)
        cmd = ["run", "-d", "--name", name, "--label", "bench.pool=" + self.label,
               "--label", "bench.run=" + self.token, "--label", "bench.owner=" + self.owner, "--label", "bench.arm=" + str(self.arm),
               "--network", "none", "--memory", MEMORY, "--memory-swap", MEMORY, "--cpus", CPUS,
               "--read-only", "--no-new-privileges", "--user", "1000:1000", "--tmpfs", "/tmp:size=" + TMPFS,
               "-v", "%s:/bot:ro" % bot_dir, "-v", "%s:/shim:ro" % shim_dir,
               "-e", "PYTHONHASHSEED=0", "-e", "BOT_DATA_DIR=/bot/data",
               IMAGE, "python3", "-u", "-c", PID1]
        _reserve_key()                       # waits while this creation would take the user's keys above the cap
        with self._lk:
            self.live.add(name)              # recorded before the run, so a half-made container is still removed at exit
        try:
            r = _run(cmd)
        finally:
            _release_key()
        if r.returncode != 0:
            self.remove(name)
            raise RuntimeError("container create failed: " + r.stderr[-400:])
        self.created += 1
        return name

    def remove(self, name):
        try:
            _run(["rm", "-f", name], timeout=300)
        except Exception:
            pass
        with self._lk:
            self.live.discard(name)

    def reset(self, name):
        """True if the container is clean (no leftover processes, empty /tmp)."""
        try:
            r = _run(["exec", name, "sh", "-c", RESET_SH], timeout=60)
        except Exception:
            return False
        return r.returncode == 0 and "SURVIVORS=[] TMPLEFT=0" in r.stdout

    def acquire(self, bot_dirs, shim_dir):
        """One container per seat (a dir used twice gets two). Idle containers were reset when released, so
        nothing runs between release and the next acquire; new ones are created concurrently."""
        from concurrent.futures import ThreadPoolExecutor
        picked, need = [None] * len(bot_dirs), []
        for i, d in enumerate(bot_dirs):
            if self.idle.get(d):
                picked[i] = self.idle[d].pop()
            else:
                need.append(i)
        try:
            if need:
                with ThreadPoolExecutor(max_workers=len(need)) as ex:
                    futs = {i: ex.submit(self._create, bot_dirs[i], shim_dir) for i in need}
                    errs = []
                    for i, f in futs.items():
                        try:
                            picked[i] = f.result()
                        except Exception as e:
                            errs.append(e)
                    if errs:
                        raise errs[0]
        except Exception:
            self.release([(d, n) for d, n in zip(bot_dirs, picked) if n], clean=False)
            raise
        return list(zip(bot_dirs, picked))

    def release(self, names, clean=True):
        """Reset (in parallel) and keep clean containers for reuse; anything that fails the reset is removed."""
        from concurrent.futures import ThreadPoolExecutor
        if not names:
            return
        with ThreadPoolExecutor(max_workers=len(names)) as ex:
            ok = list(ex.map(lambda dn: clean and self.reset(dn[1]), names))
        for (d, name), good in zip(names, ok):
            if good and len(self.idle.setdefault(d, [])) < self.max_idle:
                self.idle[d].append(name)
            else:
                self.remove(name)
                if clean and not good:
                    self.recreated += 1

    def close(self):
        """Remove every container this pool made (idle, in use, half-made); safe to call twice."""
        self.idle.clear()
        with self._lk:
            allnames = sorted(self.live)
        if allnames:                         # one command, no threads: this also runs from atexit, where new threads and executors may be refused
            try:
                _run(["rm", "-f"] + allnames, timeout=600)
            except Exception:
                pass
            with self._lk:
                self.live.difference_update(allnames)
        remove_by_label(self.label, token=self.token)       # anything labelled with this run that the list above missed

    def install_exit_cleanup(self):
        """Clean up on normal exit, an exception, and SIGTERM / SIGHUP (turned into SystemExit so `finally` blocks run)."""
        atexit.register(self.close)
        if threading.current_thread() is threading.main_thread():
            for sig in (signal.SIGTERM, signal.SIGHUP):
                if signal.getsignal(sig) in (signal.SIG_DFL, None):
                    signal.signal(sig, _exit_on_signal)


def _exit_on_signal(signum, frame):
    raise SystemExit(128 + signum)


def remove_by_label(label, attempts=3, token=None):
    """Remove the containers of label `label` that belong to run `token` (default: this run's token), retrying until none is left.
    Containers of another run with the same label are left alone."""
    token = token or run_token()
    for _ in range(attempts):
        try:
            r = _run(["ps", "-aq", "--filter", "label=bench.pool=" + label, "--filter", "label=bench.run=" + token], timeout=300)
            ids = r.stdout.split()
            if not ids:
                return True
            _run(["rm", "-f"] + ids, timeout=600)
        except Exception:
            pass
    return False


def _host_cmdlines():
    out = []
    for d in os.listdir("/proc"):
        if d.isdigit():
            try:
                with open("/proc/%s/cmdline" % d, "rb") as f:
                    out.append(f.read().replace(b"\0", b" ").decode("utf8", "replace"))
            except Exception:
                pass
    return out


def _list_pool_containers():
    """[{name, labels, started}] of every container with a bench.pool label (docker or podman JSON)."""
    r = _run(["ps", "-a", "--filter", "label=bench.pool", "--format", "json"], timeout=300)
    txt = r.stdout.strip()
    if not txt:
        return []
    try:
        rows = json.loads(txt)
        rows = rows if isinstance(rows, list) else [rows]
    except ValueError:
        rows = [json.loads(l) for l in txt.splitlines() if l.strip()]
    res = []
    for c in rows:
        nm = c.get("Names") or c.get("Name") or ""
        nm = nm[0] if isinstance(nm, list) and nm else nm
        labels = c.get("Labels") or {}
        if isinstance(labels, str):
            labels = dict(kv.split("=", 1) for kv in labels.split(",") if "=" in kv)
        started = c.get("StartedAt") or c.get("Created")
        res.append({"name": nm, "labels": labels, "started": started if isinstance(started, (int, float)) else None})
    return res


def reap_orphans(log=None, now=None, legacy=None):
    """Remove pool containers whose owner record names a dead driver. Never removes a container that is younger than REAP_MIN_AGE_S (when its age is
    known), whose owner (pid AND start time) is alive, or that a host process still names on its command line (a running `docker exec`).
    Containers without an owner record (made before this patch) are only reaped when BENCH_POOL_REAP_LEGACY=1 and the worker pid in their name is gone.
    Returns the list of removed names."""
    log = log or (lambda m: print(m, flush=True))
    legacy = os.environ.get("BENCH_POOL_REAP_LEGACY") == "1" if legacy is None else legacy
    now = time.time() if now is None else now
    try:
        cs = _list_pool_containers()
    except Exception as e:
        log("pool: reap skipped (cannot list containers: %r)" % (e,))
        return []
    cand = []
    for c in cs:
        lab = c["labels"]
        if c["started"] and now - c["started"] < REAP_MIN_AGE_S:
            continue
        if lab.get("bench.owner"):
            if not owner_alive(lab["bench.owner"]):
                cand.append(c["name"])
        elif legacy:
            try:
                wpid = int(c["name"].split("_")[1])
            except Exception:
                continue
            if proc_start(wpid) is None:
                cand.append(c["name"])
    if not cand:
        return []
    cmds = _host_cmdlines()
    dead = [n for n in cand if n and not any(n in x for x in cmds)]
    if dead:
        log("pool: reaping %d containers of dead owners: %s" % (len(dead), ", ".join(dead[:8]) + (" ..." if len(dead) > 8 else "")))
        _run(["rm", "-f"] + dead, timeout=600)
    return dead


def exec_cmd(name, env):
    """Command line for the official runner inside container `name`."""
    cmd = ["docker", "exec", "-i"]
    for k, v in env.items():
        cmd += ["-e", "%s=%s" % (k, v)]
    return cmd + [name, "python3", "-u", "/runner.py"]
