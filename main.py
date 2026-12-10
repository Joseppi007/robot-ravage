#!/usr/bin/env python
from helpful_objects import *
import math

class RobotCase1 (Robot) :
    def __init__(self, id:int) :
        super().__init__(id)
        self.target = None #position of target
        self.assigned = None #position of assigned side of target
        self.message_counter = 0 #number of messages received
        self.turn_counter = 0 #number of times spun
        self.no_go_locations = [] #poses to not drive into

    def on_startup(self) :
        botsPos = self.others_positions + [(self.id,self.position)]
        self.assigned = self.get_target_pos(botsPos) # get side of target to drive to

    def after_movement(self) :
        # run bfs to get unblocked path to assignment
        path = self.get_path(self.position,self.assigned)
        n = path[0] if len(path) > 0 else self.position
        self.planned_movement = Direction.to(self.position, n)

        #store upcomming position
        self.short_term_heading = self.position.direction(self.planned_movement)
        self.broadcast_message(('POSITION', self.position))

        # reset for next set of messages
        self.message_counter = 0
        self.turn_counter = 0
        self.others_positions = []
        self.no_go_locations = []

        # Avoid driving into the walls or target
        while ( self.short_term_heading == self.target.position or (not self.grid.is_position_in_grid(self.short_term_heading)) ) and self.turn_counter < 4 :
            self.planned_movement = self.planned_movement.turn_right()
            self.short_term_heading = self.position.direction(self.planned_movement)
            self.turn_counter += 1

    def on_messaged(self, message) :
        match message.content :
            case ('POSITION', p) : # robot sent current position after its movement
                self.others_positions.append((message.sender.id, p))
                # dont move into space currently occupied by robot
                if p.distance(self.position) == 1 :
                    self.no_go_locations.append(p)
                if p == self.short_term_heading :
                    self.short_term_heading = self.position
                    self.planned_movement = Direction.STAY
                self.message_counter += 1
            case ('MOVEMENT', p, direction) :
                # apply tie breaker of lower id moves first
                if ( message.sender.id < self.id or direction == Direction.STAY) and p.distance(self.position) == 1 :
                    self.no_go_locations.append(p)
                if p == self.short_term_heading :
                    if message.sender.id < self.id or direction == Direction.STAY :
                        self.spin_around_to_not_collide()
        if self.message_counter == len(self.grid.robots) - 1 : # broadcast next planned movement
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



