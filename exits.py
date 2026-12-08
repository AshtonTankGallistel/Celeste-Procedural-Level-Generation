# temporary room exits, until the Celeskeleton gives the real ones.
# the edges of a new room are made into walls, then two exits are opened:
# one at the bottom-left corner and one at the top-right corner,
# the same places A* starts and ends (see aStar.py)


# the most common wall tile in these rooms, None if there are no walls at all
def most_common_wall(grids):
    counts = {}
    for grid in grids:
        for row in grid:
            for tile in row:
                if tile != "0":
                    if tile not in counts:
                        counts[tile] = 0
                    counts[tile] += 1
    if len(counts) == 0:
        return None
    return max(counts, key=counts.get)


# turn every empty tile on the edge of the room into a wall
def seal_edges(grid, wall_tile):
    height = len(grid)
    width = len(grid[0])
    for x in range(width):
        for y in [0, height - 1]:
            if grid[y][x] == "0":
                grid[y][x] = wall_tile
    for y in range(height):
        for x in [0, width - 1]:
            if grid[y][x] == "0":
                grid[y][x] = wall_tile


# the tiles of the two exits, each one a size x size square in a corner
def corner_exit_tiles(width, height, size):
    tiles = []
    for y in range(height - size, height):     # bottom-left
        for x in range(size):
            tiles.append((x, y))
    for y in range(size):                      # top-right
        for x in range(width - size, width):
            tiles.append((x, y))
    return tiles


def open_exits(grid, exit_tiles):
    for x, y in exit_tiles:
        grid[y][x] = "0"
