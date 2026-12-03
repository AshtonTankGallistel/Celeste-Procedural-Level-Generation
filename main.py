import fnmatch
import os
import random
import sys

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
REAL_EDGES = True    # start each new room from the edges of a random real room, False = all empty edges
# which rooms to learn from, empty list = all rooms
LEVELS = []
MIN_ROOMS = 10      

# name is a room file name without ".txt", like "1-ForsakenCity_lvl_3"
def room_matches(name, levels):
    if len(levels) == 0:
        return True
    chapter = name.split("_lvl_")[0]
    for pattern in levels:
        if fnmatch.fnmatchcase(chapter, pattern) or fnmatch.fnmatchcase(name, pattern):
            return True
    return False


# each choice of levels gets its own folder, so runs don't overwrite each other
def get_output_folder(levels):
    if len(levels) == 0:
        return OUTPUT_FOLDER
    folder = "+".join(levels)
    for c in '/\\:*?"<>| ':
        folder = folder.replace(c, "_")
    folder = folder.strip("_")
    if folder == "":
        folder = "all"
    return os.path.join(OUTPUT_FOLDER, folder)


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


if len(sys.argv) > 1:
    LEVELS = sys.argv[1:]
for i in range(len(LEVELS)):
    if LEVELS[i].endswith(".txt"):
        LEVELS[i] = LEVELS[i][:-4]

random.seed(SEED)

rooms = []
room_names = []     # same order as rooms
chapters = []       # chapters we picked rooms from
all_chapters = []   # every chapter in the folder, to help if nothing matches
for name in sorted(os.listdir(ROOM_FOLDER)):
    if not name.endswith(".txt"):
        continue
    chapter = name.split("_lvl_")[0]
    if chapter not in all_chapters:
        all_chapters.append(chapter)
    if room_matches(name[:-4], LEVELS):
        rooms.append(load_room(os.path.join(ROOM_FOLDER, name)))
        room_names.append(name[:-4])
        if chapter not in chapters:
            chapters.append(chapter)

if len(rooms) == 0:
    print("no rooms in", ROOM_FOLDER, "match", LEVELS)
    print("chapters you can use:", ", ".join(all_chapters))
    sys.exit(1)

if len(LEVELS) == 0:
    print("loaded", len(rooms), "rooms (all of them)")
else:
    print("loaded", len(rooms), "rooms from:", ", ".join(chapters))
if len(rooms) < MIN_ROOMS:
    print("warning: only", len(rooms), "rooms to learn from, the new rooms may look odd.",
          "try adding more, like the H and X sides of the same chapter")

table, all_tiles = train(rooms, MASK)
print("found", len(table), "contexts and", len(all_tiles), "tile types:", all_tiles)

output_folder = get_output_folder(LEVELS)
os.makedirs(output_folder, exist_ok=True)
new_rooms = []
for i in range(NUM_ROOMS):
    start = None
    start_name = "none, all empty"
    if REAL_EDGES:
        k = random.randrange(len(rooms))
        start = rooms[k]
        start_name = room_names[k]
    grid, info = generate(table, all_tiles, MASK, WIDTH, HEIGHT, DEPTH, start=start)
    new_rooms.append(grid)
    save_room(grid, os.path.join(output_folder, "room_" + str(i + 1) + ".txt"))

    print()
    print("room", i + 1, "- edges from:", start_name)
    print("unseen:", info["unseen"], "fixed by backtracking:", info["fixed"],
          "random tiles:", info["random"])
    print_room(grid)

print()
draw_rooms(new_rooms, os.path.join(output_folder, "rooms.png"))
