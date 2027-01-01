# MR FreeMirror for Freenet · Linux 0.8.0-rc1

A Python companion for the MR FreeMirror WordPress plugin. Publish a text edition through a Freenet node you control. The WordPress site sends eligible posts over HTTPS. Signing keys remain on your Linux machine.

**Experimental release for fresh installations.** Linux x86-64 and ARM64, including 64-bit Raspberry Pi OS as a test target. Runs without a graphical desktop. The macOS agent and WordPress plugin stay at 0.6.0. No automatic migration between devices is provided.

## Raspberry Pi 4 and Linux endurance trial

Use a fresh non-root account on 64-bit Raspberry Pi OS or Linux x86-64 with Python 3.9+, TLS certificates and Internet access for the initial download. From this directory run:

    sh trial.sh

For offline installation use `sh trial.sh --offline /path/to/archives` with the two matching archives described below. An existing installation from a different build is left in place. The trial uses disposable keys and two simulated WordPress sites, one real local Freenet process and a loopback viewer. No site pairing or public distribution is required. The initial test simulates a timeout on one site and checks recovery on the next poll. The 72-hour phase checks both sites every five minutes and samples the peer's resident memory. Each new run replaces the previous report.

When a systemd user manager is available, the script starts a transient service. Keep the user logged in if lingering is off. Otherwise keep the foreground terminal open. Avoid suspend and reboot during the trial.

    cat ~/MR-FreeMirror/trial-report.json
    systemctl --user status mr-freemirror-trial
    journalctl --user -u mr-freemirror-trial -n 20
    # To cancel a managed trial:
    systemctl --user stop mr-freemirror-trial

Only the first command applies in foreground mode. Cancel there with Ctrl+C. A complete run must say `passed` with `target_hours` equal to 72 and at least 259200 elapsed seconds. A stale `running` report after a power loss is inconclusive. The test does not measure internet availability, persistence on the public network or boot behaviour. For a separate reboot check, use the local service instructions below on an empty test account and verify `systemctl --user is-active mr-freemirror-local` after reboot. To check unattended startup, verify that the user manager starts at boot before relying on it.

## Try it without WordPress

Use a regular Linux account with Python 3.9 or later and standard TLS certificates. Allow disk space for two executables, temporary downloads and node data. Run from this extracted folder.

    python3 install.py --check
    python3 install.py
    python3 ~/MR-FreeMirror/smoke.py

The first command checks basic host compatibility. Installation fetches the two official [Freenet 1.0.2 release archives](https://github.com/freenet/freenet-core/releases/tag/v1.0.2) for the detected architecture. The bundled assets.json records the SHA-256 digests from GitHub release metadata. Each executable is checked against its archive digest and ELF architecture before use. The installer refuses to overwrite an existing ~/MR-FreeMirror directory. Neither service is started automatically.

For a disconnected installation, place the matching fdev and freenet tar.gz files listed in assets.json in one directory and run python3 install.py --offline /path/to/archives. Executables are distributed separately by their upstream project. This version pins a tested release. If a network peer exits with code 42, check the upstream release before attempting a managed binary upgrade.

The smoke test creates disposable keys, a loopback-only local peer and three local contracts. It exercises initial publication, an unchanged edition and an edit. It simulates WordPress, peers and gateway checks locally. A PASS does not establish public replication. No WordPress account or real publishing key is needed.

## Pair a separate test site

Use a test WordPress installation with MR FreeMirror for Freenet 0.6.0 and HTTPS. Generating a new pairing code invalidates the previous one for that site. Leave existing production sites and signing keys alone.

    cd ~/MR-FreeMirror
    python3 manage.py add demo
    python3 manage.py list
    python3 agent.py

Enter the full HTTPS admin-post.php endpoint, a title, it or en for the template, then the hidden pairing code. CLI prompts are currently in Italian. The local agent runs in the foreground on 127.0.0.1 port 17510 and polls every five minutes. Check python3 ~/MR-FreeMirror/agent.py --status from another shell. Ctrl+C stops the foreground service.

## Optional systemd user services

Stop foreground agents first. The units expect /usr/bin/python3 version 3.9 or newer. Ensure the two unit names are unused. If a user bus is unavailable, keep using foreground mode.

    cd ~/MR-FreeMirror
    mkdir -p ~/.config/systemd/user
    cp -n systemd/mr-freemirror-*.service ~/.config/systemd/user/
    systemctl --user daemon-reload
    systemctl --user enable --now mr-freemirror-local.service
    systemctl --user status mr-freemirror-local.service

User services normally depend on a user session. Test reboot and logout separately before relying on unattended operation. To stop the local service, use systemctl --user disable --now mr-freemirror-local.service.

## Optional public distribution

Use only a new test publisher whose content may remain public indefinitely. The prepare command creates a new public contract identity. Never use this workflow to take over an existing production edition. Back up signing keys and the private configuration securely before publishing. The agents set XDG_CONFIG_HOME to ~/MR-FreeMirror/private. Keep pairing tokens, profiles, private keys, logs and receipts out of version control.

Enable an automatic plan for eligible posts in WordPress. Check the local edition first. Verify access rights, particularly for content behind third-party paywalls. Then prepare and review the public edition.

    cd ~/MR-FreeMirror
    python3 manage.py prepare demo
    python3 public/automatic/public_agent.py preview demo

Inspect ~/MR-FreeMirror/public/automatic/demo-preview.html. To enable the public worker, run systemctl --user enable --now mr-freemirror-public.service or use python3 ~/MR-FreeMirror/public/automatic/public_agent.py daemon in another terminal. It remains idle with no active sites. The public peer requires a free loopback API port 17511 and network port 31411.

    python3 public/automatic/public_agent.py resume demo
    python3 public/automatic/public_agent.py status

Typing ATTIVA authorizes automatic public delivery, including future edits. To stop future sends use python3 public/automatic/public_agent.py pause demo. Pending sends may finish and published copies may persist. To stop the worker use systemctl --user disable --now mr-freemirror-public.service. Check the public gateway separately. One remote match does not prove long-term availability. If an initial publish is uncertain, preserve the key and pending file and investigate before retrying.

## Test coverage

For 0.8.0-rc1, shortened runs (two timed checks each) passed on Linux x86-64 and with the ARM64 binaries under QEMU on x86-64. Both runs exercised two profiles, a simulated timeout, stale-content rejection and recovery. The x86-64 local agent also passed two start/stop cycles with a duplicate-instance check. Full endurance testing is pending. The public node now inherits service stderr for journal management instead of appending to an unbounded file.


The Linux x86-64 test used real Freenet 1.0.2 and fdev 0.3.346 executables in local mode. The same test ran with the ARM64 binaries under QEMU user-mode emulation and host Python. Unit files passed systemd-analyze verify. Physical Raspberry Pi operation, boot under a live systemd user manager, production WordPress pairing and public network delivery with this Linux release remain unverified.

Riccardo Marino · SenzaDistanza.it · Independent project · GPL-2.0-or-later
