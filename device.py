import random
import time
from datetime import datetime, timedelta
from dataclasses import dataclass, field
from typing import Optional, Dict, List
import math


@dataclass
class GPSLocation:
    """Represents GPS coordinates"""
    latitude: float
    longitude: float
    timestamp: datetime = field(default_factory=datetime.now)
    
    def distance_to(self, other: 'GPSLocation') -> float:
        """Calculate distance in meters using Haversine formula"""
        R = 6371000  # Earth radius in meters
        lat1_rad = math.radians(self.latitude)
        lat2_rad = math.radians(other.latitude)
        delta_lat = math.radians(other.latitude - self.latitude)
        delta_lon = math.radians(other.longitude - self.longitude)
        
        a = (math.sin(delta_lat / 2) ** 2 +
             math.cos(lat1_rad) * math.cos(lat2_rad) * math.sin(delta_lon / 2) ** 2)
        c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
        
        return R * c


@dataclass
class Device:
    """Represents a device in the mesh network"""
    device_id: str
    name: str
    location: GPSLocation
    step_count: int = 0
    is_connected: bool = True
    connection_strength: float = 100.0  # 0-100%
    last_seen: datetime = field(default_factory=datetime.now)
    disconnected_at: Optional[datetime] = None
    estimated_location: Optional[GPSLocation] = None
    neighbors: Dict[str, float] = field(default_factory=dict)  # device_id -> connection_strength
    movement_direction: float = 0.0  # Direction in degrees (0-360)
    movement_speed: float = 0.0  # Speed in meters per update (0 = stationary)
    
    def update_location(self, new_lat: float, new_lon: float):
        """Update device location and automatically calculate steps based on distance moved"""
        old_location = self.location
        new_location = GPSLocation(new_lat, new_lon, datetime.now())
        
        # Calculate distance moved in meters
        distance_moved = old_location.distance_to(new_location)
        
        # Convert distance to steps (average step length is ~0.7 meters)
        # Round to nearest integer step
        steps_taken = int(round(distance_moved / 0.7))
        
        # Add steps if device moved
        if steps_taken > 0:
            self.add_steps(steps_taken)
        
        # Update location
        self.location = new_location
    
    def add_steps(self, steps: int):
        """Add steps to the device"""
        self.step_count += steps
    
    def update_connection_strength(self, strength: float):
        """Update connection strength (0-100)"""
        self.connection_strength = max(0, min(100, strength))
        # Only disconnect if strength is 0 (completely out of range)
        # Weak connections (20-100%) should still keep device connected
        if self.connection_strength <= 0:
            self.is_connected = False
            if self.disconnected_at is None:
                self.disconnected_at = datetime.now()
        else:
            self.is_connected = True
            self.disconnected_at = None
        self.last_seen = datetime.now()
    
    def estimate_disconnected_location(self, avg_step_length: float = 0.7) -> GPSLocation:
        """Estimate current location based on steps taken since disconnection"""
        if self.disconnected_at is None or self.is_connected:
            return self.location
        
        # Calculate time since disconnection
        time_diff = datetime.now() - self.disconnected_at
        hours = time_diff.total_seconds() / 3600
        
        # Estimate distance traveled (steps * avg_step_length in meters)
        distance_meters = self.step_count * avg_step_length
        
        # Estimate direction (random for simulation, could be based on last known direction)
        # For simplicity, we'll move in a random direction
        bearing = random.uniform(0, 2 * math.pi)
        
        # Calculate new position
        R = 6371000  # Earth radius in meters
        lat1_rad = math.radians(self.location.latitude)
        lon1_rad = math.radians(self.location.longitude)
        
        lat2_rad = math.asin(
            math.sin(lat1_rad) * math.cos(distance_meters / R) +
            math.cos(lat1_rad) * math.sin(distance_meters / R) * math.cos(bearing)
        )
        
        lon2_rad = lon1_rad + math.atan2(
            math.sin(bearing) * math.sin(distance_meters / R) * math.cos(lat1_rad),
            math.cos(distance_meters / R) - math.sin(lat1_rad) * math.sin(lat2_rad)
        )
        
        estimated = GPSLocation(
            math.degrees(lat2_rad),
            math.degrees(lon2_rad),
            datetime.now()
        )
        self.estimated_location = estimated
        return estimated
    
    def get_status_color(self) -> str:
        """Get color code for device status"""
        if not self.is_connected:
            return "#FF0000"  # Red - disconnected
        elif self.connection_strength < 50:
            return "#FFA500"  # Orange - weak connection
        elif self.connection_strength < 70:
            return "#FFFF00"  # Yellow - moderate connection
        else:
            return "#00FF00"  # Green - strong connection
    
    def move_in_direction(self, distance_meters: float):
        """Move device in its current direction by specified distance
        Returns new (latitude, longitude)"""
        # Convert direction from degrees to radians
        direction_rad = math.radians(self.movement_direction)
        
        # Calculate displacement in meters
        # 1 degree latitude ≈ 111,000 meters
        # 1 degree longitude ≈ 111,000 * cos(latitude) meters
        lat_offset = (distance_meters / 111000.0) * math.cos(direction_rad)
        lon_offset = (distance_meters / (111000.0 * math.cos(math.radians(self.location.latitude)))) * math.sin(direction_rad)
        
        new_lat = self.location.latitude + lat_offset
        new_lon = self.location.longitude + lon_offset
        
        return new_lat, new_lon

