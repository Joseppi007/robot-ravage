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
        self.message_counter = 0
        self.short_term_heading = None
        self.turn_counter = 0
        self.no_go_locations = []
    def on_startup(self) :
        botsPos = self.others_positions + [(self.id,self.position)]
        self.assigned = get_target_pos(self.target, self.id, botsPos) # self.target.position

    def after_movement(self) :
        self.planned_movement = Direction.to(self.position, self.assigned or self.position)
        self.short_term_heading = self.position.direction(self.planned_movement)
        self.broadcast_message(('POSITION', self.position))
        self.message_counter = 0
        self.turn_counter = 0
        self.others_positions = []
        self.no_go_locations = []
        while ( self.short_term_heading == self.target.position or (not self.grid.is_position_in_grid(self.short_term_heading)) ) and self.turn_counter < 4 :
            self.planned_movement = self.planned_movement.turn_right()
            self.short_term_heading = self.position.direction(self.planned_movement)
            self.turn_counter += 1
    def on_messaged(self, message) :
        match message.content :
            case ('POSITION', p) :
                self.others_positions.append((message.sender.id, p))
                if p.distance(self.position) == 1 :
                    self.no_go_locations.append(p)
                if p == self.short_term_heading :
                    self.short_term_heading = self.position
                    self.planned_movement = Direction.STAY
                self.message_counter += 1
            case ('MOVEMENT', p, direction) :
                if ( message.sender.id < self.id or direction == Direction.STAY) and p.distance(self.position) == 1 :
                    self.no_go_locations.append(p)
                if p == self.short_term_heading :
                    if message.sender.id < self.id or direction == Direction.STAY :
                        self.spin_around_to_not_collide()
        if self.message_counter == len(self.grid.robots) - 1 :
            self.broadcast_message(('MOVEMENT', self.short_term_heading, self.planned_movement))
            self.message_counter = 0
    def spin_around_to_not_collide(self) :
        b = True
        while b or ( ( self.short_term_heading == self.target.position or (not self.grid.is_position_in_grid(self.short_term_heading)) or self.short_term_heading in self.no_go_locations ) and self.turn_counter < 4 ) :
            b = False
            self.turn_counter += 1
            self.planned_movement = self.planned_movement.turn_right()
            self.short_term_heading = self.position.direction(self.planned_movement)
        if self.turn_counter >= 4 :
            self.short_term_heading = self.position
            self.planned_movement = Direction.STAY
        self.broadcast_message(('MOVEMENT', self.short_term_heading, self.planned_movement))
        


