import streamlit as st
import folium
from streamlit_folium import st_folium
import pandas as pd
from datetime import datetime, timedelta
import random
import time
from mesh_network import MeshNetwork
from device import Device, GPSLocation

# Page configuration
st.set_page_config(
    page_title="SquadSync",
    page_icon="📡",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Initialize session state
if 'network' not in st.session_state:
    st.session_state.network = MeshNetwork()
    # Initialize with some default devices
    # Place devices closer together (within 50-80m range) to ensure initial connectivity
    # 0.0005 degrees ≈ 55 meters, 0.0008 degrees ≈ 88 meters
    # Base location: Idyllwild-Pine Cove area (33°44′40″ N, 116°43′33″ W)
    base_lat, base_lon = 33.7444, -116.7258  # Idyllwild-Pine Cove, California
    
    devices_data = [
        {"id": "DEV001", "name": "Device Alpha", "lat": base_lat, "lon": base_lon, "direction": 45.0, "speed": 0.0},
        {"id": "DEV002", "name": "Device Beta", "lat": base_lat + 0.0005, "lon": base_lon + 0.0005, "direction": 45.0, "speed": 2.0},  # Slow
        {"id": "DEV003", "name": "Device Gamma", "lat": base_lat + 0.0008, "lon": base_lon + 0.0008, "direction": 45.0, "speed": 5.0},  # Fast
        {"id": "DEV004", "name": "Device Delta", "lat": base_lat - 0.0005, "lon": base_lon - 0.0005, "direction": 0.0, "speed": 0.0},
    ]
    
    for dev_data in devices_data:
        device = Device(
            device_id=dev_data["id"],
            name=dev_data["name"],
            location=GPSLocation(dev_data["lat"], dev_data["lon"]),
            movement_direction=dev_data.get("direction", 0.0),
            movement_speed=dev_data.get("speed", 0.0)
        )
        st.session_state.network.add_device(device)
    
    st.session_state.network._update_connections()
    st.session_state.network.check_connection_health()

if 'auto_update' not in st.session_state:
    st.session_state.auto_update = False

# Custom CSS for better styling
st.markdown("""
    <style>
    .stApp {
        padding-top: 0.25rem;
    }
    .main-header {
        font-size: 2.5rem;
        font-weight: bold;
        color: #1f77b4;
        text-align: center;
        margin-top: 0;
        margin-bottom: 1rem;
        padding-top: 0;
    }
    /* Prevent layout shifts during refresh */
    [data-testid="stVerticalBlock"] > [data-testid="element-container"]:has(iframe) {
        min-height: 400px;
    }
    .warning-box {
        padding: 1rem;
        border-radius: 0.5rem;
        margin: 0.5rem 0;
    }
    .critical-warning {
        background-color: #ffebee;
        border-left: 5px solid #f44336;
    }
    .weak-warning {
        background-color: #fff3e0;
        border-left: 5px solid #ff9800;
    }
    .info-box {
        background-color: #e3f2fd;
        border-left: 5px solid #2196f3;
        padding: 1rem;
        border-radius: 0.5rem;
        margin: 0.5rem 0;
    }
    .metric-card {
        background-color: #f5f5f5;
        padding: 1rem;
        border-radius: 0.5rem;
        text-align: center;
    }
    </style>
""", unsafe_allow_html=True)

# Header
st.markdown('<h1 class="main-header">📡 SquadSync</h1>', unsafe_allow_html=True)

# Sidebar controls
with st.sidebar:
    st.header("🔧 Network Controls")
    
    # Auto-update toggle
    auto_update = st.checkbox("🔄 Auto-update (15s)", value=st.session_state.auto_update)
    st.session_state.auto_update = auto_update
    
    if st.button("🔄 Manual Refresh"):
        st.session_state.network._update_connections()
        st.session_state.network.check_connection_health()
        st.rerun()
    
    st.divider()
    
    # Device management
    st.subheader("Device Management")
    
    with st.expander("➕ Add Device"):
        new_name = st.text_input("Device Name", value="New Device")
        new_lat = st.number_input("Latitude", value=33.7444, format="%.6f")
        new_lon = st.number_input("Longitude", value=-116.7258, format="%.6f")
        if st.button("Add Device"):
            new_id = f"DEV{len(st.session_state.network.devices) + 1:03d}"
            device = Device(
                device_id=new_id,
                name=new_name,
                location=GPSLocation(new_lat, new_lon)
            )
            st.session_state.network.add_device(device)
            st.rerun()
    
    with st.expander("📍 Move Device"):
        device_options = list(st.session_state.network.devices.keys())
        selected_device = st.selectbox("Select Device", device_options)
        if selected_device:
            device = st.session_state.network.devices[selected_device]
            new_lat = st.number_input("New Latitude", value=device.location.latitude, format="%.6f", key="move_lat")
            new_lon = st.number_input("New Longitude", value=device.location.longitude, format="%.6f", key="move_lon")
            steps = st.number_input("Steps taken", value=0, min_value=0, key="steps")
            if st.button("Move Device"):
                st.session_state.network.simulate_device_movement(selected_device, new_lat, new_lon, int(steps))
                st.rerun()
    
    with st.expander("🎲 Random Movement"):
        if st.button("Move Random Device"):
            if st.session_state.network.devices:
                device_id = random.choice(list(st.session_state.network.devices.keys()))
                device = st.session_state.network.devices[device_id]
                # Move randomly within a small radius
                new_lat = device.location.latitude + random.uniform(-0.002, 0.002)
                new_lon = device.location.longitude + random.uniform(-0.002, 0.002)
                steps = random.randint(0, 100)
                st.session_state.network.simulate_device_movement(device_id, new_lat, new_lon, steps)
                st.rerun()
    
    with st.expander("⚠️ Simulate Disconnection"):
        disconnect_device = st.selectbox("Device to disconnect", device_options, key="disconnect")
        if st.button("Disconnect Device"):
            if disconnect_device in st.session_state.network.devices:
                device = st.session_state.network.devices[disconnect_device]
                device.update_connection_strength(0)
                st.rerun()
    
    st.divider()
    
    # Network statistics
    st.subheader("📊 Network Stats")
    total_devices = len(st.session_state.network.devices)
    connected_devices = sum(1 for d in st.session_state.network.devices.values() if d.is_connected)
    st.metric("Total Devices", total_devices)
    st.metric("Connected Devices", connected_devices)
    st.metric("Disconnected Devices", total_devices - connected_devices)

# Main content area
col1, col2 = st.columns([2, 1])

with col1:
    st.subheader("🗺️ Network Map")
    
    # Create placeholder for map to prevent layout shifts
    map_placeholder = st.empty()
    
    # Create map centered on average device location
    if st.session_state.network.devices:
        devices = list(st.session_state.network.devices.values())
        avg_lat = sum(d.location.latitude for d in devices) / len(devices)
        avg_lon = sum(d.location.longitude for d in devices) / len(devices)
        
        m = folium.Map(location=[avg_lat, avg_lon], zoom_start=14)
        
        # Add device markers
        for device in devices:
            color = device.get_status_color()
            icon = "exclamation-triangle" if not device.is_connected else "circle"
            
            popup_html = f"""
            <div style="font-family: Arial; width: 200px;">
                <h3>{device.name}</h3>
                <p><b>ID:</b> {device.device_id}</p>
                <p><b>Status:</b> {'🟢 Connected' if device.is_connected else '🔴 Disconnected'}</p>
                <p><b>Connection:</b> {device.connection_strength:.1f}%</p>
                <p><b>Steps:</b> {device.step_count}</p>
                <p><b>Last Seen:</b> {device.last_seen.strftime('%H:%M:%S')}</p>
            </div>
            """
            
            folium.Marker(
                [device.location.latitude, device.location.longitude],
                popup=folium.Popup(popup_html, max_width=250, height=60),
                tooltip=device.name,
                icon=folium.Icon(color='red' if not device.is_connected else 'green', icon=icon)
            ).add_to(m)
            
            # Add estimated location for disconnected devices
            if not device.is_connected and device.estimated_location:
                folium.Marker(
                    [device.estimated_location.latitude, device.estimated_location.longitude],
                    popup=f"Estimated location for {device.name}",
                    tooltip=f"Estimated: {device.name}",
                    icon=folium.Icon(color='orange', icon='location-arrow', prefix='fa')
                ).add_to(m)
                
                # Draw line from last known to estimated
                folium.PolyLine(
                    [[device.location.latitude, device.location.longitude],
                     [device.estimated_location.latitude, device.estimated_location.longitude]],
                    color='orange',
                    weight=2,
                    dashArray='5, 5',
                    popup=f"Estimated path for {device.name}"
                ).add_to(m)
        
        # Draw connections between devices
        topology = st.session_state.network.get_network_topology()
        for connection in topology['connections']:
            device1 = st.session_state.network.devices[connection['from']]
            device2 = st.session_state.network.devices[connection['to']]
            
            if device1.is_connected and device2.is_connected:
                strength = connection['strength']
                color = 'green' if strength > 70 else 'orange' if strength > 30 else 'red'
                weight = 3 if strength > 70 else 2 if strength > 30 else 1
                
                folium.PolyLine(
                    [[device1.location.latitude, device1.location.longitude],
                     [device2.location.latitude, device2.location.longitude]],
                    color=color,
                    weight=weight,
                    popup=f"Connection: {strength:.1f}%"
                ).add_to(m)
        
        # Display map in placeholder to prevent layout shifts
        with map_placeholder.container():
            map_data = st_folium(m, width=700, height=400, key="network_map")
    
    else:
        with map_placeholder.container():
            st.info("No devices in the network. Add devices using the sidebar controls.")

with col2:
    st.subheader("⚠️ Warnings & Alerts")
    
    warnings = st.session_state.network.get_warnings()
    
    if warnings:
        for warning in warnings:
            if warning['severity'] == 'critical':
                st.markdown(f"""
                <div class="warning-box critical-warning">
                    <h4>🔴 {warning['type'].upper()}</h4>
                    <p><b>{warning['device_name']}</b></p>
                    <p>{warning['message']}</p>
                    <p><small>Time: {warning['timestamp'].strftime('%H:%M:%S')}</small></p>
                </div>
                """, unsafe_allow_html=True)
            else:
                st.markdown(f"""
                <div class="warning-box weak-warning">
                    <h4>🟠 {warning['type'].upper()}</h4>
                    <p><b>{warning['device_name']}</b></p>
                    <p>{warning['message']}</p>
                </div>
                """, unsafe_allow_html=True)
    else:
        st.success("✅ No warnings - All devices healthy!")

# Device status table
st.subheader("📋 Device Status")
if st.session_state.network.devices:
    device_data = []
    for device in st.session_state.network.devices.values():
        device_data.append({
            'Device ID': device.device_id,
            'Name': device.name,
            'Status': '🟢 Connected' if device.is_connected else '🔴 Disconnected',
            'Connection %': f"{device.connection_strength:.1f}%",
            'Steps': device.step_count,
            'Latitude': f"{device.location.latitude:.6f}",
            'Longitude': f"{device.location.longitude:.6f}",
            'Last Seen': device.last_seen.strftime('%H:%M:%S'),
            'Neighbors': len(device.neighbors)
        })
    
    df = pd.DataFrame(device_data)
    st.dataframe(df, width='stretch', hide_index=True)
else:
    st.info("No devices in the network.")

# Network topology visualization
st.subheader("🔗 Network Topology")
topology_placeholder = st.empty()

with topology_placeholder.container():
    topology = st.session_state.network.get_network_topology()
    
    if topology['connections']:
        st.write("**Direct Connections:**")
        for conn in topology['connections']:
            device1 = st.session_state.network.devices[conn['from']]
            device2 = st.session_state.network.devices[conn['to']]
            strength = conn['strength']
            status_icon = "🟢" if strength > 70 else "🟠" if strength > 30 else "🔴"
            st.write(f"{status_icon} **{device1.name}** ↔ **{device2.name}** ({strength:.1f}%)")
        
        # Show mesh paths
        st.write("**Mesh Communication Paths:**")
        device_ids = list(st.session_state.network.devices.keys())
        for i, id1 in enumerate(device_ids):
            for id2 in device_ids[i+1:]:
                path = st.session_state.network._find_path(id1, id2)
                if path and len(path) > 2:  # Only show multi-hop paths
                    device1 = st.session_state.network.devices[id1]
                    device2 = st.session_state.network.devices[id2]
                    path_names = " → ".join([st.session_state.network.devices[p].name for p in path])
                    st.write(f"**{device1.name}** → {path_names} → **{device2.name}**")
    else:
        st.info("No connections in the network. Devices may be out of range.")

# Auto-refresh logic
if st.session_state.auto_update:
    placeholder = st.empty()
    with placeholder.container():
        st.info("🔄 Auto-refreshing every 30 seconds...")
    
    # Move devices automatically if they have movement speed > 0
    for device_id, device in st.session_state.network.devices.items():
        if device.movement_speed > 0:
            # Move device in its direction
            new_lat, new_lon = device.move_in_direction(device.movement_speed)
            st.session_state.network.simulate_device_movement(device_id, new_lat, new_lon, steps=0)
    
    
    time.sleep(15)
    st.session_state.network._update_connections()
    st.session_state.network.check_connection_health()
    placeholder.empty()
    st.rerun()

