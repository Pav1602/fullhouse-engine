# Local rootless sandbox (podman, no sudo)

Result: rootless podman 6.2.1 runs the official image with the official flags. All four limits are ENFORCED (raw output below).
The official `sandbox/match.py` in Docker mode runs unmodified through a `docker` shim (see `proof_match.txt`).

## Install steps actually run
```
# 1. prerequisites checked: no /usr/bin/newuidmap, /etc/subuid has gsgill:100000:65536,
#    user cgroup controllers delegated: cpu memory pids
brew install podman                      # podman 6.2.1, crun, conmon, pasta, netavark (~10 min, big deps)
mkdir -p ~/.config/containers
echo '{"default":[{"type":"insecureAcceptAnything"}]}' > ~/.config/containers/policy.json
echo 'unqualified-search-registries = ["docker.io"]' > ~/.config/containers/registries.conf
# bin/newuidmap, bin/newgidmap: fake helpers (see below); conf/storage.conf: vfs driver, ignore_chown_errors
podman build -t fullhouse-sandbox:latest -f sandbox_local/Dockerfile.rootless sandbox/    # ~66 s
```
Two deviations, both forced by having no root and no `newuidmap`:
1. `bin/newuidmap`/`newgidmap` are fake scripts that map only container uid 0 -> host uid 1000 (an unprivileged process may map its own uid). Subuid ranges are NOT used. Result: container "root" is the unprivileged host user; there is no uid 1000 inside. The `docker` shim therefore rewrites `--user 1000:1000` to `--user 0:0` (still unprivileged on the host, and `--no-new-privileges` is kept).
2. `Dockerfile.rootless` is the official Dockerfile plus one line (`RUN echo 'APT::Sandbox::User "root";' > /etc/apt/apt.conf.d/99nosandbox`) so apt works without setgroups. Package set and pins are identical (python:3.10-slim, eval7 0.1.7, numpy 1.26.4, scipy 1.13.0, treys 0.1.8, scikit-learn 1.5.2). The vendored `sandbox/Dockerfile` is untouched. Verified inside: numpy 1.26.4, eval7 imports.

## Run
```
export PATH=/home/gsgill/Projects/Poker-bot/fullhouse-engine/season2-handoff/sandbox_local:$PATH   # docker shim first
USE_DOCKER=true season2-handoff/.venv/bin/python sandbox/match.py bots/aggressor/bot.py bots/mathematician/bot.py ... --hands 50
# the exact flags match.py passes (shim forwards them to podman):
docker run --rm -i --network none --memory 768m --memory-swap 768m --cpus 0.5 --read-only --no-new-privileges \
  --user 1000:1000 --tmpfs /tmp:size=20m -v <botdir>:/bot:ro -e ACTION_TIMEOUT=2 -e BOT_PATH=/bot/bot.py \
  -e BOT_DATA_DIR=/bot/data fullhouse-sandbox:latest
```
Set `FH_DOCKER_LOG=<file>` to log every docker invocation the shim sees. A harmless podman warning ("/ is not a shared mount") is printed on stderr.
Startup overhead: about 0.9 to 1.2 s wall per container start (`python3 -c pass`), measured below.

## Proof tests (run with the exact official flags above; bot dir mounted at /bot:ro)
Raw output is copied from `proof_raw.txt`. Image was started with `R="docker run --rm -i --network none --memory 768m --memory-swap 768m --cpus 0.5 --read-only --no-new-privileges --user 1000:1000 --tmpfs /tmp:size=20m -v <dir>:/bot:ro fullhouse-sandbox:latest"`.

```
$ (a) network
FAILED 1.1.1.1 OSError(101, 'Network is unreachable')
FAILED 8.8.8.8 OSError(101, 'Network is unreachable')
DNS FAILED gaierror(-3, 'Temporary failure in name resolution')
exit=0

$ (b) writes
FAILED /etc/x OSError(30, 'Read-only file system')
FAILED /home/botuser/x OSError(30, 'Read-only file system')
FAILED /x OSError(30, 'Read-only file system')
FAILED /bot/x OSError(30, 'Read-only file system')
FAILED /usr/x OSError(30, 'Read-only file system')
WROTE /tmp/ok
exit=0

$ (c) 1GB alloc
exit=137

$ (d) cpu 10s
wall 10.0 cpu 5.01
exit=0

```
(a) outbound network: ENFORCED. Every connect fails with "Network is unreachable"; DNS fails.
(b) write outside tmp: ENFORCED. /etc, /home/botuser, /, /bot, /usr all "Read-only file system"; only the 20 MB /tmp tmpfs is writable.
(c) 1 GB allocation: ENFORCED. Process killed (exit 137 = SIGKILL, OOM at the 768 MB limit); it never printed the final line.
(d) CPU 0.5: ENFORCED. 10.0 s wall gave 5.01 s CPU time (`--cpus 0.5`).

## Startup overhead
```
$ time docker run --rm -i ... fullhouse-sandbox:latest python3 -c pass
real 0m1.231s   (earlier run without --tmpfs/-v: 0.85 s)
```
```

## Official Docker-mode match
`proof_match.txt`: 4 reference bots, 50 hands, USE_DOCKER=true, 5.2 s total; includes the 4 `docker run` lines the shim received from the unmodified match.py.
Known fidelity gaps vs real Docker: container uid is 0 (host-unprivileged) not 1000; vfs storage; fake newuidmap. Rootless networking uses pasta but `--network none` gives no interfaces at all (test a).
