# Mindfish Z9 Reader Toolkit

Tools and notes for adapting a Mindfish Z9 / Lamppa R9 e-reader for KOReader. This folder is organized as a standalone source package; the surrounding workspace is not part of the package.

## 中文簡介

給 Mindfish Z9／Lamppa R9 電子書閱讀器（Android 4.4.2、armeabi-v7a）搭配 KOReader 使用的工具包，主要內容：

- **KOReader 簡轉繁外掛**：書內選單多一項「簡體轉台灣繁體」，離線用 OpenCC `s2twp` 把 EPUB／UTF-8 TXT 轉成台灣繁體副本；原書保留，也不會覆寫已存在的副本。
- **芫荽（Iansui）字型**：一行指令透過 ADB 裝到 KOReader、系統 Fonts、多看（DuoKan）與 AlReader 的字型資料夾。
- **Mac 端批次轉換**：`z9-opencc.py` 可一次轉換電腦上或透過 ADB 轉換裝置上的多本書。
- **啟動器與韌體筆記**：讓 E-Ink Launcher 重開機後仍是主畫面的作法與研究紀錄。這屬於系統層修改，套用前請先逐台確認韌體。

### 快速開始

1. 閱讀器已安裝 KOReader，並開啟 USB 偵錯；用 USB 接上裝有 `adb` 的電腦。
2. 取得本專案：按 GitHub 頁面上的 **Code → Download ZIP**，或用 `git clone`。
3. 在專案資料夾執行 `bash install-opencc-koplugin.sh`，然後重新啟動 KOReader。
4. 開啟一本 EPUB 或 TXT，從書內選單選 **簡體轉台灣繁體** → **將目前的 EPUB／TXT 轉成台灣繁體副本**，轉好的 `.zh-TW` 副本會放在原書旁。

要安裝芫荽字型，執行 `bash install-fonts.sh`。同時連著多台 Android 裝置時，在指令前加上 `ANDROID_SERIAL=裝置序號`。Mac 端轉換的中文說明見 [`README-OpenCC.md`](README-OpenCC.md)，完整細節見下方英文說明。

## Project status

The first setup was made on an R9/Z9 running Android 4.4.2 (API 19), `armeabi-v7a`, KOReader 2021.01.1, and Modificator E-Ink Launcher 0.1.8.3. A second unit with the same firmware build was then processed; its device-specific evidence and network-dependent verification are in [`docs/Current-Changes.md`](docs/Current-Changes.md). SarkBook 3.4.214 was the original launcher and has been removed from both units. Other units may have different firmware or permissions; inspect each device before applying system-level changes.

| Area | What is included | Current evidence |
|---|---|---|
| KOReader OpenCC | Offline KOReader plugin for EPUB and UTF-8 TXT; OpenCC `s2twp` ARMv7 executable and dictionaries | Installed on the connected Z9; KOReader logged the plugin load. No book has been converted yet. |
| Launcher selection | UiAutomator source and its small `z9-home-default.jar`; launcher runbook | E-Ink Launcher remained HOME after reboot on both units. Their original `services.jar` hashes matched; OEM JARs remain local and excluded. |
| Mac conversion fallback | `z9-opencc.py` for Mac files or ADB paths | Source and usage notes are included; it leaves the original book intact. |
| Firmware research | Launcher and firmware compatibility notes | No alternate OS was flashed. No R9-specific recovery image has been verified. |
| App cleanup | Six alternate readers disabled; Comic888, UC Browser, EasyTouch, and Moon+ Reader Pro uninstalled; SarkBook, SarkReader, and Exchange system APKs removed | Package state was checked after reboot on both units. System APK recovery copies remain local and ignored. |
| Browser homepage | Built-in Android Browser | Google homepage preference is set on both. The second unit could not load it while Wi-Fi authentication failed and its clock remained at 1970. |

Six alternate reader apps remain disabled without clearing their data. Exact package names, removed system APKs, local recovery instructions, and the current app inventory are in [`docs/Current-Changes.md`](docs/Current-Changes.md).

## Quick start

Install the KOReader OpenCC plugin over ADB, then restart KOReader:

```sh
bash install-opencc-koplugin.sh
```

If more than one Android device is connected, select the Z9 explicitly:

```sh
ANDROID_SERIAL=YOUR_DEVICE_SERIAL bash install-opencc-koplugin.sh
```

Install the Iansui (芫荽) font to KOReader and system reader font directories over ADB:

