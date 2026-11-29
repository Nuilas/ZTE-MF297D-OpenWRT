# Xray TLS batching — optional performance experiment

This patch improves a CPU-bound VLESS/TLS/Vision path; it does **not** solve
500 Mbps plain TCP VPN throughput on MF297D. It is disabled in normal builds.
The existing VPN credentials, routing and TTL settings are not changed.

Real remote-server tests, TTL 64 enabled, same server 73052, four TCP streams:

| Core | Two download results (Mbps) |
| --- | --- |
| Upstream 26.11.9 | 78.96 / 88.31 |
| Patched 26.11.9 | 128.97 / 121.37 |

This uses speedtest-go, **not** the Windows Ookla application. Controlled local
VLESS tests separately measured plain traffic 121 → 212 Mbps and HTTPS/Vision
direct-copy 573 → 555 Mbps. Local HTTPS results are not Internet Speedtest
results. Small differences between runs and unrelated traffic remain possible.

After installation as the main managed Xray service, two further tests measured
96.23 and 109.27 Mbps. That run was not a matched baseline comparison; the
temporary diagnostic process's 121–129 Mbps has not yet been reproduced by the
main service's CLI. The user's subsequent Windows Ookla test reported
**193.19 Mbps down / 50 Mbps up**, versus the earlier **126 / 56 Mbps** result
with TTL 64 and Xray. This is a user-reported before/after result across
different runs, not a simultaneous controlled benchmark. Treat this as a
partial optimization under investigation, not a completed 500 Mbps speed fix.

The patch batches complete buffered TLS application records only after Vision
downlink command 1. It preserves initial framing and command 2 direct-copy,
handles both uTLS Conn and Chrome UConn readers, and defers TLS 1.3 control
processing until the next read. Local TCP writes are coalesced to 64 KiB with a
2 ms timer. This can add up to roughly 2 ms of intentional buffering latency;
scheduling or network backpressure can add more. Protocol buffer sizes stay
unchanged. Added tests cover byte integrity, fragmented reads, TLS 1.2/1.3,
KeyUpdate, no-wait reads, transition guards, writer ordering, flushes and errors.

## Build into your existing Ubuntu/DivineWRT tree

Keep your current `.config` and custom packages. You need Python 3.10+, patch,
and Go 1.27+. Sources and dependencies are pinned, and the two source archives
are checked with SHA256. Upstream Xray is MPL-2.0; uTLS retains its upstream
BSD license. Both licenses remain in the extracted source trees.

```sh
cd ~/MF297D
git pull --ff-only
cd ~/build-mf297d-nand
XRAY_TLS_BATCH=1 sh ~/MF297D/nss/build.sh nand "$PWD"
```

With no `GO_BINARY` override, `nss/build.sh` prepares the OpenWrt
`golang1.27/host` dependency first. No separate system Go installation is needed.
The builder checks versioned `staging_dir/hostpkg/lib/go-*/bin/go` paths and
then your PATH, skipping compilers older than Go 1.27. If your Go
installation is elsewhere, set `GO_BINARY` to that file.
For a standalone staging/test run:

```sh
python3 ~/MF297D/nss/experiments/xray-tls-batch/build.py \
  --tree ~/build-mf297d-nand --go /path/to/go --race
```

The builder stages `files/usr/bin/xray`, which overrides the packaged Xray in
the next firmware. Source trees and `build-info.json` remain under
`mf297d/xray-tls-batch/`. The binary reports its MF297D build marker with
`xray version`. Rebuilding without the environment flag does not remove an
already staged overlay file. To return to the packaged upstream core, remove
**only** `~/build-mf297d-nand/files/usr/bin/xray` before the next build.

Verify normal VPN access and your own workload after installation. This is an
experimental optimization with limited device/server coverage, not a universal
Xray replacement or a guaranteed throughput target. Current release firmware
assets do not include it.
