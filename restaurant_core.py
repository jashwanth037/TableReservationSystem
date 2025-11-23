from datetime import datetime, timedelta
from collections import defaultdict, deque
import heapq
import uuid
from typing import List, Dict, Optional

class Table:
    def __init__(self, table_id: int, capacity: int):
        self.table_id = table_id
        self.capacity = capacity
        self.is_occupied = False
        self.current_reservation = None

    def __repr__(self):
        return f"Table {self.table_id} ({self.capacity} seats)"

class Reservation:
    def __init__(self, customer_name: str, reservation_time: datetime, party_size: int):
        self.reservation_id = str(uuid.uuid4())
        self.customer_name = customer_name
        self.reservation_time = reservation_time
        self.party_size = party_size
        self.table_id = None
        self.status = "Pending"  # Pending, Confirmed, Cancelled

class RestaurantSystem:
    def __init__(self):
        # Initialize tables with different capacities
        self.tables = [
            Table(1, 2), Table(2, 2),
            Table(3, 4), Table(4, 4),
            Table(5, 6), Table(6, 8)
        ]
        
        # Data Structures
        self.reservations: Dict[str, Reservation] = {}  # Hash map
        self.waiting_list = deque()  # Queue
        self.available_tables = []  # Min-heap (capacity, table)
        self.time_slots = defaultdict(list)  # Time slot management
        
        # Initialize available tables heap
        for table in self.tables:
            heapq.heappush(self.available_tables, (table.capacity, table.table_id, table))

    def make_reservation(self, customer_name: str, 
                        reservation_time: datetime, 
                        party_size: int) -> Reservation:
        """Make reservation with proper table allocation"""
        reservation = Reservation(customer_name, reservation_time, party_size)
        
        # Check for available tables
        temp_heap = []
        assigned_table = None
        
        while self.available_tables:
            capacity, table_id, table = heapq.heappop(self.available_tables)
            temp_heap.append((capacity, table_id, table))
            
            if not table.is_occupied and table.capacity >= party_size:
                assigned_table = table
                break
        
        # Restore heap
        for item in temp_heap:
            heapq.heappush(self.available_tables, item)
        
        if assigned_table:
            # Assign table
            assigned_table.is_occupied = True
            assigned_table.current_reservation = reservation
            reservation.table_id = assigned_table.table_id
            reservation.status = "Confirmed"
            self.reservations[reservation.reservation_id] = reservation
            self.time_slots[reservation_time].append(reservation)
            return reservation
        else:
            # Add to waiting list
            self.waiting_list.append(reservation)
            return reservation

    def cancel_reservation(self, reservation_id: str) -> bool:
        """Cancel reservation and free the table"""
        if reservation_id in self.reservations:
            reservation = self.reservations[reservation_id]
            
            if reservation.table_id:
                # Free the table
                for table in self.tables:
                    if table.table_id == reservation.table_id:
                        table.is_occupied = False
                        table.current_reservation = None
                        heapq.heappush(self.available_tables, 
                                     (table.capacity, table.table_id, table))
                        break
            
            # Remove from time slots
            if reservation.reservation_time in self.time_slots:
                self.time_slots[reservation.reservation_time] = [
                    r for r in self.time_slots[reservation.reservation_time]
                    if r.reservation_id != reservation_id
                ]
            
            # Update status
            reservation.status = "Cancelled"
            del self.reservations[reservation_id]
            
            # Try to assign waiting customers
            self._assign_waiting_customers()
            return True
        return False

    def _assign_waiting_customers(self):
        """Assign tables to waiting customers when available"""
        if self.waiting_list:
            next_reservation = self.waiting_list[0]
            temp_heap = []
            assigned_table = None
            
            while self.available_tables:
                capacity, table_id, table = heapq.heappop(self.available_tables)
                temp_heap.append((capacity, table_id, table))
                
                if not table.is_occupied and table.capacity >= next_reservation.party_size:
                    assigned_table = table
                    break
            
            # Restore heap
            for item in temp_heap:
                heapq.heappush(self.available_tables, item)
            
            if assigned_table:
                # Assign table
                reservation = self.waiting_list.popleft()
                assigned_table.is_occupied = True
                assigned_table.current_reservation = reservation
                reservation.table_id = assigned_table.table_id
                reservation.status = "Confirmed"
                self.reservations[reservation.reservation_id] = reservation
                self.time_slots[reservation.reservation_time].append(reservation)

    def get_reservations_by_date(self, date: datetime) -> List[Reservation]:
        """Get all reservations for a specific date"""
        return [
            r for r in self.reservations.values()
            if r.reservation_time.date() == date.date()
        ]

    def get_available_tables(self, party_size: int) -> List[Table]:
        """Get available tables that can accommodate party size"""
        return [
            table for table in self.tables
            if not table.is_occupied and table.capacity >= party_size
        ]

    def get_occupancy_report(self) -> Dict[str, int]:
        """Generate occupancy report"""
        return {
            "Total Tables": len(self.tables),
            "Occupied Tables": sum(1 for t in self.tables if t.is_occupied),
            "Available Tables": sum(1 for t in self.tables if not t.is_occupied),
            "Waiting Customers": len(self.waiting_list)
        }