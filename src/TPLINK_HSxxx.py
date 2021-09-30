# -*- coding: utf-8 -*-
"""
Created on Tue Nov 24 14:44:21 2020

@author: RyanCalderon

TPLINK handler classes

March 2021 revision:
starting v1.1.0 firmware deployed on TPLINK devices, KLAP authentication protocol was introduced 
and required for security update. This method requires authorization using USERNAME
and PASSWORD used via KASA mobile application to register TPLINK devices
"""


import asyncio
from retrying import retry
import datetime
from statistics import mean, median
#import json
import copy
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
        '''
        Primary function to discover and setup TPLINK devices based on IP address
        
        
        use setNodeList() prior
        '''
        #print(f"Discovered {dev.alias}")
        missingIP = list(set(self.node_ip_list).difference(self.devices.keys()))
        for idx, dev in enumerate(missingIP):
            
            # returns dictionary of Discovered plug
            # key: ip address of PLUG
            # value: :class:`SmartDevice`-derived objects
            try:
                #devices = asyncio.run(Discover.discover(target=dev,authentication=self.kasa_auth, on_discovered=self.createTPLINK))
                asyncio.run(Discover.discover(target=dev,authentication=self.kasa_auth, on_discovered=self.createTPLINK))
                #await Discover.discover(target=dev,authentication=self.kasa_auth, on_discovered=self.createTPLINK)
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
        
        return asyncio.run(self.__queryHS110(ipAddress,thingName=thingName))
    
    def queryHS110_v110(self,plug,thingName=''):
        '''
        utilize TPLinkSmartHomeProtocol handler DISCOVER method, used for firmware v1.1.0 and lower
        :param plug: SmartDevice
        :rtype: dict
        :return: dictonary data for querying SmartDevice
        '''
        return asyncio.run(self.__queryHS110(ipAddress=None,thingName=thingName,smartPlugObj=plug))
        
    async def __queryHS110(self,ipAddress,thingName='',smartPlugObj=None):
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
                
                await plug.update()
                # asyncio.run(plug.update())
                
                
            elif smartPlugObj:
                plug = smartPlugObj
                #ipAddress = plug['host']
            
            stats = await plug.get_emeter_realtime()
            energy_d = await plug.get_emeter_daily()
            energy_m = await plug.get_emeter_monthly()
            # stats = asyncio.run(plug.get_emeter_realtime())
            # energy_d = asyncio.run(plug.get_emeter_daily())
            # energy_m = asyncio.run(plug.get_emeter_monthly())
            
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
                    'state': sysinfo['relay_state']}
                   # 'latitude' : str(sysinfo['latitude']),
                    #'longitude' : str(sysinfo['longitude']),
                    # 'gps' : str(self.systemGeoLocation['location']['lat']) + ', ' + str(self.systemGeoLocation['location']['lng'])
                    # }
            
            plugdata['fields'] = stats
            # human-readable timestamp with timezone UTC
            plugdata['time'] = datetime.datetime.now(datetime.timezone.utc).isoformat(sep=' ')
            # UTC Epoch in milliseconds for database ingestion
            plugdata['ts'] = int(datetime.datetime.now(datetime.timezone.utc).timestamp()*1000)
                        
        except Exception as e:
            print(e)
            #print('communication error :SmartPlug Oject: {}'.format(ipAddress))
        
        return plugdata
        
        
        
