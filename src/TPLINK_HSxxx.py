# -*- coding: utf-8 -*-
"""
Created on Tue Nov 24 14:44:21 2020

@author: RyanCalderon
"""


import asyncio
from kasa import SmartPlug
from retrying import retry
import datetime


class TPLINK_HSxxx:

    def __init__(self,node_ip_list = None):
        self.node_ip_list = node_ip_list
        self.node_info = None
        self.systemGeoLocation = {'location':{'lat':'','lng':''}}
    
    def setNodeList(self,nodelist):
        """ set IP node list
            nodelist (array strings) -  list of IP address connected to WLAN
        """
        self.node_ip_list = nodelist

    @retry(wait_fixed=500, stop_max_attempt_number=6)
    def createSmartPlugObj(self,ipAddress):
        return SmartPlug(ipAddress)
    
    def setGeoLocation(self,geo):
        '''
        use external geo location services
        '''
        try:
            self.systemGeoLocation = geo
            
        except:
            self.systemGeoLocation = None
        
        return self.systemGeoLocation
    

    def queryHS110(self,thingName=''):
        '''
        very application specific implimentation. Iterates of IP list to query each device
        output is meant to be ingested by IoT endpoint
    
        output:
        (array of dict): 
            measurement:
                'ePlug'         user given measurement type
            tags:
                plugName        user given PLUG identifer (usually created at plug setup)
                thingName       user given GATEWAY identifier
                mac             UUID mac address
                gps             google maps geolocation lat lng ("33.34244, 1.23534")
            fields:
                daily_kWh       measured energy
                monthly_kWh     measured energy 
                power           measured load power
                current         measured load current A RMS
                volate          measured V RMS
                total           measured energy kWh
            time                UTC iso format (YYYYMMDD HHMMSS)
            ts                  UTC epoch format
        '''
        statsArray = []
        for idx, dev in enumerate(self.node_ip_list):
            try:
                plug = self.createSmartPlugObj(dev)
                
                asyncio.run(plug.update())
                stats = asyncio.run(plug.get_emeter_realtime())
                energy_d = asyncio.run(plug.get_emeter_daily())
                energy_m = asyncio.run(plug.get_emeter_monthly())
                
                sysinfo = plug.sys_info
    #            hw_info = plug.hw_info
                
                # extract current day and month
                ss = datetime.datetime.now(datetime.timezone.utc)
                cd = ss.day
                cm = ss.month
                
                # append energy consumption, current day, current month
                stats['daily_kWh'] = energy_d[cd]
                stats['monthly_kWh'] = energy_m[cm]
                
                plugdata = dict()
                
                plugdata['measurement'] = 'ePlug'
                plugdata['tags'] = { 
                        'plugName' : plug.alias,
                        'thingName' : thingName,
                        'mac' : sysinfo['mac'],
                        'rssi': sysinfo['rssi'],
                        'state': sysinfo['relay_state'],
                       # 'latitude' : str(sysinfo['latitude']),
                        #'longitude' : str(sysinfo['longitude']),
                        'gps' : str(self.systemGeoLocation['location']['lat']) + ', ' + str(self.systemGeoLocation['location']['lng'])
                        }
                
                plugdata['fields'] = stats
                # human-readable timestamp with timezone UTC
                plugdata['time'] = datetime.datetime.now(datetime.timezone.utc).isoformat(sep=' ')
                # UTC Epoch in milliseconds for database ingestion
                plugdata['ts'] = int(datetime.datetime.now(datetime.timezone.utc).timestamp()*1000)
                
                statsArray.append(plugdata)
                
            except:
                print('communication error: ' + dev)
    
    #    print(holder)
    
        return statsArray
    
    
    
