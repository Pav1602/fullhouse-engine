# One sudo command for real Docker

    sudo apt-get update && sudo apt-get install -y docker.io uidmap && sudo usermod -aG docker "$USER"

(then `wsl --shutdown` from Windows, reopen; or `sudo service docker start`).

What it adds over the podman route here:
- Real `--user 1000:1000` (bot runs as uid 1000, not as an unprivileged-mapped container root).
- Official Dockerfile builds unmodified (no apt sandbox workaround, no fake newuidmap).
- Same engine the organisers run, so no flag translation (`--no-new-privileges`) and no shim.
- Faster image layers (overlay2 instead of vfs) and an official runtime, not a fake setuid helper.
Limits already enforced here (network, read-only fs, memory, CPU) would not change.
