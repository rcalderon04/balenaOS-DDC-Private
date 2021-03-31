# -*- coding: utf-8 -*-
"""
Created on Tue Mar 23 17:49:33 2021

@author: RyanCalderon
"""

import threading
from kasa import Auth, Discover
from time import sleep
import asyncio
import copy

class tplinkScanner(threading.Thread):
    '''
    tplinkScanner: continually iterates through IP LIST (either callable or static)
    to authenticate and create :class:SmartPlug objects for future queries
    
    getDevices() returns dictionary of active connections
    '''
    
    def __init__(self, ip_list_callback=None,iface='wlan0',connection_timeout=5):
        '''
        ip_list_callback:
            Callable or List
                Callable returns list of strings that represent IP address
                List is list of strings that represent IP address
                
        iface:
            string
                network interface name, used as parameter with ip_list_callback(iface)
        connection_timeout
            int
                timeout (seconds) given to ping TPLINK plug on network
        '''

        threading.Thread.__init__(self)
        
        if (type(ip_list_callback) is list or callable(ip_list_callback)):
            self.iface = iface
            pass
        else:
            raise Exception('Type error')
        # # filtered devices by MAC ADDRESS
        # self.scanMacFilter = scanMacFilter
        
        # # Scanner class constructor
        # self.scanner = Scanner().withDelegate(ScanDelegate())
        self.ip_list_callback = ip_list_callback
        
        # self.node_ip_list = node_ip_list
        self.node_info = None
        
        # Kasa KLAP authentication credentials
        self.kasa_auth = Auth(user='rcalderon@intven.com',password='IV-LAB-FOREVER')
        
        # device object storage {IP: {SmartPlug},...}
        self.devices = dict()
        self.__devices = dict()
        
        self.connection_timeout = connection_timeout
        
        # threading STOP flag
        self._stop_event = threading.Event()
        

    def run(self):
        # reset threading flag
        self._stop_event.clear()

        
        while True:

            # check for threading flag
            if self._stop_event.is_set():
                break
                #return
            
            if callable(self.ip_list_callback):
                node_ip_list = self.ip_list_callback(self.iface)
            else:
                node_ip_list = self.ip_list_callback
                
            # self.devices = dict()
            #ip_list_to_plug = list(set(node_ip_list).difference(self.devices.keys()))
            for idx, dev in enumerate(node_ip_list):
                try:
                    # returns dictionary of Discovered plug
                    # key: ip address of PLUG
                    # value: :class:`SmartDevice`-derived objects
                    
                    #t = asyncio.run(Discover.discover(target=dev,authentication=self.kasa_auth,timeout=self.connection_timeout))
                    asyncio.run(self.discoverDevices(dev,self.connection_timeout))
                        
                except:
                    print(dev + ' undiscoverable')
                        
                            
            # self.__devices = self.devices
            
            # remove DEVICES if not listed in node_ip_list (active ip connection)
            missingIP = list(set(self.devices.keys()).difference(node_ip_list))
            for ip in missingIP:
                self.devices.pop(ip,None)
                
    
    async def createTPLINK(self,dev):
        # append Discoverd SmartDevice object to dictonary, key is IP address
        self.devices[dev.host] = dev

    async def discoverDevices(self,dev,timeout=3):
        '''
        Primary function to discover and setup TPLINK devices based on IP address
        '''
        try:
            # returns dictionary of Discovered plug
            # key: ip address of PLUG
            # value: :class:`SmartDevice`-derived objects
            #asyncio.run(Discover.discover(target=dev,authentication=self.kasa_auth, on_discovered=self.createTPLINK,timeout=timeout))
            if not (await Discover.discover(target=dev,authentication=self.kasa_auth, on_discovered=self.createTPLINK,timeout=timeout)):
            #     # remove `SmartDevice` from device DICT to prevent queries
            #     # does not raise KeyError
                self.devices.pop(dev,None)
                
        except:
            print(dev + ' undiscoverable')
                
    def getDevices(self):
        '''
        Returns
        -------
        DICT - deep copy (prevent runtime errors, thread safe)
            Authenticated device connections
            key: IP address (string)
            value: :class: SmartPlug -- Kasa SmartDevice :class: derived
            {IP (string): {
                SmartPlug (obj)},...
            }

        '''
        return copy.copy(self.devices)
        #return copy.deepcopy(self.devices)
        
    def stopped(self):
        return self._stop_event.isSet()
    
    def stop(self):
        # set threading flag
        self._stop_event.set()  
        