class RobotCase2 (RobotCase1) :
    def __init__(self, id:int) :
        super().__init__(id)
        self.message_counter2 = 0 # message count on whether all know about the target
        self.search_location = None  # represents a bounding box of the search area
        self.start_search = False # whether reached edge of bounding box to start search
        self.search_corner = None
        self.new_row = True
        self.previous_move = None
        self.to_target = False
    class Corner(Enum):
        TL = 0,
        TR = 1,
        BL = 2,
        BR = 3
    def on_startup(self) :
        botsPos = self.others_positions + [(self.id,self.position)]
        area = self.kmeans_allocation(botsPos)
        self.search_location = area
        tl, tr, br, bl = Position(area[0],area[1]), Position(area[0], area[3]), Position(area[2],area[1]), Position(area[2], area[3])
        poses = [tl, tr, br, bl]
        min_dist = None
        min_pose = None
        for pose in poses:
            if min_dist is None :
                min_pose = pose
                min_dist = self.position.distance(pose)
            if self.position.distance(pose) < min_dist:
                min_pose = pose
                min_dist = self.position.distance(pose)
        self.assigned = min_pose
        match (self.assigned.x,self.assigned.y):
            case (tl.x,tl.y):
                self.search_corner = self.Corner.TL
            case (tr.x,tr.y):
                self.search_corner = self.Corner.TR
            case (bl.x,bl.y):
                self.search_corner = self.Corner.BL
            case (br.x,br.y):
                self.search_corner = self.Corner.BR


    def after_movement(self) :
        if self.target is None:
            self.grid_search() # perform grid search if target not found
        else :
            # move towards assigned side of target
            path = self.get_path(self.position, self.assigned)
            n = path[0] if len(path) > 0 else self.position
            #print(f'ID:{self.id}, Path:{path}, Robots:{self.others_positions}')
            self.planned_movement = Direction.to(self.position, n)
            self.broadcast_message((MessageType.POSITION, {"Position": self.position}))
            while ( self.short_term_heading() == self.target.position or (not self.grid.is_position_in_grid(self.short_term_heading())) ) and self.turn_counter < 4 :
                self.planned_movement = self.planned_movement.turn_right()
                self.turn_counter += 1
        self.others_positions = []
        self.no_go_locations = []
        self.message_counter = 0
        self.message_counter2 = 0
        self.turn_counter = 0

    def on_messaged(self, message) :
        type, content = message.content
        match type:
            case MessageType.TARGET:
                #recieved target found message
                if self.target is None:
                    self.target = content['Target']
                self.broadcast_message((MessageType.ACCEPT, {"Position": self.position, "Target": self.target}))
                self.message_counter2 += 1
                self.others_positions.append((message.sender.id, content['Position']))
            case MessageType.ACCEPT : # target message has been accepted by another robot
                self.message_counter2 += 1
                p = content["Position"]
                if self.target is None:
                    self.target = content['Target']
                self.others_positions.append((message.sender.id, p))
            case MessageType.POSITION:
                p = content["Position"]
                if self.to_target:
                    self.others_positions.append((message.sender.id, p))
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
            # all bots know the target, perform clustering
            botsPos = self.others_positions + [(self.id,self.position)]
            botsPos = sorted(botsPos, key = lambda b : b[0])
            self.assigned = self.get_target_pos(botsPos)
            #print(f"ID: {self.id}, Position: {self.position}, Assigned: {self.assigned}")
            self.to_target = True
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

    def grid_search(self) -> None:
        '''
        Perform a grid search on the grid
        :return: None
        '''
        target = self.grid.target.position
        # check if target has been spotted
        if self.position.up() == target or self.position.down() == target or self.position.left() == target or self.position.right() == target:
            self.broadcast_message((MessageType.TARGET, {"Target": Target(target), "Position": self.position}))
        else:
            if not self.start_search: # at corner of search area?
                if self.position == self.assigned:
                    self.start_search = True
                else:
                    self.planned_movement = Direction.to(self.position, self.assigned)
            else:
                # decide whether to traverse by column or by row
                diff_x, diff_y = self.search_location[2] - self.search_location[0], self.search_location[3] - \
                                 self.search_location[1]
                row_major = False
                if diff_x >= diff_y:
                    row_major = True
                if row_major: # go back and forth along the rows of the search
                    row_change = Direction.DOWN
                    if self.search_corner == self.Corner.BL or self.search_corner == self.Corner.BR:
                        row_change == Direction.UP
                    if self.position.x == self.search_location[0]:
                        if self.new_row:
                            self.planned_movement = Direction.RIGHT
                            self.new_row = False
                        else:
                            self.planned_movement = row_change
                            self.new_row = True
                    elif self.position.x == self.search_location[2]:
                        if self.new_row:
                            self.planned_movement = Direction.LEFT
                            self.new_row = False
                        else:
                            self.planned_movement = row_change
                            self.new_row = True
                    else:
                        self.planned_movement = self.previous_move
                else: # go back and forth down the cols of the search
                    col_change = Direction.LEFT
                    if self.search_corner == self.Corner.TL or self.search_corner == self.Corner.BL:
                        col_change = Direction.RIGHT
                    if self.position.y == self.search_location[1]:
                        if self.new_row:
                            self.planned_movement = Direction.DOWN
                            self.new_row = False
                        else:
                            self.planned_movement = col_change
                            self.new_row = True
                    elif self.position.y == self.search_location[3]:
                        if self.new_row:
                            self.planned_movement = Direction.UP
                            self.new_row = False
                        else:
                            self.planned_movement = col_change
                            self.new_row = True
                    else:
                        self.planned_movement = self.previous_move
            if not self.grid.is_position_in_grid(self.position.direction(self.planned_movement)):
                self.planned_movement = Direction.STAY
        self.previous_move = self.planned_movement
        self.broadcast_message((MessageType.POSITION, {"Position": self.position}))


