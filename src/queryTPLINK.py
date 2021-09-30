
#!/usr/bin/python
"""
# -*- coding: utf-8 -*-

Created on Mon Oct 14 11:01:36 2019

@author: rcalderon
"""

from AWSIoTPythonSDK.MQTTLib import AWSIoTMQTTShadowClient, AWSIoTMQTTClient
import managePowerRPI as powerHat
import TPLINK_HSxxx
import tplinkScanner
import util
#import cellulariot

import argparse
import sys
import datetime
from time import sleep
#from types import SimpleNamespace

from threading import Timer

import logging
import json
import copy
#import os
#import csv

import csvHandler
#import pytableHandler
#pyTable = pytableHandler.pytableHandler(file_path='/data/')

#%%
'''
Balena specific version!!!!!!!!!!!!!!!!!!!

COMMAND to RUN script on RasberryPi

python3 queryTPLINK.py --endpoint a3ib54rlgcnf7h-ats.iot.us-east-2.amazonaws.com --rootCA ~/Documents/aws-certs/AmazonRootCA1.pem --cert ~/Documents/aws-certs/3e60def801-certificate.pem.crt --key ~/Documents/aws-certs/3e60def801.private.key --thingName NILM_core --clientId nilm


'''


#%%


# Function called when a shadow is updated
def customShadowCallback_Update(payload, responseStatus, token):
    # Display status and data from update request
    if responseStatus == 'timeout':
        print('Update request ' + token + ' time out!')

    if responseStatus == 'accepted':
        payloadDict = json.loads(payload)
        print('~~~~~~~~~~~~~~~~~~~~~~~')
        print('Update request with token: ' + token + ' accepted!')
        print('timestamp: ' + str(payloadDict['timestamp']))
#        print('moisture: ' + str(payloadDict[“state”][“reported”][“moisture”]))
#        print('temperature: ' + str(payloadDict[“state”][“reported”][“temp”]))
        print('~~~~~~~~~~~~~~~~~~~~~~~\n\n')

    if responseStatus == 'rejected':
        print('Update request ' + token + ' rejected!')

# Function called when a shadow is deleted
def customShadowCallback_Delete(payload, responseStatus, token):
     # Display status and data from delete request
    if responseStatus == 'timeout':
        print('Delete request ' + token + ' time out!')

    if responseStatus == 'accepted':
        print('~~~~~~~~~~~~~~~~~~~~~~~')
        print('Delete request with token: ' + token + ' accepted!')
        print('~~~~~~~~~~~~~~~~~~~~~~~\n\n')

    if responseStatus == 'rejected':
        print('Delete request ' + token + ' rejected!')
        
        
# Configure logging
# AWSIoTMQTTShadowClient writes data to the log
def configureLogging():

    logger = logging.getLogger('AWSIoTPythonSDK.core')
    logger.setLevel(logging.ERROR) # logging.DEBUG
    streamHandler = logging.StreamHandler()
    formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
    streamHandler.setFormatter(formatter)
    logger.addHandler(streamHandler)
    

class RepeatedTimer(object):
    '''
    Timer object for intverval callbacks
    '''
    def __init__(self, interval, function, *args, **kwargs):
        self._timer     = None
        self.interval   = interval
        self.function   = function
        self.args       = args
        self.kwargs     = kwargs
        self.is_running = False
        self.start()

    def _run(self):
        self.is_running = False
        self.start()
        self.function(*self.args, **self.kwargs)

    def start(self):
        if not self.is_running:
            self._timer = Timer(self.interval, self._run)
            self._timer.start()
            self.is_running = True

    def stop(self):
        self._timer.cancel()
        self.is_running = False
        
#TODO
#        figure out how to identify SITE LOCATIONS
#        -   using GOOGLE to get LATLNG from IP address could work, for RAPTOR it puts in middle of Seattle, which is where the public IP is located
#
        
    

def getFakeData(thingName=None):
    data=[]
    plugData = dict()
    plugData['measurement'] = 'ePlug'
    plugData['time'] = datetime.datetime.now(datetime.timezone.utc).isoformat(sep=' ')
    plugData['tags'] = { 
                    'thingName' : thingName,
                    'plugName' : 'TP-01',
                    'mac': '034235235'
                    }
    
    data.append(plugData)
    return data

