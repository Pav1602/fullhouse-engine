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
import os
import subprocess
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


def _run(args, timeout=None, **kw):
    timeout = max(timeout or 0, CALL_TIMEOUT)
    return subprocess.run(["docker"] + args, capture_output=True, text=True, timeout=timeout, **kw)


class ContainerPool:
    def __init__(self, label, max_idle=14, name_prefix="fhpool"):
        self.label = label
        self.prefix = "%s_%d_%s" % (name_prefix, os.getpid(), uuid.uuid4().hex[:4])
        self.idle = {}      # bot_dir -> [names]
        self.n = 0
        self.max_idle = max_idle
        self.created = 0
        self.recreated = 0

    # -- container lifecycle -------------------------------------------------
    def _create(self, bot_dir, shim_dir):
        self.n += 1
        name = "%s_%d" % (self.prefix, self.n)
        cmd = ["run", "-d", "--name", name, "--label", "bench.pool=" + self.label,
               "--network", "none", "--memory", MEMORY, "--memory-swap", MEMORY, "--cpus", CPUS,
               "--read-only", "--no-new-privileges", "--user", "1000:1000", "--tmpfs", "/tmp:size=" + TMPFS,
               "-v", "%s:/bot:ro" % bot_dir, "-v", "%s:/shim:ro" % shim_dir,
               "-e", "PYTHONHASHSEED=0", "-e", "BOT_DATA_DIR=/bot/data",
               IMAGE, "python3", "-u", "-c", PID1]
        r = _run(cmd)
        if r.returncode != 0:
            raise RuntimeError("container create failed: " + r.stderr[-400:])
        self.created += 1
        return name

    def remove(self, name):
        try:
            _run(["rm", "-f", name], timeout=300)
        except Exception:
            pass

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
        from concurrent.futures import ThreadPoolExecutor
        allnames = [n for names in self.idle.values() for n in names]
        self.idle.clear()
        if allnames:
            with ThreadPoolExecutor(max_workers=len(allnames)) as ex:
                list(ex.map(self.remove, allnames))


def remove_by_label(label, attempts=3):
    """Safety net used by the parent after a kill or at the end of a run: retry until no container carries the label."""
    for _ in range(attempts):
        try:
            r = _run(["ps", "-aq", "--filter", "label=bench.pool=" + label], timeout=300)
            ids = r.stdout.split()
            if not ids:
                return True
            _run(["rm", "-f"] + ids, timeout=600)
        except Exception:
            pass
    return False


def exec_cmd(name, env):
    """Command line for the official runner inside container `name`."""
    cmd = ["docker", "exec", "-i"]
    for k, v in env.items():
        cmd += ["-e", "%s=%s" % (k, v)]
    return cmd + [name, "python3", "-u", "/runner.py"]
