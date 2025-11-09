# Flight control via DroneKit
# Provides: connect_vehicle(), arm_and_takeoff(), rc_channel_value(), safe_land()

import time
from dronekit import connect, VehicleMode
from .config import DRONE_CONNECTION, DEFAULT_TAKEOFF_ALT

_vehicle = None

def connect_vehicle(connection_str: str = None):
    global _vehicle
    if connection_str is None:
        connection_str = DRONE_CONNECTION
    print(f"[flight] Connecting to vehicle at {connection_str} ...")
    _vehicle = connect(connection_str, wait_ready=True, baud=57600)
    return _vehicle

def vehicle():
    assert _vehicle is not None, "Vehicle not connected. Call connect_vehicle() first."
    return _vehicle

def arm_and_takeoff(target_alt=DEFAULT_TAKEOFF_ALT):
    v = vehicle()
    print("[flight] Arming motors...")
    v.mode = VehicleMode("GUIDED")
    v.armed = True
    while not v.armed:
        print("[flight] Waiting for arming...")
        time.sleep(1)

    print(f"[flight] Taking off to {target_alt} m")
    v.simple_takeoff(target_alt)
    while True:
        alt = v.location.global_relative_frame.alt or 0.0
        print(f"[flight] Altitude: {alt:.2f}")
        if alt >= target_alt * 0.95:
            print("[flight] Reached target altitude")
            break
        time.sleep(1)

def rc_channel_value(ch: int) -> int:
    v = vehicle()
    try:
        return int(v.channels.get(str(ch), 0) or 0)
    except Exception:
        return 0

def safe_land():
    v = vehicle()
    print("[flight] Landing...")
    v.mode = VehicleMode("LAND")
    # Give it a moment to land
    for _ in range(10):
        time.sleep(1)
    print("[flight] Land command sent.")
