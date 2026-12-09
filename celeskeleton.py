from __future__ import annotations

from collections import deque
from dataclasses import dataclass, field
import json
import random
import warnings
from typing import Dict, List, Literal, Optional, Sequence, Tuple


import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle

Coord = Tuple[int, int]  # (x, y) in tiles
Size = Tuple[int, int]   # (width, height) in tiles
Span = Tuple[int, int]   # [start, end) along the shared edge in local room coords
Side = Literal["top", "bottom", "left", "right"]

TILE_SIZE_PX = 8
DEFAULT_ROOM_SIZE= (40, 23)  # one Celeste screen (320x184 px)
SIDES = ("top", "bottom", "left", "right")
OPPOSITE_SIDE = {
    "top": "bottom",
    "bottom": "top",
    "left": "right",
    "right": "left",
}


class Room:
    def __init__(self, origin: Coord, size: Size = DEFAULT_ROOM_SIZE):
        self.origin = origin
        self.size = size
        
        width, height = self.size
        if width <= 0 or height <= 0:
            raise ValueError(f"Room size should be positive, got {self.size}")
            
       
        # initialize with air, taken from maple info.txt
        self.grid = [["0"] * width for _ in range(height)]
        self.exits = {side: [] for side in SIDES}
        self.exit_neighbors = {side: [] for side in SIDES}


    def x(self):
        return self.origin[0] # left edge

    def y(self):
        return self.origin[1] #top edge




    def width(self):
        return self.size[0] 

    def height(self):
        return self.size[1] 
    def right(self):
        return self.x() + self.width() # right edge


    def bottom(self):
        return self.y() + self.height() # bottom edge

    def num_neighbors(self):
        total = 0 
        for n in self.exit_neighbors.values():
            total = total + len(n)
        return total

    def add_exit(self, side, start, end, neighbor):
        if side in ("top", "bottom"):
            limit = self.width()
        else:
            limit = self.height()
        if start < 0 or end > limit or start >= end:
            raise ValueError(
                f"Invalid ({start}, {end}) on side '{side}' for length {limit}"
            )
        self.exits[side].append((start, end))
        self.exit_neighbors[side].append(neighbor) # record which room the exit leads to

    def overlaps(self, other: Room):
        if self.x() < other.right() and self.right() > other.x() and self.y() < other.bottom() and self.bottom() > other.y():
            return True
        return False



# choose connected side with probility p1
def choose_connected_side(rng, weights):
    return rng.choices(SIDES, weights)[0]


def choose_random_size(rng, size_range):
    (min_width, min_height), (max_width, max_height) = size_range
    return (rng.randint(min_width, max_width), rng.randint(min_height, max_height))


def propose_room(
    target: Room,
    side,
    new_size,
    min_overlap, # smallest an exit can be in tiles
    rng, 
    corner_margin = 2,
    max_exit_tiles  = 8,
) :
 
    new_width, new_height = new_size
    horizontal_edge = side in ("top", "bottom")  # shared edge runs along x

    # Positions along the shared edge (t_* = target, n_len = new room)
    if side in ("top", "bottom"):
        target_start, target_end = target.x(), target.right()
        new_len = new_width
    else:
        target_start, target_end = target.y(), target.bottom()
        new_len = new_height

    needed = min_overlap + 2 * corner_margin
    if min(target_end - target_start, new_len) < needed:
        return None

    # so basically the two rooms touch for at least 8 tiles
    low = target_start - new_len + needed
    high = target_end - needed
    new_start = rng.randint(low, high)

    # # Move the new room so it touches the old room
    if side == "right":
        origin = (target.right(), new_start)
    elif side == "left":
        origin = (target.x() - new_width, new_start)
    elif side == "bottom":
        origin = (new_start, target.bottom())
    else:  # top
        origin = (new_start, target.y() - new_height)

    # part of shared edge can be used for exit
    # is at least corner_margin (2) tiles from either room's corners
    shared_start = max(target_start, new_start) + corner_margin
    shared_end = min(target_end, new_start + new_len) - corner_margin
    shared_len = shared_end - shared_start

    span_len = rng.randint(min_overlap, min(shared_len, max_exit_tiles))

    exit_start = rng.randint(shared_start, shared_end - span_len)
    exit_end = exit_start + span_len
    return (
        origin,
        OPPOSITE_SIDE[side],
        (exit_start - target_start, exit_end - target_start),
        (exit_start - new_start, exit_end - new_start),
    )


