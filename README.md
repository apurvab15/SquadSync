# Bluetooth Mesh Network Monitor

A real-time simulation and monitoring system for Bluetooth mesh networks, designed for hackathon presentation.

## Features

### Core Functionality
- **Mesh Network Simulation**: 3+ devices connected in a mesh topology where devices can communicate through intermediate nodes
- **Network Awareness**: All devices are aware of all connected devices in the network
- **Connection Monitoring**: Real-time tracking of connection strength between devices
- **Weak Connection Detection**: Automatic warnings when device connections become weak (<50%)
- **Disconnection Alerts**: Critical warnings when devices disconnect from the network
- **GPS Tracking**: Location tracking for all devices
- **Step Count Integration**: Uses step count data to estimate where disconnected devices might have moved

### Visualization
- **Interactive Map**: Folium-based map showing device locations and connections
- **Real-time Status**: Live updates of device connection status
- **Warning System**: Color-coded alerts for weak connections and disconnections
- **Network Topology**: Visual representation of mesh network paths
- **Device Status Table**: Comprehensive table showing all device information

## Installation

1. Install dependencies:
```bash
pip install -r requirements.txt
```

## Usage

Run the Streamlit application:
```bash
streamlit run app.py
```

The application will open in your browser with:
- Interactive map showing device locations
- Sidebar controls for managing devices
- Real-time warnings and alerts
- Device status table
- Network topology visualization

## Device Management

### Adding Devices
- Use the sidebar "Add Device" section to create new devices
- Specify device name and GPS coordinates

### Moving Devices
- Use "Move Device" to manually relocate a device
- Add step count to simulate movement
- Use "Random Movement" for automated testing

### Simulating Disconnections
- Use "Simulate Disconnection" to test the warning system
- Disconnected devices will show estimated locations based on step count

## Network Characteristics

- **Bluetooth Range**: 10-100 meters (optimal connection)
- **Weak Connection Range**: 100-150 meters (devices remain connected but with weak signal)
- **Disconnection**: Beyond 150 meters, devices disconnect
- **Connection Strength**: Calculated based on distance between devices
- **Mesh Routing**: Automatic path finding between devices using BFS algorithm
- **Health Monitoring**: Continuous monitoring of connection health

## Technical Details

### Mesh Network Algorithm
- Uses Breadth-First Search (BFS) to find communication paths
- Devices can communicate directly or through intermediate nodes
- Connection strength calculated using Haversine formula for distance

### GPS and Step Tracking
- Disconnected devices use step count to estimate new location
- Average step length: 0.7 meters
- Estimated location shown on map with dashed line

### Connection Strength Levels
- **Green (>70%)**: Strong connection
- **Yellow (30-70%)**: Moderate connection
- **Orange (<30%)**: Weak connection
- **Red (0%)**: Disconnected

## Project Structure

```
.
├── app.py              # Streamlit application
├── mesh_network.py     # Mesh network simulation logic
├── device.py           # Device class with GPS and step tracking
├── requirements.txt    # Python dependencies
└── README.md          # This file
```

## Hackathon Presentation Tips

1. **Start with Auto-update enabled** to show real-time monitoring
2. **Demonstrate mesh connectivity** by showing how Device A can reach Device C via Device B
3. **Simulate a disconnection** to show the warning system and GPS tracking
4. **Show step count estimation** by moving a disconnected device
5. **Highlight the network topology** visualization to show mesh paths

## Future Enhancements

- Add more realistic Bluetooth signal propagation
- Implement device battery level tracking
- Add data packet routing simulation
- Include network performance metrics
- Add export functionality for network logs