class RobotCase2 (Robot) :
    def __init__(self, id:int) :
        super().__init__(id)
        self.target = None
        self.others_positions = []
        self.search_location = [[None, None], [None, None]] #represents a bounding box of the search area
        self.assigned = None
        self.no_go_locations = []
        self.message_counter = 0
        self.message_counter2 = 0
        self.turn_counter = 0
    def on_startup(self) :
        botsPos = self.others_positions + [(self.id,self.position)]
        search_area = kmeans_allocation(self.grid, self.id, botsPos)
    def after_movement(self) :
        self.others_positions = []
        self.no_go_locations = []
        self.message_counter = 0
        self.message_counter2 = 0
        self.turn_counter = 0
        if self.target is None:
            target = self.grid.target.position
            if self.position.up() == target or self.position.down() == target or self.position.left() == target or self.position.right() == target:
                self.broadcast_message((MessageType.TARGET, {"Target": Target(target), "Position": self.position}))
            else :
                self.planned_movement = Direction.random()
                while (not self.grid.is_position_in_grid(self.short_term_heading())) and self.turn_counter < 4 :
                    self.planned_movement = self.planned_movement.turn_right()
                    self.turn_counter += 1
                if self.turn_counter >= 4 :
                    self.planned_movement = Direction.STAY
                self.broadcast_message((MessageType.POSITION, {"Position": self.position}))
        else :
            self.planned_movement = Direction.to(self.position, self.assigned or self.position)
            self.broadcast_message((MessageType.POSITION, {"Position": self.position}))
            while ( self.short_term_heading() == self.target.position or (not self.grid.is_position_in_grid(self.short_term_heading())) ) and self.turn_counter < 4 :
                self.planned_movement = self.planned_movement.turn_right()
                self.turn_counter += 1
            
    def on_messaged(self, message) :
        type, content = message.content
        match type:
            case MessageType.TARGET:
                if self.target is None:
                    self.target = content['Target']
                self.broadcast_message((MessageType.ACCEPT, {"Position": self.position, "Target": self.target}))
                self.message_counter2 += 1
                self.others_positions.append((message.sender.id, content['Position']))
            case MessageType.ACCEPT :
                self.message_counter2 += 1
                p = content["Position"]
                if self.target is None:
                    self.target = content['Target']
                self.others_positions.append((message.sender.id, p))
            case MessageType.POSITION:
                p = content["Position"]
                # self.others_positions.append((message.sender.id, p))
                if p.distance(self.position) == 1 :
                    self.no_go_locations.append(p)
                if p == self.short_term_heading() :
                    self.planned_movement = Direction.STAY
                self.message_counter += 1
                if self.message_counter == len(self.grid.robots) - 1 :
                    self.broadcast_message((MessageType.MOVE_TO, {"Position": self.short_term_heading(), "Direction": self.planned_movement}))
                    self.message_counter = 0
            case MessageType.MOVE_TO :
                p = content["Position"]
                d = content["Direction"]
                if ( message.sender.id < self.id or d == Direction.STAY ) and p.distance(self.position) == 1 :
                    self.no_go_locations.append(p)
                if p == self.short_term_heading() :
                    if message.sender.id < self.id or d == Direction.STAY :
                        self.spin_around_to_not_collide()
        if self.message_counter2 == len(self.grid.robots) - 1 :
            botsPos = self.others_positions + [(self.id,self.position)]
            botsPos = sorted(botsPos, key = lambda b : b[0])
            self.assigned = get_target_pos(self.target, self.id, botsPos)
            self.message_counter2 = 0
                
    def spin_around_to_not_collide(self) :
        b = True
        while b or ( ( (self.target is not None and self.short_term_heading() == self.target.position) or (not self.grid.is_position_in_grid(self.short_term_heading())) or self.short_term_heading() in self.no_go_locations ) and self.turn_counter < 4 ) :
            b = False
            self.turn_counter += 1
            self.planned_movement = self.planned_movement.turn_right()
        if self.turn_counter >= 4 :
            self.planned_movement = Direction.STAY
        self.broadcast_message((MessageType.MOVE_TO, {"Position":self.short_term_heading(), "Direction":self.planned_movement}))
    def short_term_heading(self) :
        return self.position.direction(self.planned_movement)


class RobotCase3 (Robot) :
    def __init__(self, id:int) :
        super().__init__(id)
        self.target = None
        self.robot_positions = {}
        self.search_location = None #represents a bounding box of the search area
        self.assigned = None
        self.num_tot = None
    def on_startup(self) :
        # send robot positions
        self.robot_positions[self.id] = self.position
        self.broadcast_message((MessageType.POSITION,{"Id":self.id,"Position":self.position}))
    def after_movement(self) :
        pass
    def on_messaged(self, message) :
        type, content = message.content
        match type:
            case MessageType.POSITION:
                self.robot_positions[content['id']] = content['Position']
                if len(self.robot_positions) == self.num_tot and self.search_location is None:
                    poses = []
                    for k,v in self.robot_positions.items():
                        poses.append((k,v))
                    self.search_location = kmeans_allocation(self.grid,self.id,poses)
            case MessageType.TARGET:
                self.target = content['Position']
                poses = []
                for k, v in self.robot_positions.items():
                    poses.append((k, v))
                self.assigned = get_target_pos(self.target, self.id, poses)
                if not self.assigned is None:
                    self.planned_movement = self.position.to(self.assigned) # replace with moving twoards target code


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
            grid.loop_until_done(debug = True)
        case 2 :
            bots = [RobotCase2(i) for i in range(bot_count)]
            grid.scatter_list_of_bots(bots)
            for bot in bots:
                for other_bot in bots:
                    if other_bot == bots:
                        continue
                    bot.others_positions.append((other_bot.id, other_bot.position))
            grid.loop_until_done(debug = True)
        case 3 :
            bots = [RobotCase3(i) for i in range(bot_count)]
            grid.scatter_list_of_bots(bots)
            for bot in bots:
                bot.num_others = bot_count
            grid.loop_until_done(debug=False)
        case 4 :
            malicious_bot_count = int(input("How many of them are malicious? "))
            good_bot_count = bot_count - malicious_bot_count

if __name__ == '__main__' :
    main()
