from my_roboclaw import Roboclaw
import struct
import time
import numpy as np
from collections import deque
import csv
import ast

csv_file = "animations/policy_log-11-15-26-1.csv"
output_csv = "animations/motorTrackingTest.csv"

# Initialize serial communication
rc_shoulders = Roboclaw("/dev/roboclaw_shoulders",115200)#/dev/roboclaw_shoulders
rc_shoulders.Open()
rc_elbows = Roboclaw("/dev/roboclaw_elbows",115200)#/dev/roboclaw_elbows
rc_elbows.Open()
rc_wheels = Roboclaw("/dev/roboclaw_wheels",115200)#/dev/roboclaw_wheels
rc_wheels.Open()
address = 0x80

SHOULDER_ENCODER_PPR = 5281.1
ELBOW_ENCODER_PPR = 2*5281.1
WHEEL_ENCODER_PPR = 5281.1

left_shoulder_index = 0
right_shoulder_index = 1
left_elbow_index = 2
right_elbow_index = 3
left_wheel_index = 4
right_wheel_index = 5

POSITION_TARGET_THRESHOLD = 10

motor_limits = [[-367,1174],[-367,1174],[1320,3814],[1320,3814],[-400000,400000],[587, 3814]] # elbow physically limited at [587,3814] but [1320,3814] prevents overextension
motor_default_offset = [np.deg2rad(-10),np.deg2rad(-10),np.deg2rad(50),np.deg2rad(-50)]


motor_positions = [0.0,0.0]#left, right
motor_speeds = [0.0,0.0]
motor_ispeeds = [deque(maxlen=3) for _ in range(2)]#stores 3 speed readings for 2 motors

def read_motor_speeds():
    w_right, w_left = rc_wheels.ReadISpeedM1M2(address)[1:]

    motor_ispeeds[0].append(w_left)
    motor_ispeeds[1].append(w_right)

    averages = [round(sum(buf) / len(buf)) for buf in motor_ispeeds]
    return averages

def enc2rad(encoder,joint):
    if joint == left_shoulder_index:
        return -2 * np.pi * float(encoder)/SHOULDER_ENCODER_PPR
    elif joint == right_shoulder_index:
        return -2 * np.pi * float(encoder)/SHOULDER_ENCODER_PPR
    elif joint == left_elbow_index:
        return 2 * np.pi * float(encoder)/ELBOW_ENCODER_PPR
    elif joint == right_elbow_index:
        return -2 * np.pi * float(encoder)/ELBOW_ENCODER_PPR
    elif joint == left_wheel_index:
        return 2 * np.pi * float(encoder)/WHEEL_ENCODER_PPR
    elif joint == right_wheel_index:
        return 2 * np.pi * float(encoder)/WHEEL_ENCODER_PPR

def rad2enc(radians,joint):
    if joint == left_shoulder_index:
        raw = int(SHOULDER_ENCODER_PPR * radians/(-2* np.pi))
    elif joint == right_shoulder_index:
        raw = int(SHOULDER_ENCODER_PPR * radians/(-2* np.pi))
    elif joint == left_elbow_index:
        raw = int(ELBOW_ENCODER_PPR * radians/(2* np.pi))
    elif joint == right_elbow_index:
        raw = int(ELBOW_ENCODER_PPR * radians/(-2* np.pi))
    elif joint == left_wheel_index:
        raw = int(WHEEL_ENCODER_PPR * radians/(2* np.pi))
    elif joint == right_wheel_index:
        raw = int(WHEEL_ENCODER_PPR * radians/(2* np.pi))

    return min(max(raw,motor_limits[joint][0]),motor_limits[joint][1])
try:
    rc_shoulders.ResetEncoders(address)
    print(f"shoulder position PID: {rc_shoulders.ReadM1PositionPID(address)}")
except Exception as e:
    print("failed to communicate with shoulders roboclaw via serial...") 

try:
    rc_elbows.ResetEncoders(address)
    print(f"elbow position PID: {rc_elbows.ReadM1PositionPID(address)}")
except Exception as e:
    print("failed to communicate with elbows roboclaw via serial...")

try:
    rc_wheels.ResetEncoders(address)
    print(f"wheel position PID: {rc_wheels.ReadM1PositionPID(address)}")
    rc_wheels.SetM1PositionPID(address,5, 0, 0, 0, 0, 587, 3814)
    print(f"altered wheel position PID: {rc_wheels.ReadM1PositionPID(address)}")
except Exception as e:
    print(f"failed to communicate with wheels roboclaw via serial [{e}]...")
        
print('Roboclaw controllers initialized...')

#rc_wheels.PositionM1M2(address,-400,-400,1)
time.sleep(3)

with open(csv_file, "r", newline="") as infile, \
    open(output_csv, "w", newline="") as outfile:
    reader = csv.reader(infile)
    writer = csv.writer(outfile)

    # Skip header row
    next(reader)

    for row in reader:
        # First column: timestamp
        timestamp = float(row[0])

        # Third CSV column: second column group
        values = ast.literal_eval(row[2])
        values[0] = 0.2 * -values[0]
        values[2] = 0.2 * -values[2] +1.0


        left_wheel = rad2enc(values[0],left_wheel_index)
        right_wheel = rad2enc(values[2],left_wheel_index)
        rc_wheels.PositionM1M2(address,right_wheel,left_wheel,1)

        motor_positions[1], motor_positions[0] = rc_wheels.ReadEncM1M2(address)[1:]
        motor_positions[0] = enc2rad(motor_positions[0],left_wheel_index)
        motor_positions[1] = enc2rad(motor_positions[1],right_wheel_index)

        motor_speeds = read_motor_speeds()
        motor_speeds[0] = enc2rad(motor_speeds[0],left_wheel_index)
        motor_speeds[1] = enc2rad(motor_speeds[1],right_wheel_index)

        writer.writerow([timestamp,[values[0],values[2]],motor_positions,motor_speeds])

        time.sleep(0.02)


rc_wheels.DutyM1M2(address,0,0)