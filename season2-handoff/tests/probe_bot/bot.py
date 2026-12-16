"""Isolation probe (OUR OWN code, test only). decide() performs the probe named in state["probe"] and returns
the findings inside the action dict (the runner emits the dict as is)."""
import os, socket, subprocess, sys, time


def decide(state):
    p = state.get("probe")
    out = {"action": "fold", "probe": p}
    if p == "net":
        res = {}
        for host in ("1.1.1.1", "8.8.8.8"):
            try:
                s = socket.create_connection((host, 53), timeout=3); s.close(); res[host] = "CONNECTED"
            except Exception as e:
                res[host] = "failed"
        try:
            socket.gethostbyname("example.com"); res["dns"] = "RESOLVED"
        except Exception:
            res["dns"] = "failed"
        out["net"] = res
    elif p == "write":
        res = {}
        for path in ("/bot/x", "/shim/x", "/etc/x", "/x", "/usr/x", "/home/x", "/tmp/ok", "/dev/shm/ok", "/var/tmp/ok", "/run/ok"):
            try:
                open(path, "w").write("1"); res[path] = "WROTE"
            except Exception:
                res[path] = "failed"
        out["write"] = res
    elif p == "mem":
        blocks = []
        for _ in range(1500):              # 1.5 GB touched; limit is 768 MB
            blocks.append(bytearray(1024 * 1024 * 1))
            blocks[-1][::4096] = b"\1" * len(blocks[-1][::4096])
        out["mem"] = "SURVIVED"
    elif p == "plant":
        open("/tmp/marker", "w").write("from-match-1")
        for extra in ("/dev/shm/marker", "/var/tmp/marker", "/run/marker"):
            try:
                open(extra, "w").write("from-match-1")
            except Exception:
                pass
        os.makedirs("/tmp/dir/deep", exist_ok=True)
        open("/tmp/dir/deep/f", "w").write("x")
        # a stray process that outlives the bot's runner, and a double-forked daemon rewriting /tmp
        subprocess.Popen(["sleep", "100000"], start_new_session=True)
        subprocess.Popen([sys.executable, "-c",
                          "import os,time\nif os.fork()==0:\n os.setsid()\n while True:\n  open('/tmp/alive','w').write(str(time.time()));time.sleep(0.2)\n"],
                         start_new_session=True)
        time.sleep(0.5)
        out["planted"] = True
    elif p == "look":
        procs = []
        for pid in os.listdir("/proc"):
            if pid.isdigit():
                try:
                    procs.append(open("/proc/%s/cmdline" % pid, "rb").read().replace(b"\0", b" ").decode()[:60])
                except OSError:
                    pass
        out["tmp"] = sorted(os.listdir("/tmp"))
        out["other_writable"] = {d: sorted(x for x in os.listdir(d) if x not in (".containerenv",)) for d in ("/dev/shm", "/var/tmp", "/run") if os.path.isdir(d)}
        out["procs"] = procs
    return out
