import cv2
import numpy as np
import os
from datetime import datetime

def get_red_coords(img):
    os.makedirs("imgs", exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    blurred = cv2.GaussianBlur(img, (9, 9), 0)
    hsv = cv2.cvtColor(blurred, cv2.COLOR_BGR2HSV)

    lower_red1 = (0, 70, 0)
    upper_red1 = (5, 255, 255)

    lower_red2 = (165, 70, 0)
    upper_red2 = (180, 255, 255)

    # Create two masks for the red color in both ranges
    red_mask1 = cv2.inRange(hsv, lower_red1, upper_red1)
    red_mask2 = cv2.inRange(hsv, lower_red2, upper_red2)

    # Combine the two masks using bitwise OR
    red_mask = cv2.bitwise_or(red_mask1, red_mask2)
    cv2.imwrite(f"imgs/red_mask_{timestamp}.jpg", red_mask)

    contours, _ = cv2.findContours(red_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    if not contours:
        return 0, 0
    largest_contour = max(contours, key=cv2.contourArea)

    largest_mask = np.zeros_like(red_mask)
    cv2.drawContours(largest_mask, [largest_contour], -1, (255), thickness=cv2.FILLED)
    cv2.imwrite(f"imgs/largest_red_contour_{timestamp}.jpg", largest_mask)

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

def get_blue_coords(img):
    os.makedirs("imgs", exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    blurred = cv2.GaussianBlur(img, (9, 9), 0)
    hsv = cv2.cvtColor(blurred, cv2.COLOR_BGR2HSV)

    lower_blue = (100, 70, 0)
    upper_blue = (120, 255, 255)

    blue_mask = cv2.inRange(hsv, lower_blue, upper_blue)
    cv2.imwrite(f"imgs/blue_mask_{timestamp}.jpg", blue_mask)

    contours, _ = cv2.findContours(blue_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    if not contours:
        return 0, 0
    largest_contour = max(contours, key=cv2.contourArea)

    largest_mask = np.zeros_like(blue_mask)
    cv2.drawContours(largest_mask, [largest_contour], -1, (255), thickness=cv2.FILLED)
    cv2.imwrite(f"imgs/largest_blue_contour_{timestamp}.jpg", largest_mask)

    M = cv2.moments(largest_contour)
    if M['m00'] != 0:
        cX = int(M['m10'] / M['m00'])
        cY = int(M['m01'] / M['m00'])
        x_dim = np.shape(blue_mask)[1]
        y_dim = np.shape(blue_mask)[0]
        x_dist = cX - x_dim/2
        y_dist = cY - y_dim/2
    else:
        x_dist, y_dist = 0, 0
    return x_dist, y_dist