"""Pool clean-up tests (no container needed): a stub `docker` script on PATH keeps container records as files in a scratch folder next to this file.
Run from the season 2 root:  .venv/bin/python -m pytest tests/test_pool_cleanup.py -q   (after the pool patch is applied)."""
import json
import os
import shutil
import signal
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

import pytest

S2 = Path(os.environ.get("S2_TEST_ROOT") or Path(__file__).resolve().parents[1])     # S2_TEST_ROOT: only for trying the tests before the patch is applied
sys.path.insert(0, str(S2))
from bench import pool as P                                   # noqa: E402

STUB = r'''#!/usr/bin/env python3
import json, os, sys, time
d = os.environ["STUB_DOCKER_DIR"]
a = sys.argv[1:]
def recs():
    out = []
    for f in sorted(os.listdir(d)):
        if f.endswith(".json"):
            out.append(json.load(open(os.path.join(d, f))))
    return out
if a[0] == "run":
    name, labels, i = None, {}, 1
    while i < len(a):
        if a[i] == "--name": name = a[i + 1]; i += 2
        elif a[i] == "--label": k, v = a[i + 1].split("=", 1); labels[k] = v; i += 2
        else: i += 1
    if os.path.exists(os.path.join(d, name + ".json")): sys.exit(125)
    json.dump({"Names": [name], "Labels": labels, "StartedAt": int(os.environ.get("STUB_STARTED", time.time() - 3600))}, open(os.path.join(d, name + ".json"), "w"))
    print("id_" + name)
elif a[0] == "ps":
    flt = [a[i + 1][6:] for i, x in enumerate(a) if x == "--filter"]
    rows = []
    for r in recs():
        ok = True
        for f in flt:
            k, _, v = f.partition("=")
            if k not in r["Labels"] or (v and r["Labels"][k] != v): ok = False
        if ok: rows.append(r)
    if "--format" in a: print(json.dumps(rows))
    else:
        for r in rows: print(r["Names"][0])
elif a[0] == "rm":
    for n in a[1:]:
        if not n.startswith("-"):
            try: os.unlink(os.path.join(d, n + ".json"))
            except FileNotFoundError: pass
elif a[0] == "exec":
    print("SURVIVORS=[] TMPLEFT=0")
'''


@pytest.fixture
def stub(monkeypatch):
    d = Path(tempfile.mkdtemp(prefix="_stubdocker_", dir=str(Path(__file__).resolve().parent)))
    (d / "bin").mkdir()
    (d / "state").mkdir()
    exe = d / "bin" / "docker"
    exe.write_text(STUB)
    exe.chmod(0o755)
    monkeypatch.setenv("PATH", str(d / "bin") + os.pathsep + os.environ["PATH"])
    monkeypatch.setenv("STUB_DOCKER_DIR", str(d / "state"))
    monkeypatch.setattr(P, "KEY_CAP", 10 ** 6)
    monkeypatch.setattr(P, "REAP_MIN_AGE_S", 60)
    yield d / "state"
    shutil.rmtree(d, ignore_errors=True)


def names(state):
    return sorted(f[:-5] for f in os.listdir(state) if f.endswith(".json"))


def mk(label, token, n, **kw):
    p = P.ContainerPool(label, token=token, **kw)
    return p, [p._create("/botdir", "/shimdir") for _ in range(n)]


def test_labels_and_names_carry_the_run(stub):
    p, ns = mk("unit_w0", "111-aaaa", 1, arm="armX")
    rec = json.load(open(stub / (ns[0] + ".json")))
    assert rec["Labels"]["bench.pool"] == "unit_w0" and rec["Labels"]["bench.run"] == "111-aaaa"
    assert rec["Labels"]["bench.arm"] == "armX" and ":" in rec["Labels"]["bench.owner"]
    assert ns[0].startswith("fhpool_%d_" % os.getpid())


def test_removal_is_scoped_to_own_token(stub):
    a, na = mk("g3_gen2_w0", "1-aaaa", 2)
    b, nb = mk("g3_gen2_w0", "2-bbbb", 2)        # same unit label, other run
    assert P.remove_by_label("g3_gen2_w0", token="1-aaaa") is True
    assert names(stub) == sorted(nb)
    a.close()                                      # closing an already emptied pool is harmless
    b.close()
    assert names(stub) == []


def test_close_removes_in_use_containers_too(stub):
    p, ns = mk("u_w0", "3-cccc", 3)
    p.idle["/botdir"] = [ns[0]]                    # only one is idle; two are "in use"
    p.close()
    assert names(stub) == []


def test_reap_removes_only_dead_owners(stub, monkeypatch):
    me = P.owner_record()
    done = subprocess.Popen([sys.executable, "-c", "pass"])
    done.wait()
    dead_pid = "%d:%s" % (done.pid, 12345)                     # process gone
    reused = "%d:%d" % (os.getpid(), P.proc_start(os.getpid()) + 777)    # live pid, other start time: pid was reused
    for nm, owner in (("alive", me), ("gone", dead_pid), ("reused", reused)):
        P.ContainerPool("u_w0", token="9-" + nm, name_prefix="fhpool_" + nm).__dict__["owner"]
        p = P.ContainerPool("u_w0", token="9-" + nm, name_prefix="fhpool_" + nm)
        p.owner = owner
        p._create("/b", "/s")
    removed = P.reap_orphans(log=lambda m: None)
    left = names(stub)
    assert len(left) == 1 and left[0].startswith("fhpool_alive")
    assert len(removed) == 2