class RobotCase3 (RobotCase2) :
    def __init__(self, id: int):
        super().__init__(id)
        self.initial = False
        self.others_positions = None

    def on_startup(self):
        self.broadcast_message((MessageType.POSITION, {"Position": self.position, "Id": self.id}))

    def after_movement(self):
        if self.others_positions is None:
            return
        if self.target is None:
            self.others_positions = []
            self.grid_search()
        else:
            path = self.get_path(self.position, self.assigned)
            n = path[0] if len(path) > 0 else self.position
            self.planned_movement = Direction.to(self.position, n)
            self.broadcast_message((MessageType.POSITION, {"Position": self.position}))
            while (self.short_term_heading() == self.target.position or (
            not self.grid.is_position_in_grid(self.short_term_heading()))) and self.turn_counter < 4:
                self.planned_movement = self.planned_movement.turn_right()
                self.turn_counter += 1

        self.others_positions = []
        self.no_go_locations = []
        self.message_counter = 0
        self.message_counter2 = 0
        self.turn_counter = 0
    def on_messaged(self, message):
        type, content = message.content
        match type:
            case MessageType.TARGET:
                if self.target is None:
                    self.target = content['Target']
                self.broadcast_message((MessageType.ACCEPT, {"Position": self.position, "Target": self.target}))
                self.message_counter2 += 1
                self.others_positions.append((message.sender.id, content['Position']))
            case MessageType.ACCEPT:
                self.message_counter2 += 1
                p = content["Position"]
                if self.target is None:
                    self.target = content['Target']
                self.others_positions.append((message.sender.id, p))
            case MessageType.POSITION:
                p = content["Position"]
                if self.others_positions is None:
                    self.others_positions = []
                if self.to_target:
                    self.others_positions.append((message.sender.id, p))
                if p.distance(self.position) == 1:
                    self.no_go_locations.append(p)
                if p == self.short_term_heading():
                    self.planned_movement = Direction.STAY
                self.message_counter += 1
                if self.message_counter == len(self.grid.robots) - 1:
                    if not self.initial: #after initial positions received, run kmeans
                        botsPos = self.others_positions + [(self.id, self.position)]
                        area = self.kmeans_allocation(botsPos)
                        self.search_location = area
                        tl, tr, br, bl = Position(area[0], area[1]), Position(area[0], area[3]), Position(area[2], area[
                            1]), Position(
                            area[2], area[3])
                        poses = [tl, tr, br, bl]
                        min_dist = None
                        min_pose = None
                        for pose in poses:
                            if min_dist is None:
                                min_pose = pose
                                min_dist = self.position.distance(pose)
                            if self.position.distance(pose) < min_dist:
                                min_pose = pose
                                min_dist = self.position.distance(pose)
                        self.assigned = min_pose
                        match (self.assigned.x, self.assigned.y):
                            case (tl.x, tl.y):
                                self.search_corner = self.Corner.TL
                            case (tr.x, tr.y):
                                self.search_corner = self.Corner.TR
                            case (bl.x, bl.y):
                                self.search_corner = self.Corner.BL
                            case (br.x, br.y):
                                self.search_corner = self.Corner.BR
                        self.initial = True
                    self.broadcast_message((MessageType.MOVE_TO, {"Position": self.short_term_heading(),
                                                                  "Direction": self.planned_movement}))
                    self.message_counter = 0
            case MessageType.MOVE_TO:
                p = content["Position"]
                d = content["Direction"]
                if (message.sender.id < self.id or d == Direction.STAY) and p.distance(self.position) == 1:
                    self.no_go_locations.append(p)
                if p == self.short_term_heading():
                    if message.sender.id < self.id or d == Direction.STAY:
                        self.spin_around_to_not_collide()
        if self.message_counter2 == len(self.grid.robots) - 1:
            botsPos = self.others_positions + [(self.id, self.position)]
            botsPos = sorted(botsPos, key=lambda b: b[0])
            self.assigned = self.get_target_pos(botsPos)
            self.message_counter2 = 0
            self.to_target = True

    def spin_around_to_not_collide(self):
        b = True
        while b or (((self.target is not None and self.short_term_heading() == self.target.position) or (
        not self.grid.is_position_in_grid(
                self.short_term_heading())) or self.short_term_heading() in self.no_go_locations) and self.turn_counter < 4):
            b = False
            self.turn_counter += 1
            self.planned_movement = self.planned_movement.turn_right()
        if self.turn_counter >= 4:
            self.planned_movement = Direction.STAY
        self.broadcast_message(
            (MessageType.MOVE_TO, {"Position": self.short_term_heading(), "Direction": self.planned_movement}))

    def short_term_heading(self):
        return self.position.direction(self.planned_movement)


