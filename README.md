# balenaOS-DDC
 
Enviornment variables
- define in DOCKER template or deployment OS
AWS_ENDPOINT
- AWS IoT Core endpoint URL
AWS_PORT
- AWS IoT Core port
AWS_PRIVATE_CERT
- AWS IoT Core Thing private X.509 certificate
AWS_ROOT_CERT
- AWS root certificate
AWS_THING_CERT
- AWS IoT Core Thing X.509 certificate
AWS_THING_NAME
- UUID for gateway (AWS Thing), user defined string
BATTERY_DESIGN_CAPACITY
- battery mAh capacity to calibrate hardware "fuel guage" 
BATTERY_MAX_CHARGE
- maximum battery charge [%], user defined
BATTERY_SAFE_SHUTDOWN_LEVEL
- minimum battery level, soft shutdown of docker application
FAN_FAST_THRES_TEMP
- temperature threshold for fan speed, fast 
FAN_SLOW_THRES_TEMP
- temperature threshold for fan speed, slow. Below this Fan is off
PMS_QUERY_INTERVAL_S
- reporting interval for power management system of gateway
TPLINK_PUBLISH_INTERVAL_S
- reporting interval for aggregated TPLINK data stream
TPLINK_QUERY_INTERVAL_S
- internal query interval for TPLINK data stream. TPLINK_PUBLISH_INTERVAL_S / TPLINK_QUERY_INTERVAL_S = N number of data points used for aggregation

AWS IoT MQTT data structure (JSON data packet)
thingName : gateway unique identifier 
plugName: TP-Link plug unique identifier 

MQTT topic: data/ddc/ePlug/{thingName}/{plugName}

measurement			Data structure type identifier	String
ts			Unix-epoch timestamp (GMT)	int
time			String timestamp (yyyy-mm-dd hh:MM:ss.ssssss+ZZ:ZZ)	String
tags	plugName		TPLINK plug ID	String
	thingName		Gateway ID	String
	mac		Mac address	String
	rssi			
	state		Plug switch status [0,1-on]	Int

	gps		Global positioning system (latitude, longitude)	String
fields	voltage_mv		Tplink plug mains voltage (mV)	
		mean	Aggregate mean	Float
		median	Aggregate median	Float
		min	Aggregate min	Float
		max	Aggregate max	Float
		value 	Last value	Float
		n 	Number of values used to compute aggregate	int
	current_ma		Tplink plug current to load (mA)	
		mean	Aggregate mean	Float
		median	Aggregate median	Float
		min	Aggregate min	Float
		max	Aggregate max	Float
		value 	Last value	Float
		n 	Number of values used to compute aggregate	int
	power_mw		Tplink plug power to load (mW)	
		mean	Aggregate mean	Float
		median	Aggregate median	Float
		min	Aggregate min	Float
		max	Aggregate max	Float
		value 	Last value	Float
		n 	Number of values used to compute aggregate	int
	total_wh		Tplink plug total energy [Wh] delivered (cumulative sum)	
		mean	Aggregate mean	Float
		median	Aggregate median	Float
		min	Aggregate min	Float
		max	Aggregate max	Float
		value 	Last value	Float
		n 	Number of values used to compute aggregate	int
	daily_kwh		Tplink plug energy delivered this calendar day [kWh]	
		mean	Aggregate mean	Float
		median	Aggregate median	Float
		min	Aggregate min	Float
		max	Aggregate max	Float
		value 	Last value	Float
		n 	Number of values used to compute aggregate	int
	monthly_kwh		Tplink plug energy delivered this calendar month [kWh]	
		mean	Aggregate mean	Float
		median	Aggregate median	Float
		min	Aggregate min	Float
		max	Aggregate max	Float
		value 	Last value	Float
		n 	Number of values used to compute aggregate	int




MQTT topic: data/ddc/pms/{thingName}
measurement		Data structure type identifier	String
ts		Unix-epoch timestamp (GMT)	int
time		String timestamp (yyyy-mm-dd hh:MM:ss.ssssss+ZZ:ZZ)	String
tags	thingname	Gateway ID	String
	gps	Global positioning system (latitude, longitude)	String
fields	pms_input_temp	[C] board level temperature sensor	float
	pms_input_voltage	[V] voltage from power adaptor	Float
	pms_input_current	[A] current from external power adaptor	Float
	pms_input_power	[W] power from external power adaptor	Float
	pms_system_temp	[C] temperature of gateway CPU	Float
	pms_system_voltage	[V] voltage at gateway input 
	Float
	pms_system_current	[A] current consumed by gateway system	Float
	pms_system_power	[W] power consumed by gateway system	Float
	pms_working_mode	Power and adaptor status [0-battery powered, 1-adaptor powered, 2-adaptor powered and fully charged]	Int
	battery_temp	[C] battery temperature (PCB mounted sensor)
	Float
	battery_voltage	[V] battery voltage	Float
	battery_current	battery current (source or sink) [mA]	Float
	battery_power	[W] battery power (source or sink)	Float
	battery_level	[%] battery charge level	Float
	battery_health	[0-100]Texas Instruments impedance calculation to define “health”	Float
	pms_fan_health	binary good or bad	Float
	pms_fan_speed	[RPM] fan speed	Float
