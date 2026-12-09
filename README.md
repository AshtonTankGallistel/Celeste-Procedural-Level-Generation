# Celeste room generator

Makes new Celeste-like rooms from real Celeste rooms.
Based on the paper by Robinet et al. (FDG 2025).

## How to run

First turn the Celeste map files in `jsonFiles/` into rooms and spikes (only needed once):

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

Spikes (`^` `v` `<` `>`) are added after the whole room is made (`SPIKES` in `main.py`).
Most spikes stick to the wall behind them, and for a spike pointing up that wall is the floor
below it, which the tile-by-tile generator can't see yet. So for spikes we look at all 8 tiles
around an empty tile (wall or empty), plus the spikes already placed to its left and above it.
The picture shows spikes in red.

Exits are temporary for now (`EXITS` in `main.py`, code in `exits.py`): the room edges are made
into walls, and a 3x3 exit is opened at the bottom-left and top-right corners, which is where
A* starts and ends. No spikes are put in the exits. Once the Celeskeleton gives real exit
positions, only the exit tiles need to change.

Each room is then checked with A* (`aStar.py`): if there is no path from the bottom-left exit
to the top-right exit, the room is made again, up to `MAX_TRIES` times (`CHECK_PATH` in `main.py`).
Spikes count as walls for A*, so the path also avoids them.

## Files

- `convert.py` - turns the Celeste map files into rooms in `celeste_rooms/` and their spikes in `celeste_entities/`
- `main.py` - run this
- `markov.py` - the generator
- `exits.py` - temporary exits at the bottom-left and top-right corners
- `rooms/` - a few small test rooms (`0` = empty, `#` = wall)
