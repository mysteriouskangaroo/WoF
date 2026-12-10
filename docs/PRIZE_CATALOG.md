# Bonus prize catalog

The tracked `prizes.csv` contains 1,000 unique, original fictional prize packages. Its assigned game values are $5,000 through $15,000; they are not actual 1980s retail quotations. Every entry is individually written in `tools/prize_names.txt`, across twenty sections of fifty prizes: decor, kitchen theater, home improvements, office empires, analog electronics, music, arcades, toys, fashion, transport, vacations, parties, household staff, gardens, collections, food, television, hobbies, mall life and oversized absurdities. Only ten prizes are actual cars. There are no classroom packages or repeated brand/year/flavor bundle combinations. The ceramic dalmatian den remains.

## Inspiration

- [The Strong National Museum of Play: Wheel of...Shopping?](https://www.museumofplay.org/blog/wheel-of-shopping/) describes the shopping-era boutiques, ordinary cars/trips/furniture/appliances and eccentric prizes. The ceramic-dalmatian, brass, onyx and novelty-decor themes are playful expansions of that history.
- [The Price Is Right episode guide, May 20, 1987 (6513D)](https://tpirepguide.com/?p=2915) records a sailboat/entertainment/appliance package, projection television, dining room, piano, arcade game and overseas-trip showcases. It informed the range of prize categories rather than the seed values.
- [The Price Is Right official 1985 time-capsule showcase clip](https://www.youtube.com/watch?v=6CWTMoiG4Ns) provides a period-showcase reference.

These references are inspiration; the catalog does not transcribe 1,000 historical broadcast prizes or claim that each package was offered on television. Period technology, shopping-mall culture, game-show staging, fashion and extravagant decor supply the 1980s flavor. Absurd services and objects are deliberate inventions; they are not claims about historical products.

## Reproduce the seed

Normal builds read the CSV and never regenerate it. `tools/seed_prizes.py` reads the individually authored names and uses a fixed random seed for the fictional values. Edit the names file to change the reproducible seed; edit `prizes.csv` to customize the actual game. It refuses to overwrite an existing output:

```powershell
python .\tools\seed_prizes.py --output .\local\new-prizes-seed.csv
```

Each row has PRIZE and VALUE. The runtime checks the entire catalog before gameplay at startup and before each later game. Invalid entries stop loading with an actionable CSV error. Four offers are cached for the current game; edits during play take effect in the next game. The runtime requires at least four distinct normalized names, a 48-character printable ASCII limit, integer values 1..999999 and valid CSV structure. There is no imposed row count or file-size limit. A streaming seeded-priority draw retains only four records, then shuffles their display positions. Repeated normalized names share one priority and cannot bias the draw or occupy multiple cards; their first value wins. Larger files take longer to scan, but catalog memory use stays constant. The catalog remains independent of the puzzle-file preference and seen-answer history.