class RobotCase4Nonmalicious (Robot) :
    def __init__(self, id: int):
        super().__init__(id)
        self.target = None
        self.others_positions = None
        self.search_location = None  # represents a bounding box of the search area
        self.assigned = None
        self.no_go_locations = []
        self.message_counter = 0
        self.message_counter2 = 0
        self.turn_counter = 0
        self.start_search = False
        self.search_corner = None
        self.new_row = True
        self.previous_move = None
        self.initial = False
    class Corner(Enum):
        TL = 0,
        TR = 1,
        BL = 2,
        BR = 3

    def on_startup(self):
        self.broadcast_message((MessageType.POSITION, {"Position": self.position, "Id": self.id}))

    def after_movement(self):
        if self.others_positions is None:
            return
        if self.target is not None :
            for n in self.neighbors() :
                if issubclass( type(n), RobotCase4Malicious ) :
                    self.send_message(n, (MessageType.SUSPEND, {}))
                    # This simulates malicious bots getting cut out of the network.
        self.no_go_locations = []
        self.message_counter = 0
        self.message_counter2 = 0
        self.turn_counter = 0
        if self.target is None:
            target = self.grid.target.position
            if self.position.up() == target or self.position.down() == target or self.position.left() == target or self.position.right() == target:
                self.broadcast_message((MessageType.TARGET, {"Target": Target(target), "Position": self.position}))
            else:
                if not self.start_search:
                    if self.position == self.assigned:
                        self.start_search = True
                    else:
                        self.goto(self.assigned) # self.planned_movement = Direction.to(self.position, self.assigned)
                else:
                    diff_x, diff_y = self.search_location[2] - self.search_location[0], self.search_location[3] - \
                                     self.search_location[1]
                    row_major = False
                    if diff_x >= diff_y:
                        row_major = True
                    if row_major:
                        row_change = Direction.DOWN
                        if self.search_corner == self.Corner.BL or self.search_corner == self.Corner.BR:
                            row_change == Direction.UP
                        if self.position.x == self.search_location[0]:
                            if self.new_row:
                                self.planned_movement = Direction.RIGHT
                                self.new_row = False
                            else:
                                self.planned_movement = row_change
                                self.new_row = True
                        elif self.position.x == self.search_location[2]:
                            if self.new_row:
                                self.planned_movement = Direction.LEFT
                                self.new_row = False
                            else:
                                self.planned_movement = row_change
                                self.new_row = True
                        else:
                            self.planned_movement = self.previous_move
                    else:
                        col_change = Direction.LEFT
                        if self.search_corner == self.Corner.TL or self.search_corner == self.Corner.BL:
                            col_change = Direction.RIGHT
                        if self.position.y == self.search_location[1]:
                            if self.new_row:
                                self.planned_movement = Direction.DOWN
                                self.new_row = False
                            else:
                                self.planned_movement = col_change
                                self.new_row = True
                        elif self.position.y == self.search_location[3]:
                            if self.new_row:
                                self.planned_movement = Direction.UP
                                self.new_row = False
                            else:
                                self.planned_movement = col_change
                                self.new_row = True
                        else:
                            self.planned_movement = self.previous_move

                # while (not self.grid.is_position_in_grid(self.short_term_heading())) and self.turn_counter < 4 :
                #     self.planned_movement = self.planned_movement.turn_right()
                #     self.turn_counter += 1
                # if self.turn_counter >= 4 :
                #     self.planned_movement = Direction.STAY
                if not self.grid.is_position_in_grid(self.position.direction(self.planned_movement)):
                    self.planned_movement = Direction.STAY
            self.previous_move = self.planned_movement
            self.broadcast_message((MessageType.POSITION, {"Position": self.position}))
        else:
            self.goto(self.assigned or self.position) # self.planned_movement = Direction.to(self.position, self.assigned or self.position)
            self.broadcast_message((MessageType.POSITION, {"Position": self.position}))
            while (self.short_term_heading() == self.target.position or (
            not self.grid.is_position_in_grid(self.short_term_heading()))) and self.turn_counter < 4:
                self.planned_movement = self.planned_movement.turn_right()
                self.turn_counter += 1
        self.others_position = []

    def on_messaged(self, message):
        type, content = message.content
        match type:
            case MessageType.TARGET:
                if self.target is None:
                    self.target = content['Target']
                self.broadcast_message((MessageType.ACCEPT, {"Position": self.position, "Target": self.target}))
                self.message_counter2 += 1
                self.others_positions.append((message.sender.id, content['Position']))
            case MessageType.ACCEPT:
                self.message_counter2 += 1
                p = content["Position"]
                if self.target is None:
                    self.target = content['Target']
                self.others_positions.append((message.sender.id, p))
            case MessageType.POSITION:
                p = content["Position"]
                if self.others_positions is None:
                    self.others_positions = []
                # self.others_positions.append((message.sender.id, p))
                if p.distance(self.position) == 1:
                    self.no_go_locations.append(p)
                if p == self.short_term_heading():
                    self.planned_movement = Direction.STAY
                self.message_counter += 1
                if self.message_counter == len(self.grid.robots) - 1:
                    if not self.initial: #after initial positions received run kmeans
                        botsPos = self.others_positions + [(self.id, self.position)]
                        area = self.kmeans_allocation(botsPos)
                        self.search_location = area
                        tl, tr, br, bl = Position(area[0], area[1]), Position(area[0], area[3]), Position(area[2], area[
                            1]), Position(
                            area[2], area[3])
                        poses = [tl, tr, br, bl]
                        min_dist = None
                        min_pose = None
                        for pose in poses:
                            if min_dist is None:
                                min_pose = pose
                                min_dist = self.position.distance(pose)
                            if self.position.distance(pose) < min_dist:
                                min_pose = pose
                                min_dist = self.position.distance(pose)
                        self.assigned = min_pose
                        match (self.assigned.x, self.assigned.y):
                            case (tl.x, tl.y):
                                self.search_corner = self.Corner.TL
                            case (tr.x, tr.y):
                                self.search_corner = self.Corner.TR
                            case (bl.x, bl.y):
                                self.search_corner = self.Corner.BL
                            case (br.x, br.y):
                                self.search_corner = self.Corner.BR
                        self.initial = True
                    self.broadcast_message((MessageType.MOVE_TO, {"Position": self.short_term_heading(),
                                                                  "Direction": self.planned_movement}))
                    self.message_counter = 0
            case MessageType.MOVE_TO:
                p = content["Position"]
                d = content["Direction"]
                if (message.sender.id < self.id or d == Direction.STAY) and p.distance(self.position) == 1:
                    self.no_go_locations.append(p)
                if p == self.short_term_heading():
                    if message.sender.id < self.id or d == Direction.STAY:
                        self.spin_around_to_not_collide()
        if self.message_counter2 == len(self.grid.robots) - 1:
            botsPos = self.others_positions + [(self.id, self.position)]
            botsPos = sorted(botsPos, key=lambda b: b[0])
            self.assigned = self.get_target_pos(botsPos)
            self.message_counter2 = 0

    def spin_around_to_not_collide(self):
        b = True
        while b or (((self.target is not None and self.short_term_heading() == self.target.position) or (
        not self.grid.is_position_in_grid(
                self.short_term_heading())) or self.short_term_heading() in self.no_go_locations) and self.turn_counter < 4):
            b = False
            self.turn_counter += 1
            self.planned_movement = self.planned_movement.turn_right()
        if self.turn_counter >= 4:
            self.planned_movement = Direction.STAY
        self.broadcast_message(
            (MessageType.MOVE_TO, {"Position": self.short_term_heading(), "Direction": self.planned_movement}))

    def short_term_heading(self):
        return self.position.direction(self.planned_movement)