def copyFakeData(jsonArray,thingName,gps=None):
    statsArray = []
    copyArray = copy.deepcopy(jsonArray)
    for plug in copyArray:
        #new = {**data[0],'tags':{'thingName':thingName,'gps':gps}}
        #new = {**plug, 'tags':{'thingName':thingName,'gps':gps}}
        
        plug['tags']['thingName'] = thingName
        if gps:
            plug['tags']['gps'] = gps
        
        statsArray.append(plug)
    return statsArray

def fakeQueryAndPublish(MQTT_CLIENT,TPLINK_CLIENT, thingName=''):
    
    # update IP list of connected clients to WiFi hotspot (wlan0)
    node_ip_list = util.get_ap_lease_ip()
    TPLINK_CLIENT.setNodeList(node_ip_list)
    
    publishTopic = 'data/ddc/ePlug/{}'.format(thingName)
    data = TPLINK_CLIENT.queryHS110(thingName)
    #mqttPublish(MQTT_CLIENT,data,publishTopic)
    
    
    #thingName = 'rpi-01'
    publishTopic = 'data/ddc/ePlug/{}'.format(thingName)
    fakeData = copyFakeData(data,thingName)
    #fakeData = copyFakeData(data,thingName,gps='-1.304896, 36.800045')
    mqttPublish(MQTT_CLIENT,fakeData,publishTopic)

# def queryTPLINK(TPLINK_CLIENT,thingName=''):
#     # update IP list of connected clients to WiFi hotspot (wlan0)
#     node_ip_list = util.get_ap_lease_ip(iface='wlp1s0u1u1')
#     TPLINK_CLIENT.setNodeList(node_ip_list)

#     TPLINK_CLIENT.query_all(thingName)
    
#     #print('comms: ')
#     #print(json.dumps(TPLINK_CLIENT.tp_link_nodes))
    
def queryTPLINK(TPLINK_CLIENT,tpScanner,thingName=''):

    tp_ip = util.get_ap_lease_ip(iface='wlp1s0u1u1')
    for plug in tp_ip:
         
        TPLINK_CLIENT.query_ip(ip=plug,thingName=thingName)
    

    # plugs = tpScanner.getDevices()
    # for ip,plug in plugs.items():
    #     TPLINK_CLIENT.query(plug,thingName)
    
        # TPLINK_CLIENT.query_all(tpScanner.devices,thingName)
    
    #print('comms: ')
    #print(json.dumps(TPLINK_CLIENT.tp_link_nodes))
    
def aggregateAndPublish(MQTT_CLIENT,TPLINK_CLIENT, thingName=''):
    
    # AWS IoT Topic
    publishTopic = 'data/ddc/ePlug/{}'.format(thingName)
    
    # aggregate stream data
    TPLINK_CLIENT.aggregate_all()
    
    plugs = TPLINK_CLIENT.getDevicesData()        
    # iterate through AP Clients
    for plug in plugs.items():
        # items() creates tuples, index 0 is MAC address, index 1 is data fields
        #print(json.dumps(plug[1]))
        
        # append device name onto topic
        localTopic = publishTopic + '/{}'.format(plug[1]['agg']['tags']['plugName'])
        
        #send to AWS IOT
        mqttPublish(MQTT_CLIENT,plug[1]['agg'],localTopic)

        # append data to h5 file
        csvHandler.append_dict_as_row('/data/ePlug.csv',plug[1]['agg'])
        
    # delete stream data
    TPLINK_CLIENT.delete_stream()
    
    

