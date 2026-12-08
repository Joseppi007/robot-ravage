#!/usr/bin/env python
from unittest import case

from helpful_objects import *
import math

class RobotCase1 (Robot) :
    def __init__(self, id:int) :
        super().__init__(id)
        self.target = None
        self.others_positions = []
        self.assigned = None
    def on_startup(self) :
        botsPos = self.others_positions + [(self.id,self.position)]
        self.assigned = get_target_pos(self.target, self.id, botsPos)
        print(self.assigned)

    def after_movement(self) :
        pass
    def on_messaged(self, message) :
        pass

class RobotCase2 (Robot) :
    def __init__(self, id:int) :
        super().__init__(id)
        self.target = None
        self.others_positions = []
        self.search_location = [[None, None], [None, None]] #represents a bounding box of the search area
        self.assigned = None
    def on_startup(self) :
        botsPos = self.others_positions + [(self.id,self.position)]
        search_area = kmeans_allocation(self.grid, self.id, botsPos)
    def after_movement(self) :
        pass
    def on_messaged(self, message) :
        pass

def kmeans_allocation(grid: Grid,self_id:int, robots:list[tuple[int, Position]]) -> list[Position] :
    assigned_cells = []
    for row in range(grid.bredth):
        for col in range(grid.length):
            distances = []
            for bot_id,pos in robots:
                dist = pos.distance(Position(row,col))
                distances.append((bot_id,dist))
            distances.sort(key = lambda x : x[1])
            if distances[0][0] == self_id :
                assigned_cells.append(Position(row,col))
    return assigned_cells

def get_target_pos(target: Target, self_id: int, robots:list[tuple[int, Position]])-> Position:
    # Get positions of robots relative to the different sides of the target
    assignments = {}
    assigned_pos = None

    target_north_queue = []
    target_south_queue = []
    target_east_queue = []
    target_west_queue = []

    for b in robots:
        assignments[b[0]] = None
        target_north_queue.append((b[0], target.position.up().distance(b[1])))
        target_south_queue.append((b[0], target.position.down().distance(b[1])))
        target_west_queue.append((b[0], target.position.left().distance(b[1])))
        target_east_queue.append((b[0], target.position.right().distance(b[1])))

    # sort lists by closest distance
    target_north_queue = sorted(target_north_queue, key=lambda x: x[1])
    target_south_queue = sorted(target_south_queue, key=lambda x: x[1])
    target_west_queue = sorted(target_west_queue, key=lambda x: x[1])
    target_east_queue = sorted(target_east_queue, key=lambda x: x[1])

    assigned = [False, False, False, False]  # north, south, west, east

    while not assigned[0] or not assigned[1] or not assigned[2] or not assigned[3]:
        queues = []
        if not assigned[0]:
            queues.append(target_north_queue)
        if not assigned[1]:
            queues.append(target_south_queue)
        if not assigned[2]:
            queues.append(target_west_queue)
        if not assigned[3]:
            queues.append(target_east_queue)

        closest = min(queues, key=lambda x: x[0][1])

        if closest == target_north_queue:
            assigned[0] = True
            for bot in target_north_queue:
                if assignments[bot[0]] is None:
                    assignments[bot[0]] = target.position.up()
                    if bot[0] == self_id:
                        assigned_pos = target.position.up()
                    break

        elif closest == target_south_queue:
            assigned[1] = True
            for bot in target_south_queue:
                if assignments[bot[0]] is None:
                    assignments[bot[0]] = target.position.down()
                    if bot[0] == self_id:
                        assigned_pos = target.position.down()
                    break

        elif closest == target_west_queue:
            assigned[2] = True
            for bot in target_west_queue:
                if assignments[bot[0]] is None:
                    assignments[bot[0]] = target.position.left()
                    if bot[0] == self_id:
                        assigned_pos = target.position.left()
                    break

        else:
            assigned[3] = True
            for bot in target_east_queue:
                if assignments[bot[0]] is None:
                    assignments[bot[0]] = target.position.right()
                    if bot[0] == self_id:
                        assigned_pos = target.position.right()
                    break

    return assigned_pos



def main() :
    length = int(input("Grid length:  (width) "))
    bredth = int(input("Grid bredth: (height) "))
    grid = Grid(length, bredth)
    print("There are four cases you can choose from:")
    print("1: Target and Robot positions known at start.")
    print("2: 1 but with an unknown target position.")
    print("3: 2 and robots only know their own location.")
    print("4: 3 with malicious robots.")
    case_selected = int(input("Case: "))
    bot_count = int(input("How many bots? "))
    match case_selected :
        case 1 :
            bots = [RobotCase1(i) for i in range(bot_count)]
            grid.scatter_list_of_bots(bots)
            for bot in bots :
                bot.target = grid.target
                for other_bot in bots :
                    if other_bot == bots :
                        continue
                    bot.others_positions.append((other_bot.id,other_bot.position))
            print(grid)
            grid.loop_until_done(debug = False)
        case 2 :
            bots = [RobotCase2(i) for i in range(bot_count)]
            grid.scatter_list_of_bots(bots)
            for bot in bots:
                for other_bot in bots:
                    if other_bot == bots:
                        continue
                    bot.others_positions.append((other_bot.id, other_bot.position))
            grid.loop_until_done(debug = False)
        case 3 :
            pass
        case 4 :
            malicious_bot_count = int(input("How many of them are malicious? "))
            good_bot_count = bot_count - malicious_bot_count

if __name__ == '__main__' :
    main()
