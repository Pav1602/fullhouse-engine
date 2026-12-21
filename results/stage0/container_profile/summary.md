# Container match profile (machine load average 50-57 on 28 cores, another worker running 12 podman jobs)

One 400-hand match, six reference bots, official `docker` mode (`bench/profile_container.py`, raw in `match400.json`):
- container start-up (waited for in the warm-up calls): 65 s + 35 s + 5 s = about 105 s wall to get all six ready
- 400 hands: 5.9 s (14.7 ms per hand, 2,370 decisions, 2.4 ms mean per decision through the pipe)
- tear-down: 6 x 5.0 s = 30 s (`BotProcess.stop` waits 5 s per bot for `docker run --rm -i` to exit, then kills)
- total 142 s. Start-up 74%, tear-down 21%, hands 4%.

podman primitives under the same load (seconds): `run` of a trivial container 90, 97, 56 sequential; 74, 88, 111 for three at once
(no worse than sequential: slow per call, not serialised); `run -d` 27; `exec` 7.7, 3.3, 14; `rm -f` 14; even `podman images` took more than 120 s.
Cause: vfs storage driver (`sandbox_local/conf/storage.conf`) copies the image layers for every new container, plus a CPU oversubscribed host.

docker vs docker-pool at the same time, one worker each, 8 matches x 100 hands, identical per-hand results (`docker_vs_pool_concurrent.json`, load about 27):
docker 15.2 s per match (6.6 hands/s/worker); docker-pool 10.2 s steady (9.8 hands/s/worker): 6.5 s in the match (exec starts, hands, stop), 3.7 s reset after the match; first match 22 s.
Subprocess: 1.2 s per 60-hand match (50 hands/s/worker).