def publishTPLINK(MQTT_CLIENT,TPLINK_CLIENT, thingName=''):
    '''
    Query TPLINK devices connected via HOST WiFi hotspot and publishes to AWS IoT. AWS IoT MQTT TOPIC is hardcoded (publishTopic)
    INPUTS
    MQTT_ClIENT - [AWSIoTMQTTClient] MQTT handler for communication with AWS IoT Broker
    TPLINK_CLIENT - [TPLINK_HSxxx] TPLINK object for API interface
    thingName - [String] Access Point IoT Name, should be configured to same as AWS IoT Thing
    '''

    # update IP list of connected clients to WiFi hotspot (wlan0)
    node_ip_list = util.get_ap_lease_ip(iface='wlp1s0u1u1')
    TPLINK_CLIENT.setNodeList(node_ip_list)
    
    # AWS IoT Topic
    publishTopic = 'data/ddc/ePlug/{}'.format(thingName)

    # query TPLINK sensor values
    data = TPLINK_CLIENT.queryHS110(thingName)
    
    # loop over multiple TPLINK devices
    for plug in data:
        # append device name onto topic
        localTopic = publishTopic + '/{}'.format(plug['tags']['plugName'])
        
        #send to AWS IOT
        mqttPublish(MQTT_CLIENT,plug,localTopic)

        # append data to h5 file
        csvHandler.append_dict_as_row('/data/ePlug.csv',plug)
    
    # query GPS
    #util.getGPS()



def publishPowerManagement(MQTT_CLIENT,thingName='',printValues=False):
    '''
    Reads Sixfab PMS Hat sensor values and packages them. AWS IoT MQTT TOPIC is hardcoded (publishTopic)
    INPUTS
    MQTT_ClIENT - [AWSIoTMQTTClient] MQTT handler for communication with AWS IoT Broker
    thingName - [String] Access Point IoT Name, should be configured to same as AWS IoT Thing
    printValues - [bool] logical flag for verbose printing, useful when debugging
    '''
    publishTopic = 'data/ddc/pms/{}'.format(thingName)
    
    pmsValues = powerHat.read_all_sensors(printValues)
    toSend = dict()
    toSend['measurement'] = 'PMS'
    toSend['tags'] = { 
            'thingName' : thingName}
            #'gps' : str(util.systemGeoLocation['location']['lat']) + ', ' + str(util.systemGeoLocation['location']['lng'])
            
    
    toSend['fields'] = pmsValues
    toSend['time'] = datetime.datetime.now(datetime.timezone.utc).isoformat(sep=' ')
    toSend['ts'] = int(datetime.datetime.now(datetime.timezone.utc).timestamp()*1000)
    
    #send to AWS IOT
    mqttPublish(MQTT_CLIENT,toSend,publishTopic)
        


def mqttPublish(MQTT_CLIENT,data,publishTopic='',printDebug=False):
    '''
    AWS IOT MQTT publish handler. 
    inputs
    MQTT_ClIENT - [AWSIoTMQTTClient] MQTT handler for communication with AWS IoT Broker
    data - [JSON object] json object of data to send to AWS IoT MQTT broker
    publishTopic - [String] AWS IoT MQTT TOPIC 
    printDebug - [bool] logical flag for verbose printing, useful when debugging
    '''
    try:
        MQTT_CLIENT.publish(publishTopic,
                            json.dumps(data),
                            1)
        if printDebug:
            print('Published topic %s: %s\n' % (publishTopic, json.dumps(data,indent=4, sort_keys=True)))
    except: 
        if printDebug:
            print('mqtt publish error: {0}'.format(json.dumps(data)))

def updateGPSLocation(TPLINK_CLIENT):
    systemGeoLocation= util.geoLocate()
    TPLINK_CLIENT.setGeoLocation(systemGeoLocation)
    
    
