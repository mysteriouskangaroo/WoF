# Bonus prize catalog

The tracked `prizes.csv` contains 1,000 unique, original fictional prize packages. Its assigned game values are $5,000 through $15,000; they are not actual 1980s retail quotations. The catalog includes 100 model-year cars, 200 computer packages, 100 arcade offerings, 100 audio/video packages, 150 travel packages, 100 decor packages, 100 recreation packages, 100 bulk/lifetime candy prizes and 50 additional console, toy and music packages.

## Inspiration

- [The Strong National Museum of Play: Wheel of...Shopping?](https://www.museumofplay.org/blog/wheel-of-shopping/) describes the shopping-era boutiques, ordinary cars/trips/furniture/appliances and eccentric prizes. The ceramic-dalmatian, brass, onyx and novelty-decor themes are playful expansions of that history.
- [The Price Is Right episode guide, May 20, 1987 (6513D)](https://tpirepguide.com/?p=2915) records a sailboat/entertainment/appliance package, projection television, dining room, piano, arcade game and overseas-trip showcases. It informed the range of prize categories rather than the seed values.
- [The Price Is Right official 1985 time-capsule showcase clip](https://www.youtube.com/watch?v=6CWTMoiG4Ns) provides a period-showcase reference.

These references are inspiration; the catalog does not transcribe 1,000 historical broadcast prizes or claim that each package was offered on television. Model names, 1980s consoles, computers, synths and toys supply period flavor. Bulk candy and other absurd offerings are deliberate inventions.

## Reproduce the seed

Normal builds read the CSV and never regenerate it. `tools/seed_prizes.py` uses curated period items, distinct package combinations and a fixed random seed for the fictional values. It refuses to overwrite an existing output:

```powershell
python .\tools\seed_prizes.py --output .\local\new-prizes-seed.csv
```

Each row has PRIZE and VALUE. The runtime validates 4..10,000 distinct normalized names, a 48-character printable ASCII limit, integer values 1..999999 and CSV structure before sampling. A four-record reservoir followed by a shuffle gives four different offers and random positions. The catalog remains independent of the puzzle-file preference and seen-answer history.