```sh
bash install-fonts.sh
```

If more than one Android device is connected, select the serial explicitly:

```sh
ANDROID_SERIAL=YOUR_DEVICE_SERIAL bash install-fonts.sh
```

Open an EPUB or TXT book and use the book menu: **簡體轉台灣繁體** → **將目前的 EPUB／TXT 轉成台灣繁體副本**. The converted `.zh-TW` copy is saved beside the source; the source and any existing copy are preserved.

For the Mac-side converter, see [`README-OpenCC.md`](README-OpenCC.md). For launcher behavior and per-device checks, start with [`docs/Current-Changes.md`](docs/Current-Changes.md) and [`docs/Launcher-Runbook.md`](docs/Launcher-Runbook.md).

## Wi-Fi book transfer

The installed KOReader 2021.01.1 package includes its Calibre wireless client. The plugin is present in the device build, but wireless transfer has not yet been tested against a Calibre server on this unit.

To transfer books from a computer, connect the reader and computer to the same local Wi-Fi network. In Calibre, start **Wireless Device Connection** from **Connect/share**. In KOReader, choose **Calibre → Connect**; on first use, choose the inbox folder for received books. Then use Calibre's **Send to device** action. KOReader uses Calibre's Wireless Device Connection, not its Content Server. See the [KOReader Calibre guide](https://github.com/koreader/koreader/wiki/calibre).

If automatic discovery fails, use **Calibre → Wireless settings → Server address → Manual** in KOReader and enter the address and port shown by Calibre. The reader's Wi-Fi was off when this toolkit was prepared; joining a network remains a per-device setup step.

## System language

The device locale is set to Traditional Chinese (`zh_TW`). After reboot, the Android Settings screen was verified with Traditional Chinese labels such as **設定** and **語言與輸入設定**. Some individual apps may still show Simplified Chinese when their own resources do not include a Taiwan translation.

## Package map

- `opencc.koplugin/` — KOReader menu plugin, markup-aware EPUB conversion, native OpenCC executable, dictionaries, and license texts.
- `fonts/` — Iansui (芫荽) font (`Iansui-Regular.ttf`) and SIL Open Font License 1.1 terms.
- `install-fonts.sh` — installs fonts to KOReader, system Fonts, DuoKan, and AlReader over ADB.
- `z9-opencc.py` — Mac/ADB conversion fallback; accepts several books in one run.
- `tests/` — standard-library unit tests for `z9-opencc.py` (`python3 -m unittest discover -s tests`).
- `SetLauncherDefaultBinderTest.java` and `z9-home-default.jar` — Android 4.4 UiAutomator helper for setting the HOME preference.
- `patch-services-launcher.py` — rebuilds the device-specific Launcher framework change from an exact-hash original JAR.
- `build-opencc-android.sh`, `install-opencc-koplugin.sh` — build and install helpers.
- `docs/` — current modification inventory, launcher runbook, and research.
- `backups/` — local-only OEM framework and removed system APK recovery copies; ignored and absent from a public checkout.

## Device-specific Launcher change

On this R9, Android's framework reset the HOME preference to SarkBook during boot. A firmware-specific `services.jar` change made the E-Ink Launcher survive ordinary reboot. The public package does **not** include either the original or modified OEM `services.jar`; both contain firmware-specific Android framework code. `patch-services-launcher.py` accepts only the exact known original SHA-256, verifies the target method, and rebuilds an unsigned JAR locally using user-supplied smali/baksmali tools. It does not install the result. A different hash is rejected and requires fresh firmware analysis. See the [launcher runbook](docs/Launcher-Runbook.md) for prerequisites and recovery steps.

## Supported conversion scope

- TXT must be UTF-8 for the KOReader plugin. The Mac fallback also recognizes BOM-marked UTF-16 and UTF-32 TXT.
- EPUB must be a standard single-disk ZIP archive. The plugin rejects ZIP64, encrypted entries, unsupported flags, invalid UTF-8, and files beyond its documented size limits.
- The plugin converts visible text in markup entries and keeps tags, attributes, scripts, CSS, images, fonts, and other binary content unchanged.

## License

The project is licensed under AGPL-3.0 because the EPUB ZIP writer is adapted from KOReader's AGPL-3.0 code. Third-party OpenCC, dictionary, and LuaRocks notices are included in `opencc.koplugin/licenses/` and [`THIRD-PARTY-NOTICES.md`](THIRD-PARTY-NOTICES.md).