def mainloop(args):
    
    configureLogging()

    # Init AWSIoTMQTTShadowClient
    myAWSIoTMQTTShadowClient = None
    myAWSIoTMQTTShadowClient = AWSIoTMQTTShadowClient(args.clientId)
    myAWSIoTMQTTShadowClient.configureEndpoint(args.host, args.port)
    myAWSIoTMQTTShadowClient.configureCredentials(args.rootCAPath, args.privateKeyPath, args.certificatePath)
    
    # AWSIoTMQTTShadowClient connection configuration
    myAWSIoTMQTTShadowClient.configureAutoReconnectBackoffTime(1, 32, 20)
    myAWSIoTMQTTShadowClient.configureConnectDisconnectTimeout(10) # 10 sec
    myAWSIoTMQTTShadowClient.configureMQTTOperationTimeout(5) # 5 sec
    
    # MQTT CLIENT
    myAWSIoTMQTTClient  = AWSIoTMQTTClient(args.clientId)
    myAWSIoTMQTTClient.configureEndpoint(args.host, args.port)
    myAWSIoTMQTTClient.configureCredentials(args.rootCAPath, args.privateKeyPath, args.certificatePath)
    
    myAWSIoTMQTTClient.configureAutoReconnectBackoffTime(1, 32, 20)
    myAWSIoTMQTTClient.configureOfflinePublishQueueing(-1)  # Infinite offline Publish queueing
    myAWSIoTMQTTClient.configureDrainingFrequency(10)  # Draining: 2 Hz
    myAWSIoTMQTTClient.configureConnectDisconnectTimeout(60)  # 60 sec
    myAWSIoTMQTTClient.configureMQTTOperationTimeout(20)  # 20 sec

    # create AWS IOT client
    myAWSIoTMQTTClient.connect()	
        
    # create TPLINK object client
    # tpClient = TPLINK_HSxxx.TPLINK_HSxxx()
    # tpClient.setGeoLocation(util.systemGeoLocation)
    #tpClient.systemGeoLocation = util.systemGeoLocation
    tpClient = TPLINK_HSxxx.TPLINK_HANLDER()
    
    updateGPSLocation(tpClient)


    
    # set ENV variables from BalenaCloud
    powerHat.config_rpi_power()

    # set power on actions
    powerHat.config_power_on_by_default()
    
    #node = cellulariot.CellularIoT(serial_port='/dev/ttyUSB2',rtscts=True,dsrdtr=True)
    #node.turnOnGNSS()

    #while True:
    #    node.getLatitude()
    #    node.getLongitude()

    #    sleep(10)

    # timer handles QUERY of TPLINK clients
    # tpLinkTimer = RepeatedTimer(args.tp_query_interval,
    #                   publishTPLINK,
    #                   MQTT_CLIENT=myAWSIoTMQTTClient,
    #                   TPLINK_CLIENT=tpClient,
    #                   thingName=args.thingName)
    
    
    # create tpScanner object, handles authentication and connection within network, creates its own thread
    tpScanner = tplinkScanner.tplinkScanner(util.get_ap_lease_ip,iface='wlp1s0u1u1',connection_timeout=3)
    
    gpsUpdateTimer = RepeatedTimer(43200, 
                                   updateGPSLocation, 
                                   TPLINK_CLIENT=tpClient)
    
    # timer handles QUERY of TPLINK clients
    tpLinkTimer = RepeatedTimer(args.tp_query_interval,
                      queryTPLINK,
                      TPLINK_CLIENT=tpClient,
                      tpScanner = tpScanner,
                      thingName=args.thingName)
    
    
    # timer handles AGGREGATE and PUBLISH data 
    aggPublishTimer = RepeatedTimer(args.tp_publish_interval,
                      aggregateAndPublish,
                      MQTT_CLIENT=myAWSIoTMQTTClient,
                      TPLINK_CLIENT=tpClient,
                      thingName=args.thingName)
    
    # timer handles PMS PUBLISH data
    pmsTimer = RepeatedTimer(args.pms_query_interval,
                      publishPowerManagement,
                      MQTT_CLIENT=myAWSIoTMQTTClient,
                      thingName=args.thingName)
    
    try:
        gpsUpdateTimer.start()
        tpLinkTimer.start()
        aggPublishTimer.start()
        pmsTimer.start()
        # tpScanner.start()
        
    except (KeyboardInterrupt, SystemExit):
        print("Goodbye!")
        gpsUpdateTimer.stop()
        tpLinkTimer.stop()
        aggPublishTimer.stop()
        pmsTimer.stop()
        # tpScanner.stop()
        
        sys.exit(0)


