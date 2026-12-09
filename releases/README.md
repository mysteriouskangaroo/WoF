# Player download

[**Download WoF 1.2.5 for Windows**](https://github.com/mysteriouskangaroo/WoF/raw/main/releases/WoF-1.2.5-Windows.zip)

Version 1.2.5 updates the optional gamer collection to 1,372 puzzles with clearer categories for game titles, characters, gamer names, hardware and gameplay terms. It includes the 31 reviewed category fixes: fictional Punch-Out!! characters, plural character pairs, Triathlakong as an event, hardware components, and singular/plural object labels. All 1.2.4 game features and fixes are included.

Extract the entire ZIP into a writable folder and run `WheelOfFortune/wof.exe` or `Play.bat`. The ZIP includes the Windows game, artwork, default and arcade CSV collections, and player instructions. No developer tools or DOSBox are needed. Do not use GitHub's source-code ZIP as the player download.

The download starts with an empty champion list and includes no seen-puzzle history. For upgrades, preserve your `clist.dat` and your `wof-settings.ini`, customized `prizes.csv`, and any customized puzzle CSV; shared history remains in Common AppData. See `INSTALL.txt` inside the ZIP.

Windows XP SP3, 7, 8, 10 and 11 are compatibility targets. Runtime testing has been performed on Windows 11 only.

The adjacent `.sha256` file verifies the ZIP. The `.manifest.json` lists the packaged files, sizes and SHA-256 hashes, source revision and whether the source had local edits. The same manifest is inside the download.

Developers: update `VERSION`, then run `./Release.ps1 -GameRoot <game-folder>` from the repository. It rebuilds and validates the engine, packages a fixed file list with fresh champions, extracts the ZIP, and launches that exact extracted game with its complete CSV before publishing it here. Private inputs, backups and staging stay in ignored `local/`. Build tools are listed in the [project README](../README.md#build-on-windows).