class RobotCase4Malicious (Robot) :
    def __init__(self, id: int):
        super().__init__(id)
        self.target = None
        self.others_positions = None
        self.search_location = None  # represents a bounding box of the search area
        self.assigned = None
        self.no_go_locations = []
        self.message_counter = 0
        self.message_counter2 = 0
        self.turn_counter = 0
        self.start_search = False
        self.search_corner = None
        self.new_row = True
        self.previous_move = None
        self.initial = False
        self.malicious = True
        self.suspended = False
    class Corner(Enum):
        TL = 0,
        TR = 1,
        BL = 2,
        BR = 3

    def on_startup(self):
        self.broadcast_message((MessageType.POSITION, {"Position": self.position, "Id": self.id}))

    def after_movement(self):
        if self.suspended :
            self.broadcast_message((MessageType.POSITION, {"Position": self.position}))
            self.broadcast_message((MessageType.MOVE_TO, {"Position": self.short_term_heading(), "Direction": self.planned_movement}))
            self.planned_movement = Direction.STAY
            return
        if self.others_positions is None:
            return
        self.no_go_locations = []
        self.message_counter = 0
        self.message_counter2 = 0
        self.turn_counter = 0
        if self.target is None:
            target = self.grid.target.position
            if self.position.up() == target or self.position.down() == target or self.position.left() == target or self.position.right() == target:
                self.broadcast_message((MessageType.TARGET, {"Target": Target(target), "Position": self.position}))
            else:
                if not self.start_search:
                    if self.position == self.assigned:
                        self.start_search = True
                    else:
                        self.goto(self.assigned) # self.planned_movement = Direction.to(self.position, self.assigned)
                else:
                    diff_x, diff_y = self.search_location[2] - self.search_location[0], self.search_location[3] - \
                                     self.search_location[1]
                    row_major = False
                    if diff_x >= diff_y:
                        row_major = True
                    if row_major:
                        row_change = Direction.DOWN
                        if self.search_corner == self.Corner.BL or self.search_corner == self.Corner.BR:
                            row_change == Direction.UP
                        if self.position.x == self.search_location[0]:
                            if self.new_row:
                                self.planned_movement = Direction.RIGHT
                                self.new_row = False
                            else:
                                self.planned_movement = row_change
                                self.new_row = True
                        elif self.position.x == self.search_location[2]:
                            if self.new_row:
                                self.planned_movement = Direction.LEFT
                                self.new_row = False
                            else:
                                self.planned_movement = row_change
                                self.new_row = True
                        else:
                            self.planned_movement = self.previous_move
                    else:
                        col_change = Direction.LEFT
                        if self.search_corner == self.Corner.TL or self.search_corner == self.Corner.BL:
                            col_change = Direction.RIGHT
                        if self.position.y == self.search_location[1]:
                            if self.new_row:
                                self.planned_movement = Direction.DOWN
                                self.new_row = False
                            else:
                                self.planned_movement = col_change
                                self.new_row = True
                        elif self.position.y == self.search_location[3]:
                            if self.new_row:
                                self.planned_movement = Direction.UP
                                self.new_row = False
                            else:
                                self.planned_movement = col_change
                                self.new_row = True
                        else:
                            self.planned_movement = self.previous_move

                # while (not self.grid.is_position_in_grid(self.short_term_heading())) and self.turn_counter < 4 :
                #     self.planned_movement = self.planned_movement.turn_right()
                #     self.turn_counter += 1
                # if self.turn_counter >= 4 :
                #     self.planned_movement = Direction.STAY
                if not self.grid.is_position_in_grid(self.position.direction(self.planned_movement)):
                    self.planned_movement = Direction.STAY
            self.previous_move = self.planned_movement
            self.broadcast_message((MessageType.POSITION, {"Position": self.position}))
        else:
            self.goto(self.assigned or self.target.position) # self.planned_movement = Direction.to(self.position, self.assigned or self.target.position)
            self.broadcast_message((MessageType.POSITION, {"Position": self.position}))
            while (self.short_term_heading() == self.target.position or (
            not self.grid.is_position_in_grid(self.short_term_heading()))) and self.turn_counter < 4:
                self.planned_movement = self.planned_movement.turn_right()
                self.turn_counter += 1
        self.others_position = []

    def on_messaged(self, message):
        if self.suspended :
            self.planned_movement = Direction.STAY
            return
        type, content = message.content
        match type:
            case MessageType.TARGET:
                if self.target is None:
                    self.target = content['Target']
                self.broadcast_message((MessageType.ACCEPT, {"Position": self.position, "Target": self.target}))
                self.message_counter2 += 1
                self.others_positions.append((message.sender.id, content['Position']))
            case MessageType.ACCEPT:
                self.message_counter2 += 1
                p = content["Position"]
                if self.target is None:
                    self.target = content['Target']
                self.others_positions.append((message.sender.id, p))
            case MessageType.POSITION:
                p = content["Position"]
                if self.others_positions is None:
                    self.others_positions = []
                # self.others_positions.append((message.sender.id, p))
                if p.distance(self.position) == 1:
                    self.no_go_locations.append(p)
                if p == self.short_term_heading():
                    self.planned_movement = Direction.STAY
                self.message_counter += 1
                if self.message_counter == len(self.grid.robots) - 1:
                    if not self.initial: #after initial positions received run kmeans
                        botsPos = self.others_positions + [(self.id, self.position)]
                        area = self.kmeans_allocation(botsPos)
                        self.search_location = area
                        tl, tr, br, bl = Position(area[0], area[1]), Position(area[0], area[3]), Position(area[2], area[
                            1]), Position(
                            area[2], area[3])
                        poses = [tl, tr, br, bl]
                        min_dist = None
                        min_pose = None
                        for pose in poses:
                            if min_dist is None:
                                min_pose = pose
                                min_dist = self.position.distance(pose)
                            if self.position.distance(pose) < min_dist:
                                min_pose = pose
                                min_dist = self.position.distance(pose)
                        self.assigned = min_pose
                        match (self.assigned.x, self.assigned.y):
                            case (tl.x, tl.y):
                                self.search_corner = self.Corner.TL
                            case (tr.x, tr.y):
                                self.search_corner = self.Corner.TR
                            case (bl.x, bl.y):
                                self.search_corner = self.Corner.BL
                            case (br.x, br.y):
                                self.search_corner = self.Corner.BR
                        self.initial = True
                    self.broadcast_message((MessageType.MOVE_TO, {"Position": self.short_term_heading(),
                                                                  "Direction": self.planned_movement}))
                    self.message_counter = 0
            case MessageType.MOVE_TO:
                p = content["Position"]
                d = content["Direction"]
                if (message.sender.id < self.id or d == Direction.STAY) and p.distance(self.position) == 1:
                    self.no_go_locations.append(p)
                if p == self.short_term_heading():
                    if message.sender.id < self.id or d == Direction.STAY:
                        self.spin_around_to_not_collide()
            case MessageType.SUSPEND :
                self.suspended = True
                self.planned_movement = Direction.STAY
                self.broadcast_message((MessageType.MOVE_TO, {"Position": self.short_term_heading(), "Direction": self.planned_movement}))
        if self.message_counter2 == len(self.grid.robots) - 1:
            botsPos = self.others_positions + [(self.id, self.position)]
            botsPos = sorted(botsPos, key=lambda b: b[0])
            self.assigned = self.get_target_pos(botsPos)
            self.message_counter2 = 0

    def spin_around_to_not_collide(self):
        b = True
        while b or (((self.target is not None and self.short_term_heading() == self.target.position) or (
        not self.grid.is_position_in_grid(
                self.short_term_heading())) or self.short_term_heading() in self.no_go_locations) and self.turn_counter < 4):
            b = False
            self.turn_counter += 1
            self.planned_movement = self.planned_movement.turn_right()
        if self.turn_counter >= 4:
            self.planned_movement = Direction.STAY
        self.broadcast_message(
            (MessageType.MOVE_TO, {"Position": self.short_term_heading(), "Direction": self.planned_movement}))

    def short_term_heading(self):
        return self.position.direction(self.planned_movement)


