# turns the Celeste map json files into txt rooms that main.py can read
# only the "solids" layer (the foreground tiles) is used

import json
import os
import zipfile

# put the path to the Celeste map zip here (the one with the jsonFiles folder inside)
# for example: ZIP_PATH = "../../Celeste-Procedural-Level-Generation.zip"
ZIP_PATH = ""
OUTPUT_FOLDER = "celeste_rooms"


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


if ZIP_PATH == "":
    print("please set ZIP_PATH at the top of convert.py first")
    exit()

os.makedirs(OUTPUT_FOLDER, exist_ok=True)
count = 0

with zipfile.ZipFile(ZIP_PATH) as z:
    for file_name in sorted(z.namelist()):
        if not file_name.endswith(".bin.json"):
            continue

        data = json.loads(z.read(file_name))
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

            room_name = map_name + "_" + str(info["name"])
            for c in '/\\:*?"<>| ':
                room_name = room_name.replace(c, "_")

            with open(os.path.join(OUTPUT_FOLDER, room_name + ".txt"), "w") as f:
                f.write("\n".join(grid) + "\n")
            count += 1

print("saved", count, "rooms to", OUTPUT_FOLDER)
