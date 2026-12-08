import random


# the mask is 9 characters, read as a 3x3 box (row by row)
# 0 = ignore, 1 = a neighbor we look at, 2 = the tile we want to predict (bottom right)
# "000011012" means: look at up-left, up and left
def get_neighbors(mask):
    neighbors = []
    for i in range(9):
        if mask[i] == "1":
            dx = i % 3 - 2
            dy = i // 3 - 2
            neighbors.append((dx, dy))
    return neighbors


def get_context(grid, x, y, neighbors):
    context = ""
    for dx, dy in neighbors:
        context += grid[y + dy][x + dx]
    return context


# all the tiles we fill in, left to right, top to bottom
# we start at (2, 2) because the first 2 rows and columns are used as the starting context
def get_positions(width, height):
    positions = []
    for y in range(2, height):
        for x in range(2, width):
            positions.append((x, y))
    return positions


def train(rooms, mask):
    neighbors = get_neighbors(mask)
    counts = {}
    all_tiles = []

    for grid in rooms:
        height = len(grid)
        width = len(grid[0])
        for x, y in get_positions(width, height):
            context = get_context(grid, x, y, neighbors)
            tile = grid[y][x]
            if context not in counts:
                counts[context] = {}
            if tile not in counts[context]:
                counts[context][tile] = 0
            counts[context][tile] += 1
            if tile not in all_tiles:
                all_tiles.append(tile)

    return to_probabilities(counts), sorted(all_tiles)


# turn counts into probabilities
def to_probabilities(counts):
    table = {}
    for context in counts:
        total = sum(counts[context].values())
        table[context] = {}
        for tile in counts[context]:
            table[context][tile] = counts[context][tile] / total
    return table


def pick_tile(probs):
    tiles = list(probs.keys())
    weights = list(probs.values())
    return random.choices(tiles, weights=weights)[0]


# tiles we have seen after this context go first, then all the other tiles
def tiles_to_try(probs, all_tiles):
    good = list(probs.keys())
    random.shuffle(good)
    others = [t for t in all_tiles if t not in probs]
    random.shuffle(others)
    return good + others


# try every way of filling positions[k] ... positions[end - 1]
# returns True if the tile at positions[end] ends up with a context we know
def refill(grid, positions, k, end, table, all_tiles, neighbors):
    if k == end:
        x, y = positions[end]
        return get_context(grid, x, y, neighbors) in table

    x, y = positions[k]
    context = get_context(grid, x, y, neighbors)
    for tile in tiles_to_try(table.get(context, {}), all_tiles):
        grid[y][x] = tile
        if refill(grid, positions, k + 1, end, table, all_tiles, neighbors):
            return True
    return False


# position i has a context we never saw in training
# go back 1 tile, then 2 tiles, ... up to depth tiles and try to change them
def backtrack(grid, positions, i, table, all_tiles, neighbors, depth):
    for d in range(1, depth + 1):
        if i - d < 0:
            break
        old_tiles = []
        for x, y in positions[i - d:i]:
            old_tiles.append(grid[y][x])

        if refill(grid, positions, i - d, i, table, all_tiles, neighbors):
            return True

        # didn't work, put the old tiles back
        for j in range(d):
            x, y = positions[i - d + j]
            grid[y][x] = old_tiles[j]
    return False


# start is a real room (or None): its first 2 rows and 2 columns are copied in as the edges
# of the new room. those tiles are never picked, they are only the starting context, and
# leaving them all empty makes the new room mostly empty too
def generate(table, all_tiles, mask, width, height, depth, empty="0", start=None):
    neighbors = get_neighbors(mask)
    grid = []
    for y in range(height):
        grid.append([empty] * width)

    if start is not None:
        # if the real room is smaller than the new one, the rest of the edges stay empty
        for y in range(min(height, len(start))):
            for x in range(min(width, len(start[y]))):
                if x < 2 or y < 2:
                    grid[y][x] = start[y][x]

    info = {"unseen": 0, "fixed": 0, "random": 0}
    positions = get_positions(width, height)

    for i in range(len(positions)):
        x, y = positions[i]
        context = get_context(grid, x, y, neighbors)

        if context not in table:
            info["unseen"] += 1
            if depth > 0 and backtrack(grid, positions, i, table, all_tiles, neighbors, depth):
                info["fixed"] += 1
                context = get_context(grid, x, y, neighbors)

        if context in table:
            grid[y][x] = pick_tile(table[context])
        else:
            # still nothing we know, just pick a random tile
            grid[y][x] = random.choice(all_tiles)
            info["random"] += 1

    return grid, info


# ---- spikes ----
# spikes are added after the whole room is made, so we can look all around a tile, also below
# and to the right. that matters because most spikes stick to the wall behind them, and for
# a spike pointing up that wall is the floor below it.
# the context of an empty tile is its 8 neighbors as solid ("1") or empty ("0"), plus the spikes
# already placed on its left and above it, so spikes come in rows like in the real game.

def is_solid(grid, x, y):
    if y < 0 or y >= len(grid) or x < 0 or x >= len(grid[0]):
        return True   # outside the room counts as wall
    return grid[y][x] != "0"


def get_spike_context(grid, spikes, x, y):
    context = ""
    for dy in [-1, 0, 1]:
        for dx in [-1, 0, 1]:
            if dx == 0 and dy == 0:
                continue
            if is_solid(grid, x + dx, y + dy):
                context += "1"
            else:
                context += "0"
    if x > 0:
        context += spikes[y][x - 1]
    else:
        context += "0"
    if y > 0:
        context += spikes[y - 1][x]
    else:
        context += "0"
    return context


# rooms and spike_rooms are in the same order, spike_rooms[i] holds the spikes of rooms[i]
def train_spikes(rooms, spike_rooms):
    counts = {}
    for i in range(len(rooms)):
        grid = rooms[i]
        spikes = spike_rooms[i]
        for y in range(len(grid)):
            for x in range(len(grid[0])):
                if grid[y][x] != "0":
                    continue   # spikes only go on empty tiles
                context = get_spike_context(grid, spikes, x, y)
                spike = spikes[y][x]
                if context not in counts:
                    counts[context] = {}
                if spike not in counts[context]:
                    counts[context][spike] = 0
                counts[context][spike] += 1
    return to_probabilities(counts)


# adds spikes to a finished room, returns how many spike tiles were added
# skip is a list of (x, y) tiles that must stay free, like the exits
def add_spikes(grid, table, skip=None):
    height = len(grid)
    width = len(grid[0])
    if skip is None:
        skip = []
    skip = set(skip)
    spikes = []
    for y in range(height):
        spikes.append(["0"] * width)

    # first pick all the spikes on their own grid, so a new spike doesn't count as a wall
    for y in range(height):
        for x in range(width):
            if grid[y][x] != "0" or (x, y) in skip:
                continue
            context = get_spike_context(grid, spikes, x, y)
            if context in table:   # never seen this context: leave the tile empty
                spikes[y][x] = pick_tile(table[context])

    # then put them in the room
    count = 0
    for y in range(height):
        for x in range(width):
            if spikes[y][x] != "0":
                grid[y][x] = spikes[y][x]
                count += 1
    return count
