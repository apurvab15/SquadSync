import random
import math
from typing import Dict, List, Set, Optional
from datetime import datetime, timedelta
from device import Device, GPSLocation


class MeshNetwork:
    """Simulates a Bluetooth mesh network with multiple devices"""
    
    BLUETOOTH_RANGE_MIN = 10  # meters
    BLUETOOTH_RANGE_MAX = 100  # meters (beyond this is weak connection)
    WEAK_CONNECTION_RANGE = 150  # meters (beyond this, device disconnects)
    
    def __init__(self):
        self.devices: Dict[str, Device] = {}
        self.connection_graph: Dict[str, Set[str]] = {}  # Adjacency list
        self.warnings: List[Dict] = []
    
    def add_device(self, device: Device):
        """Add a device to the network"""
        self.devices[device.device_id] = device
        self.connection_graph[device.device_id] = set()
        self._update_connections()
    
    def remove_device(self, device_id: str):
        """Remove a device from the network"""
        if device_id in self.devices:
            del self.devices[device_id]
        if device_id in self.connection_graph:
            # Remove from all other devices' neighbor lists
            for other_id in self.connection_graph[device_id]:
                if other_id in self.connection_graph:
                    self.connection_graph[other_id].discard(device_id)
            del self.connection_graph[device_id]
        self._update_connections()
    
    def _calculate_connection_strength(self, device1: Device, device2: Device) -> float:
        """Calculate connection strength based on distance"""
        distance = device1.location.distance_to(device2.location)
        
        if distance > self.WEAK_CONNECTION_RANGE:
            # Beyond weak connection range, device disconnects
            return 0.0
        elif distance > self.BLUETOOTH_RANGE_MAX:
            # Beyond 100m but within weak connection range - weak connection (20-40%)
            # Linear interpolation from 100m to 150m
            weak_strength = 40.0 * (1 - (distance - self.BLUETOOTH_RANGE_MAX) / 
                                   (self.WEAK_CONNECTION_RANGE - self.BLUETOOTH_RANGE_MAX))
            return max(20.0, weak_strength)
        elif distance < self.BLUETOOTH_RANGE_MIN:
            return 100.0
        else:
            # Linear interpolation between min and max range (10m to 100m)
            # At 10m: 100%, at 100m: 40% (still connected but weaker)
            strength = 100.0 - 60.0 * ((distance - self.BLUETOOTH_RANGE_MIN) / 
                                      (self.BLUETOOTH_RANGE_MAX - self.BLUETOOTH_RANGE_MIN))
            return max(40, min(100, strength))
    
    def _update_connections(self):
        """Update all device connections based on their locations"""
        device_ids = list(self.devices.keys())
        
        # Reset connection graph
        for device_id in device_ids:
            self.connection_graph[device_id] = set()
            self.devices[device_id].neighbors = {}
        
        # Check all pairs of devices (including disconnected ones to allow reconnection)
        for i, id1 in enumerate(device_ids):
            device1 = self.devices[id1]
                
            for j, id2 in enumerate(device_ids):
                if i >= j:
                    continue
                    
                device2 = self.devices[id2]
                
                distance = device1.location.distance_to(device2.location)
                
                if distance <= self.WEAK_CONNECTION_RANGE:
                    # Devices are in range (including weak connection range)
                    strength = self._calculate_connection_strength(device1, device2)
                    
                    if strength > 0:
                        # If device was disconnected and is now in range, reconnect it
                        if not device1.is_connected and distance <= self.BLUETOOTH_RANGE_MAX:
                            device1.is_connected = True
                            device1.disconnected_at = None
                        if not device2.is_connected and distance <= self.BLUETOOTH_RANGE_MAX:
                            device2.is_connected = True
                            device2.disconnected_at = None
                        
                        self.connection_graph[id1].add(id2)
                        self.connection_graph[id2].add(id1)
                        device1.neighbors[id2] = strength
                        device2.neighbors[id1] = strength
        
        # Update device connection strength (average of all connections)
        for device_id in device_ids:
            device = self.devices[device_id]
            if device.neighbors:
                avg_strength = sum(device.neighbors.values()) / len(device.neighbors)
                device.update_connection_strength(avg_strength)
            else:
                # Device has no neighbors - check distance to closest device
                # Check all devices (including disconnected ones) for potential reconnection
                min_distance = float('inf')
                closest_device = None
                for other_id, other_device in self.devices.items():
                    if other_id != device_id:
                        distance = device.location.distance_to(other_device.location)
                        if distance < min_distance:
                            min_distance = distance
                            closest_device = other_device
                
                # If closest device is within 100m, reconnect
                if min_distance <= self.BLUETOOTH_RANGE_MAX:
                    # Device is within optimal range - reconnect if disconnected
                    if not device.is_connected:
                        device.is_connected = True
                        device.disconnected_at = None
                    # Calculate connection strength based on distance
                    strength = self._calculate_connection_strength(device, closest_device)
                    device.update_connection_strength(strength)
                elif min_distance <= self.WEAK_CONNECTION_RANGE:
                    # Device is in weak connection range (100-150m)
                    if not device.is_connected:
                        device.is_connected = True
                        device.disconnected_at = None
                    # Calculate weak connection strength
                    weak_strength = 40.0 * (1 - (min_distance - self.BLUETOOTH_RANGE_MAX) / 
                                           (self.WEAK_CONNECTION_RANGE - self.BLUETOOTH_RANGE_MAX))
                    device.update_connection_strength(max(20.0, weak_strength))
                else:
                    # Beyond weak connection range, disconnect
                    device.update_connection_strength(0)
    
    def _find_path(self, start_id: str, end_id: str, visited: Set[str] = None) -> Optional[List[str]]:
        """Find a path between two devices using BFS"""
        if visited is None:
            visited = set()
        
        if start_id == end_id:
            return [start_id]
        
        if start_id not in self.connection_graph or end_id not in self.connection_graph:
            return None
        
        # BFS to find shortest path
        queue = [(start_id, [start_id])]
        visited_set = {start_id}
        
        while queue:
            current_id, path = queue.pop(0)
            
            for neighbor_id in self.connection_graph.get(current_id, set()):
                if neighbor_id == end_id:
                    return path + [neighbor_id]
                
                if neighbor_id not in visited_set:
                    visited_set.add(neighbor_id)
                    queue.append((neighbor_id, path + [neighbor_id]))
        
        return None
    
    def can_communicate(self, device1_id: str, device2_id: str) -> bool:
        """Check if two devices can communicate (directly or via mesh)"""
        if device1_id not in self.devices or device2_id not in self.devices:
            return False
        
        device1 = self.devices[device1_id]
        device2 = self.devices[device2_id]
        
        if not device1.is_connected or not device2.is_connected:
            return False
        
        return self._find_path(device1_id, device2_id) is not None
    
    def get_all_connected_devices(self, device_id: str) -> List[str]:
        """Get all devices that can communicate with the given device"""
        if device_id not in self.devices:
            return []
        
        device = self.devices[device_id]
        if not device.is_connected:
            return []
        
        connected = []
        for other_id in self.devices.keys():
            if other_id != device_id and self.can_communicate(device_id, other_id):
                connected.append(other_id)
        
        return connected
    
    def get_network_topology(self) -> Dict:
        """Get the complete network topology"""
        topology = {
            'devices': {},
            'connections': [],
            'paths': {}
        }
        
        for device_id, device in self.devices.items():
            topology['devices'][device_id] = {
                'name': device.name,
                'location': (device.location.latitude, device.location.longitude),
                'is_connected': device.is_connected,
                'connection_strength': device.connection_strength,
                'neighbors': list(device.neighbors.keys())
            }
        
        # Get all direct connections
        for device_id, neighbors in self.connection_graph.items():
            for neighbor_id in neighbors:
                if device_id < neighbor_id:  # Avoid duplicates
                    topology['connections'].append({
                        'from': device_id,
                        'to': neighbor_id,
                        'strength': self.devices[device_id].neighbors.get(neighbor_id, 0)
                    })
        
        return topology
    
    def check_connection_health(self):
        """Check connection health and generate warnings"""
        self.warnings = []
        current_time = datetime.now()
        
        for device_id, device in self.devices.items():
            # Check for weak connections
            if device.is_connected and device.connection_strength < 30:
                self.warnings.append({
                    'type': 'weak_connection',
                    'device_id': device_id,
                    'device_name': device.name,
                    'severity': 'warning',
                    'message': f"{device.name} has weak connection ({device.connection_strength:.1f}%)",
                    'timestamp': current_time,
                    'connection_strength': device.connection_strength
                })
            
            # Check for disconnections
            if not device.is_connected:
                time_since_disconnect = current_time - device.disconnected_at if device.disconnected_at else timedelta(0)
                self.warnings.append({
                    'type': 'disconnection',
                    'device_id': device_id,
                    'device_name': device.name,
                    'severity': 'critical',
                    'message': f"{device.name} is DISCONNECTED from the network!",
                    'timestamp': device.disconnected_at or current_time,
                    'time_since_disconnect': str(time_since_disconnect),
                    'last_location': (device.location.latitude, device.location.longitude),
                    'estimated_location': device.estimate_disconnected_location()
                })
            
            # Check for stale connections (device hasn't been seen in a while)
            time_since_last_seen = current_time - device.last_seen
            if time_since_last_seen > timedelta(minutes=5) and device.is_connected:
                self.warnings.append({
                    'type': 'stale_connection',
                    'device_id': device_id,
                    'device_name': device.name,
                    'severity': 'warning',
                    'message': f"{device.name} hasn't been seen in {time_since_last_seen}",
                    'timestamp': current_time
                })
    
    def simulate_device_movement(self, device_id: str, new_lat: float, new_lon: float, steps: int = 0):
        """Simulate device movement"""
        if device_id in self.devices:
            device = self.devices[device_id]
            # update_location automatically calculates and adds steps based on distance moved
            device.update_location(new_lat, new_lon)
            # If manual steps are provided, add them as well (for testing/simulation)
            if steps > 0:
                device.add_steps(steps)
            self._update_connections()
    
    def get_warnings(self) -> List[Dict]:
        """Get all current warnings"""
        return self.warnings

