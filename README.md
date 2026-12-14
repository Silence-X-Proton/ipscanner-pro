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
