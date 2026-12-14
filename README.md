# 🌐 IPScanner Pro

Ubuntu CLI for testing **explicitly authorized** networks. Public BGP announcements are not permission to scan. You are responsible for obtaining permission for every selected network, IP and port and for proxy use.

## Install

```bash
bash -c 'f=$(mktemp); curl -fsSL https://raw.githubusercontent.com/Silence-X-Proton/ipscanner-pro/main/install.sh -o "$f" && bash "$f"; rm -f "$f"'
```

Review the installer and this repository before running. Ubuntu installation uses `sudo apt-get`, installs git, Python venv and tmux, and creates `~/ipscanner-pro/.venv`.

## Start / return to session

```bash
bash ~/ipscanner-pro/start.sh
```

Detach with **Ctrl+B**, then **D**. Re-run the command to attach. If the scan completes, press Enter to close the finished session; running the command later starts a fresh scan. No survival after server restart or reboot is promised.

Choose a country or group, worker count and duration. An optional 85% or 90% limit is **RLIMIT_AS on process virtual address space**, not a promise to reserve or use that amount of physical RAM; the process can use less or fail to allocate. More memory does not improve discovery automatically. Workers are capped at 100 for resource safety.

Country profiles cover selected provider ASNs, not all networks in the named country. RIPEstat provides announced network prefixes; they are not necessarily resident, in-country, currently live, or authorized for you. It samples a random IPv4 host from each chosen ASN group in turn; common TCP ports are checked first, followed by the remaining TCP ports 1–65535, subject to duration and network timeouts. It is not an exhaustive scan of the Internet. IPv6 and UDP are not tested. More ports cannot guarantee a proxy exists.

A result requires HTTPS requests to two echo services, exit metadata and a complete 256 KiB download test. Only passing results print, saved incrementally to `results.csv`; download speed is a short sample from your server. Country and ISP classification can be wrong, and two exit IPs may differ. IP-type lookup is best-effort from ProxyCheck; `unknown` means unknown and even `Residential` is not proof of a household, consent, safety, or availability. Open proxies may be malicious or exposed by mistake; do not send credentials, personal or payment data through them.

`requests` connect/read timeouts do not always impose a strict total deadline on every network response; outstanding checks can finish after the selected duration. Search terminates when the timer expires, followed by worker cleanup. Not a proxy service, anonymity guarantee, or residential verification tool.

## Browser dashboard

```bash
bash ~/ipscanner-pro/web.sh
```

The script prints a **private** Cloudflare Quick Tunnel link. Anyone with the complete link can control scan sessions and download results, so do not share it publicly. The token is in the URL fragment and is sent as an authorization header to the dashboard. The service listens only on localhost; Cloudflare carries its traffic. Dashboard credentials and session logs/results are stored with restricted permissions in `~/.ipscanner-pro/`. There is no independent user account or multi-factor authentication; for sensitive or shared servers use a VPN or Cloudflare Access in addition.

Start sessions in the dashboard, check logs and download each session's CSV. Stop an individual session with its Stop button. At most 4 sessions can run at once, each with up to 100 workers. The dashboard disables the CLI memory-cap prompt for web sessions; it does **not** enforce an 85% memory cap. A dashboard restart creates a new token and new public link; active sessions are tracked by PID, but `stop.sh` stops them. The Quick Tunnel is temporary and depends on Cloudflare availability; it is not persistent, and may disconnect or change URL.

Stop the dashboard, its managed session process groups, tunnel, and the `ipscanner-pro` tmux CLI session:

```bash
bash ~/ipscanner-pro/stop.sh
```

Update code and dependencies:

```bash
bash ~/ipscanner-pro/update.sh
```

Updates use `git pull --ff-only`, and do not automatically restart running sessions. Restart the dashboard using `stop.sh` and `web.sh` to load changes; doing so stops managed sessions. This command does not stop independent scanner copies started outside the app. Installer downloads the Cloudflare client from its official GitHub release for x86-64/ARM64; inspect the install script before executing.


### Fresh install or refresh (Ubuntu / Debian)

Run the following as the same user who previously ran the dashboard (root uses `/root/ipscanner-pro`):

```bash
bash <(curl -fsSL https://raw.githubusercontent.com/Silence-X-Proton/ipscanner-pro/main/install.sh)
```

The installer requests a stop for recorded app-managed processes and the `ipscanner-pro` tmux session, updates the repository without discarding changes, updates Python dependencies and the bundled official Cloudflare client, and starts the dashboard. It does not delete existing results or terminate unrelated/manually launched scanners. Existing conflicting local changes must be resolved manually. Only share your private dashboard URL with trusted users.
