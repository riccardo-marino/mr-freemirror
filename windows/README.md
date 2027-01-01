# MR FreeMirror · Windows x64 preview

Local testing build 0.9.0-alpha1 by [Riccardo Marino](https://www.riccardomarino.net/en/mr-freemirror/). The installer uses the same Python sources as the Linux agent. Public delivery and automatic startup are disabled.

1. Use a standard Windows 11 x64 test account with 64-bit Python 3.10+ and an internet connection. Extract the entire archive, keeping the linux and windows folders together.
2. Run Installa.cmd in the windows folder. It downloads the two official [Freenet 1.0.2 archives](https://github.com/freenet/freenet-core/releases/tag/v1.0.2), checks their SHA-256 digests and executable architecture, and installs under your user profile in MR-FreeMirror. Existing installations are left untouched. For offline installation run python -X utf8 install.py --offline PATH from this folder, then start the test from Menu.cmd.
3. Look for PASS. The test uses a real loopback peer, two simulated WordPress sites and a simulated gateway. It exercises edits, timeouts and recovery. No pairing code is needed.
4. Open Menu.cmd in the installed folder to repeat the test, pair a separate HTTPS test site, start the foreground agent or check its status. Stop with Ctrl+C. Leave existing WordPress pairings untouched. New pairing codes invalidate previous ones.

Use a separate Windows account for tests. The profile folder contains private configuration. Freenet stores signing keys in the Windows roaming application data folder under freenet/website-keys. The test uses random mrfm-test- names and cleans up its own keys on normal exit. Forced termination can leave test files behind. Keep real keys private. Never upload an installed folder or share logs containing personal details. To remove the preview stop the agent and remove its installation folder only after backing up any paired profiles. Existing Freenet data is separate.

Windows on ARM, public delivery and production pairing are outside this preview. Report only the error text and versions after removing personal paths and any tokens.