def test_reap_spares_young_containers_and_running_exec(stub, monkeypatch):
    dead = "%d:%d" % (2 ** 22 + 5, 1)
    p = P.ContainerPool("u_w0", token="5-dd", name_prefix="fhpool_young"); p.owner = dead
    monkeypatch.setenv("STUB_STARTED", str(int(time.time()) - 5))      # created 5 s ago
    young = p._create("/b", "/s")
    monkeypatch.setenv("STUB_STARTED", str(int(time.time()) - 7200))
    q = P.ContainerPool("u_w0", token="5-ee", name_prefix="fhpool_busy"); q.owner = dead
    busy = q._create("/b", "/s")
    r = P.ContainerPool("u_w0", token="5-ff", name_prefix="fhpool_idle"); r.owner = dead
    idle = r._create("/b", "/s")
    ex = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(30)", "docker", "exec", "-i", busy, "python3", "-u", "/runner.py"])
    try:
        time.sleep(0.3)
        removed = P.reap_orphans(log=lambda m: None)
    finally:
        ex.kill(); ex.wait()
    assert removed == [idle]
    assert names(stub) == sorted([young, busy])


def test_legacy_containers_only_with_opt_in(stub):
    sub = subprocess.Popen([sys.executable, "-c", "pass"]); sub.wait()
    name = "fhpool_%d_ab12_1" % sub.pid
    subprocess.run(["docker", "run", "-d", "--name", name, "--label", "bench.pool=old_w0", "x"], check=True, capture_output=True)
    assert P.reap_orphans(log=lambda m: None) == [] and names(stub) == [name]
    assert P.reap_orphans(log=lambda m: None, legacy=True) == [name] and names(stub) == []


def test_key_cap_waits_then_proceeds(stub, monkeypatch):
    used = [170]
    monkeypatch.setattr(P, "my_keys", lambda uid=None: (used[0], 200))
    monkeypatch.setattr(P, "KEY_CAP", 160)
    msgs = []
    threading.Timer(0.6, lambda: used.__setitem__(0, 100)).start()
    t0 = time.time()
    P._reserve_key(poll=0.1, log=msgs.append)
    assert time.time() - t0 >= 0.5 and msgs and "waiting" in msgs[0]
    P._release_key()
    assert P._PENDING[0] == 0


def test_key_cap_timeout_is_a_clear_error(stub, monkeypatch):
    monkeypatch.setattr(P, "my_keys", lambda uid=None: (190, 200))
    monkeypatch.setattr(P, "KEY_CAP", 160)
    with pytest.raises(RuntimeError, match="kernel keys stayed above the cap"):
        P._reserve_key(timeout=0.3, poll=0.1, log=lambda m: None)
    assert P._PENDING[0] == 0


def test_pending_creations_count_against_the_cap(monkeypatch):
    monkeypatch.setattr(P, "my_keys", lambda uid=None: (158, 200))
    monkeypatch.setattr(P, "KEY_CAP", 160)
    P._reserve_key(); P._reserve_key()
    try:
        with pytest.raises(RuntimeError):
            P._reserve_key(timeout=0.2, poll=0.05, log=lambda m: None)
    finally:
        P._release_key(); P._release_key()
    assert P._PENDING[0] == 0


def test_my_keys_reads_proc(monkeypatch):
    used, lim = P.my_keys()
    assert used is None or (used >= 0 and lim >= used)


CHILD = r'''
import sys, time
sys.path.insert(0, %r)
from bench import pool as P
p = P.ContainerPool("u_w0", token=P.new_token())
p.install_exit_cleanup()
for _ in range(2): p._create("/b", "/s")
if sys.argv[1] == "raise":
    raise ValueError("boom")
if sys.argv[1] == "exit":
    sys.exit(0)
print("READY", flush=True)
time.sleep(60)
'''


@pytest.mark.parametrize("how", ["exit", "raise", "sigterm", "sighup"])
def test_cleanup_on_every_exit_path(stub, how):
    env = {**os.environ, "BENCH_POOL_KEY_CAP": "1000000"}
    pr = subprocess.Popen([sys.executable, "-c", CHILD % str(S2), how], env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    if how.startswith("sig"):
        assert pr.stdout.readline().strip() == "READY"
        assert len(names(stub)) == 2
        pr.send_signal(signal.SIGTERM if how == "sigterm" else signal.SIGHUP)
    pr.wait(timeout=120)          # a loaded machine (28 workers) took more than 30 s to import and clean up
    assert names(stub) == [], pr.stderr.read()


def test_slot_kill_removes_only_its_token(stub):
    from bench import runner as R
    a, na = mk("run1_w0", "1-aaaa", 1)
    b, nb = mk("run1_w0", "2-bbbb", 1)
    slot = R._PoolSlot("run1_w0", Path("."), {"BENCH_POOL_TOKEN": "1-aaaa"})
    slot.kill()
    assert names(stub) == nb
