#!/usr/bin/env python
from unittest import case

from helpful_objects import *
import math

class RobotCase1 (Robot) :
    def __init__(self, id:int) :
        super().__init__(id)
        self.target = None
        self.others_positions = []
        self.target_north_queue = []
        self.target_south_queue = []
        self.target_east_queue = []
        self.target_west_queue = []
        self.assigned = None
    def on_startup(self) :
        botsPos = self.others_positions + [(self.id,self.position)]

        # Get positions of robots relative to the different sides of the target
        assignments = {}
        for b in botsPos:
            assignments[b[0]] = None
            self.target_north_queue.append((b[0], self.target.position.up().distance(b[1])))
            self.target_south_queue.append((b[0], self.target.position.down().distance(b[1])))
            self.target_west_queue.append((b[0], self.target.position.left().distance(b[1])))
            self.target_east_queue.append((b[0], self.target.position.right().distance(b[1])))

        # sort lists by closest distance
        self.target_north_queue = sorted(self.target_north_queue, key = lambda x : x[1])
        self.target_south_queue = sorted(self.target_south_queue, key=lambda x: x[1])
        self.target_west_queue = sorted(self.target_west_queue, key=lambda x: x[1])
        self.target_east_queue = sorted(self.target_east_queue, key=lambda x: x[1])

        assigned = [False, False, False, False] #north, south, west, east
        for i in range(4):
            queues = []
            if not assigned[0]:
                queues.append(self.target_north_queue)
            if not assigned[1]:
                queues.append(self.target_south_queue)
            if not assigned[2]:
                queues.append(self.target_west_queue)
            if not assigned[3]:
                queues.append(self.target_east_queue)

            closest = min(queues, key = lambda x : x[0][1])

            match closest:
                case self.target_north_queue :
                    assigned[0] = True
                    for bot in self.target_north_queue :
                        if assignments[bot[0]] is None :
                            assignments[bot[0]] = self.target.position.up()
                            break
                    if closest[0][0] == self.id:
                        self.assigned = self.target.position.up()

                case self.target_south_queue :
                    assigned[1] = True
                    for bot in self.target_south_queue:
                        if assignments[bot[0]] is None:
                            assignments[bot[0]] = self.target.position.down()
                            break
                    if closest[0][0] == self.id:
                        self.assigned = self.target.position.down()

                case self.target_west_queue :
                    assigned[2] = True
                    for bot in self.target_west_queue :
                        if assignments[bot[0]] is None :
                            assignments[bot[0]] = self.target.position.left()
                            break
                    if closest[0][0] == self.id:
                        self.assigned = self.target.position.left()

                case self.target_east_queue :
                    assigned[3] = True
                    for bot in self.target_east_queue :
                        if assignments[bot[0]] is None :
                            assignments[bot[0]] = self.target.position.right()
                            break
                    if closest[0][0] == self.id:
                        self.assigned = self.target.position.right()

    def after_movement(self) :
        pass
    def on_messaged(self, message) :
        pass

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
            grid.loop_until_done(debug = True)
        case 2 :
            pass
        case 3 :
            pass
        case 4 :
            malicious_bot_count = int(input("How many of them are malicious? "))
            good_bot_count = bot_count - malicious_bot_count

if __name__ == '__main__' :
    main()
