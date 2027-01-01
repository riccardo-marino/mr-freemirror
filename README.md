# MR FreeMirror for Freenet

**Publish a second, text-only edition of a WordPress site on [Freenet](https://freenet.org/).** Readers can save the entire edition as one HTML file, open its index and read every article offline.

Created by [Riccardo Marino](https://www.riccardomarino.net/en/english/) in Ivrea, Italy · [Project overview](https://www.riccardomarino.net/en/mr-freemirror/) · [Field report](https://www.riccardomarino.net/en/apps-en/wordpress-freenet-mac-offline/)

Experimental software · [GPL-2.0-or-later](LICENSE) · English and Italian WordPress interface

## Explore two editions

Open a link in the Freenet browser viewer and select a title under *Articoli*. No installation is required.

| Edition | What to look for |
| --- | --- |
| [Riccardo Marino](https://freenet.org/open?via=browser#4kKsN6YZ6XPtzVbiQYLCTEfuHREvFEog4nzA4uELa9Vq/) | Move between essays using the index inside the edition. |
| [Ivrea Observatory](https://freenet.org/open?via=browser#7ydeEyXyLsdxRCnhxgk5qzFAhxJRbKPgUMH92dVNzVQ/) | Compare the experience of reading an observing guide with using the [live observatory](https://www.ivreaobservatory.it/). Images and interactive tools stay on the original site. |

## Try a local export

1. Copy the [mr-freemirror](mr-freemirror/) directory into `wp-content/plugins/` on a test site running WordPress 6.2+ and PHP 7.4+. Activate **MR FreeMirror for Freenet**.
2. Open **Tools → MR FreeMirror for Freenet**. Select a few public articles, then choose **Preview**. Check any passages that refer to photographs or embedded content.
3. Choose **Download index.html**. Disconnect from the network and reopen the saved file in a browser.

This exercise stays local. You can stop here without installing a node or configuring publication.

## Choose a publishing setup

| Component | Version | Intended use |
| --- | --- | --- |
| [WordPress plugin](mr-freemirror/README.md) | 0.6.0 | Select, preview and export text. |
| [Linux agent](linux/README.md) | 0.8.0-rc1 | Fresh installation on x86-64 or ARM64. Start with the local smoke test. |
| [Windows x64 preview](windows/README.md) | 0.9.0-alpha1 | Local tests only. Extract both folders, then run windows/Installa.cmd. |
| [macOS agent](macos/README.md) | 0.6.0 | Upgrade an existing installation with Local Agent 0.4.0 and Public Agent 0.5.1. |

The agent fetches the edition over HTTPS. A local node lets you check the result. If you enable public delivery for a site, the public agent uses `fdev` to sign updates on your machine. The signing key stays off the WordPress server.

**Before enabling automatic publication**, check the selection rules, including how your site handles membership content. Future posts can enter the edition automatically. Pausing delivery stops future sends but cannot recall copies readers already have. Keep independent backups of your site and signing keys.

## What happens when the publisher goes offline?

On 31 December 2026, I retrieved five essays from my blog and five articles plus eight page extracts from Ivrea Observatory through a remote node. All 18 entries matched the source text. My publishing node was still online.

A reader who saved the file can keep reading. Can a new reader fetch it after the publisher disconnects? How quickly does a correction reach someone opening the same address? These questions guide the next tests. A successful retrieval alone cannot establish long-term availability.

## Share a result

For a reproducible issue, include the component version, platform, expected behaviour and what happened. For a retrieval test, include the edition, time zone, timestamp and whether you used a fresh node or the hosted viewer. Remove pairing codes, keys, private paths and unpublished content. [Contact Riccardo privately](https://www.riccardomarino.net/prendiamoci-un-caffe/) for sensitive reports.

An independent project by Riccardo Marino, developed with [SenzaDistanza.it](https://www.senzadistanza.it/) as a testing ground. No official affiliation with Freenet. The bundled QR library retains its [MIT licence](mr-freemirror/QR-LICENSE.txt).
