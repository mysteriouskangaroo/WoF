# Player download

[**Download WoF 1.2.2 for Windows**](https://github.com/mysteriouskangaroo/WoF/raw/main/releases/WoF-1.2.2-Windows.zip)

Version 1.2.2 restores the original letter-turn effect for every free RSTLNE tile, synchronized with the flip. It also makes the bonus-result key prompt functional and clears it before the champions menus. Player-position shuffles now use Windows randomness on every new game, including fresh launches. It also remembers the accepted puzzle CSV across restarts and adds an editable bonus-prize catalog with 1,000 fictional 1980s-style prizes. Four distinct prizes are offered, and winning awards the selected value. The catalog streams without an imposed row or file-size cap; the revised seed includes individually written absurd prizes and no classrooms. The DOS-style keep/change prompt and optional BR labels remain supported.

Extract the entire ZIP into a writable folder and run `WheelOfFortune/wof.exe` or `Play.bat`. The ZIP includes the Windows game, artwork, default and arcade CSV collections, and player instructions. No developer tools or DOSBox are needed. Do not use GitHub's source-code ZIP as the player download.

The download starts with an empty champion list and includes no seen-puzzle history. For upgrades, preserve your `clist.dat` and your `wof-settings.ini`, customized `prizes.csv`, and any customized puzzle CSV; shared history remains in Common AppData. See `INSTALL.txt` inside the ZIP.

Windows XP SP3, 7, 8, 10 and 11 are compatibility targets. Runtime testing has been performed on Windows 11 only.

The adjacent `.sha256` file verifies the ZIP. The `.manifest.json` lists the packaged files, sizes and SHA-256 hashes, source revision and whether the source had local edits. The same manifest is inside the download.

Developers: update `VERSION`, then run `./Release.ps1 -GameRoot <game-folder>` from the repository. It rebuilds and validates the engine, packages a fixed file list with fresh champions, extracts the ZIP, and launches that exact extracted game with its complete CSV before publishing it here. Private inputs, backups and staging stay in ignored `local/`. Build tools are listed in the [project README](../README.md#build-on-windows).
