import matplotlib.pyplot as plt

#Stolen from Xiangyue's code. ty Xiangyue!
def draw_rooms(rooms, path):

    fig, axes = plt.subplots(1, len(rooms), figsize=(5 * len(rooms), 3.5))
    if len(rooms) == 1:
        axes = [axes]
    for i in range(len(rooms)):
        numbers = []
        for row in rooms[i]:
            numbers.append([0 if t == "0" else 1 for t in row])
        axes[i].imshow(numbers, cmap="Blues")
        axes[i].set_title("room " + str(i + 1))
    plt.tight_layout()
    plt.savefig(path)
    print("saved picture to", path)

#Draws a room with an A* path through it
def draw_room_with_path(grid, aStarPath, path=None):
    #setup plot
    ax = plt.subplot()
    #reformat grid into pyplot info
    pltGrid = []
    #loop through original
    for row in range(len(grid)):
        pltGrid.append([])
        for col in range(len(grid[row])):
            #Astar check
            if (row, col) in aStarPath:
                pltGrid[row].append(2)
            elif not grid[row][col] == "0": # not air
                #Want custom handling here for entities vs regular ground. handle later
                pltGrid[row].append(1)
            else: # air
                pltGrid[row].append(0)


    #print(pltGrid)
    ax.imshow(pltGrid)
    #If no path, display instantly
    if(path == None):
        plt.show()
    else:
        plt.savefig(path)