# Wheel of Fortune for Windows

A standalone Windows engine for the 1987 ShareData Wheel of Fortune game, preserving its original screens, artwork and gameplay. Run `wof.exe` directly or use `Play.bat`. DOSBox is no longer the maintained playing environment.

## Download and play

[**Download the complete Windows game (ZIP)**](https://github.com/mysteriouskangaroo/WoF/raw/main/releases/WoF-1.2.6-Windows.zip)

Extract the ZIP into a writable folder and run `WheelOfFortune/wof.exe`. Everything needed to play is bundled; no DOSBox or developer tools are required. See [release downloads and upgrade instructions](releases/README.md).

This repository contains the development source. Loose original game files, private imports and build outputs stay private. The default `PUZZLES.CSV` and optional `puzzles-gamers.csv` collections are tracked in this repository; the player ZIP under `releases/` bundles the runtime assets and both collections, with a fresh champion list and no shared puzzle history.

- Show the loaded CSV in the game's bitmap font before each new game: F1 keeps it, F2 opens the CSV browser. Start at `PUZZLES.CSV` on first use, remember the last selection across restarts, and share separate seen history for each file.
- Read up to 100,000 playable puzzles directly from an editable CSV.
- Wrap long puzzle categories across two right-aligned lines, keeping an ellipsis when the name still does not fit.
- Show the puzzle's decade in the top-right corner when its optional DATE field can be parsed; leave it blank otherwise.
- Share seen-answer history across players and Windows accounts on the same computer.
- Reserve BR puzzles for bonus rounds, fall back to regular puzzles when needed, and automatically start another history cycle after all answers have been used.
- Draw four distinct bonus prizes from the constant editable `prizes.csv`, show names and values in the DOS font, and award the selected value when won. The seed includes 1,000 fictional 1980s-style prizes valued from $5,000 to $15,000.
- Give RSTLNE in the bonus round, followed by three other consonants and one other vowel. From the start of Vanna's free-letter reveal, large panels show the given letters on the left and your choices on the right; used letters disappear from the alphabet. Choose consonants within 30 seconds and the vowel within 10 seconds; at the deadline the game keeps your choices and randomly fills any empty slots.
- Shuffle the vertical order of the player names for each new game, including returning champions. Names, scores and turn highlighting move together. The top row starts round 1, the middle row starts round 2, and the bottom row starts round 3; subsequent turns follow the displayed row order.
- Choose human spin strength with a double-speed oscillating bar and F1; the puzzle is covered while choosing. The minimum human strength is unchanged and the maximum travels about 20% farther. Computer players retain random spins. The wheel animation runs about 25% faster for human and computer spins.
- Start solving at the first editable tile, including the top-left corner. Ignore letters already called in the current puzzle during solve entry, while allowing repeated missing letters and normal editing.
- Run Vanna's walking, letter turns and return walk at twice the original speed.
- Correct the detached pixel in both front-facing Vanna sprites.

## Play and edit puzzles

`PUZZLES.CSV` is the original default collection restored from the 1.0.2 release. At the start of each new game, including returning champions, an in-game prompt shows the last selected filename and the playable puzzle count in the DOS-style bitmap font. Press **F1** (or Enter) to keep it and continue, **F2** to change the puzzle file, or Escape to exit. No Windows dialog opens unless you choose F2. On first use it starts with `PUZZLES.CSV`. Accepting a file saves its path in `wof-settings.ini` beside the game, including Unicode paths. Later games and restarts reuse it. If the saved CSV is missing or invalid, the DOS prompt shows the problem and lets you retry or choose another file. Cancel and validation alone keep the previous preference.

After F2, use **Browse...** to navigate folders and select another CSV, **Validate** to check it, then **Use this file** to return to the game prompt with the new filename and count. Press F1 to continue. **Cancel** returns to the prompt with the current file. **Use default** restores the default path in the picker. Invalid files cannot start a game; they can be replaced through F2 or repaired and retried with F1. Browsing, validating and cancelling do not mark puzzles seen.

The bundled `puzzles-gamers.csv` is an optional arcade collection. Select it with Browse; there is no need to overwrite or rename your default CSV. Bonus labels are optional: a CSV containing only PUZZLE and CATEGORY works for all rounds. At least one playable regular puzzle is required.

Keep `wof.exe`, `PUZZLES.CSV`, `girl.dat`, `wheels.dat`, `values.dat`, `champs.dat` and `clist.dat` together. Launch from a command prompt, Explorer or `Play.bat`:

```powershell
.\wof.exe
# Alternatively, use assets and puzzles from another directory:
.\wof.exe --game 'C:\games\Wheel_Of_Fortune'
# Optionally select a collection directly and skip the prompt:
.\wof.exe --puzzles 'D:\My Puzzles\custom.csv'
```

Playing requires no DOSBox, Python, NASM or separately installed Visual C++ Redistributable. The resizable window preserves the CGA graphics, keyboard controls and PC-speaker sound. Press F1 to choose SPIN and F1 again to lock the rising/falling strength bar.

Edit the CSV directly; no puzzle rebuild or compiled database is needed. Save changes before starting a new game. The Windows engine reads the CSV when preparing each round.

```csv
PUZZLE,CATEGORY
A QUIET CABIN,PLACE
HELLO WORLD,PHRASE
"READY, SET, GO!",MY OWN CATEGORY
```

Puzzles must fit four rows of 13 tiles without splitting words. Categories permit up to 64 normalized printable ASCII characters; screen labels wrap onto two right-aligned rows of 12 characters, with an ellipsis on the second row if needed. CLUE and parenthesized supplemental rows are ignored. An optional DATE column supplies the top-right decade label, such as `80's`, `90's`, `2000's` or `2010's`. Blank or unparseable dates leave it blank and do not exclude the puzzle. An optional TYPE column (or ROUND, as used by the supplied collection) marks bonus puzzles with `BR`; other values and blank types mean regular puzzles. Other metadata columns are ignored. See [CSV Instructions.txt](CSV%20Instructions.txt) for the input rules.

Optional validation lists rejected puzzles and category labels:

```powershell
python .\upgrade\check_puzzles.py 'C:\games\Wheel_Of_Fortune\PUZZLES.CSV' --reports .\native\build\csv-reports
```

## Editable bonus prizes

`prizes.csv` always comes from the playing folder beside `wof.exe`, independently of the selected puzzle CSV. Edit and save it before starting a game; there is no rebuild. The entire catalog is validated at application startup and before each later game, with the CSV row and reason reported for invalid entries. The draw is cached for that game, so edits during play take effect in the next game. Each bonus offer draws four distinct names from the entire catalog, with random display positions. Use the original Up/Down keys and Enter to choose. The selected prize and its listed value appear on the result screen, and a win adds that exact value to the contestant's total. Prize offers can repeat in later games; seen-puzzle history does not track prizes.

```csv
PRIZE,VALUE
1985 TOYOTA CELICA,12500
NES WITH R.O.B. GAME ROOM,6500
1000 LBS OF JELLY BEANS,7500
TAHITI FIRST CLASS TRIP,14500
```

Include at least four distinct names, each up to 48 printable ASCII characters, and whole-dollar values from 1 to 999999. `NAME` also works as the prize-name header. Normal CSV quoting is supported. There is no imposed CSV row count or file-size limit. Repeated normalized names count as one offer (the first value wins); malformed rows stop loading with an error; names wrap within the four prize cards. The bundled 1,000-prize seed stays between $5,000 and $15,000. It is an original, fictional catalog inspired by 1980s game-show prizes, not a historical retail-price database. See [Prize Instructions.txt](Prize%20Instructions.txt) and [catalog inspiration and reproduction](docs/PRIZE_CATALOG.md). Older installations without the file use the original four prizes until a catalog is installed.

## Shared puzzle history

All players and Windows accounts on one computer share history for the selected collection. The default `PUZZLES.CSV` keeps its existing **Common AppData\WoF\PUZZLES.HST**, normally `C:\ProgramData\WoF\PUZZLES.HST` on Windows 7 through 11 (the All Users application-data folder on XP). Your existing default history is preserved.

Other CSV files use `PUZZLES-<file-path-id>.HST` in the same shared directory. The identifier is a SHA-1 of the normalized absolute file path, with case, relative paths and short Windows names normalized. Reopening the same path across players retains its history; editing or reordering that file retains it too. A different path, including a renamed or moved file, has separate history even if its answers match another collection. The chooser remembers the last accepted file for this installation in `wof-settings.ini`; selecting Use default and accepting it restores `PUZZLES.CSV`. Player names do not divide history. The CSV is opened read-only and never receives seen flags.

A round randomly selects an unseen eligible CSV row and saves its normalized answer when that round is assigned. It does not reserve or mark the other three rounds in advance. Exiting during a round keeps that answer marked seen. A crash immediately after assignment can also leave that answer recorded before its screen appears.

Identity uses the full uppercase answer with normalized whitespace, independently of category or row position. Duplicate answers are excluded together after one has been used; changing categories or sorting the CSV does not revive them. Editing the answer's spelling or punctuation creates a different identity. Duplicate unseen rows can increase that answer's selection probability until it is used; selection is weighted by eligible CSV rows.

New answers added to the CSV become eligible automatically. Bonus rounds choose unseen BR puzzles first, then unseen regular puzzles if no unseen BR remains. Regular rounds use regular puzzles only; once that pool is exhausted they may repeat regular answers while unseen BR answers stay reserved. Once every playable answer in the CSV has been seen, the game automatically starts another cycle. This clears the active seen set and appends a cycle marker; previous records are retained. This shared reset applies to other running games using that collection too. Concurrent Windows games serialize selection and saving through an exclusive file handle.

Back up the collection's `.HST` file to preserve history. The file is separate from the puzzle collection and grows by 64 bytes per played round, plus 64 bytes per cycle: approximately 6.4 MB per 100,000 rounds. Invalid or unwritable history stops selection with an error instead of silently repeating answers. Close games before restoring a backup. Renaming the file while games are closed deliberately starts a fresh history.

`--history 'C:\some\existing-folder\test.hst'` selects an isolated history file for testing; it overrides the system-wide default. `--no-history` is a diagnostic/reference mode. Automatic rollover is the default. `--stop-on-exhaustion` is a diagnostic flag that stops instead; `--new-cycle` explicitly restores the default.

## Build on Windows

Install:

1. **Python 3.10 or newer**, available as `python` on PATH.
2. **Visual Studio 2022 Build Tools**, with **Desktop development with C++**, **MSVC x86/x64 build tools**, and a **Windows 10/11 SDK**. The x86 compiler must support inline assembly. A full Visual Studio IDE is optional.
3. **NASM**, tested with **2.16.03**, on PATH or supplied through `-Nasm`.
4. **Unicorn 2.1.4**, installed with the command below, for execution-core and assembly validation.

The build host is a modern Windows development machine. These developer tools are not needed on a playing computer. DOSBox is not needed for the maintained Windows build or tests.

Supply an untouched original EXEPACK `MENU.EXE`, the five original data files, and your CSV. Place the untouched executable at `local/original-game/menu.exe`, or pass `-OriginalExe` for another location. Older installations can still use `GameRoot\backup-before-expanded-puzzles\menu.exe` as a fallback. An already patched executable cannot be used as the original. Keep originals backed up.

```powershell
python -m pip install -r .\upgrade\requirements-test.txt
.\Build.ps1 -GameRoot 'C:\games\Wheel_Of_Fortune' -Nasm 'C:\tools\nasm.exe'
```

This rebuilds the patched game image from the original and assembly source, embeds it into the Windows host, audits the executable, then runs the native CPU, CSV, history and gameplay checks. The output is `native/build/wof.exe`. Add `-Install` to install the validated executable and Windows launcher beside the game data, preserving previous launcher/executable/documentation files in `local/install-backups/`. The CSV, graphics, saved puzzle-file preference and shared history are preserved; `prizes.csv` is installed only when absent.

NASM is also discovered at `local/tools/nasm.exe`, then at the old `GameRoot\upgrade\nasm.exe` location. Pass `-VcVars 'C:\path\VC\Auxiliary\Build\vcvars32.bat'` if Visual Studio discovery through `vswhere.exe` is unavailable.

To rebuild only the Windows host from an already built local game image and its matching `.extension.lst` NASM listing:

```powershell
.\native\Build.ps1 -GameExe .\upgrade\build\MENU.EXE
.\native\Test.ps1 -GameRoot 'C:\games\Wheel_Of_Fortune'
```

The sprite correction is a separate reproducible step using an untouched original asset:

```powershell
.\upgrade\Fix-CharacterPixel.ps1 -Source 'C:\backup\girl.dat' -Output 'C:\games\Wheel_Of_Fortune\girl.dat'
```

Keep the original asset; applying the patch twice intentionally fails its original-byte checks.

## How this version was built

Work began by unpacking and examining the original DOS executable. The first changes added direct CSV loading, bounded custom category labels, modern bonus letters, an F1 strength meter, a hidden puzzle during strength selection and the Vanna pixel correction. Those gameplay changes remain in readable NASM source under `upgrade/` and are rebuilt against verified original instruction sites.

For Windows, the chosen approach keeps the patched game machine code instead of independently recreating every rule and animation. `native/` supplies a small real-mode execution core and the DOS/BIOS services this game uses. Win32 provides the window, keyboard, local file access, timing and speaker audio. The exact locally built game image is embedded into `wof.exe`; it does not launch DOSBox. A buffered Windows CSV parser replaces the slow interpreted scan, and the round-loading hook supplies shared unseen-answer selection.

The maintained build uses the assembly as part of this Windows engine. Older DOSBox runners and assembly inspection tools remain as historical development references; continued DOSBox compatibility and shared history for DOSBox are outside the current scope.

The compiler produces a **32-bit PE32 Windows executable** with a Windows 5.01 subsystem target, legacy Windows API imports, and no modern CRT dependency. The compatibility target is **XP SP3, 7, 8, 10 and 11**, including WOW64 on 64-bit Windows. Runtime checks have been performed on **Windows 11 Pro only**. XP, 7, 8 and 10 compatibility remains unverified; the executable audit alone cannot establish it.

See [native design and build notes](docs/NATIVE_DESIGN.md) and [validation results and limits](docs/VALIDATION.md). The BIOS-style font uses Daniel Hepper's public-domain [font8x8](https://github.com/dhepper/font8x8/blob/master/font8x8_basic.h), retaining its attribution. The player ZIP includes the runtime artwork; local builds use your supplied original assets.

## Project layout and releases

- `native/`: Windows host, execution core, build and validation tools.
- `upgrade/`: maintained assembly patches and reconstruction tools; older DOS test tools remain as development references.
- `docs/`: design, process and validation details.
- `releases/`: complete player ZIP, file manifest, checksum and download instructions.
- `local/` (ignored): private original executable/data, tools, archived installation backups and release staging.

Set the semantic version in `VERSION`, then create a player download:

```powershell
.\Release.ps1 -GameRoot 'C:\games\Wheel_Of_Fortune' -Nasm 'C:\tools\nasm.exe'
# Add -Install to update this local playing installation after validation.
```

`Release.ps1` rebuilds and runs all source/native checks, stages only the runtime files, creates an empty `clist.dat`, writes a file manifest, compresses one `WheelOfFortune` folder and tests the exact extracted ZIP before replacing the release artifact. It includes the current default CSV unchanged, the optional arcade CSV and the tracked prize catalog. No personal champions, machine-wide history, logs, developer dependencies, original DOS `menu.exe` or backup folders enter the download. Existing ZIPs remain recoverable in private staging when rebuilding the same version.

The installed playing folder uses `INSTALL.txt`/`README.txt`; this README and build documentation live in the development repository. Old DOS launchers and tools from the local installation are archived under `local/legacy-installation/`. Earlier recoverable backups remain under the playing folder's `dev/` directory. The original executable needed for repeatable builds is retained privately under `local/original-game/`.
