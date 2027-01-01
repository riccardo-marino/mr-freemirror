# MR FreeMirror for Freenet

Turn selected WordPress posts into a lightweight HTML edition that readers can open through [Freenet](https://freenet.org/). Keep writing in WordPress. Your publishing node signs the edition, so your Freenet signing key stays off the WordPress server.

**0.6.0 · Experimental · PHP plugin + Python 3 agents · GPL-2.0-or-later**

The publishing logic lives in Python. The `.command` files are short macOS launchers. **You can try the WordPress export from Linux, Windows or macOS today.** This package upgrades an existing macOS setup. See the [Linux installation guide](../linux/README.md) for the separate 0.7.0 release.

## Try it without a Freenet node

1. On a test WordPress site, install the [mr-freemirror](../mr-freemirror/) folder under `wp-content/plugins/` and activate **MR FreeMirror for Freenet**. If you have the plugin release ZIP, upload it under **Plugins → Add New → Upload Plugin** instead. The full source archive includes other components and cannot be uploaded as a plugin.
2. Open **Tools → MR FreeMirror for Freenet**. Select up to 20 public posts. Start with one short post and one long article.
3. Choose **Preview**, then **Download index.html**. Open the downloaded file in your browser and expand the articles. Disconnect from the network and reopen the file to check the offline reading experience.

This produces a local file. No public Freenet upload takes place during these steps. The plugin declares WordPress 6.2+ and PHP 7.4+ as its minimum versions. Its interface supports English and Italian.

## What gets published?

The edition focuses on text. Check the preview for missing images, links, shortcodes and complex blocks. The plugin excludes password-protected posts. Check third-party membership and paywall rules separately before sharing anything.

For automatic delivery, WordPress selects the latest 1–20 public posts. A local agent fetches the edition over HTTPS and verifies it against a local node. The public agent checks the WordPress revision and content digest, signs changes with the site's own key using `fdev`, and compares the result with the origin and a remote gateway. Existing editions can retain static archive sections.

Each publisher has a separate profile. Adding a local profile leaves public delivery off. Enabling it authorizes future changes to the automatic selection. **Copies may remain available after you pause delivery or remove a post.** A successful gateway check shows what was available at that moment. It does not establish how many independent replicas exist or how long they will last.

## Platform status

| Component | macOS | Linux | Windows |
| --- | --- | --- | --- |
| WordPress controls and downloaded HTML | Browser | Browser | Browser |
| Python agents and Freenet tooling | Existing installation tested | Selected components tested locally | Native support pending |
| Managed background services | User LaunchAgents | Experimental systemd units | Service integration pending |

The agents use Python's standard library plus separate `freenet` and `fdev` executables. The release was exercised with Python 3.9 on macOS. Linux tests covered HTML reconstruction and publishing to a local test node with simulated service management. Windows has not been tested.

## Upgrade an existing Mac installation

This source tree includes a **migration** for Local Agent 0.4.0 and Public Agent 0.5.1. It expects both services, their existing profiles, matching keys, receipts and archived editions under the existing setup. A fresh workstation needs a separate installation workflow.

Back up your signing keys separately. From the extracted directory, run the preflight first.

```bash
bash Verifica.command
```

Continue only if the expected profiles appear and each public edition reports `HTML identico`. The upgrade restarts both user services and restores the previous public delivery plan.

```bash
bash Aggiorna.command
python3 ~/MR-FreeMirror/manage.py list
python3 ~/MR-FreeMirror/agent.py --status
python3 ~/MR-FreeMirror/public/automatic/public_agent.py status
```

Check for new timestamps after a full five-minute cycle. To restore the previous programs, pause any newly added public profiles and run `bash Ripristina.command` from the extracted directory. See the [Italian operations guide](LEGGIMI.txt) for details.

**Upgrading WordPress from a customized 0.5.0 package?** Save the displayed badge settings once in the old plugin before replacing it. This preserves site-specific defaults in the WordPress database. See the [plugin guide](../mr-freemirror/README.md).

## Portability notes for the macOS codebase

A useful first milestone is a local-only run with a disposable profile. Use test articles and a separate test key. Keep public delivery disabled.

| Area | Starting point | First change to test |
| --- | --- | --- |
| Edition rendering | [public_agent.py](public_agent.py) and [profiles.py](profiles.py) | Isolate HTML rendering from machine settings and service imports. Compare output byte for byte on each OS. |
| Process locking | [profiles.py](profiles.py) and [public_agent.py](public_agent.py) | Replace direct Unix `fcntl` calls with a portable lock abstraction. Verify two workers cannot publish concurrently. |
| Node and service lifecycle | [agent.py](agent.py), [public_agent.py](public_agent.py) and [migrate.py](migrate.py) | Separate macOS `launchctl`, `os.getuid()` and `/usr/bin/open` from service management, paths and preview launching on other systems. |
| Profile setup | [manage.py](manage.py) | Bootstrap an empty registry without earlier Mac installations. Confirm that a new profile starts local-only. |

When reporting an issue, include the OS, Python version, Freenet and fdev versions, and the smallest reproducible example. Never attach a live installation directory, pairing code, private key, profile file or unpublished article.

## Project

Created by [Riccardo Marino](https://www.riccardomarino.net/) · Experimental lab [SenzaDistanza.it](https://www.senzadistanza.it/)

Independent project. Licensed under [GPL-2.0-or-later](LICENSE). The bundled QR code library carries its own [MIT license](../mr-freemirror/QR-LICENSE.txt).