class TPLINK_HANLDER():
    '''
    TPLINK_HANDLER helps align multiple devices, in the case data aggregation is needed
    TPLINK_HSxxx designed to be used as SIGNLE data point query, managed in this class
    '''
    
    def __init__(self,node_ip_list = None):
        
        # holds list of IP addresses for each TPLINK device to query
        self.node_ip_list = node_ip_list
        
        # master dict: holds aggregate data from all active TP LINK clients
        self.tp_link_nodes = dict()

        self.systemGeoLocation = {'location':{'lat':'','lng':''}}        
        
        # create TPLINK handler object, needed to return data model
        self.tplink = TPLINK_HSxxx()
        
    def setGeoLocation(self,geo):
        '''
        use external geo location services
        '''
        try:
            self.tplink.systemGeoLocation = geo
            
        except:
            self.tplink.systemGeoLocation = None
        
        return self.tplink.systemGeoLocation
    
    def setNodeList(self,nodelist):
        """ 
        set IP node list
        
        :param nodelist: list of IP address connected to WLAN
        :param type: list of strings
        """
        self.node_ip_list = nodelist
        

    # def query_all(self,thingName=''):
    #     '''
    #     Query ALL TPLINK devices, device list is from self.node_ip_list
    #     use setNodeList() prior to this function
    #     data fields are concatenated in a list for later aggregation. Data structure
    #     is stored via MAC address for each device
    #         {MAC:
    #              dataStream: {
    #                  voltage_mv: [3,5,...],
    #                  current_ma: [5,34,3,...],
    #                  power_mw: [3,4,...]},
    #              lastQuery: {
    #                  voltage_mv: 1,
    #                  current_ma: 3,
    #                  power_mw: 4}}
        
    #     :param thingName: defines IoT name, used to identify gateway
    #     :param type: String
    #     :rtype: None
    #     :return: None
    #     '''
        
    #     self.tplink.setNodeList(self.node_ip_list)
    #     self.tplink.discoverDevices()
        
    #     #(self.tplink.discoverDevices())
        
    #     for ip,plug in self.tplink.devices.items():
        
    #         tpData = self.tplink.queryHS110_v110(plug,thingName)
            
    #         # append data based on TPLINK MAC address
    #         #if tpData:
    #         try:
    #             if tpData['tags']['mac'] not in self.tp_link_nodes:
    #                 self.tp_link_nodes[tpData['tags']['mac']] = {'dataStream':{k: [] for k in tpData['fields'].keys()},
    #                                                             'lastQuery':tpData}
                
                    
    #             self.__append_stats(tpData)
    #         except:
    #             print("Failed to connect: {}".format(ip))
    #             #print("plug: {}".format(plug.mac))

    
    def query_all(self,plugs,thingName=''):
        '''
        Query ALL TPLINK devices, device list is from self.node_ip_list
        use setNodeList() prior to this function
        data fields are concatenated in a list for later aggregation. Data structure
        is stored via MAC address for each device
            {MAC:
                 dataStream: {
                     voltage_mv: [3,5,...],
                     current_ma: [5,34,3,...],
                     power_mw: [3,4,...]},
                 lastQuery: {
                     voltage_mv: 1,
                     current_ma: 3,
                     power_mw: 4}}
        
        :param thingName: defines IoT name, used to identify gateway
        :param type: String
        :rtype: None
        :return: None
        '''
                
        for ip,plug in plugs:
        
            tpData = self.tplink.queryHS110_v110(plug,thingName)
            
            print('{}: {}'.format(ip,tpData))
            # append data based on TPLINK MAC address
            #if tpData:
            try:
                if tpData['tags']['mac'] not in self.tp_link_nodes:
                    self.tp_link_nodes[tpData['tags']['mac']] = {'dataStream':{k: [] for k in tpData['fields'].keys()},
                                                                'lastQuery':tpData}
                
                    
                self.__append_stats(tpData)
            except:
                print("Failed to query: {}".format(ip))
                #print("plug: {}".format(plug.mac))
                
    def query(self,plug,thingName=''):
        '''
        Query ALL TPLINK devices, device list is from self.node_ip_list
        use setNodeList() prior to this function
        data fields are concatenated in a list for later aggregation. Data structure
        is stored via MAC address for each device
            {MAC:
                 dataStream: {
                     voltage_mv: [3,5,...],
                     current_ma: [5,34,3,...],
                     power_mw: [3,4,...]},
                 lastQuery: {
                     voltage_mv: 1,
                     current_ma: 3,
                     power_mw: 4}}
        
        :param thingName: defines IoT name, used to identify gateway
        :param type: String
        :rtype: None
        :return: None
        '''
                
        
        

        try:
            tpData = self.tplink.queryHS110_v110(plug,thingName)
        
            # print('{}: {}'.format(plug.host,tpData))
            # append data based on TPLINK MAC address
        
            if tpData['tags']['mac'] not in self.tp_link_nodes:
                self.tp_link_nodes[tpData['tags']['mac']] = {'dataStream':{k: [] for k in tpData['fields'].keys()},
                                                            'lastQuery':tpData}
            
                
            self.__append_stats(tpData)
        except:
            print("Failed to query: {}".format(plug.host))
            #print("plug: {}".format(plug.mac))
    
    def query_ip(self,ip,thingName=''):
        '''
        Query ALL TPLINK devices, device list is from self.node_ip_list
        use setNodeList() prior to this function
        data fields are concatenated in a list for later aggregation. Data structure
        is stored via MAC address for each device
            {MAC:
                 dataStream: {
                     voltage_mv: [3,5,...],
                     current_ma: [5,34,3,...],
                     power_mw: [3,4,...]},
                 lastQuery: {
                     voltage_mv: 1,
                     current_ma: 3,
                     power_mw: 4}}
        
        :param thingName: defines IoT name, used to identify gateway
        :param type: String
        :rtype: None
        :return: None
        '''
                
        
        

        try:
            tpData = self.tplink.queryHS110(ip,thingName)
        
            # print('{}: {}'.format(plug.host,tpData))
            # append data based on TPLINK MAC address
        
            if tpData['tags']['mac'] not in self.tp_link_nodes:
                self.tp_link_nodes[tpData['tags']['mac']] = {'dataStream':{k: [] for k in tpData['fields'].keys()},
                                                            'lastQuery':tpData}
            
                
            self.__append_stats(tpData)
        except:
            print("Failed to query: {}".format(ip))
            #print("plug: {}".format(plug.mac))
            
    
    def delete_stream(self):
        '''
        erase client node data. Should be done after aggregation and publish
        
        '''
        self.tp_link_nodes = dict()
        
    def aggregate_all(self):
        '''
        aggregate all data fields in data structure
        new data fields: mean, median, max, min, value (last value), n
        updates self variable self.tp_link_nodes
        {MAC:
                 agg: {
                     voltage_mv: {
                         mean: ,
                         median: ,
                         max: ,
                         min: ,
                         value: ,
                         n: },
                     current_mw: {
                         mean: ,
                         median: ,
                         max: ,
                         min: ,
                         value: ,
                         n: }}}
                 dataStream: {
                     voltage_mv: [3,5,...],
                     current_ma: [5,34,3,...],
                     power_mw: [3,4,...]},
                 lastQuery: {
                     voltage_mv: 1,
                     current_ma: 3,
                     power_mw: 4}}
        
        Returns
        -------
        None
        '''
        for mac in self.tp_link_nodes:
            tmp = self.__aggregate_stats(self.tp_link_nodes[mac]['dataStream'])
            
            #
            self.tp_link_nodes[mac]['agg'] = self.tp_link_nodes[mac]['lastQuery']
            
            self.tp_link_nodes[mac]['agg']['fields'].update(tmp)
                    
    def getDevicesData(self):
        '''
        Returns
        -------
        DICT - deep copy (prevent runtime errors)
            data stored since last DELETE, delete_stream()
            {MAC:
                 agg: {
                     voltage_mv: {
                         mean: ,
                         median: ,
                         max: ,
                         min: ,
                         value: ,
                         n: },
                     current_mw: {
                         mean: ,
                         median: ,
                         max: ,
                         min: ,
                         value: ,
                         n: }}}
                 dataStream: {
                     voltage_mv: [3,5,...],
                     current_ma: [5,34,3,...],
                     power_mw: [3,4,...]},
                 lastQuery: {
                     voltage_mv: 1,
                     current_ma: 3,
                     power_mw: 4}}

        '''
        return copy.deepcopy(self.tp_link_nodes)
    
    def __aggregate_stats(self,stats):        
        '''
        
        '''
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
        '''
        internal helper function to append data fields 
        '''
        
        # df = pd.DataFrame(stats['fields'],index=[0])#index=stats['ts'])
        
        # self.tp_link_nodes[stats['tags']['mac']]['dataStream'] = self.tp_link_nodes[stats['tags']['mac']]['dataStream'].append(df)
        
        for k in stats['fields'].keys():
            self.tp_link_nodes[stats['tags']['mac']]['dataStream'][k].append(stats['fields'][k])
        
        # self.tmpData = self.tmpData.append(df)
        
        # for key in stats:
        #     if key not in self.tmpData.keys():
        #         self.tmpData[key] = []
        #     self.tmpData[key].append(stats[key])
        
    
    
