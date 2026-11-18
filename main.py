import os
import random

from markov import train, generate

# settings, change these to try different things
ROOM_FOLDER = "celeste_rooms"   # real Celeste rooms (made by convert.py), or "rooms" for the small test rooms
OUTPUT_FOLDER = "outputs"
WIDTH = 40   # normal Celeste room size
HEIGHT = 23
NUM_ROOMS = 3
MASK = "000011012"   # try "111111112" to see more backtracking
DEPTH = 2            # how many tiles backtracking can go back, 0 = no backtracking
SEED = 7


def load_room(path):
    grid = []
    with open(path) as f:
        for line in f:
            line = line.strip()
            if line != "":
                grid.append(list(line))
    return grid


def save_room(grid, path):
    with open(path, "w") as f:
        for row in grid:
            f.write("".join(row) + "\n")


def print_room(grid):
    for row in grid:
        print("".join(row).replace("0", "."))


def draw_rooms(rooms, path):
    try:
        import matplotlib.pyplot as plt
    except ImportError:
        print("matplotlib is not installed, skipping the picture")
        return

    fig, axes = plt.subplots(1, len(rooms), figsize=(5 * len(rooms), 3.5))
    if len(rooms) == 1:
        axes = [axes]
    for i in range(len(rooms)):
        numbers = []
        for row in rooms[i]:
            numbers.append([0 if t == "0" else 1 for t in row])
        axes[i].imshow(numbers, cmap="Blues")
        axes[i].set_title("room " + str(i + 1))
    plt.tight_layout()
    plt.savefig(path)
    print("saved picture to", path)


random.seed(SEED)

rooms = []
for name in sorted(os.listdir(ROOM_FOLDER)):
    if name.endswith(".txt"):
        rooms.append(load_room(os.path.join(ROOM_FOLDER, name)))
print("loaded", len(rooms), "rooms")

table, all_tiles = train(rooms, MASK)
print("found", len(table), "contexts and", len(all_tiles), "tile types:", all_tiles)

os.makedirs(OUTPUT_FOLDER, exist_ok=True)
new_rooms = []
for i in range(NUM_ROOMS):
    grid, info = generate(table, all_tiles, MASK, WIDTH, HEIGHT, DEPTH)
    new_rooms.append(grid)
    save_room(grid, os.path.join(OUTPUT_FOLDER, "room_" + str(i + 1) + ".txt"))

    print()
    print("room", i + 1, "- unseen:", info["unseen"], "fixed by backtracking:", info["fixed"],
          "random tiles:", info["random"])
    print_room(grid)

print()
draw_rooms(new_rooms, os.path.join(OUTPUT_FOLDER, "rooms.png"))
