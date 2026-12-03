# Celeste room generator

Makes new Celeste-like rooms from real Celeste rooms.
Based on the paper by Robinet et al. (FDG 2025).

## How to run

First turn the Celeste map files into rooms (only needed once):

```
python convert.py
```

Then make new rooms:

```
python main.py
```

The new rooms show up in the terminal and in the `outputs` folder.

To learn from only some chapters, put their names after `main.py`
(or set `LEVELS` at the top of `main.py`):

```
python main.py 1-ForsakenCity                  # chapter 1, A side only
python main.py "1*-ForsakenCity"               # chapter 1, A, B (H) and C (X) sides
python main.py 1-ForsakenCity_lvl_3            # just one room
python main.py 3-CelestialResort 7-Summit      # more than one chapter
```

These rooms go in their own folder, like `outputs/1-ForsakenCity/`.
With nothing after `main.py`, all rooms are used, same as before.

## Idea

Each tile is picked by looking at the tiles to its left and above it.
If it gets stuck, it goes back a few tiles and tries again.

The first 2 rows and 2 columns have nothing above or to the left, so they are not picked.
Instead they are copied from a random real room (`REAL_EDGES` in `main.py`).
Real rooms have walls and floors at their edges, and the solid tiles grow in from there.
If the edges are left empty, the new rooms come out mostly empty.

## Files

- `convert.py` - turns the Celeste map files into rooms in `celeste_rooms/`
- `main.py` - run this
- `markov.py` - the generator
- `rooms/` - a few small test rooms (`0` = empty, `#` = wall)
