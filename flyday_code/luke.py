#!/usr/bin/env python3
# Lukes code
import asyncio
import os
import cv2 
import numpy as np
from mavsdk import System
from camera import Video
from mavsdk.gimbal import (GimbalMode, ControlMode)
from mavsdk.offboard import (OffboardError, PositionNedYaw, VelocityNedYaw)

# This is a function which takes image as input and outputs the x and y coordinates of the red circle from the center of the image
def get_coords(img):
  #blurred = cv2.GaussianBlur(img, (9, 9), 0)
  hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)

  lower_red1 = (0, 70, 0)
  upper_red1 = (5, 255, 255)

  lower_red2 = (165, 70, 0)
  upper_red2 = (180, 255, 255)

  # Create two masks for the red color in both ranges
  red_mask1 = cv2.inRange(hsv, lower_red1, upper_red1)
  red_mask2 = cv2.inRange(hsv, lower_red2, upper_red2)

  # Combine the two masks using bitwise OR
  red_mask = cv2.bitwise_or(red_mask1, red_mask2)

  contours, _ = cv2.findContours(red_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
  largest_contour = max(contours, key=cv2.contourArea)

  M = cv2.moments(largest_contour)
  if M['m00'] != 0:
      cX = int(M['m10'] / M['m00'])
      cY = int(M['m01'] / M['m00'])
      x_dim = np.shape(red_mask)[1]
      y_dim = np.shape(red_mask)[0]
      x_dist = cX - x_dim/2
      y_dist = cY - y_dim/2
  else:
      x_dist, y_dist = 0, 0
  return x_dist, y_dist

async def point_gimbal_down(drone):
    print("Pointing camera gimbal straight down")
    await drone.gimbal.take_control(ControlMode.PRIMARY)
    await drone.gimbal.set_mode(GimbalMode.YAW_LOCK)
    await drone.gimbal.set_pitch_and_yaw(-90,0)
    await asyncio.sleep(5)

def get_velocity(x_dist, y_dist, prev_x_dist, prev_y_dist):
    k_p = 0.8
    k_i = 0
    #k_d = 0.3
    x_amt = k_p * x_dist  #k_d*(x_dist-prev_x_dist)
    y_amt = k_p * y_dist  #k_d*(y_dist-prev_y_dist)    
    return x_amt, y_amt

async def run():
    # Define drone and connect to it
    drone = System()
    camera = Video()
    await drone.connect(system_address="udp://:14540")

    # Wait for connection
    print("Waiting for drone to connect...")
    async for state in drone.core.connection_state():
        if state.is_connected:
            print("-- Connected to drone!")
            break

    await drone.action.arm()

    print("Starting offboard mode...")
    # Step 1: Send an initial neutral position (required by PX4)
    await drone.offboard.set_position_ned(PositionNedYaw(0.0, 0.0, 0.0, 0.0))

    # Step 2: Start offboard mode
    await drone.offboard.start()

    print("Taking off to 2 meters...")
    # Step 3: Command the drone to move up to 2 m (negative Z = up)
    await drone.offboard.set_position_ned(PositionNedYaw(0.0, 0.0, -1.5, 0.0))

    # Step 4: Wait a few seconds for it to reach altitude
    await asyncio.sleep(5)


    '''print("Pointing camera gimbal straight down")
    await drone.gimbal.take_control(ControlMode.PRIMARY)
    await drone.gimbal.set_mode(GimbalMode.YAW_LOCK)
    await drone.gimbal.set_pitch_and_yaw(-90,0)
    await asyncio.sleep(5)'''






    await point_gimbal_down(drone)
    await asyncio.sleep(1)
    img = camera.frame()
    x_dist, y_dist = get_coords(img)

    await asyncio.sleep(1)
    for i in range(20):
        prev_x_dist, prev_y_dist = x_dist, y_dist
        img = camera.frame()
        x_dist, y_dist = get_coords(img)
        print(f"X: {x_dist}, Y: {y_dist}")
        xVel, yVel = get_velocity(x_dist, y_dist, prev_x_dist, prev_y_dist)
        print(f"X Vel: {xVel}, Y Vel: {yVel}")

        #await drone.offboard.set_velocity_ned(VelocityNedYaw(xVel/500, yVel/500, 0.0, 0.0))
        vel_sp = VelocityNedYaw(-yVel/200, xVel/200, 0.0, 0.0)  # v_down=0 keeps altitude
        print(vel_sp)

        # Stream at ~10 Hz for ~1s between images
        stream_dt = 0.1
        for _ in range(int(1.0/stream_dt)):
            await drone.offboard.set_velocity_ned(vel_sp)
            await asyncio.sleep(stream_dt)
        await asyncio.sleep(1)



    """
    Rest of routine is up to you.
    """
    await drone.action.land()

if __name__ == "__main__":
    asyncio.run(run())

