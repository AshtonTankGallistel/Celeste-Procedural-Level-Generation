import markov
import math

#This file runs A* on a room to determine it's playability.
#A* has some funky modifications to ensure that the process results in a more realistic path

#At the time of writing, we have an issue where the entrance/exit sides/positions aren't determined yet...
#So we'll just grab the center point on the left/right of the screen.
#In the future, this info will be sent along with the room via a Celeskeleton system. probably. hopefully

#Notes:
#grid is [y][x], NOT x,y.
#All 'loc' values are (for now) lists in the form of [y,x], so as to best match the grid without taking up excess memory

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
        right = len(self.queue)
        while(True):
            #List fully searched, value is new! place next to L/R
            if(self.queue[left].priority == self.queue[right].priority):
                if(value <= self.queue[left].priority): #To the left. Could also be equal, which has same result
                    self.queue.insert(left, myObj)
                else: #To the right. No need for manual check, only possible result
                    self.queue.insert(right + 1, myObj) #offset needed here
                break
            #Still searching, set up center value
            center = (right - left) / 2 + left
            centerPrio = self.queue[center].priority
            #Continue searching list
            if(value < centerPrio): #To the left
                right = center
            elif(value > centerPrio): #To the right
                left = center
            else: #the same! Found it :)
                self.queue.insert(center, myObj)
                break

    #Pop top of queue (ie lowest/best priority)
    def pop(self):
        return self.queue.pop[0]

    #Pop bottom of queue (ie highest/worst priority)
    def popEnd(self):
        return self.queue.pop[len(self.queue) - 1]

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
    cameFrom.Add(startPos, None) #None means we've hit the start
    #costSoFar reports for each position (the key) the cost to reach that point
    costSoFar = dict()
    cameFrom.Add(startPos, 0) #no cost because we just started
    #The above 2 dicts will have new values added, AND previous values updated to match new better values as we explore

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
            #Add a skip for impassable blocks later
            newCost = costSoFar[currObj.loc] + 1; #Plus 1 because you travel 1 space. TODO: add diff number for diagonals maybe?
            #If next neighbor is new, or if it's a closer location then a previous calculation, add to priorityqueue
            if(not next in costSoFar or newCost < costSoFar[next]):
                costSoFar[next] = newCost
                newPriority = newCost
                #TODO; Add ability to switch out heuristic system based on user input/function parameter
                newPriority += baseAStarHeuristic(next, currObj)
                toVisit.add(next,newPriority)
                cameFrom[next] = currObj.loc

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
        path.insert(0,endPos)

    return path


#Gets neighbors on the grid (horizontal, vertical, and diagonal) of position
def gridNeighbors(position, grid):
    neighbors = []
    for x in range(-1,2):
        if(x < 0 or x >= len(grid[0])):
            continue
        for y in range(-1,2):
            if(not (x == 0 and y == 0)):
                if(y < 0 or y >= len(grid)):
                    continue
                neighbors.append([y,x]) #y,x to match grid order

#Basic A* heuristic
def baseAStarHeuristic(next, currObj):
    return math.sqrt(math.fabs(next.x - currObj.x) + math.fabs(next.y - currObj.y))