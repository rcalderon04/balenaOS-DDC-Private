# -*- coding: utf-8 -*-
"""
Created on Wed May 27 15:12:32 2020

@author: rcalderon
"""

import PowerManagement
import util
from retrying import retry
import RPi.GPIO as GPIO
import time

'''
application specfic functions
'''
def get_balenaOS_env_var():
    # enviornment variables, set on balenaCloud dashboard
    balena_env_var = util.get_balenaOS_env_var(
            ["BATTERY_MAX_CHARGE","BATTERY_DESIGN_CAPACITY","BATTERY_SAFE_SHUTDOWN_LEVEL",\
             "FAN_FAST_THRES_TEMP","FAN_SLOW_THRES_TEMP"])
    return balena_env_var

@retry(stop_max_attempt_number=5, wait_fixed = 1000)
def config_rpi_power():
    
    
    balena_env_var = get_balenaOS_env_var()
    
    PM = PowerManagement.PowerManagement()  # power management HAT API interface
    
    result = PM.api.set_battery_design_capacity(int(balena_env_var['BATTERY_DESIGN_CAPACITY']))
    if result == 2:
        print('battery design capacity setting failed: ' + balena_env_var['BATTERY_DESIGN_CAPACITY'])
        
    result = PM.api.set_battery_max_charge_level(int(balena_env_var['BATTERY_MAX_CHARGE']))
    if result == 2:
        print('battery max charge setting failed: ' + balena_env_var['BATTERY_MAX_CHARGE'])
        
    result = PM.api.set_safe_shutdown_battery_level(int(balena_env_var['BATTERY_SAFE_SHUTDOWN_LEVEL']))
    if result == 2:
        print('battery safe shutdown setting failed: ' + balena_env_var['BATTERY_SAFE_SHUTDOWN_LEVEL'])
    # set_safe_shutdown_battery_status removed v0.1.0
    #result = PM.api.set_safe_shutdown_battery_status(1) #1 for enabled
    result = PM.api.set_safe_shutdown_status(1)
    if result == 2:
        print('battery enable safe shutdown setting failed')
    
    result = PM.api.set_fan_automation(int(balena_env_var['FAN_SLOW_THRES_TEMP']),int(balena_env_var['FAN_FAST_THRES_TEMP']))
    if result == 2:
        print('battery fan automation setting failed: ' + balena_env_var['FAN_SLOW_THRES_TEMP'])
    
@retry(stop_max_attempt_number=2, wait_fixed = 1000)
def read_all_sensors(printValues=False):
    '''
    read all sensors
    return combined DICT
    '''
    PM = PowerManagement.PowerManagement()  # power management HAT API interface
    try:
        PM.read_all_sensors(printValues)
    except:
        print('PM HAT query failure')
    
    return PM.combine_sensor_dict()

def config_power_on_by_default():
    # configure Sixfab Power Management system to POWER-ON in RPI Hard power-on scenerio
    POWERKEY = 24
    GPIO.setmode(GPIO.BCM)
    GPIO.setwarnings(False)
    GPIO.setup(POWERKEY, GPIO.OUT)

    try:
        GPIO.output(POWERKEY,1)
        time.sleep(5)
        GPIO.output(POWERKEY,0)
        time.sleep(5)             
    except:
        print("Error") 
    finally:
        print("configured PMS power-on by default") 
        GPIO.cleanup()

def pms_soft_hard_power_down():
    PM = PowerManagement.PowerManagement()
    PM.config_power_down_event()

def check_pms_battery_shutdown_state():
    # returns TRUE if battery level less than BATTERY_SAFE_SHUTDOWN_LEVEL

    PM = PowerManagement.PowerManagement()

    # get balenaCloud env variable 
    balena_env_var = get_balenaOS_env_var()
    safe_shutdown_lvl = int(balena_env_var['BATTERY_SAFE_SHUTDOWN_LEVEL'])

    # PMS batter level (%)
    battery_lvl = PM.get_battery_level()

    # get PMS power mode
    working_mode = PM.get_working_mode()

    if (battery_lvl < safe_shutdown_lvl) and (working_mode == 3):
        return 1
    else:
        return 0