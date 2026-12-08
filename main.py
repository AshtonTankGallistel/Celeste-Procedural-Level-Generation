import fnmatch
import os
import random
import sys

from markov import train, generate, train_spikes, add_spikes
from exits import most_common_wall, seal_edges, corner_exit_tiles, open_exits

# settings, change these to try different things
ROOM_FOLDER = "celeste_rooms"   # real Celeste rooms (made by convert.py), or "rooms" for the small test rooms
ENTITY_FOLDER = "celeste_entities"   # spikes of the real rooms (made by convert.py)
OUTPUT_FOLDER = "outputs"
WIDTH = 40   # normal Celeste room size
HEIGHT = 23
NUM_ROOMS = 3
MASK = "000011012"   # try "111111112" to see more backtracking
DEPTH = 2            # how many tiles backtracking can go back, 0 = no backtracking
SEED = 7
REAL_EDGES = True    # start each new room from the edges of a random real room, False = all empty edges
SPIKES = True        # add spikes (^ v < >) after making each room
SPIKE_SYMBOLS = "^v<>"
EXITS = True
EXIT_SIZE = 3
CHECK_PATH = True    # make a room again until A* gets from the bottom-left exit to the top-right exit (needs EXITS)
MAX_TRIES = 100      # give up after this many tries and keep the last room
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


# astar_paths is a list with the A* path of each room (or None), drawn as a yellow line
def draw_rooms(rooms, path, astar_paths=None):
    try:
        import matplotlib.pyplot as plt
        from matplotlib.colors import ListedColormap
    except ImportError:
        print("matplotlib is not installed, skipping the picture")
        return

    # empty = white, wall = blue, spike = red
    colors = ListedColormap(["#f7fbff", "#08306b", "#d62728"])
    fig, axes = plt.subplots(1, len(rooms), figsize=(5 * len(rooms), 3.5))
    if len(rooms) == 1:
        axes = [axes]
    for i in range(len(rooms)):
        numbers = []
        for row in rooms[i]:
            line = []
            for t in row:
                if t == "0":
                    line.append(0)
                elif t in SPIKE_SYMBOLS:
                    line.append(2)
                else:
                    line.append(1)
            numbers.append(line)
        axes[i].imshow(numbers, cmap=colors, vmin=0, vmax=2)
        title = "room " + str(i + 1)
        if astar_paths is not None and astar_paths[i] is not None:
            # A* paths are lists of (y, x)
            xs = [p[1] for p in astar_paths[i]]
            ys = [p[0] for p in astar_paths[i]]
            axes[i].plot(xs, ys, color="#ffbf00", linewidth=2.5)
            axes[i].plot(xs[0], ys[0], "o", color="#ffbf00")    # start
            axes[i].plot(xs[-1], ys[-1], "*", color="#ffbf00", markersize=12)   # end
            title += " - A* path " + str(len(astar_paths[i])) + " tiles"
        axes[i].set_title(title)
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
spike_rooms = []    # spikes of each room, same order as rooms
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
        spike_path = os.path.join(ENTITY_FOLDER, name)
        if os.path.exists(spike_path):
            spike_rooms.append(load_room(spike_path))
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

use_spikes = SPIKES
if SPIKES and len(spike_rooms) != len(rooms):
    print("some rooms have no spike file in", ENTITY_FOLDER, "(run convert.py), making rooms without spikes")
    use_spikes = False
if use_spikes:
    spike_table = train_spikes(rooms, spike_rooms)
    print("found", len(spike_table), "spike contexts")

# used to wall off the edges if a new room has no walls of its own
default_wall = most_common_wall(rooms)

check_path = CHECK_PATH and EXITS
if check_path:
    try:
        from aStar import aStar
    except ImportError:
        print("could not load aStar.py (it needs matplotlib), making rooms without the path check")
        check_path = False

output_folder = get_output_folder(LEVELS)
os.makedirs(output_folder, exist_ok=True)
new_rooms = []
new_paths = []      # A* path of each new room, None if there is no path check
for i in range(NUM_ROOMS):
    tries = 0
    while True:
        tries += 1
        path = None
        start = None
        start_name = "none, all empty"
        if REAL_EDGES:
            k = random.randrange(len(rooms))
            start = rooms[k]
            start_name = room_names[k]
        grid, info = generate(table, all_tiles, MASK, WIDTH, HEIGHT, DEPTH, start=start)
        exit_tiles = []
        if EXITS:
            wall = most_common_wall([grid])
            if wall is None:
                wall = default_wall
            seal_edges(grid, wall)
            exit_tiles = corner_exit_tiles(WIDTH, HEIGHT, EXIT_SIZE)
            open_exits(grid, exit_tiles)
        num_spikes = 0
        if use_spikes:
            num_spikes = add_spikes(grid, spike_table, skip=exit_tiles)

        if not check_path:
            break
        # spikes count as walls for A*, so the path also avoids them
        path = aStar((HEIGHT - 1, 0), (0, WIDTH - 1), grid)
        if path is not None:
            break
        if tries >= MAX_TRIES:
            print("warning: no path after", MAX_TRIES, "tries, keeping the last room")
            break

    new_rooms.append(grid)
    new_paths.append(path)
    save_room(grid, os.path.join(output_folder, "room_" + str(i + 1) + ".txt"))

    print()
    print("room", i + 1, "- edges from:", start_name)
    print("unseen:", info["unseen"], "fixed by backtracking:", info["fixed"],
          "random tiles:", info["random"], "spike tiles:", num_spikes)
    if check_path:
        if path is None:
            print("tries:", tries, "- A* found no path")
        else:
            print("tries:", tries, "- A* path:", len(path), "tiles")
    print_room(grid)

print()
draw_rooms(new_rooms, os.path.join(output_folder, "rooms.png"), new_paths)
