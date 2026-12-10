import time
from enum import Enum
import random
from sysconfig import get_path


class Grid :
    def __init__(self, length, bredth) :
        self.length = length # width
        self.bredth = bredth # height
        self.cells = []
        self.robots = []
        target_position = Position.random(self.length, self.bredth)
        self.target = Target(target_position)
        self.network = Network()
        for b in range(bredth) :
            self.cells.append([])
            for l in range(length) :
                self.cells[-1].append(None)
        self.set(target_position, self.target)
    def __str__(self) :
        s = "┏"+("━"*self.length)+"┓\n"
        for b in range(self.bredth) :
            s += "┃"
            for l in range(self.length) :
                cell = self.cells[b][l]
                if cell is None :
                    s += " "
                elif issubclass(type(cell), Robot) :
                    s += str(cell)
                elif issubclass(type(cell), Target) :
                    s += "\x1b[33m\x1b[1m*\x1b[0m"
                else :
                    s += "?"
            s += "┃\n"
        s += "┗"+("━"*self.length)+"┛"
        return s
    def get(self, position) :
        """
        Gets what is at some position. The grid is enclosed in walls.
        """
        if position.x < 0 or position.y < 0 or position.x >= self.length or position.y >= self.bredth :
            return Wall()
        return self.cells[position.y][position.x]
    def set(self, position, value) :
        """
        Attempts to place something at some position. Fails if occupied, even
        by a wall.
        """
        if self.get(position) is not None :
            e = Exception("Tried to place something at an occupied location of a grid.")
            e.add_note(f"There was a(n) {type(self.get(position))} in the way.")
            raise e
        self.force_set(position, value)
    def force_set(self, position, value) :
        self.cells[position.y][position.x] = value
    def move_bots(self) :
        """
        After all of the bots decide what they want to do, this function will
        move the bots all at once.
        """
        for robot in self.shuffled_bots() :
            if robot.planned_movement == Direction.STAY :
                continue
            old_position = robot.position
            new_position = old_position.direction(robot.planned_movement)
            robot.planned_movement = Direction.STAY
            self.force_set(old_position, None)
            self.set(new_position, robot)
            robot.position = new_position
        for robot in self.shuffled_bots() :
            robot.after_movement()
    def scatter_bots(self, number) :
        """
        Scatters some number of bots about the grid.
        """
        bots = []
        for i in range(number) :
            bots.append(Robot())
        self.scatter_list_of_bots(bots)
    def scatter_list_of_bots(self, bots) :
        """
        If you want to subclass the bots to give them unique behavior, this is
        the method for you. You can make one of the bots a coordinator if you'd
        like. You can do anything. Welcome to zombo.com.
        """
        b = []
        for bot in bots :
            b.append(bot)
        while True :
            if len(b) == 0 :
                return
            p = Position.random(self.length, self.bredth)
            if self.get(p) is not None :
                continue
            r = b.pop()
            r.position = p
            self.set(p, r)
            r.grid = self
            self.network.add_group_member(r)
            self.robots.append(r)
    def loop_until_done(self, debug=False, sleep=0) :
        """
        Goes between the messaging phase and movement phase over and over
        until the target is surrounded.
        Debugging prints out the grid after each movement phase and at the
        very beginning of the algorithm.
        """
        if debug :
            print(self)
        for bot in self.shuffled_bots() :
            bot.on_startup()
        while not self.is_target_surrounded() :
            self.move_bots()
            self.network.handle_messages()
            if debug :
                print(self)
            time.sleep(sleep)
    def is_target_surrounded(self) :
        """
        Checks if the target is surrounded. A target against a wall is
        surrounded on the walled off side.
        """
        p = self.target.position
        u = self.get(p.up()) is not None
        d = self.get(p.down()) is not None
        l = self.get(p.left()) is not None
        r = self.get(p.right()) is not None
        return u and d and l and r
    def shuffled_bots(self) :
        """
        Shuffles the bots to be more stocastic.
        Feels networkier that way.
        """
        bots = [r for r in self.robots]
        random.shuffle(bots)
        return bots
    def is_position_in_grid(self, pos) :
        return pos.x >= 0 and pos.y >=0 and pos.x < self.length and pos.y < self.bredth