if __name__ == "__main__":
    
    parser = argparse.ArgumentParser()
    parser.add_argument('-e', '--endpoint', action='store',  dest='host', help='Your AWS IoT custom endpoint')
    parser.add_argument('-r', '--rootCA', action='store',  dest='rootCAPath', help='Root CA file path')
    parser.add_argument('-c', '--cert', action='store', dest='certificatePath', help='Certificate file path')
    parser.add_argument('-k', '--key', action='store', dest='privateKeyPath', help='Private key file path')
    parser.add_argument('-p', '--port', action='store', dest='port', type=int, help='Port number override')
    parser.add_argument('-n', '--thingName', action='store', dest='thingName', default='Bot', help='Targeted thing name')
    parser.add_argument('-id', '--clientId', action='store', dest='clientId', default='basicShadowUpdater', help='Targeted client id')

    args = parser.parse_args()

    ##### TODO should have a check for if running on balenaOS (balena_env_var) or from local python environment (command line arguments)
    # if inside BalenaOS, then ENV variables need to configured in CLOUD
    # 
    #if os.environ['os'] != 'Windows_NT':
        
    
    print("query TPLINK script starting...")
#    print("CWD: " + os.getcwd())
#    
#    (_, _, filenames) = next(os.walk(os.getcwd()))
#    print("files:")
#    for i in filenames:
#        print(i)
    
    # known balena device variables, set on balenaCloud dashboard
    balena_env_var = util.get_balenaOS_env_var(["AWS_ENDPOINT","AWS_PORT","AWS_THING_NAME","TPLINK_QUERY_INTERVAL_S","PMS_QUERY_INTERVAL_S","TPLINK_PUBLISH_INTERVAL_S"])
    # Save credential files to local flash, only certs required for AWS IOT
    util.set_cred("AWS_ROOT_CERT","root-CA.crt")
    util.set_cred("AWS_THING_CERT","thing.cert.pem")
    util.set_cred("AWS_PRIVATE_CERT","thing.private.key")
    
    #overwrite ARGS passed at command line,
    args.port = int(balena_env_var['AWS_PORT']) or 8883
    args.thingName = balena_env_var['AWS_THING_NAME'] or 'AWS_THING'
    args.host = balena_env_var['AWS_ENDPOINT']
    args.clientId = args.thingName
    # set path to certs saved 
    certRootPath = '/usr/src/app/'
    args.rootCAPath = certRootPath+"root-CA.crt"
    args.certificatePath = certRootPath+"thing.cert.pem"
    args.privateKeyPath = certRootPath+"thing.private.key"
    
    args.tp_query_interval = int(balena_env_var['TPLINK_QUERY_INTERVAL_S']) or 5
    args.tp_publish_interval = int(balena_env_var['TPLINK_PUBLISH_INTERVAL_S']) or 60
    args.pms_query_interval = int(balena_env_var['PMS_QUERY_INTERVAL_S']) or 300
    
#    aws_endpoint = os.getenv("AWS_ENDPOINT", "data.iot.us-east-1.amazonaws.com")
#    print("aws endpoint: " + aws_endpoint)
#    
#    aws_port = os.getenv("AWS_PORT", 8883)
#    
#    device_uuid = os.getenv("BALENA_DEVICE_UUID")
#    print("balena UUID: " + device_uuid)
#    
#    root_cert = os.getenv("AWS_ROOT_CERT")
#    print("root cert: " + root_cert)
#    
#    aws_thing_name = os.getenv("AWS_THING_NAME",args.thingName)
#    
#    # Save credential files
#    set_cred("AWS_ROOT_CERT","root-CA.crt")
#    set_cred("AWS_THING_CERT","thing.cert.pem")
#    set_cred("AWS_PRIVATE_CERT","thing.private.key")
#    
##    (_, _, filenames) = next(os.walk(os.getcwd()))
##    print("files:")
##    for i in filenames:
##        print(i)
#    
#    args.host = aws_endpoint
#    args.rootCAPath = certRootPath+"root-CA.crt"
#    args.certificatePath = certRootPath+"thing.cert.pem"
#    args.privateKeyPath = certRootPath+"thing.private.key"
#    args.port = aws_port
#    args.thingName = aws_thing_name
#    args.clientId = 'nilm'
    
    
    if not args.certificatePath or not args.privateKeyPath:
        #parser.error('Missing credentials for authentication.')
        exit(2)

    # If no --port argument is passed, default to 8883
    if not args.port: 
        args.port = 8883
    
    mainloop(args)