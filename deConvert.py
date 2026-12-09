# turns the txt rooms back into Celeste map json files that Celeste can use
#(ideally we'd use saved grids or generate json files right away, but Xiangyue converts them into txt files and we don't have time to change that this late)
#Modified from convert.py by Xiangyue. ty Xiangyue!
# celeste_rooms/     the "solids" layer (the foreground tiles)
# celeste_entities/  the spikes of each room, same size as the room, "0" = no spike

import json
import os
import zipfile
import sys

JSON_FOLDER = "Reference info"   # folder containing a clone of the lvl1 to modify for easy json level file making
# or put the path to a zip with the map files here, for example "../../Celeste-Procedural-Level-Generation.zip"
ZIP_PATH = ""
OUTPUT_FOLDER = "Generated Levels Jsons"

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

#Takes a grid of a text level and converts it to a level within a json file
def txtLevelGridToJson(grid, lvlName="basicLevel", xyOffset = (0,0)):
    cleanGrid = grid.copy()
    entities = []
    
    #we're gonna loop through the grid, put each entity into a dedicated dictionary for later, and clear them from the grid.
    idCounter = 0
    for y in range(len(cleanGrid)):
        for x in range(len(cleanGrid[y])):
            if cleanGrid[y][x] == "^" or cleanGrid[y][x] == "v":
                spot = cleanGrid[y][x]
                cleanGrid[y][x] = "0"
                name = "spikesDown"
                if(spot == "^"):
                    name = "spikesUp"

                width = 1
                while(x + width < len(cleanGrid[y])):
                    if(cleanGrid[y][x + width] == spot):
                        cleanGrid[y][x + width] = "0"
                        width += 1
                    else:
                        break
                entities.append({
                    "name": name,
                    "attributes": {
                        "id": idCounter,
                        "originX": 0,
                        "originY": 0, #TODO: i have no idea what this does but it may be critically important
                        "type": "default",
                        "width": width * 8,
                        "x": x * 8,
                        "y": y * 8
                    },
                    "children": []
                })
                idCounter += 1
            elif cleanGrid[y][x] == "<" or cleanGrid[y][x] == ">":
                spot = cleanGrid[y][x]
                cleanGrid[y][x] = "0"
                name = "spikesLeft"
                if(spot == ">"):
                    name = "spikesRight"

                height = 1
                while(y + height < len(cleanGrid)):
                    if(cleanGrid[y + height][x] == spot):
                        cleanGrid[y + height][x] = "0"
                        height += 1
                    else:
                        break
                entities.append({
                    "name": name,
                    "attributes": {
                        "id": idCounter,
                        "originX": 0,
                        "originY": 0, #TODO: i have no idea what this does but it may be critically important
                        "type": "default",
                        "height": height * 8,
                        "x": x * 8,
                        "y": y * 8
                    },
                    "children": []
                })
                idCounter += 1

    #didnt think this through and low on time so we're gonna loop through cleanGrid again but differently to get it into text
    innerText = ""
    for y in range(len(cleanGrid)): #bottom to top
        startOfLine = True
        for x in range(len(cleanGrid), 0, -1): #right to left
            if startOfLine and x == "0": #rightmost 0s of line are skipped in json file
                continue
            startOfLine = "False"
            innerText = cleanGrid[y][x] + innerText
        innerText = "\n" + innerText


    level = {
        "name": "level",
        "attributes":{
                        "alt_music": "",
                        "ambience": "",
                        "ambienceProgress": "",
                        "c": 0,
                        "cameraOffsetX": 0,
                        "cameraOffsetY": 0,
                        "dark": False,
                        "disableDownTransition": False,
                        "height": len(grid) * 8,
                        "music": "",
                        "musicLayer1": True,
                        "musicLayer2": True,
                        "musicLayer3": True,
                        "musicLayer4": True,
                        "musicProgress": "",
                        "name": lvlName,
                        "space": False,
                        "underwater": False,
                        "whisper": False,
                        "width": len(grid[0]) * 8,
                        "windPattern": "None",
                        "x": xyOffset[0] * 8,
                        "y": xyOffset[1] * 8
                    },
        "children": [
                        {
                            "name": "triggers",
                            "attributes": {
                                "offsetX": 0,
                                "offsetY": 0
                            },
                            "children": []
                        },
                        {
                            "name": "fgtiles",
                            "attributes": {
                                "exportMode": 0,
                                "offsetX": 0,
                                "offsetY": 0,
                                "tileset": "Scenery"
                            },
                            "children": []
                        },
                        {
                            "name": "fgdecals",
                            "attributes": {
                                "offsetX": 0,
                                "offsetY": 0
                            },
                            "children": []
                        },
                        {
                            "name": "solids",
                            "attributes": {
                                "innerText": innerText,
                                "offsetX": 0,
                                "offsetY": 0
                            },
                            "children": []
                        },
                        {
                            "name": "entities",
                            "attributes": {
                                "offsetX": 0,
                                "offsetY": 0
                            },
                            "children": entities
                        },
                        {
                            "name": "bgtiles",
                            "attributes": {
                                "exportMode": 0,
                                "offsetX": 0,
                                "offsetY": 0,
                                "tileset": "Scenery"
                            },
                            "children": []
                        },
                        {
                            "name": "bgdecals",
                            "attributes": {
                                "offsetX": 0,
                                "offsetY": 0
                            },
                            "children": []
                        },
                        {
                            "name": "bg",
                            "attributes": {
                                "innerText": innerText,
                                "offsetX": 0,
                                "offsetY": 0
                            },
                            "children": []
                        },
                        {
                            "name": "objtiles",
                            "attributes": {
                                "exportMode": 0,
                                "offsetX": 0,
                                "offsetY": 0,
                                "tileset": "Scenery"
                            },
                            "children": []
                        }
        ]
    }
    return level

#I stole this from A*, where I had stolen it from main...
#Hooray for stealing! /j
def load_room(path):
    grid = []
    with open(path) as f:
        for line in f:
            line = line.strip()
            if line != "":
                grid.append(list(line))
    return grid


print("You're running the de-converter right now! This is for reverting text rooms back into json files...")
if(len(sys.argv) <= 1 or type(sys.argv[1]) != str):
    print("Please add a room path when running this! (and the subfolder afterwards maybe, default is 'outputs')")
else:
    #default to outputs folder. otehrwise, use 2 as folder
    subfolder = "outputs"
    if(len(sys.argv) > 2 and type(sys.argv[1]) == str):
        subfolder = sys.argv[2]
    print(os.path.join(subfolder,sys.argv[1]))
    myRoom = load_room(os.path.join(subfolder,sys.argv[1]))


    os.makedirs(OUTPUT_FOLDER, exist_ok=True)

    file_name = "LevelFormatRef.bin.json"
    fileJson = json.load(open(os.path.join(JSON_FOLDER, file_name), encoding="utf-8"))

    #Get levels section
    levelChildId = 0
    while(fileJson["children"][levelChildId]["name"] != "levels"):
        levelChildId += 1

    #below, if a full level, would have a call to the function for every child i think
    fileJson["children"][levelChildId]["children"] = [txtLevelGridToJson(myRoom)]

    with open(os.path.join(OUTPUT_FOLDER, sys.argv[1] + ".json"), "w") as f:
        json.dump(fileJson, f, indent=4) #writes the json file. indent ensures the file has an indent

    print("Room has been decoded! Look for it at " + os.path.join(OUTPUT_FOLDER, sys.argv[1] + ".json"))