class Wall :
    def __init__(self) :
        pass
    def __eq__(self, other) :
        return issubclass(type(other), Wall)

class Position :
    def __init__(self, x, y) :
        self.x = x
        self.y = y
    def __str__(self) :
        return f"<{self.x},{self.y}>"
    def __repr__(self) :
        return str(self)
    def __eq__(self, other) :
        if issubclass(type(other), Position) :
            return self.x == other.x and self.y == other.y
        else :
            return False
    def __hash__(self) :
        return hash((self.x, self.y))
    def up(self) :
        return Position(self.x, self.y-1)
    def down(self) :
        return Position(self.x, self.y+1)
    def left(self) :
        return Position(self.x-1, self.y)
    def right(self) :
        return Position(self.x+1, self.y)
    def direction(self, direction) :
        match direction :
            case Direction.UP :
                return self.up()
            case Direction.DOWN :
                return self.down()
            case Direction.LEFT :
                return self.left()
            case Direction.RIGHT :
                return self.right()
            case Direction.STAY :
                return Position(self.x, self.y)
            case _ :
                raise Exception(f"Position.direction cannot handle {direction}.")
    def random(width, height) :
        return Position(random.randint(0, width-1), random.randint(0, height-1))
    def distance(self, other) :
        """
        Because of how the robots move, this is the Manhattan distance.
        """
        return (max(self.x, other.x) - min(self.x, other.x)) + (max(self.y, other.y) - min(self.y, other.y))
    def neighbors(self):
        return [self.up(), self.down(), self.left(), self.right()]


class Target :
    def __init__(self, position) :
        self.position = position
    def __str__(self) :
        return self.position

class Direction(Enum) :
    STAY = 0
    UP = 1
    RIGHT = 2
    DOWN = 3
    LEFT = 4
    def random() :
        return random.choice([Direction.UP, Direction.DOWN, Direction.LEFT, Direction.RIGHT])
    def to(position0, position1) :
        """
        The direction to head in to go from position0 to position1.
        """
        return Direction.to_options(position0, position1)[0]
    def to_options(position0, position1) :
        """
        In order to go from position0 to position1, returns a list of
        directions where, if the first item of the list cannot be taken due to
        an obsticle, an alternative movement exists as the next element of the
        list.
        """
        vertical_offset = position1.y - position0.y
        horizontal_offset = position1.x - position0.x
        if abs(vertical_offset) > abs(horizontal_offset) :
            r = []
            if vertical_offset < 0 :
                r.append(Direction.UP)
            if vertical_offset > 0 :
                r.append(Direction.DOWN)
            if horizontal_offset < 0 :
                r.append(Direction.LEFT)
            if horizontal_offset > 0 :
                r.append(Direction.RIGHT)
            r.append(Direction.STAY)
            return r
        else :
            r = []
            if horizontal_offset < 0 :
                r.append(Direction.LEFT)
            if horizontal_offset > 0 :
                r.append(Direction.RIGHT)
            if vertical_offset < 0 :
                r.append(Direction.UP)
            if vertical_offset > 0 :
                r.append(Direction.DOWN)
            r.append(Direction.STAY)
            return r
    def backwards(self) :
        match self :
            case Direction.UP :
                return Direction.DOWN
            case Direction.DOWN :
                return Direction.UP
            case Direction.LEFT :
                return Direction.RIGHT
            case Direction.RIGHT :
                return Direction.LEFT
            case _ :
                return Direction.STAY
    def turn_right(self) :
        match self :
            case Direction.UP :
                return Direction.RIGHT
            case Direction.DOWN :
                return Direction.LEFT
            case Direction.LEFT :
                return Direction.UP
            case Direction.RIGHT :
                return Direction.DOWN
            case _ :
                return Direction.STAY
    def turn_left(self) :
        match self :
            case Direction.UP :
                return Direction.LEFT
            case Direction.DOWN :
                return Direction.RIGHT
            case Direction.LEFT :
                return Direction.DOWN
            case Direction.RIGHT :
                return Direction.UP
            case _ :
                return Direction.STAY
