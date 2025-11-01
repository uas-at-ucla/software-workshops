#!/usr/bin/env python3
# Take off and land routine
# VM 1 Code
import asyncio
from mavsdk import System
from camera import Video
from mavsdk.gimbal import (GimbalMode, ControlMode)
import cv2
import matplotlib.pylab as plt
import numpy as np
from mavsdk.offboard import (OffboardError, PositionNedYaw, VelocityNedYaw)
def get_coords(img):
  '''
  Inputs: The image as an array
  Outputs: A set of x and y coordinates showing the offset from the center of the image
  '''

  height,width = img.shape[:2]
  hsv_img = cv2.cvtColor(img, cv2.COLOR_RGB2HSV)
  bilateral_filtered = cv2.bilateralFilter(hsv_img, 9, 75, 75)
  cv2.imwrite("filter_image.jpg", bilateral_filtered)

  red_mask = cv2.inRange(bilateral_filtered, (0, 120, 70), (180, 255, 255))
  final_image = cv2.bitwise_and(bilateral_filtered, bilateral_filtered, mask=red_mask)
  cv2.imwrite("final_image.jpg", final_image)

  edges = cv2.Canny(final_image, 100, 200)
  cv2.imwrite("edges.jpg", edges)

  contours, _ = cv2.findContours(edges, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
  largest_contour = max(contours, key=cv2.contourArea)
  contour_image = np.zeros_like(edges)
  cv2.drawContours(contour_image, [largest_contour], -1, (255), thickness=cv2.FILLED)
#   plt.imshow(final_image, cmap='gray')
#   plt.show()
  M = cv2.moments(largest_contour)
  if M['m00'] != 0:
      cX = int(M['m10'] / M['m00'])
      cY = int(M['m01'] / M['m00'])
      print(f"Centered location: {cX}, {cY}")
  x_dist = cX - (width // 2)
  y_dist = cY - (height // 2)
  print(f"X distance: {x_dist}")
  print(f"Y distance: {y_dist}")
  return x_dist, y_dist

def get_velocity(x_dist, y_dist, prev_x_dist, prev_y_dist):
    k_p = 0.8
    k_i = 0
    k_d = 0.3
    x_amt = k_p * x_dist + k_d*(x_dist-prev_x_dist)
    y_amt = k_p * y_dist + k_d*(y_dist-prev_y_dist)    
    return x_amt, y_amt

async def run():
    camera = Video()
    # Define drone and connect to it
    drone = System()
    await drone.connect(system_address="udp://:14540")

    # Wait for connection
    print("Waiting for drone to connect...")
    async for state in drone.core.connection_state():
        if state.is_connected:
            print("-- Connected to drone!")
            break

    # # Set takeoff altitude to 5 meters
    await drone.action.set_takeoff_altitude(3)
    # await drone.offboard.set_velocity_ned(VelocityNedYaw(0, 0, -1, 0))
    # await asyncio.sleep(1)
    # await drone.offboard.set_velocity_ned(VelocityNedYaw(0, 0, 0, 0))
    # Arm drone
    try:
        print("Arming...")
        await drone.action.arm()

    except Exception as e:
        print(f"Failed to arm: {e}")

    try:
        # Takeoff
        print("Taking off...")
        # await drone.action.takeoff()
        # await asyncio.sleep(5)
        
        await drone.offboard.set_position_ned(PositionNedYaw(0, 0, 0, 0))
        await drone.offboard.start()
        await drone.offboard.set_velocity_ned(VelocityNedYaw(0, 0, -5, 0))
        await asyncio.sleep(3)
        await drone.offboard.set_velocity_ned(VelocityNedYaw(3, 0, 0, 0))
        await asyncio.sleep(5)
        await drone.offboard.stop()
        await drone.action.land()


        
    
    except Exception as e:
        print(f"Exception: {e}")


        # Hover for some time
        # await asyncio.sleep(3)
        # await drone.gimbal.take_control(ControlMode.PRIMARY)
        # await drone.gimbal.set_mode(GimbalMode.YAW_LOCK)
        # await drone.gimbal.set_pitch_and_yaw(-90,0)
        # await asyncio.sleep(3)

        # await drone.offboard.start()

        # print("taking photo...")
        # for i in range(10):

        #     center = 500, 300
        #     dot_center = 800, 300
        #     x_error = x - 500 -400
        #     y_error = y - 300 0

        #     x_speed = kp_x * x_error -400
        #     y_speed = kp_y * y_error
        #     frame = camera.frame()
        #     print("photo taken")
        #     image_location = "image.jpg"
        #     cv2.imwrite(image_location, frame)
        #     img = cv2.imread(image_location)
        #     try:
            #     prev_x_dist, prev_y_dist = x_dist, y_dist
            # except:
            #     prev_x_dist, prev_y_dist = get_coords(img)
            # x_dist, y_dist = get_coords(img)
            # x_vel, y_vel = get_velocity(x_dist, y_dist, prev_x_dist, prev_y_dist)
            # await drone.offboard.set_velocity_ned(
            #     VelocityNedYaw(x_vel/500, y_vel/500, 0.0, 0.0)
            # )
            # await drone.offboard.start()
    #         # await asyncio.sleep(1)
    # except Exception as e:
    #     print(f"Exception: {e}")

    # Land
   

if __name__ == "__main__":
    asyncio.run(run())
