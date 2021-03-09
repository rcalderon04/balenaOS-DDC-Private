# -*- coding: utf-8 -*-
"""
Created on Tue Nov 17 12:44:14 2020

@author: RyanCalderon
"""


from csv import writer, DictWriter
import os.path

def append_list_as_row(file_name, list_of_elem):
    # Open file in append mode
    with open(file_name, 'a+', newline='') as write_obj:
        # Create a writer object from csv module
        csv_writer = writer(write_obj)
        # Add contents of list as last row in the csv file
        csv_writer.writerow(list_of_elem)
        

def append_dict_as_row(file_name, data):
    file_exists = os.path.isfile(file_name)
    
    # Open file in append mode
    with open(file_name, 'a+', newline='') as write_obj:
        
        row = dict()
        
        for key,value in data.items():
            if isinstance(value, dict):
                for nKey, nValue in value.items():
                    #print(nKey)
                    row[nKey] = nValue
            else:
                #print(key)
                row[key] = value
        
        # Create a writer object from csv module
        dict_writer = DictWriter(write_obj,lineterminator='\n', fieldnames=row.keys())
        
        if not file_exists:
            dict_writer.writeheader()  # file doesn't exist yet, write a header
            
        # Add dictionary as wor in the csv
        dict_writer.writerow(row)