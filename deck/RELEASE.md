Deck Link 0.1.0-beta.2 for Steam Deck.

- Checks GitHub Releases on startup at most once every six hours. **Check for updates** runs the check immediately. New builds are verified against GitHub’s SHA-256 digest before activation.
- Added **USB cable (ADB)** and an option to try ADB if the Samsung device fails to return in USB accessory mode. Enable USB debugging, reconnect the phone, authorize this Deck and start USB sharing in the phone app. Use an ET Phone Home CLI whose `usb --help` lists `--usb-link`.
- The Android beta.1 APK is still available in the [previous release](https://github.com/Lropss/etphonehome/releases/tag/deck-link-v0.1.0-beta.1). A signed Android update is pending.

Install this SteamOS release once to enable future updates. Extract the ZIP in Desktop Mode, open a terminal in the extracted folder, and run `bash install.sh`. Then launch **Deck Link** from the application menu.

Automated Linux tests cover the update, checksum rejection and ADB retry. USB with a physical phone is pending.
