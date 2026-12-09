import math
import os
import sys
import random

from roomDisplay import draw_room_with_path

#This file runs A* on a room to determine it's playability.
#A* has some funky modifications to ensure that the process results in a more realistic path

#At the time of writing, we have an issue where the entrance/exit sides/positions aren't determined yet...
#So we'll just grab the center point on the left/right of the screen.
#In the future, this info will be sent along with the room via a Celeskeleton system. probably. hopefully

#Notes:
#grid is [y][x], NOT x,y.
#All 'loc' values are (for now) lists in the form of [y,x], so as to best match the grid without taking up excess memory
#positions are stored as Tuples, ie (), not lists, ie [].
#   this is because only tuples work as dict keys, and we need them to be dict keys

#Big note maybe: Consider implementing a "heatmap" dictionary that tracks how often each step was visited/considered
#so as to better show how the level was explored

USECELESTEASTAR = True
#CHOICESHUFFLE = True #Tied to CelesteA* being true
CHOICESHUFFLERANGE = 5

SPIKE_SYMBOLS = "^v<>"
AOI_RANGE = 2

#Custom priority queue implementation. there's prob some in a library right now but i dont wanna deal with avoiding AI rn and i've written it before in C#
class priorityQueue:
    def __init__(self):
        self.queue = []

    class queueObj:
        def __init__(self, location, num):
            self.loc = location
            self.priority = num

    #Add location based on priority
    def add(self, location, value):
        myObj = self.queueObj(location,value)

        #easy entry on exceptions
        if(len(self.queue) == 0 or self.queue[0].priority > myObj.priority):
            self.queue.insert(0, myObj)
        #binary search
        left = 0
        right = len(self.queue) - 1
        while(True):
            #List fully searched, value is new! place next to L/R
            if(self.queue[left].priority == self.queue[right].priority):
                if(value <= self.queue[left].priority): #To the left. Could also be equal, which has same result
                    self.queue.insert(left, myObj)
                else: #To the right. No need for manual check, only possible result
                    self.queue.insert(right + 1, myObj) #offset needed here
                break
            #Still searching, set up center value
            center = (right + left) // 2 
            centerPrio = self.queue[center].priority
            #bugtesting? uncomment the below
            #print(str(left) + "," + str(center) + "," + str(right) + ";" + str(value))
            #Continue searching list
            if(value < centerPrio): #To the left
                #we should -1 to remove center, but we default to the center-left on evens, 
                #so we can't subtract 1 without causing right to be less then left when 2 nodes left
                right = center 
            elif(value > centerPrio): #To the right
                #Add 1 to remove center from options.
                left = center + 1
            else: #the same! Found it :)
                self.queue.insert(center, myObj)
                break

    #Pop top of queue (ie lowest/best priority)
    def pop(self):
        if(not USECELESTEASTAR):
            return self.queue.pop(0)
        else:
            return self.queue.pop(random.randint(0, min(len(self.queue) - 1, CHOICESHUFFLERANGE - 1)))

    #Pop bottom of queue (ie highest/worst priority)
    def popEnd(self):
        return self.queue.pop(len(self.queue) - 1)

    #helper function that tells if the queue is empty
    def isEmpty(self):
        return len(self.queue) == 0

    #debug function that prints out the current queue
    def print(self):
        myString = ""
        for x in self.queue:
            myString += str(x) + ", "
        print(myString)

        

#Performs A* on the map
#Oh yeah, not doing double A* btw, because past actions impact what we can do, which means working backwards is impossible (or rather so complicated the time save ain't worth it)
def aStar(startPos, endPos, grid):
    toVisit = priorityQueue()
    toVisit.add(startPos,0)
    #In case I/we don't remember what this stuff does:
    #cameFrom reports for each position (the key) where it came from (the value)
    cameFrom = dict()
    cameFrom[startPos] = None #None means we've hit the start
    #costSoFar reports for each position (the key) the cost to reach that point
    costSoFar = dict()
    costSoFar[startPos] = 0 #no cost because we just started
    #The above 2 dicts will have new values added, AND previous values updated to match new better values as we explore
    #heatmap tracks how many times each position has been visited
    #heatmap = [[0 for x in grid[y]] for y in grid]

    while(not toVisit.isEmpty()):
        #Get next obj
        currObj = toVisit.pop()

        #Exit if it's the final position
        if(currObj.loc == endPos):
            #TODO: ok less of a todo more of a we-prob-need-to-modify-this
            #The paper has like 20 different A* paths. We only get 1 rn.
            #To change this, we'll need to modify this check, at least. probably
            #future me will handle this. sorry future me
            break
        
        #Get adjacent objects
        currNeighbors = gridNeighbors(currObj.loc, grid)
        #Loop through them
        for next in currNeighbors:
            #If grid isn't air, skip this neighbor
            if(next[2] != "0"):
                continue
            newCost = costSoFar[currObj.loc] + next[1] #next[1] contains distance between next and currobj
            #If next neighbor is new, or if it's a closer location then a previous calculation, add to priorityqueue
            if(not (next[0] in costSoFar) or newCost < costSoFar[next[0]]):
                costSoFar[next[0]] = newCost
                newPriority = newCost
                #TODO; Add ability to switch out heuristic system based on user input/function parameter
                if USECELESTEASTAR:
                    newPriority += CelesteAStarHeuristic(currObj, next[0], currObj, grid)
                else:
                    newPriority += baseAStarHeuristic(currObj, next[0], currObj, grid)
                toVisit.add(next[0],newPriority)
                cameFrom[next[0]] = currObj.loc

    #Check if we were able to reach endPosition
    if(not endPos in cameFrom):
        return None #If it's not there, we can't reach it; return none
    
    #If it's there, form a proper path of points
    #Start from the end, then work backwards via cameFrom until you hit the start
    currentSpot = endPos
    path = []
    path.insert(0,endPos)

    while(cameFrom[currentSpot] != None):
        currentSpot = cameFrom[currentSpot]
        path.insert(0,currentSpot)

    return path


