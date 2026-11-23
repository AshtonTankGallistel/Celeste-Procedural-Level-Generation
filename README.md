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

## Idea

Each tile is picked by looking at the tiles to its left and above it.
If it gets stuck, it goes back a few tiles and tries again.

## Files

- `convert.py` - turns the Celeste map files into rooms in `celeste_rooms/`
- `main.py` - run this
- `markov.py` - the generator
- `rooms/` - a few small test rooms (`0` = empty, `#` = wall)
