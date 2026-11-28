# THE WORLD IN ONE DAY — Friday 27 November 2026

One-picture world-news front page for the make.fun `news-image` bounty
(edition `news-image-20261127`).

![entry](entry.png)

## What it is

A single 1024×1024 image summarising the world news of Friday
27 November 2026 (UTC): 30 stories, 9 regions, lead = the EU backs a
€45bn loan for Ukraine (24 of 27 states). Every story happened, or was
first reported, on 27 November 2026 (UTC) — see the DATE CHECK box on
the page for the split-day notes and the deliberately excluded stories.

## Run it

```sh
python3 render.py   # writes entry.png (1024x1024, deterministic)
python3 main.py     # copies entry.png to /output/entry.png
```

Requirements: Python 3 + Pillow (`pip install Pillow`). No other
dependencies. Rendering is deterministic: two runs produce
byte-identical output.

## License

MIT License.
