
#!/usr/bin/python

"""
# -*- coding: utf-8 -*-
Created on Tue May 26 14:12:29 2020

@author: rcalderon
"""

from power_api import SixfabPower, Definition, Event
import time
'''
wrapper class for SixFab power_api python library
https://htmlpreview.github.io/?https://raw.githubusercontent.com/sixfab/sixfab-power-python-api/master/docs/index.html

PowerManagement Class exposes "api" subclass for direct library access
'''
class PowerManagement:
    
    def __init__(self):
        self.input_sensors = dict()
        self.system_sensors = dict()
        self.battery = dict()
        self.fan = dict()
        
        # sixfab API
        self.api = SixfabPower() 

    def read_input_sensors(self, printValues=False):
        self.input_sensors['pms_input_temp'] = self.api.get_input_temp()
        self.input_sensors['pms_input_voltage'] = self.api.get_input_voltage()
        self.input_sensors['pms_input_current'] = self.api.get_input_current()
        self.input_sensors['pms_input_power'] = self.api.get_input_power()
        
        if printValues:
            print("************* Input Sensors **************")
            print("Input Temp: " + str(self.api.get_input_temp()))
            print("Input Voltage: " + str(self.api.get_input_voltage()))
            print("Input Current: " + str(self.api.get_input_current()))
            print("Input Power: " + str(self.api.get_input_power()))			#Required delay #default 50
        
        return self.input_sensors
    
    def read_system_sensors(self, printValues=False):
        self.system_sensors['pms_system_temp'] = self.api.get_system_temp()
        self.system_sensors['pms_system_voltage'] = self.api.get_system_voltage()
        self.system_sensors['pms_system_current'] = self.api.get_system_current()
        self.system_sensors['pms_system_power'] = self.api.get_system_power()
        self.system_sensors['pms_working_mode'] = self.api.get_working_mode()

        if printValues:
            print("************* System Sensors **************")
            print("System Temp: " + str(self.api.get_system_temp()))
            print("System Voltage: " + str(self.api.get_system_voltage()))
            print("System Current: " + str(self.api.get_system_current()))      #Required delay #default 50
            print("System Power: " + str(self.api.get_system_power()))			#Required delay #default 50
        
        return self.system_sensors
    
    def read_battery(self, printValues=False):
        self.battery['battery_temp'] = self.api.get_battery_temp()
        self.battery['battery_voltage'] = self.api.get_battery_voltage()
        self.battery['battery_current'] = self.api.get_battery_current()
        self.battery['battery_power'] = self.api.get_battery_power()
        self.battery['battery_level'] = self.api.get_battery_level()
        self.battery['battery_health'] = self.api.get_battery_health()
        
        if printValues:
            print("************* Battery Sensors **************")
            print("Battery Temp: " + str(self.api.get_battery_temp()))
            print("Battery Voltage: " + str(self.api.get_battery_voltage()))
            print("Battery Current: " + str(self.api.get_battery_current()))     
            print("Battery Power: " + str(self.api.get_battery_power()))			
            print("Battery Level: " + str(self.api.get_battery_level()))
            print("Battery Health: " + str(self.api.get_battery_health()))
        
        return self.battery
    
    def read_fan(self, printValues=False):
        self.fan['pms_fan_health'] = self.api.get_fan_health()
        self.fan['pms_fan_speed'] = self.api.get_fan_speed()
        
        if printValues:
            print("************* Fan **************")
            print("Fan Health: " + str(self.api.get_fan_health()))
            print("Fan Speed: " + str(self.api.get_fan_speed()))
            
        return self.fan

    def set_rtc(self, printValues=False):
        epoch = time.time() # to get timestamp in seconds in GMT0

        # to get local time on raspberry pi 
        localtime = time.asctime( time.localtime(time.time()) )
        
        self.api.set_rtc_time(int(epoch) - time.timezone)
        
        if printValues:
            # to get timezone difference as minus 
            print(time.timezone)
            
            print("Local current time :", localtime)
            # standard epoch time with no location specific
            print("Epoch Time: " + str(int(epoch)))
            
            # to calculate epoch with respect to local time
            # use it for set_rtc_time() function as timestamp (epoch - time.timezone)
            print("Epoch Local: " + str(int(epoch) - time.timezone))
            print("Result: " + str(self.api.set_rtc_time(int(epoch) - time.timezone)))


    def set_battery_capacity(self, batteryCapacity):
        '''
        batteryCapacity: [mAh]
        required for accuarte battery level reporting
        '''
        return self.set_battery_capacity(batteryCapacity)
    
    def clear_sensor_holder(self):
        self.input_sensors = dict()
        self.system_sensors = dict()
        self.battery = dict()
        self.fan = dict()
        
    def read_all_sensors(self,printValues=False):
        self.clear_sensor_holder()
        self.read_input_sensors(printValues)
        self.read_system_sensors(printValues)
        self.read_battery(printValues)
        self.read_fan(printValues)
        
    def combine_sensor_dict(self):
        return {**self.input_sensors, **self.system_sensors, **self.battery, **self.fan}

    def config_power_down_event(self):

        self.api.create_scheduled_event(1, Definition.EVENT_INTERVAL, Definition.EVENT_ONE_SHOT, 15, Definition.INTERVAL_TYPE_SEC, 0, 3, 500)
        self.api.create_scheduled_event(2, Definition.EVENT_INTERVAL, Definition.EVENT_ONE_SHOT, 30, Definition.INTERVAL_TYPE_SEC, 0, 2, 500)

    def get_working_mode(self):
        # int "1" for CHARGING, "2" for FULLY_CHARGED, "3" for BATTERY POWERED
        return self.api.get_working_mode()

    def get_battery_level(self):
        return self.api.get_battery_level()

