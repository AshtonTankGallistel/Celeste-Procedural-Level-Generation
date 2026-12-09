import os
import random

import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap
from matplotlib.patches import Rectangle

from celeskeleton import generate_celeskeleton
from markov import train, generate, train_spikes, add_spikes
from exits import most_common_wall, seal_edges, open_exits
from aStar import aStar

# settings
ROOM_FOLDER = "celeste_rooms"
ENTITY_FOLDER = "celeste_entities"
CHAPTER = "2-OldSite_"
OUTPUT_FOLDER = "outputs"
MASK = "000011012"       
DEPTH = 2                
NUM_ROOMS = 6
MAX_TRIES = 100         
EXIT_DEPTH = 3           
SEED = random.randrange(1000000)


def load_room(path):
    grid = []
    with open(path) as f:
        for line in f:
            line = line.strip()
            if line != "":
                grid.append(list(line))
    return grid


def load_training_rooms(folder, prefix):
    rooms = []
    for name in sorted(os.listdir(folder)):
        if name.endswith(".txt") and name.startswith(prefix):
            rooms.append(load_room(os.path.join(folder, name)))
    return rooms


# list of tiles that form the box near an exit that have to be empty
def skeleton_exit_tiles(room):
    w = room.width()
    h = room.height()
    tiles = []
    for side in room.exits:
        for start, end in room.exits[side]:
            for k in range(start, end):
                for d in range(EXIT_DEPTH):
                    if side == "top":
                        tiles.append((k, d))
                    elif side == "bottom":
                        tiles.append((k, h - 1 - d))
                    elif side == "left":
                        tiles.append((d, k))
                    else:
                        tiles.append((w - 1 - d, k))
    return tiles


def exit_point(room, side, span):
    start, end = span
    mid = (start + end) // 2
    if side == "top":
        return (0, mid)
    if side == "bottom":
        return (room.height() - 1, mid)
    if side == "left":
        return (mid, 0)
    return (mid, room.width() - 1)


def exit_to(room, neighbor):
    for side in room.exits:
        for span, adj in zip(room.exits[side], room.exit_neighbors[side]):
            if adj == neighbor:
                return exit_point(room, side, span)
    return None



# where the player spawns or where the level ends (only for the first and last rooms)
def far_standing_tile(grid, exit_pos, skip):
    best = None
    best_dist = -1
    for y in range(len(grid) - 1):
        for x in range(len(grid[0])):
            if grid[y][x] != "0" or (x, y) in skip:
                continue
            if grid[y + 1][x] == "0" or grid[y + 1][x] in "^v<>":
                continue   # nothing to stand on
            dist = abs(y - exit_pos[0]) + abs(x - exit_pos[1])
            if dist > best_dist:
                best = (y, x)
                best_dist = dist
    return best


# fills one room with the Markov model until A* gets from start to end
def fill_room(room, table, all_tiles, spike_table, training, default_wall, start, end):
    exit_tiles = skeleton_exit_tiles(room)
    skip = set(exit_tiles)
    path = None
    for tries in range(1, MAX_TRIES + 1):
        grid, info = generate(table, all_tiles, MASK, room.width(), room.height(), DEPTH,
                              start=random.choice(training))
        wall = most_common_wall([grid])
        if wall is None:
            wall = default_wall
        seal_edges(grid, wall)
        open_exits(grid, exit_tiles)
        add_spikes(grid, spike_table, skip=exit_tiles)

        a = start
        b = end
        if a is None:
            a = far_standing_tile(grid, b, skip)
        if b is None:
            b = far_standing_tile(grid, a, skip)
        if a is None or b is None:
            continue
        path = aStar(a, b, grid)
        if path is not None:
            break
    room.grid = grid
    return path, tries


def draw_level(skel, paths, file_path):
    fig, ax = plt.subplots(figsize=(14, 9))
    # empty = white, wall = blue, spike = red (same colors as main.py)
    colors = ListedColormap(["#f7fbff", "#08306b", "#d62728"])

    for room in skel.rooms:
        numbers = []
        for row in room.grid:
            line = []
            for t in row:
                if t == "0":
                    line.append(0)
                elif t in "^v<>":
                    line.append(2)
                else:
                    line.append(1)
            numbers.append(line)
        # extent puts each room at its real place in the level
        ax.imshow(numbers, cmap=colors, vmin=0, vmax=2,
                  extent=(room.x(), room.right(), room.bottom(), room.y()))
        ax.add_patch(Rectangle((room.x(), room.y()), room.width(), room.height(),
                               fill=False, edgecolor="black", linewidth=1.5))

    # A* paths in yellow; +0.5 puts the line in the middle of each tile
    for i in paths:
        room = skel.rooms[i]
        path = paths[i]
        if path is None:
            continue
        xs = [room.x() + p[1] + 0.5 for p in path]
        ys = [room.y() + p[0] + 0.5 for p in path]
        ax.plot(xs, ys, color="#ffbf00", linewidth=2.5)

    # y grows downward like in Celeste
    ax.set_xlim(min(r.x() for r in skel.rooms) - 2, max(r.right() for r in skel.rooms) + 2)
    ax.set_ylim(max(r.bottom() for r in skel.rooms) + 2, min(r.y() for r in skel.rooms) - 2)
    ax.set_aspect("equal")
    ax.set_title("seed " + str(SEED))
    plt.savefig(file_path, bbox_inches="tight")
    print("saved picture to", file_path)


if __name__ == "__main__":
    print("seed:", SEED)
    random.seed(SEED)  # markov.py uses the global random module

    skel = generate_celeskeleton(
        num_rooms=NUM_ROOMS,
        p2=0.0,                 # pathway: one chain
        default_size=(40, 23),
        size_range=None,        # every room 40x23
        seed=SEED,
    )
    route = skel.shortest_path(skel.start_idx, skel.end_idx)
    print("route:", route)

    training = load_training_rooms(ROOM_FOLDER, CHAPTER)
    spike_training = load_training_rooms(ENTITY_FOLDER, CHAPTER)   # same file names, same order
    print("training on", len(training), "rooms")
    table, all_tiles = train(training, MASK)
    spike_table = train_spikes(training, spike_training)
    default_wall = most_common_wall(training)

    paths = {}
    for k in range(len(route)):
        i = route[k]
        room = skel.rooms[i]
        start = None   # first room: start where the player spawns
        end = None     # last room: end somewhere far from the entrance
        if k > 0:
            start = exit_to(room, route[k - 1])
        if k < len(route) - 1:
            end = exit_to(room, route[k + 1])
        path, tries = fill_room(room, table, all_tiles, spike_table, training, default_wall, start, end)
        paths[i] = path
        if path is None:
            print("room", i, "- no path after", tries, "tries")
        else:
            print("room", i, "- tries:", tries, "- A* path:", len(path), "tiles")

    os.makedirs(OUTPUT_FOLDER, exist_ok=True)
    draw_level(skel, paths, os.path.join(OUTPUT_FOLDER, "level.png"))
