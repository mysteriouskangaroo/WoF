# Player download

[**Download WoF 1.2.6 for Windows**](https://github.com/mysteriouskangaroo/WoF/raw/main/releases/WoF-1.2.6-Windows.zip)

[Older releases](old/) include their original manifests and checksums.

Version 1.2.6 checks the entire prize CSV at startup and before each later game, reports invalid rows before gameplay, and keeps the current game's prize draw safe from edits during play. The congratulations screen now shows the selected CSV prize, wrapping long names onto two centered lines. The second category line is restored after scoreboard and countdown-area clears, preserving right alignment and overflow ellipses. All 1.2.5 content, including the reviewed 1,372-puzzle gamer collection, is included.

Extract the entire ZIP into a writable folder and run `WheelOfFortune/wof.exe` or `Play.bat`. The ZIP includes the Windows game, artwork, default and arcade CSV collections, and player instructions. No developer tools or DOSBox are needed. Do not use GitHub's source-code ZIP as the player download.

The download starts with an empty champion list and includes no seen-puzzle history. For upgrades, preserve your `clist.dat` and your `wof-settings.ini`, customized `prizes.csv`, and any customized puzzle CSV; shared history remains in Common AppData. See `INSTALL.txt` inside the ZIP.

Windows XP SP3, 7, 8, 10 and 11 are compatibility targets. Runtime testing has been performed on Windows 11 only.

The adjacent `.sha256` file verifies the ZIP. The `.manifest.json` lists the packaged files, sizes and SHA-256 hashes, source revision and whether the source had local edits. The same manifest is inside the download.

Developers: update `VERSION`, then run `./Release.ps1 -GameRoot <game-folder>` from the repository. It rebuilds and validates the engine, packages a fixed file list with fresh champions, extracts the ZIP, and launches that exact extracted game with its complete CSV before publishing it here. Private inputs, backups and staging stay in ignored `local/`. Build tools are listed in the [project README](../README.md#build-on-windows).
