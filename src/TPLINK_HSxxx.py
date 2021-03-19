# -*- coding: utf-8 -*-
"""
Created on Tue Nov 24 14:44:21 2020

@author: RyanCalderon
"""


import asyncio
from retrying import retry
import datetime
from statistics import mean, median

from kasa import SmartPlug, Auth, Discover

class TPLINK_HSxxx:
    # designed to by used as SINGLE data point query object. SmartPlug library
    # requires IP address to be known but that can change.
    
    def __init__(self,node_ip_list = None):
        
        self.node_ip_list = node_ip_list
        self.node_info = None
        self.systemGeoLocation = {'location':{'lat':'','lng':''}}
        self.kasa_auth = Auth(user='rcalderon@intven.com',password='IV-LAB-FOREVER')
        self.devices = dict()

    
    def setNodeList(self,nodelist):
        """ set IP node list
            nodelist (array strings) -  list of IP address connected to WLAN
        """
        self.node_ip_list = nodelist

    @retry(wait_fixed=500, stop_max_attempt_number=6)
    def createSmartPlugObj(self,ipAddress):
        return SmartPlug(ipAddress)
    
    @retry(wait_fixed=500, stop_max_attempt_number=6)
    def createTPLinkKLAP(self,ipAddress):
        return SmartPlug(ipAddress,self.kasa_auth)
    
    def dualProtocolCreate(self,ipAddress):
        plug = []
        try:
            plug = self.createSmartPlugOb(ipAddress)
            asyncio.run(plug.update())
        except:
            plug = self.createTPLinkKLAP(ipAddress)
            asyncio.run(plug.update())
            
        return plug
    
    async def createTPLINK(self,dev):
        # append Discoverd SmartDevice object to dictonary, key is IP address
        self.devices[dev.host] = dev

    def discoverDevices(self):
        #
        #print(f"Discovered {dev.alias}")
        missingIP = list(set(self.node_ip_list).difference(self.devices.keys()))
        for idx, dev in enumerate(missingIP):
            
            # returns dictionary of Discovered plug
            # key: ip address of PLUG
            # value: :class:`SmartDevice`-derived objects
            try:
                devices = asyncio.run(Discover.discover(target=dev,authentication=self.kasa_auth, on_discovered=self.createTPLINK))
            except:
                print(dev + ' undiscoverable')
    
    def setGeoLocation(self,geo):
        '''
        use external geo location services
        '''
        try:
            self.systemGeoLocation = geo
            
        except:
            self.systemGeoLocation = None
        
        return self.systemGeoLocation

    def queryAllHS110(self,thingName=''):
        '''
        very application specific implimentation. Iterates of IP list to query each device
        output is meant to be ingested by IoT endpoint
        '''
        statsArray = []
        for idx, dev in enumerate(self.node_ip_list):
            plugdata = self.__queryHS110(dev,thingName=thingName)
            statsArray.append(plugdata)
        return statsArray
    
    
    def queryHS110(self,ipAddress,thingName=''):
        
        return self.__queryHS110(ipAddress,thingName=thingName)
    
    def queryHS110_v110(self,plug,thingName=''):
        '''
        utilize TPLinkSmartHomeProtocol handler DISCOVER method, used for firmware v1.1.0 and lower
        :param plug: SmartDevice
        :rtype: dict
        :return: dictonary data for querying SmartDevice
        '''
        return self.__queryHS110(ipAddress=None,thingName=thingName,smartPlugObj=plug)
        
    def __queryHS110(self,ipAddress,thingName='',smartPlugObj=None):
        '''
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
        plugdata = dict()
        try:
            
            if ipAddress:
                plug = self.createSmartPlugObj(ipAddress)
                
                asyncio.run(plug.update())
            elif smartPlugObj:
                plug = smartPlugObj
            
            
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
                        
        except:
            print('communication error: ' + ipAddress)
        
        return plugdata
        
        
        
class TPLINK_HANLDER():
    #TPLINK_HSxxx designed to be used as SIGNLE data point query
    #TPLINK_HANDLER helps align multiple devices, in the case data aggregation is needed
    
    def __init__(self,node_ip_list = None):
        self.node_ip_list = node_ip_list
        
        # master dict: holds aggregate data from all active TP LINK clients
        self.tp_link_nodes = dict()

        self.systemGeoLocation = {'location':{'lat':'','lng':''}}
        # super().__init__(self,node_ip_list=node_ip_list)
        
        
        # create TPLINK handler object, needed to return data model
        self.tplink = TPLINK_HSxxx()
        
            
    def setNodeList(self,nodelist):
        """ set IP node list
            nodelist (array strings) -  list of IP address connected to WLAN
        """
        self.node_ip_list = nodelist
        
        
    # create and update TP LINK node based on MAC 
    
    def query_all(self,thingName=''):
        
        
        self.tplink.setNodeList(self.node_ip_list)
        self.tplink.discoverDevices()
        
        for ip,plug in self.tplink.devices.items():
            
            tpData = self.tplink.queryHS110_v110(plug,thingName)
            
            # append data based on TPLINK MAC address
            if tpData:
                if tpData['tags']['mac'] not in self.tp_link_nodes:
                    self.tp_link_nodes[tpData['tags']['mac']] = {'dataStream':{k: [] for k in tpData['fields'].keys()},
                                                                'lastQuery':tpData}
                
                    
                self.__append_stats(tpData)
            
        # for idx, ip in enumerate(self.node_ip_list):
            
        #     tpData = tplink.queryHS110(ip,thingName)
            
            
        #     # if tpData['tags']['mac'] not in self.tp_link_nodes:
        #     #     self.tp_link_nodes[tpData['tags']['mac']] = {'dataStream':pd.DataFrame(),
        #     #                                                 'lastQuery':tpData}
        #     if tpData:
        #         if tpData['tags']['mac'] not in self.tp_link_nodes:
        #             self.tp_link_nodes[tpData['tags']['mac']] = {'dataStream':{k: [] for k in tpData['fields'].keys()},
        #                                                         'lastQuery':tpData}
                
                    
        #         self.__append_stats(tpData)
    
    
    def delete_stream(self):
        '''
        erase client node data. Should be done after aggregation and publish
        '''
        self.tp_link_nodes = dict()
        
    def aggregate_all(self):
        for mac in self.tp_link_nodes:
            tmp = self.__aggregate_stats(self.tp_link_nodes[mac]['dataStream'])
            
            #
            self.tp_link_nodes[mac]['agg'] = self.tp_link_nodes[mac]['lastQuery']
            
            self.tp_link_nodes[mac]['agg']['fields'].update(tmp)
        
        
    def __aggregate_stats(self,stats):        
        
        #stats : pandas DataFrame, columns as data fields
        tmpData = dict()
        # rs,cs = stats.shape
        for key in stats.keys():
            tmpData[key] = {'mean':mean(stats[key]),
                            'median': median(stats[key]),
                            'max': max(stats[key]),
                            'min': min(stats[key]),
                            'value': stats[key][-1],
                            'n': len(stats[key])}
            
            # tmpData[key] = {'mean':stats[key].mean(),
            #                 'median': stats[key].median(),
            #                 'max': stats[key].max(),
            #                 'min': stats[key].min(),
            #                 'value': stats[key].iloc[-1],
            #                 'n': rs}
        
        return tmpData
        
    def __append_stats(self,stats):
        
        # df = pd.DataFrame(stats['fields'],index=[0])#index=stats['ts'])
        
        # self.tp_link_nodes[stats['tags']['mac']]['dataStream'] = self.tp_link_nodes[stats['tags']['mac']]['dataStream'].append(df)
        
        for k in stats['fields'].keys():
            self.tp_link_nodes[stats['tags']['mac']]['dataStream'][k].append(stats['fields'][k])
        
        # self.tmpData = self.tmpData.append(df)
        
        # for key in stats:
        #     if key not in self.tmpData.keys():
        #         self.tmpData[key] = []
        #     self.tmpData[key].append(stats[key])
        
    
    
