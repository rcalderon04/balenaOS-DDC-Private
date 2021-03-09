# -*- coding: utf-8 -*-
"""
Created on Mon Nov 16 10:11:47 2020

@author: RyanCalderon
"""

import tables
#import pandas as pd

class pytableHandler():
    def __init__(self,file_path=''):
        self.h5TableName = file_path + 'ePlugTable.h5'
        self.h5file = ''
        self.rootFilePath = file_path
        self.pyTable = ''

        
    def openh5file(self):
        self.h5file = tables.open_file(self.h5TableName, mode="a", title="ePlug")
        if "/ePlugData" in self.h5file:
            #print("Quotes already exists in the file {hdf_file}")
            self.pyTable = self.h5file.root.ePlugData
        else:
            self.pyTable = self.h5file.create_table('/', 'ePlugData', ePlug, "ePlug readout")
        
    def appendToFile(self,data):
        row = self.pyTable.row
        for key,value in data.items():
            if isinstance(value, dict):
                for nKey, nValue in value.items():
                    print(nKey)
                    row[nKey] = nValue
            else:
                print(key)
                row[key] = value
        row.append()
        self.pyTable.flush()
        
    def closeFile(self):
        self.h5file.close()
        
#    def readFileIntoDataFrame(self):
#        #return pd.HDFStore(self.h5TableName)
#        table = self.h5file.root.ePlugData
#        return pd.DataFrame.from_records(table.read())

        #return pd.read_hdf('ePlugTable.h5')
        
'''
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
                power_mw        measured load power
                current_ma      measured load current A RMS
                voltage_mv      measured V RMS
            time                UTC iso format (YYYYMMDD HHMMSS)
            ts                  UTC epoch format
'''

class ePlug(tables.IsDescription):
    plugName = tables.StringCol(32)
    thingName = tables.StringCol(32)
    mac = tables.StringCol(32)
    gps = tables.StringCol(32)
    daily_kWh = tables.Float64Col()
    monthly_kWh = tables.Float64Col()
    power_mw = tables.Float64Col()
    current_ma = tables.Float64Col()
    voltage_mv = tables.Float64Col()
    time = tables.StringCol(32)
    ts = tables.Float64Col()
    measurement = tables.StringCol(32)


#        data = {'tags': {'plugName': 'TP',
#          'thingName': 'eplug',
#          'mac': '45:BE:34',
#          'gps': '33.23241, 3.1234'},
#         'fields': {'daily_kWh': 543,
#          'monthly_kWh': 456,
#          'power_mw': 4534,
#          'current_ma': 3425,
#          'voltage_mv': 3424},
#         'ts': 463534535,
#         'time': '20200412 333432'}
    
#class fields(tables.IsDescription):
#    daily_kWh = tables.Float64Col()
#    monthly_kWh = tables.Float64Col()
#    power_mw = tables.Float64Col()
#    current_ma = tables.Float64Col()
#    voltage_mv = tables.Float64Col()
#
#class tags(tables.IsDescription):
#    plugName = tables.StringCol(16)
#    thingName = tables.StringCol(16)
#    mac = tables.StringCol(16)
#    gps = tables.StringCol(16)
#
#class ePlug(tables.IsDescription):
#    measurement = tables.StringCol(16)
#    time = tables.StringCol(16)
#    ts = tables.Float64Col()
#    tags = tags()
#    fields = fields

#h5file = open_file("tutorial1.h5", mode="w", title="Test file")
#table = h5file.create_table('/', 'readout', Particle, "Readout example")
#
#table = h5file.root.detector.readout
#particle = table.row
#for i in xrange(10, 15):
#particle.append()
#table.flush()
#
#h5file.close()