#Gets neighbors on the grid (horizontal, vertical, and diagonal) of position
#returned list is (position tuple, distance from neighbor, grid type value)
def gridNeighbors(pos, grid):
    neighbors = []
    for x in range(-1,2):
        x2 = x + pos[1]
        if(x2 < 0 or x2 >= len(grid[0])):
            continue
        for y in range(-1,2):
            y2 = y + pos[0]
            if(not (x == 0 and y == 0)):
                if(y2 < 0 or y2 >= len(grid)):
                    continue
                #determine exact distance between neighbor and pos
                #don't need to square x and y because they're always 1
                distance = math.sqrt(abs(x) + abs(y))
                neighbors.append(((y2,x2), distance, grid[y2][x2])) #y,x to match grid order
    return neighbors

#Basic A* heuristic
def baseAStarHeuristic(last, next, currObj, grid):
    #reminder: x=1,y=0
    return math.sqrt(math.fabs(next[1] - currObj.loc[1]) + math.fabs(next[0] - currObj.loc[0]))

#Specialized A* heuristic
def CelesteAStarHeuristic(last, next, currObj, grid):
    #madeline jump height is three, dash distance is 6, combined 9
    #climb height is 12ish?
    #horizontal jump distance is 6

    #Important note: only add, never subtract. that way we always get the best path possible

    #default value
    value = math.sqrt(math.fabs(next[1] - currObj.loc[1]) + math.fabs(next[0] - currObj.loc[0]))

    #weights aren't actually specified... so i guesstimated

    #go-up penalty
    #check if last spot y is lower then next spot y
    if(last.loc[0] < next[0]):
        value += 0.5
    elif(last.loc[0] == next[0]):
        value += 0.1
    #if going down then +0. not actually done for obvious reasons lol

    #Area of Interest check
    closestObjDistance = AOI_RANGE * AOI_RANGE #Higher distance then possible within range, discourages exploring isolated zones
    #closestBadObjDistance = math.inf Not currently used, but consider adding to account for spikes
    endEarly = False
    for y in range(-AOI_RANGE, AOI_RANGE + 1):
        if(next[0] + y < 0 or next[0] + y >= len(grid)):
            continue
        if endEarly:
            break
        for x in range(-AOI_RANGE, AOI_RANGE + 1):
            if(next[1] + x < 0 or next[1] + x >= len(grid[0])):
                continue
            tempObj = grid[next[0] + y][next[1] + x]
            #Check if the spot is a safe tile. If it is, check if it's the closest one!
            if(tempObj != 0 and not tempObj in SPIKE_SYMBOLS):
                cODContender = math.sqrt(math.fabs(next[1] - x) + math.fabs(next[0] - y))
                if(cODContender < closestObjDistance):
                    closestObjDistance = cODContender
                    if(closestObjDistance == 1): #can't be closer then 1. end early if so to save time!
                        endEarly = True
                        break
    value += closestObjDistance
    

    #Below check for heights should be:
    #---P---
    #--CCC--
    #-CCCCC-
    #CCCCCCC
    #JUMPHEIGHT = 3 #constant, height of pyramid check
    #jumpStart = -1 #left edge of pyramid
    #jumpEnd = -1 #right edge of pyramid
    #safeJump = False
    #for y in range(-1,JUMPHEIGHT + 1, -1):
    #    if(next[1][0] + y < 0): #stop check when hitting bottom of grid
    #        break
    #    for x in range(jumpStart, jumpEnd):
    #        blockPos = (next[1][0] + y, next[1][1] + x) #spot we're checking
    #        blockVal = grid[blockPos[0],blockPos[1]]
    #        if blockVal != "0" and not blockVal in SPIKE_SYMBOLS: #if a safe block
    #            #Check block right above! if air, we're good!
    #            if grid[blockPos[0] + 1,blockPos[1]] == "0":
    #                safeJump = True
    #                break
    #Realized halfway through writing the above that the OG paper went with a way simpler solution. saving this for a possible re-iteration instead
        


    return value

#This function is stolen from main, since I can't grab it without running main
#ideally the load/save rooms functions will have a dedicated file...
#But i don't want to mess up the other's work, so I'll run that by them first after running this
def load_room(path):
    grid = []
    with open(path) as f:
        for line in f:
            line = line.strip()
            if line != "":
                grid.append(list(line))
    return grid

#Tester code for when this is ran
if(sys.argv[0] == 'aStar.py'):
    print("You're running Ashton's A* right now! This is for testing purposes currently...")
    if(len(sys.argv) <= 1 or type(sys.argv[1]) != str):
        print("Please add a room path when running this! (and the subfolder afterwards maybe, default is 'outputs')")
    else:
        #default to outputs folder. otehrwise, use 2 as folder
        subfolder = "outputs"
        if(len(sys.argv) > 2 and type(sys.argv[1]) == str):
            subfolder = sys.argv[2]
        print(os.path.join(subfolder,sys.argv[1]))
        testRoom = load_room(os.path.join(subfolder,sys.argv[1]))
        #print(testRoom)
        start = (len(testRoom) - 1,0) #bottom left
        end = (0,len(testRoom[0]) - 1) #top right
        result = aStar(start,end,testRoom)
        print(result)

        draw_room_with_path(testRoom, result, os.path.join("outputs\\aStar", sys.argv[1] + ".png"))