class CeleskeletonResult:
    def __init__(self, rooms: List[Room], edges):
        self.rooms = rooms
        self.edges = edges
        self.start_idx = 0
        self.end_idx = len(rooms) - 1

    def neighbors(self):
        adj = {i: [] for i in range(len(self.rooms))}
        for a, b in self.edges:
            adj[a].append(b)
            adj[b].append(a)
        return adj

    def bfs(self, start_idx):
        adj = self.neighbors()
        dist = {start_idx: 0}
        parent = {start_idx: None}
        queue = deque([start_idx])
        while queue:
            cur = queue.popleft()
            for nxt in adj[cur]:
                if nxt not in dist:
                    dist[nxt] = dist[cur] + 1
                    parent[nxt] = cur
                    queue.append(nxt)
        return dist, parent

    def shortest_path(self, start_idx, end_idx):
        _, parent = self.bfs(start_idx)
        if end_idx not in parent:
            raise ValueError(f"No path between room {start_idx} and {end_idx}")
        path = []
        cur = end_idx
        while cur is not None:
            path.append(cur)
            cur = parent[cur]
        return path[::-1]

    def farthest_pair(self):
    
        if len(self.rooms) <= 1:
            return (0, 0)
        dist, _ = self.bfs(0)
        a = max(dist, key=dist.get)
        dist, _ = self.bfs(a)
        b = max(dist, key=dist.get)
        return (a, b)

    def route_exits_per_room(
        self, start_idx, end_idx
    ):
        path = self.shortest_path(start_idx, end_idx)
        route_neighbors= {idx: set() for idx in path}
        for a, b in zip(path, path[1:]):
            route_neighbors[a].add(b)
            route_neighbors[b].add(a)

        filtered = {}
        for idx in path:
            room = self.rooms[idx]
            filtered[idx] = {
                side: [
                    span
                    for span, nbr in zip(room.exits[side], room.exit_neighbors[side])
                    if nbr in route_neighbors[idx]
                ]
                for side in SIDES
            }
        return filtered
# One pass of alg
def build_once(
    num_rooms,
    p1,
    p2: float,
    initial_origin: Coord,
    initial_size,
    size_range,
    min_shared_tiles,
    max_attempts_per_room,
    rng,
    corner_margin = 2,
    max_exit_tiles = 8,
    max_neighbors = 2,
) :
    rooms = [Room(origin=initial_origin, size=initial_size)]
    edges = []

    while len(rooms) < num_rooms:
        placed = False
        for _ in range(max_attempts_per_room):
            # generate a new empty room
            new_size = choose_random_size(rng, size_range) if size_range else initial_size

            # choose the room to connect to (p2) and the side (p1)
            if rng.random() < p2:
                open_rooms = []
                for i in range(len(rooms)):
                    room = rooms[i]
                    if room.num_neighbors() < max_neighbors:
                        open_rooms.append(i)
                parent_idx = rng.choice(open_rooms)
            else:
                parent_idx = len(rooms) - 1
            parent = rooms[parent_idx]
            side = choose_connected_side(rng, p1)

            # attempt to place it
            proposal = propose_room(
                parent, side, new_size, min_shared_tiles, rng,
                corner_margin=corner_margin, max_exit_tiles=max_exit_tiles,
            )
            if proposal is None:
                continue
            new_origin, child_side, parent_span, child_span = proposal
            candidate = Room(origin=new_origin, size=new_size)

            # reject if overlap
            if any(candidate.overlaps(existing) for existing in rooms):
                continue

            child_idx = len(rooms)
            parent.add_exit(side, *parent_span, neighbor=child_idx)
            candidate.add_exit(child_side, *child_span, neighbor=parent_idx)
            rooms.append(candidate)
            edges.append((parent_idx, child_idx))
            placed = True
            break

        if not placed:
            break  

    

    return CeleskeletonResult(rooms=rooms, edges=edges)


