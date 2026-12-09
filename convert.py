# turns the Celeste map json files into txt rooms that main.py can read
# celeste_rooms/     the "solids" layer (the foreground tiles)
# celeste_entities/  the spikes of each room, same size as the room, "0" = no spike

import json
import os
import zipfile

JSON_FOLDER = "jsonFiles"   # the Celeste map files that come with this repo
# or put the path to a zip with the map files here, for example "../../Celeste-Procedural-Level-Generation.zip"
ZIP_PATH = ""
OUTPUT_FOLDER = "celeste_rooms"
ENTITY_FOLDER = "celeste_entities"

# spike name in the map files -> symbol in the txt files
SPIKES = {
    "spikesUp": "^",
    "spikesDown": "v",
    "spikesLeft": "<",
    "spikesRight": ">",
}


def find_child(node, name):
    for child in node["children"]:
        if child["name"] == name:
            return child
    return None


def make_grid(text, width, height):
    lines = text.replace("\r", "").split("\n")
    grid = []
    for y in range(height):
        if y < len(lines):
            line = lines[y]
        else:
            line = ""
        # the map files leave out empty tiles at the end of a row, so add them back
        line = line[:width].ljust(width, "0")
        grid.append(line)
    return grid


# gives back (file name, map data) for every map file, one at a time
def read_maps():
    if ZIP_PATH != "":
        with zipfile.ZipFile(ZIP_PATH) as z:
            for file_name in sorted(z.namelist()):
                if file_name.endswith(".bin.json"):
                    yield file_name, json.loads(z.read(file_name))
    else:
        for file_name in sorted(os.listdir(JSON_FOLDER)):
            if file_name.endswith(".bin.json"):
                with open(os.path.join(JSON_FOLDER, file_name), encoding="utf-8") as f:
                    yield file_name, json.load(f)


def is_solid(grid, x, y):
    if y < 0 or y >= len(grid) or x < 0 or x >= len(grid[0]):
        return True   # outside the room counts as wall
    return grid[y][x] != "0"


# the tiles a spike covers, each with the tile behind it (the wall it sticks to)
# positions in the map files are in pixels, 1 tile = 8 pixels
def spike_tiles(entity):
    info = entity["attributes"]
    x = info["x"] // 8
    y = info["y"] // 8
    name = entity["name"]
    tiles = []
    if name == "spikesUp":        # on a floor: spike in row y - 1, floor in row y
        for k in range(info.get("width", 8) // 8):
            tiles.append(((x + k, y - 1), (x + k, y)))
    elif name == "spikesDown":    # on a ceiling: spike in row y, ceiling in row y - 1
        for k in range(info.get("width", 8) // 8):
            tiles.append(((x + k, y), (x + k, y - 1)))
    elif name == "spikesLeft":    # on a wall to its right: spike in column x - 1, wall in column x
        for k in range(info.get("height", 8) // 8):
            tiles.append(((x - 1, y + k), (x, y + k)))
    elif name == "spikesRight":   # on a wall to its left: spike in column x, wall in column x - 1
        for k in range(info.get("height", 8) // 8):
            tiles.append(((x, y + k), (x - 1, y + k)))
    return tiles


def make_spike_grid(level, grid, width, height):
    spikes = []
    for y in range(height):
        spikes.append(["0"] * width)

    entities = find_child(level, "entities")
    if entities is not None:
        for entity in entities["children"]:
            if entity["name"] not in SPIKES:
                continue
            for (x, y), (wall_x, wall_y) in spike_tiles(entity):
                if x < 0 or x >= width or y < 0 or y >= height:
                    continue
                # only keep spikes on an empty tile that stick to a solid tile.
                # about 1 in 5 spikes sit on moving blocks or platforms instead, which we don't make
                if grid[y][x] == "0" and is_solid(grid, wall_x, wall_y):
                    spikes[y][x] = SPIKES[entity["name"]]

    lines = []
    for row in spikes:
        lines.append("".join(row))
    return lines


os.makedirs(OUTPUT_FOLDER, exist_ok=True)
os.makedirs(ENTITY_FOLDER, exist_ok=True)
count = 0
with_spikes = 0

for file_name, data in read_maps():
    map_name = os.path.basename(file_name).replace(".bin.json", "")
    levels = find_child(data, "levels")

    for level in levels["children"]:
        info = level["attributes"]
        width = info["width"] // 8     # sizes are in pixels, 1 tile = 8 pixels
        height = info["height"] // 8

        solids = find_child(level, "solids")
        if solids is None:
            continue
        text = solids["attributes"].get("innerText", "")
        grid = make_grid(text, width, height)
        spikes = make_spike_grid(level, grid, width, height)

        room_name = map_name + "_" + str(info["name"])
        for c in '/\\:*?"<>| ':
            room_name = room_name.replace(c, "_")

        with open(os.path.join(OUTPUT_FOLDER, room_name + ".txt"), "w") as f:
            f.write("\n".join(grid) + "\n")
        with open(os.path.join(ENTITY_FOLDER, room_name + ".txt"), "w") as f:
            f.write("\n".join(spikes) + "\n")
        count += 1
        if "".join(spikes).strip("0") != "":
            with_spikes += 1

print("saved", count, "rooms to", OUTPUT_FOLDER, "and their spikes to", ENTITY_FOLDER)
print(with_spikes, "rooms have spikes")