class MessageType(Enum) :
    POSITION = 0,
    TARGET = 1,
    MOVE_TO = 2,
    ACCEPT = 3,
    REJECT = 4,
    SUSPEND = 5

class Robot :
    def __init__(self, id:int) :
        self.malicious = False
        self.network = None
        self.grid = None
        self.position = None
        self.id = id
        self.planned_movement = Direction.STAY
        self.target = None
        self.others_positions = []
    def __str__(self) :
        a = "\x1b[1m"
        if self.malicious :
            a += "\x1b[31m"
        else :
            a += "\x1b[36m"
        match self.planned_movement :
            case Direction.UP :
                a += "↑"
            case Direction.DOWN :
                a += "↓"
            case Direction.LEFT :
                a += "←"
            case Direction.RIGHT :
                a += "→"
            case _ :
                a += "O"
        a += "\x1b[0m"
        return a
    def send_message(self, reciever, content) :
        self.network.send_message(Message(self, reciever, content))
    def broadcast_message(self, content) :
        for member in self.network.group :
            if member == self :
                continue
            self.send_message(member, content)
    def after_movement(self) :
        """
        This method is called after movement is performed.
        """
        pass
        # if random.randint(1, 100) == 1:
        #     self.planned_movement = Direction.random()
    def on_startup(self) :
        """
        This method is called at the beginning of the algorithm, before any
        movement occurs.
        """
        pass
        # if random.randint(1, 100) == 1:
        #     self.planned_movement = Direction.random()
    def on_messaged(self, message) :
        """
        This method is called when a message is recieved.
        """
        pass

    def get_target_pos(self, robots: list[tuple[int, Position]]) -> Position:
        '''
        Gets the assigned side of target for a robot
        :param robots: List of all robots by (id, position)
        :return: Position of assignment, if no assignment None
        '''
        assignments = {} #assignment of robots
        target = self.target # target position
        assigned_pos = None # calling robots assignment

        target_dists = [] # list of robot distances to each side

        for b in robots:
            assignments[b[0]] = None
            target_dists.append((b[0], target.position.up().distance(b[1]), 0))
            target_dists.append((b[0], target.position.right().distance(b[1]), 1))
            target_dists.append((b[0], target.position.down().distance(b[1]), 2))
            target_dists.append((b[0], target.position.left().distance(b[1]), 3))


        # sort lists by closest distance
        target_dists = sorted(target_dists, key=lambda x: (x[1],x[0]))

        assigned = [False, False, False, False]  # north, east, south, west

        #check if side of target in grid bounds
        if not self.grid.is_position_in_grid(target.position.up()):
            assigned[0] = True
        if not self.grid.is_position_in_grid(target.position.right()):
            assigned[1] = True
        if not self.grid.is_position_in_grid(target.position.down()):
            assigned[2] = True
        if not self.grid.is_position_in_grid(target.position.left()):
            assigned[3] = True

        # assign sides by closest distance to robot, continue until all sides assigned
        while not (assigned[0] and assigned[1] and assigned[2] and assigned[3]):
            bot = target_dists[0]
            if not assignments.get(bot[0]) is None or assigned[bot[2]]:
                target_dists.pop(0)
                continue
            match bot[2]:
                case 0:
                    assignments[bot[0]] = target.position.up()
                    if bot[0] == self.id:
                        assigned_pos = target.position.up()
                    assigned[0] = True
                case 1:
                    assigned[1] = True
                    assignments[bot[0]] = target.position.right()
                    if bot[0] == self.id:
                        assigned_pos = target.position.right()
                case 2:
                    assigned[2] = True
                    assignments[bot[0]] = target.position.down()
                    if bot[0] == self.id:
                        assigned_pos = target.position.down()
                case 3:
                    assigned[3] = True
                    assignments[bot[0]] = target.position.left()
                    if bot[0] == self.id:
                        assigned_pos = target.position.left()

        # print(assignments)
        return assigned_pos

    def kmeans_allocation(self, robots: list[tuple[int, Position]]) -> list[Position]:
        '''
        Perform k-means cluster for grid search. Requires robots to know positions of other robots
        :param robots: List of all robots by (id, position)
        :return: [min x, min y, max x, max y] of search area
        '''
        assigned_cells = []
        for row in range(self.grid.bredth):
            for col in range(self.grid.length):
                distances = []
                for bot_id, pos in robots:
                    dist = pos.distance(Position(col, row))
                    distances.append((bot_id, dist))
                distances.sort(key=lambda x: x[1])
                if distances[0][0] == self.id:
                    assigned_cells.append(Position(col, row))
        if len(assigned_cells) == 0:  # When there are no assigned cells, just use the current position as the bounding box.
            p = [x for x in filter(lambda r: r[0] == self.id, robots)][0][1]
            return (p.x, p.y, p.x, p.y)
        # min row, min col, max row, max col
        bound_box = (min(assigned_cells, key=lambda x: x.x).x, min(assigned_cells, key=lambda x: x.y).y,
                     max(assigned_cells, key=lambda x: x.x).x, max(assigned_cells, key=lambda x: x.y).y)
        return bound_box

    def neighbors (self) :
        '''
        Get neighbors of each position next to robot
        :return: List of neighbors
        '''
        a = []
        a.append(self.grid.get(self.position.left()))
        a.append(self.grid.get(self.position.up()))
        a.append(self.grid.get(self.position.right()))
        a.append(self.grid.get(self.position.down()))
        return a

    def get_path(self, start: Position, end: Position) :
        '''
        Use BFS to get path from start to end avoiding obstacles, to be used only when robots have other robot poses
        Requires assumption that all robots know each others position accurately and target to be run.
        :param start: Start of path
        :param end: End of path
        :return: List of nodes
        '''
        if start == end:
            return []

        no_go = set() if self.target is None else {self.target}
        for pos in self.others_positions:
            no_go.add(pos[1])

        queue =[start]
        visited = {start}
        parent = {start:None}

        while queue:
            curr = queue.pop(0)
            for n in curr.neighbors():
                if curr == start and self.grid.get(n) is not None:
                        continue
                if n not in visited and self.grid.is_position_in_grid(n) and n not in no_go:
                    visited.add(n)
                    parent[n] = curr
                    if n == end:
                        path = []
                        node = end
                        while node is not None:
                            if node == start:
                                break
                            path.append(node)
                            node = parent[node]
                        return path[::-1]
                    queue.append(n)

        return []

    def goto(self, end: Position) :
        '''
        Uses get_path to find out one move into the future and sets the planned
        movement accordingly. Sure, this is a bit more expensive if nothing
        else is moving, but things tend to move, so I think we'll be fine.
        :param end: The destination
        '''
        path = self.get_path(self.position, end)
        if len(path) == 0 :
            self.planned_movement = Direction.STAY
        else :
            self.planned_movement = Direction.to(self.position, path[0])


class Message :
    def __init__(self, sender, reciever, content) :
        self.sender = sender
        self.reciever = reciever
        self.content = content

class Network :
    def __init__(self) :
        self.group = [] # List of Robot clients
        self.messages = [] # List of Messages
    def add_group_member(self, client) :
        self.group.append(client)
        client.network = self
    def send_message(self, message) :
        self.messages.append(message)
    def handle_messages(self) :
        """
        Goes through the messages in a random order. Does no processing, just
        shuffles and notifies.
        """
        while len(self.messages) > 0 :
            idx = random.randint(0, len(self.messages)-1)
            m = self.messages.pop(idx)
            m.reciever.on_messaged(m)
