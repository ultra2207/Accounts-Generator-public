import pyautogui
import cv2
import numpy as np
import pygetwindow as gw
import time
import subprocess
import re
import csv
from tqdm import tqdm
import sys
import ctypes

# Check for administrative privileges
def is_admin():
    try:
        return ctypes.windll.shell32.IsUserAnAdmin()
    except:
        return False

if not is_admin():
    print("This script requires administrative privileges. Please run as an administrator.")
    sys.exit(1)

# Global counter for server attempts
current_server = 0 

# Placeholder functions
def success_action():
    global current_server
    # Check Mullvad status to confirm the connection
    result = subprocess.run(['mullvad', 'status'], capture_output=True, text=True)
    output = result.stdout
    
    # Extract the location string
    pattern = re.compile(r'\S*wg\S*|\S*ovpn\S*')
    location_string = pattern.findall(output)[0]  # Assuming there's always a match

    # Save the working server to CSV
    with open('working_servers.csv', 'a', newline='') as csvfile:
        writer = csv.writer(csvfile)
        writer.writerow([location_string])
    print(f"Connected to: {location_string}")

    current_server += 1
    if current_server >= len(location_strings):
        print("All servers attempted. Exiting.")
        return False
    
    # Set the next relay location
    next_server = location_strings[current_server]
    subprocess.run(['mullvad', 'relay', 'set', 'location', next_server])
    subprocess.run(['mullvad', 'connect'])
    time.sleep(6)
    print(f"Trying to connect to: {next_server}")
    return True

def failure_action():
    global current_server
    # Move to the next server
    current_server += 1
    if current_server >= len(location_strings):
        print("All servers attempted. Exiting.")
        return False
    
    # Set the next relay location
    next_server = location_strings[current_server]
    subprocess.run(['mullvad', 'relay', 'set', 'location', next_server])
    subprocess.run(['mullvad', 'connect'])
    time.sleep(6)
    print(f"Trying to connect to: {next_server}")
    return True

# Minimize VSCode windows
def minimize_vscode():
    vscode_windows = [w for w in gw.getWindowsWithTitle('Visual Studio Code')]
    for window in vscode_windows:
        window.minimize()

# Function to convert hex to BGR
def hex_to_bgr(hex_color):
    hex_color = hex_color.lstrip('#')
    return tuple(int(hex_color[i:i+2], 16) for i in (4, 2, 0))

# Define the colors to check (in BGR format)
stop_colors_bgr = [hex_to_bgr('7480FF'), hex_to_bgr('646EE4')]
success_color_bgr = hex_to_bgr('00A96E')

# Define the area to capture for stop colors
top_left_x = 1727
top_left_y = 355
width = 388
height = 76

# Define the area to capture for the success color
rect_x = 1289
rect_y = 631
rect_width = 1241
rect_height = 729

# Minimize VSCode
minimize_vscode()

# Give some time for the windows to minimize
time.sleep(2)

# Get the relay list output and extract location strings
def get_mullvad_relay_list():
    result = subprocess.run(['mullvad', 'relay', 'list'], capture_output=True, text=True)
    return result.stdout

def extract_location_strings(output):
    pattern = re.compile(r'\S*wg\S*|\S*ovpn\S*')
    location_strings = pattern.findall(output)
    return location_strings

relay_list_output = get_mullvad_relay_list()
location_strings = extract_location_strings(relay_list_output)

# Initialize progress bar
pbar = tqdm(total=len(location_strings))

print('Connecting to:', location_strings[current_server])
subprocess.run(['mullvad', 'relay', 'set', 'location', location_strings[current_server]])
subprocess.run(['mullvad', 'connect'])
time.sleep(6)

# Define click function with debugging
def click_at(x, y):
    print(f"Clicking at ({x}, {y})")
    pyautogui.moveTo(x, y)
    time.sleep(0.5)  # Small delay before the click
    pyautogui.click()

center_x = top_left_x + width // 2
center_y = top_left_y + height // 2

click_at(center_x, center_y)

time.sleep(3)
while True:
    # Capture the screenshot of the specified area
    screenshot = pyautogui.screenshot(region=(top_left_x, top_left_y, width, height))

    # Convert the screenshot to a numpy array
    screenshot_np = np.array(screenshot)

    # Convert the color format from RGB to BGR
    screenshot_bgr = cv2.cvtColor(screenshot_np, cv2.COLOR_RGB2BGR)

    # Check for stop colors
    stop_detected = False
    for stop_color in stop_colors_bgr:
        mask = cv2.inRange(screenshot_bgr, np.array(stop_color), np.array(stop_color))
        if cv2.countNonZero(mask) > 0:
            print(f"Detected stop color {stop_color} in the specified area.")
            stop_detected = True
            break

    if stop_detected:
        # Capture the screenshot of the larger rectangle area
        large_screenshot = pyautogui.screenshot(region=(rect_x, rect_y, rect_width, rect_height))
        
        # Convert the screenshot to a numpy array
        large_screenshot_np = np.array(large_screenshot)

        # Convert the color format from RGB to BGR
        large_screenshot_bgr = cv2.cvtColor(large_screenshot_np, cv2.COLOR_RGB2BGR)

        # Check for the success color in the larger rectangle area
        success_mask = cv2.inRange(large_screenshot_bgr, np.array(success_color_bgr), np.array(success_color_bgr))
        if cv2.countNonZero(success_mask) > 0:
            a = success_action()
            if not a:
                sys.exit(0)
        else:
            a = failure_action()
            if not a:
                sys.exit(0)
        
        pbar.update(1)

        center_x = top_left_x + width // 2
        center_y = top_left_y + height // 2
        
        click_at(center_x, center_y)

        time.sleep(3)

    # Sleep for a short period to avoid excessive CPU usage
    time.sleep(1)
