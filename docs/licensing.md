# Licensing and attribution

[中文](licensing.zh-CN.md)

The root [MIT license](../LICENSE) applies to owner-authored code and documentation. Third-party material keeps its own license and copyright notices; the root license does not relicense it.

| Material | License and provenance |
|---|---|
| Imported AI Passport/XiaoZhi firmware core | MIT, with the exceptions listed below; original copyright retained in [firmware/LICENSE](../firmware/LICENSE), [firmware/NOTICE](../firmware/NOTICE) |
| `firmware/vendor/esp-ml307` | Apache-2.0; upstream notice/license retained, pinned revision in [NOTICE](../NOTICE) |
| Espressif SPIFFS asset generator | Apache-2.0; retained [SPDX header](../firmware/scripts/spiffs_assets/spiffs_assets_gen.py), full license in the [included Apache-2.0 text](../firmware/vendor/esp-ml307/LICENSE) |
| gifdec decoder | Original [public-domain dedication](../firmware/main/display/lvgl_display/gif/LICENSE.txt) |
| Whale companion character/animations | Referenced upstream artwork is CC BY-NC-SA4.0; creators and pinned files/hashes in [asset attribution](../firmware/main/local_terminal/assets/ASSET_LICENSE.txt) and [source manifest](../firmware/main/local_terminal/assets/sources.json) |

The actual whale animation files and converted packs are not committed. Obtain and use them under the upstream terms. If distributing adaptations, retain attribution, identify changes, respect the noncommercial restriction and share-alike terms. See the [Creative Commons license](https://creativecommons.org/licenses/by-nc-sa/4.0/). The reference project's MIT code license does not override its artwork license. This repository does not claim ownership of that character or endorsement by its creators.

Device flash dumps, original firmware backups, private voice metadata/IDs and personal credentials are not project source or public release assets. Generated voice services have their own service terms; a source-code license does not provide API access or access to another user's private voice. Configure your own account and voice.