def generate_celeskeleton(
    num_rooms = 12,
    p1 = (0.25, 0.25, 0.25, 0.25),  # weights for top, bottom, left, right
    p2 = 0.0,  # 0.0 = pathway (attach to last room), 1.0 = labyrinth (attach to any)
    initial_origin = (0, 0),
    default_size = None,  # first room's size, None = random from size_range
    size_range = ((40, 23), (80, 46)),  
    min_shared_tiles = 4,
    max_attempts_per_room = 200,
    max_restarts = 100,
    seed = 42,
    corner_margin = 2,  
    max_exit_tiles = 8,  # widest an exit opening can be
    max_neighbors = 2,  
):


    rng = random.Random(seed)
    best = None

    for _ in range(max_restarts + 1):
        #initial room size from input or random
        if default_size is not None:
            initial_size = default_size
        elif size_range is not None:
            initial_size = choose_random_size(rng, size_range)
        else:
            initial_size = DEFAULT_ROOM_SIZE

        result = build_once(
            num_rooms, p1, p2, initial_origin, initial_size, size_range,
            min_shared_tiles, max_attempts_per_room, rng,
            corner_margin=corner_margin, max_exit_tiles=max_exit_tiles, max_neighbors=max_neighbors
        )
        if best is None or len(result.rooms) > len(best.rooms):
            best = result
        if len(result.rooms) == num_rooms:
            break
    else:
        warnings.warn(f"Only placed {len(best.rooms)} rooms out of {num_rooms} after {max_restarts} restarts")

    # Algorithm 1 step 12 set start and end rooms
    if (p2 == 0.0):
        best.start_idx, best.end_idx = 0, len(best.rooms) - 1  # pathway: a chain
    else:
        best.start_idx, best.end_idx = best.farthest_pair()     # labyrinth: longest route
    return best




def plot_celeskeleton(result, ax=None):
    ax = ax or plt.subplots()[1]
    for i, r in enumerate(result.rooms):
        ax.add_patch(Rectangle((r.x(), r.y()), r.width(), r.height(), fill=False))
        ax.text(r.x() + r.width() / 2, r.y() + r.height() / 2, str(i), ha="center", va="center")
        for side, spans in r.exits.items():
            for s, e in spans:
                ax.plot([r.x() + s, r.x() + e] if side in ("top", "bottom") else [r.x() + (r.width() if side == "right" else 0)] * 2,
                        [r.y() + (r.height() if side == "bottom" else 0)] * 2 if side in ("top", "bottom") else [r.y() + s, r.y() + e], "r")
    ax.autoscale(); ax.invert_yaxis(); ax.set_aspect("equal")
    return ax

if __name__ == "__main__":
   
    path1 = generate_celeskeleton(
        num_rooms=10,
        p1 = (0.25, 0.25, 0.25, 0.25),
        p2 = 0.0,
        initial_origin=(419, -302),  # 419 * 8 = 3352 px, -302 * 8 = -2416 px
            default_size=(40, 23),
        size_range=None,  # without this only the FIRST room is 40x23
        seed=7,
    )
    print("Pathway start->end:", path1.shortest_path(path1.start_idx, path1.end_idx))
    plot_celeskeleton(path1)

    path2 = generate_celeskeleton(
        num_rooms=12,
        p1 = (0.2, 0.2, 0.3, 0.3),
        p2 = 1.0,
        initial_origin = (0, 0),
        seed = 12,
    )
    start_i, end_i = path2.start_idx, path2.end_idx
    route_exits = path2.route_exits_per_room(start_i, end_i)
    print(f"Path2 farthest pair ({start_i} -> {end_i}):", route_exits)

    plot_celeskeleton(path2)
    plt.tight_layout()
    plt.show()

  