# Deck Link

## Steam Deck

In Desktop Mode extract the SteamOS release ZIP, open the extracted folder in Dolphin, then open a terminal there and run `bash install.sh` once. Launch **Deck Link** from the application menu. It needs Python 3, Zenity and sudo.

**USB cable** uses the existing executable at `~/Downloads/etphonehome` or on PATH. Otherwise choose your trusted executable in the file picker. Start USB sharing on the phone first and close any existing CLI or original GUI session. Enter the Deck sudo password when prompted. The window shows client output. **Disconnect** interrupts the foreground session. The launcher does not add any retry flag or modify your sudo configuration.

**USB cable (ADB)** skips Android Open Accessory negotiation. Use it if the phone is detected but does not return in accessory mode. Replug the cable after enabling USB debugging on the phone, approve this Steam Deck, and start USB sharing on the phone. An accessory timeout also offers one manual retry using ADB. For older CLI versions, check that `etphonehome usb --help` lists `--usb-link`.

**Phone Wi-Fi hotspot** opens NetworkManager’s network picker (or directs you to the system Wi-Fi menu). Select the phone's network and enter its hotspot password.

**Check for updates** checks GitHub Releases immediately. Deck Link also checks at startup at most once every six hours and activates a verified update in the current user’s account.

## Android and Windows

In the customized Android app press **Start phone Wi-Fi hotspot**. Android 16+ requests native Wi-Fi tethering. When the system requires manual activation, the app opens settings. Use **Hotspot password and switch** to see the network name, change the password or stop sharing. On Windows 11 select the same network in Quick Settings → Wi-Fi. This native hotspot uses the ordinary Wi-Fi connection on either client. The separate ETPH encrypted Wi-Fi relay retains upstream licensing.

Build the side-by-side Android APK from `android/` with `./gradlew -PdeckBuild :app:assembleDebug`. The output is `app/build/outputs/apk/debug/app-debug.apk`. Open the fork manually for sharing. Existing auto-start tooling can target the upstream package. Only start one instance of USB sharing at a time. For USB on Windows use the upstream Windows client and its tray app.