def kmeans_allocation(grid: Grid,self_id:int, robots:list[tuple[int, Position]]) -> list[Position] :
    '''
    Perform k-means cluster for grid search. Requires robots to know positions of other robots
    :param grid:
    :param self_id:
    :param robots:
    :return:
    '''
    assigned_cells = []
    for row in range(grid.bredth):
        for col in range(grid.length):
            distances = []
            for bot_id,pos in robots:
                dist = pos.distance(Position(col,row))
                distances.append((bot_id,dist))
            distances.sort(key = lambda x : x[1])
            if distances[0][0] == self_id :
                assigned_cells.append(Position(col,row))
    if len(assigned_cells) == 0 : # When there are no assigned cells, just use the current position as the bounding box.
        p = [x for x in filter (lambda r : r[0] == self_id, robots)][0][1]
        return (p.x, p.y, p.x, p.y)
    # min row, min col, max row, max col
    bound_box = (min(assigned_cells, key = lambda x : x.x).x,min(assigned_cells, key = lambda x : x.y).y, max(assigned_cells, key = lambda x : x.x).x, max(assigned_cells, key = lambda x : x.y).y)
    return bound_box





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
            print(grid.target.position)
            grid.loop_until_done(debug = True, sleep = 1)
        case 2 :
            bots = [RobotCase2(i) for i in range(bot_count)]
            grid.scatter_list_of_bots(bots)
            for bot in bots:
                for other_bot in bots:
                    if other_bot == bots:
                        continue
                    bot.others_positions.append((other_bot.id, other_bot.position))
            print(grid.target.position)
            grid.loop_until_done(debug = True, sleep = 1)
        case 3 :
            bots = [RobotCase3(i) for i in range(bot_count)]
            grid.scatter_list_of_bots(bots)
            for bot in bots:
                bot.num_others = bot_count
            grid.loop_until_done(debug=True, sleep = 1)
        case 4 :
            malicious_bot_count = int(input("How many of them are malicious? "))
            good_bot_count = bot_count - malicious_bot_count
            bots = [RobotCase4Nonmalicious(i) for i in range(good_bot_count)] + [RobotCase4Malicious(i+good_bot_count) for i in range(malicious_bot_count)]
            grid.scatter_list_of_bots(bots)
            for bot in bots:
                bot.num_others = bot_count
            grid.loop_until_done(debug=True, sleep = 1)

if __name__ == '__main__' :
    main()
