# Player download

[**Download WoF 1.2.7 for Windows**](https://github.com/mysteriouskangaroo/WoF/raw/main/releases/WoF-1.2.7-Windows.zip)

[Older releases](old/) include their original manifests and checksums.

Version 1.2.7 fixes category line two being erased by the smaller countdown clears between turn actions, including spinning, buying vowels, solving and selecting consonants. Both lines keep their right alignment and overflow ellipses; the active countdown can still cover line two. The wheel also starts smoothly in rounds 2 and 3, with its animation and prize-slot counters matching the newly drawn position. All 1.2.6 prize validation, selected-prize display and puzzle collections are included.

Extract the entire ZIP into a writable folder and run `WheelOfFortune/wof.exe` or `Play.bat`. The ZIP includes the Windows game, artwork, default and arcade CSV collections, and player instructions. No developer tools or DOSBox are needed. Do not use GitHub's source-code ZIP as the player download.

The download starts with an empty champion list and includes no seen-puzzle history. For upgrades, preserve your `clist.dat` and your `wof-settings.ini`, customized `prizes.csv`, and any customized puzzle CSV; shared history remains in Common AppData. See `INSTALL.txt` inside the ZIP.

Windows XP SP3, 7, 8, 10 and 11 are compatibility targets. Runtime testing has been performed on Windows 11 only.

The adjacent `.sha256` file verifies the ZIP. The `.manifest.json` lists the packaged files, sizes and SHA-256 hashes, source revision and whether the source had local edits. The same manifest is inside the download.

Developers: update `VERSION`, then run `./Release.ps1 -GameRoot <game-folder>` from the repository. It rebuilds and validates the engine, packages a fixed file list with fresh champions, extracts the ZIP, and launches that exact extracted game with its complete CSV before publishing it here. Private inputs, backups and staging stay in ignored `local/`. Build tools are listed in the [project README](../README.md#build-on-windows).
