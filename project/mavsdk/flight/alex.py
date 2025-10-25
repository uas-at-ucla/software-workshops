import asyncio
import os
from mavsdk import System
from mavsdk.offboard import (OffboardError, PositionNedYaw, VelocityNedYaw)
from mavsdk.gimbal import (GimbalMode, ControlMode)
from camera import Video
from color import get_blue_coords, get_red_coords
from pid import PID
import cv2
import requests
import time as time
import numpy as np
import os
from datetime import datetime

async def run():
    drone = System()
    camera = Video()
    pid = PID(1, 0.01, 0.05, np.array([0, 0]))
    offset = {}
    position = {"x": 0.0, "y": 0.0}
    await drone.connect(system_address="udp://:14540")
    print("Waiting for drone to connect...")
    async for state in drone.core.connection_state():
        if state.is_connected:
            print(f"-- Connected to drone!")
            break

    altitude = 1.5
    print(f"Setting takeoff altitude to {altitude} m")

    print("Arming drone...")
    await drone.action.arm()

    print("Starting offboard mode...")
    # Step 1: Send an initial neutral position (required by PX4)
    await drone.offboard.set_position_ned(PositionNedYaw(0.0, 0.0, 0.0, 0.0))

    # Step 2: Start offboard mode
    await drone.offboard.start()

    print("Taking off to 2 meters...")
    # Step 3: Command the drone to move up to 2 m (negative Z = up)
    await drone.offboard.set_position_ned(PositionNedYaw(0.0, 0.0, -10.0, 0.0))

    # Step 4: Wait a few seconds for it to reach altitude
    await asyncio.sleep(5)


    '''print("Pointing camera gimbal straight down")
    await drone.gimbal.take_control(ControlMode.PRIMARY)
    await drone.gimbal.set_mode(GimbalMode.YAW_LOCK)
    await drone.gimbal.set_pitch_and_yaw(-90,0)
    await asyncio.sleep(5)'''

    do_continue = True
    first_pic = True
    last_time = time.time() 
    while(do_continue):
        current_time = time.time()
        elapsed_time = current_time - last_time + 1e-6
        do_continue = await take_photo_and_move(drone, camera, -1 * altitude, position, first_pic, pid, elapsed_time)
        first_pic = False
        last_time = current_time

    await drone.offboard.stop()
    await drone.action.land()

'''async def take_photo_and_move(drone, camera, altitude, position, first_pic, pid_controller, elapsed_time):
    try:
        print("Taking photo...")
        frame = camera.frame()
        image_location = '../images/image.jpg'
        cv2.imwrite(image_location, frame)
        print("Sending photo to vision...")
        x_offset, y_offset = get_red_coords(frame)
        pixel_m_conversion = 100
        target = np.array([-x_offset / pixel_m_conversion, y_offset / pixel_m_conversion])
        print(target)
        if first_pic:
            #pid_controller.reset(target)
            pid_controller.reset(np.array([0, 0]))
            print("Set target")
        output = pid_controller.update(target, elapsed_time)
        vx_east, vy_north = float(output[0]), float(output[1])
        pos_setpoint = PositionNedYaw(0.0, 0.0, altitude, 0.0)
        vel_setpoint = VelocityNedYaw(vy_north, vx_east, 0.0, 0.0 )
        print(pos_setpoint)
        print(vel_setpoint)
        await drone.offboard.set_position_velocity_ned(pos_setpoint, vel_setpoint)
        await asyncio.sleep(5)
        return (abs(x_offset) >= 10 or abs(y_offset) >= 10)


    except Exception as error:
        print(f"{error}")
        print("Didn't work")
        return None'''

async def take_photo_and_move(drone, camera, altitude, position, first_pic, pid_controller, elapsed_time):
    try:
        # 1) Snapshot and detect offsets (pixels)
        frame = camera.frame()
        cv2.imwrite('../images/image.jpg', frame)
        x_px, y_px = get_blue_coords(frame)  # swap from blue to red

        # 2) Convert pixels -> meters (simple scale)
        px_to_m = 1.0 / 150.0
        meas_m = np.array([x_px * px_to_m, y_px * px_to_m], dtype=float)
        print(f"X and Y offset (pixels): {meas_m}")

        # 3) PID target is the image center (0,0). Reset once.
        if first_pic:
            pid_controller.reset(np.array([0.0, 0.0], dtype=float))
            # (If your PID stores target internally, ensure it is [0,0].)
        
        # 4) Update PID with the **measurement**, not the target.
        #    PID should compute: error = target([0,0]) - measurement([x_m,y_m])
        #    Integrate/derivative inside the class; guard dt with epsilon there or here.
        dt = float(elapsed_time) + 1e-6
        pid_out = pid_controller.update(meas_m, dt)  # shape (2,)

        # 5) Map image axes to NED velocities:
        #    x (right) -> +East; y (down) -> -North
        v_north  = float(+pid_out[1])
        v_east = float(-pid_out[0])

        # Optional: saturate to safe speeds
        vmax = 0.5  # m/s
        v_north = max(-vmax, min(vmax, v_north))
        v_east  = max(-vmax, min(vmax, v_east))

        vel_sp = VelocityNedYaw(v_north, v_east, 0.0, 0.0)  # v_down=0 keeps altitude
        print(vel_sp)

        # Stream at ~10 Hz for ~1s between images
        stream_dt = 0.1
        for _ in range(int(1.0/stream_dt)):
            await drone.offboard.set_velocity_ned(vel_sp)
            await asyncio.sleep(stream_dt)

        # keep looping while we're still far from center (≥10 px)
        return (abs(x_px) >= 10 or abs(y_px) >= 10)

    except Exception as e:
        print("take_photo_and_move error:", e)
        return None

if __name__ == "__main__":
    asyncio.run(run())