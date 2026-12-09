# Player download

[**Download WoF 1.2.4 for Windows**](https://github.com/mysteriouskangaroo/WoF/raw/main/releases/WoF-1.2.4-Windows.zip)

Version 1.2.4 wraps longer puzzle categories across two right-aligned lines in the original font. Names that still do not fit end with ... on the second line. The time-remaining display may cover that line temporarily; the normal category redraw restores it afterward. Includes all 1.2.3 features, fixes and the cleaned default puzzle collection.

Extract the entire ZIP into a writable folder and run `WheelOfFortune/wof.exe` or `Play.bat`. The ZIP includes the Windows game, artwork, default and arcade CSV collections, and player instructions. No developer tools or DOSBox are needed. Do not use GitHub's source-code ZIP as the player download.

The download starts with an empty champion list and includes no seen-puzzle history. For upgrades, preserve your `clist.dat` and your `wof-settings.ini`, customized `prizes.csv`, and any customized puzzle CSV; shared history remains in Common AppData. See `INSTALL.txt` inside the ZIP.

Windows XP SP3, 7, 8, 10 and 11 are compatibility targets. Runtime testing has been performed on Windows 11 only.

The adjacent `.sha256` file verifies the ZIP. The `.manifest.json` lists the packaged files, sizes and SHA-256 hashes, source revision and whether the source had local edits. The same manifest is inside the download.

Developers: update `VERSION`, then run `./Release.ps1 -GameRoot <game-folder>` from the repository. It rebuilds and validates the engine, packages a fixed file list with fresh champions, extracts the ZIP, and launches that exact extracted game with its complete CSV before publishing it here. Private inputs, backups and staging stay in ignored `local/`. Build tools are listed in the [project README](../README.md#build-on-windows).
