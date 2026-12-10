First public beta of the Deck Link fork of [ET Phone Home](https://github.com/CanuteTheGreat/etphonehome), based on upstream 0.9.6.

### Downloads

| Device | File | Installation |
| --- | --- | --- |
| Android phone | `Deck-Link-0.1.0-beta.1-Android.apk` | Install the APK and open **Deck Link**. It installs alongside the upstream Android app. |
| Steam Deck | `Deck-Link-0.1.0-beta.1-SteamOS.zip` | Extract in Desktop Mode. Open a terminal in the extracted folder, run `bash install.sh`, then open **Deck Link** from the application menu. Requires an existing ET Phone Home Linux CLI, Python 3, Zenity and sudo. |
| Windows PC | Built-in Wi-Fi | Join the hotspot from Windows Quick Settings. For ETPH USB use the [upstream Windows client](https://errant.solutions/etphonehome/). |

### Included

- **USB on Steam Deck.** The graphical launcher runs the existing CLI, displays session output and lets you disconnect. Start USB sharing on the phone before connecting.
- **Phone Wi-Fi hotspot.** The Android app requests native hotspot activation on Android 16 or later, with a system settings fallback. A second button opens settings for the network password and switch.

### Build and verification

The APK is the same debug-signed beta binary as the [tested build](https://github.com/Lropss/etphonehome/actions/runs/48645381622). Android reports the upstream version 0.9.6 internally. The GitHub release number tracks the Deck Link fork. Future APKs signed with another key will require a reinstall. Linux USB process tests and Android unit tests passed. Physical-device USB and Wi-Fi testing is pending.

Use `SHA256SUMS.txt` to verify the downloads. Source is distributed under the upstream MIT license.
