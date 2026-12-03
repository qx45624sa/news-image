# The World in One Day — Thursday, 3 December 2026

[![make.fun · news-image-20261203](https://make.fun/badge/news-image-20261203.svg)](https://make.fun/bounty/news-image-20261203)
[![rank](https://make.fun/badge/news-image-20261203/qx45624sa/news-image/rank.svg)](https://make.fun/bounty/news-image-20261203/leaderboard)
[![reward](https://make.fun/badge/news-image-20261203/qx45624sa/news-image/reward.svg)](https://make.fun/bounty/news-image-20261203)

Entry for the make.fun bounty
[“Sum up 3 December's world news in one image”](https://make.fun/bounty/news-image-20261203).

## What it does

`main.py` renders one 1024×1024 PNG that sums up the world news of
Thursday 3 December 2026: **32 real stories, 12 regions, 5 sections**
(War & Security, Politics & Diplomacy, Economy & Markets, Climate &
Science, Sport & Culture), with two top stories highlighted at the top
and a region legend + source line at the bottom.

The news was gathered on 3 December 2026 from Reuters, AFP, AP, BBC,
Dawn, Morningstar, Copernicus and NOAA reporting. See `NEWS.md` for the
full list of 32 stories and their sources.

## Run it

```sh
python3 main.py        # standard library only, no dependencies
```

Writes the image to `/output/entry.png` (or `$OUTPUT_PATH`, falling back
to `./output/entry.png` if `/output` is not writable).

## Determinism

The program is fully offline and deterministic: the story list is
embedded in the code, there is no network access, no clock, no randomness.
Running it twice produces byte-identical output (verified: same SHA-256).

## Output

- Size: 1024 × 1024 px, PNG, ~32 KB (limit: 1 MiB)
- SHA-256 of the submitted image:
  `be0d3a7ae07156891e5cd044ea029b9e51464bcfd3c628b382dd8e008b1d7ba8`

## License

MIT — see `LICENSE`.
