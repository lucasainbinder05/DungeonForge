class Dungeon:
    "Represents a dungeon as an undirected graph."

    def __init__(self) -> None:
        """Initializes the adjacency dictionary"""

        self.adjacency: dict[int, set[int]] = {}


    def add_room(self, room_id: int) -> None:
        """Function to add a room to dictionary"""

        if room_id in self.adjacency:
            raise ValueError(f"Room {room_id} already exists")

        self.adjacency[room_id] = set()
    


    def add_hallway(self, room_a: int, room_b: int) -> None:
        """Function to add a halway between two rooms"""

        if room_a not in self.adjacency:
            raise ValueError(f"Room {room_a} does not exist")
        if room_b not in self.adjacency:
            raise ValueError(f"Room {room_b} does not exist")
        if room_a in self.adjacency[room_b]:
            raise ValueError("Hallway already exists between the two rooms")
        if room_a == room_b:
            raise ValueError("A room cannot connect to itself")
        
        self.adjacency[room_a].add(room_b)
        self.adjacency[room_b].add(room_a)
    

    def get_neighbors(self, room_id: int) -> set[int]:
        """Function to return a copy of its neighbor set"""

        if room_id not in self.adjacency:
            raise ValueError(f"Room {room_id} does not exist")
        return self.adjacency[room_id].copy()
    

    def get_degree(self, room_id: int) -> int:
        """Returns the degree of the specified room"""

        if room_id not in self.adjacency:
            raise ValueError(f"Room {room_id} does not exist")
        return len(self.adjacency[room_id])


    def room_count(self) -> int:
        """Returns the total number of rooms in the dungeon"""
        return len(self.adjacency)

    

    def hallway_count(self) -> int:
        """Returns the total number of hallways in the dungeon"""

        count = 0
        for room_id in self.adjacency:
            count += self.get_degree(room_id)
        
        return count // 2

    def remove_hallway(self, room_a: int, room_b: int) -> None:
        """Remove an existing hallway between two rooms"""

        if room_a not in self.adjacency:
            raise ValueError(f"Room {room_a} does not exist")

        if room_b not in self.adjacency:
            raise ValueError(f"Room {room_b} does not exist")
        
        if room_b not in self.adjacency[room_a]:
            raise ValueError(
                f"No hallway exists between the two rooms"
            )
        
        self.adjacency[room_a].remove(room_b)
        self.adjacency[room_b].remove(room_a)