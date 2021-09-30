# -*- coding: utf-8 -*-
"""
Created on Wed May 27 15:33:48 2020

@author: rcalderon
"""

import os
import base64
import csv
import googlemaps
#from retrying import retry
from time import sleep
import serial


# google maps API
gmaps = googlemaps.Client(key='AIzaSyAPu7OH5dgKkEzPhvhr4FsYnlOXLH69x-E')
systemGeoLocation = {'location':{'lat':None,'lng':None}}

def get_balenaOS_env_var(key_list):
    '''
    helper function to read ALL enviornment variables
    returns
    dict with key from key_list
    '''
    env_var = dict()
    for key in key_list:
        env_var[key] = os.getenv(key)
    
    return env_var

def set_cred(env_name, file_name):
    #Turn base64 encoded environmental variable into a certificate file
    env = os.getenv(env_name)
    with open(file_name, "wb") as output_file:
        #output_file.write(env)
        output_file.write(base64.b64decode(env + "==="))
        
        
def get_arp_table():
    """
        Get ARP table from /proc/net/arp
    """
    with open('/proc/net/arp') as arpt:
        names = [
            'IP address', 'HW type', 'Flags', 'HW address', 'Mask', 'Device'
        ]  # arp 1.88, net-tools 1.60

        reader = csv.DictReader(
            arpt, fieldnames=names, skipinitialspace=True, delimiter=' ')

        next(reader)  # Skip header.

        return [block for block in reader]
    
def get_ap_lease_ip(iface='wlan0'):
    '''
    return list of all connected IP address to iface:
        iface : (string) define interface (ex. wlan0, wlp1s0u1u1....)
    '''
    devicelist = get_arp_table()
    ll = []
    for dict_item in devicelist:
        if dict_item['Device'] == iface and dict_item['Flags'] == '0x2':
            ll.append(dict_item['IP address'])
            
    return ll

def geoLocate():
    '''
    Google Maps API, must have a valid Google subscription with HASH key
    '''
    global systemGeoLocation
    try:
        systemGeoLocation = gmaps.geolocate()
        
    except:
        systemGeoLocation = {'location':{'lat':None,'lng':None}}
    
    return systemGeoLocation


def parseGPS(data):
    print("raw: {0}".format(data)) #prints raw data
    if data[0:6] == "$GPRMC":
        sdata = data.split(",")
        if sdata[2] == 'V':
            print("no satellite data available")
            return
        print("-----Parsing GPRMC-----")
        time = sdata[1][0:2] + ":" + sdata[1][2:4] + ":" + sdata[1][4:6]
        lat = decode(sdata[3]) #latitude
        dirLat = sdata[4]      #latitude direction N/S
        lon = decode(sdata[5]) #longitute
        dirLon = sdata[6]      #longitude direction E/W
        speed = sdata[7]       #Speed in knots
        trCourse = sdata[8]    #True course
        date = sdata[9][0:2] + "/" + sdata[9][2:4] + "/" + sdata[9][4:6]
                           #date
        variation = sdata[10]  #variation
        degreeChecksum = sdata[12]
        dc = degreeChecksum.split("*")
        degree = dc[0]        #degree
        checksum = dc[1]      #checksum
        print ("time : %s, latitude : %s(%s), longitude : %s(%s), speed : %s, True Course : %s, Date : %s, Magnetic Variation : %s(%s),Checksum : %s "%    (time,lat,dirLat,lon,dirLon,speed,trCourse,date,variation,degree,checksum))
    else:
        print("Printed data is {0}".format(data[0:6]))

def decode(coord):
    #Converts DDDMM.MMMMM -> DD deg MM.MMMMM min
    x = coord.split(".")
    head = x[0]
    tail = x[1]
    deg = head[0:-2]
    min = head[-2:]
    return deg + " deg " + min + "." + tail + " min"

def getGPS():
    portwrite = "/dev/ttyUSB2"
    port = "/dev/ttyUSB1"

    print("Connecting port")
    serw = serial.Serial(portwrite, baudrate = 115200, timeout = 1,rtscts=True, dsrdtr=True)
    #Turn on GNSS engine.
    #serw.write('AT+QGPS=1\r'.encode()) 
    serw.write('AT+QGPS=1'.encode()) 
    sleep(0.5)
    serw.flushInput()
    serw.flushOutput()

    serw.write('AT+QGPSLOC=2'.encode()) 

    serw.close()
    sleep(0.5)

    print("Receiving GPS data")
    ser = serial.Serial(port, baudrate = 115200, timeout = 0.5,rtscts=True, dsrdtr=True)
#    while True:
    data = ser.readline()
    parseGPS(data.decode('utf-8'))


'''
GPGGA - Global Positioning System Fix Data, Time, Position and related fix data
GPRMC - Recommended minimum data
GPGSV - Detailed satellite data
GPGSA - Overall satellite data
GPVTG - Vector track and speed over the ground

GLGSV - Detailed satellite data 
GNGSA - Overall satellite data (Two GNGSA sentences will be generated, one contains the GPS
satellites and the other contains the GLONASS satellites.)
GNGNS - Positioning System
'''
