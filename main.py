import network
from time import sleep
from picozero import pico_led
import machine
import rp2
import sys
import time
from umqtt.simple import MQTTClient
import dht
import gc


ssid = "Test"
password = "12345678"


#MQtt 
Broker = "255.255.255.255"
Client_id = "pico_2w_client_001"
topic = b"plant/1"
port = 8883

#tamp sensor
DHT22_PIN = 3 #Device pin
DHT22 = dht.DHT22(machine.Pin(DHT22_PIN)) #Initialize the DHT22 sensor

#Light sensor

# I2C setup for Pico 2 (GP0=SDA, GP1=SCL)
i2c = machine.I2C(0, sda=machine.Pin(0), scl=machine.Pin(1), freq=100000)

# BH1750 Address is usually 0x23
ADDR = 0x23

def get_lux():
    # Send power on command and continuous high-res mode
    i2c.writeto(ADDR, b'\x01') # Power on
    i2c.writeto(ADDR, b'\x10') # High Res Mode
    time.sleep(0.2)
    
    data = i2c.readfrom(ADDR, 2)
    # Convert 2 bytes of data to lux
    lux = (data[0] << 8 | data[1]) / 1.2
    return lux

#Connect to WLAN
wlan = network.WLAN(network.STA_IF)
wlan.active(True)

def connect():
    #print(wlan.scan())
    wlan.connect(ssid, password)
    while wlan.isconnected() == False:
        print('Waiting for connection...\n')
        
        sleep(1)
    print(wlan.ifconfig())
    
    if wlan.isconnected() == True:
        pico_led.blink()
    
def sub_cb(topic, msg):
    print(f"Received: {msg.decode()} on topic: {topic.decode()}")



connect()

def getDataAndPublish():
    #Clean up RAM immediately to prevent socket errors
    gc.collect()
    
    try:
        # Measure Sensors first so we spend less time "connected"
        DHT22.measure()
        t, h = DHT22.temperature(), DHT22.humidity()
        l = get_lux()
        payload = f"{t},{h},{l:.2f}"
        
        #Ensure Wi-Fi is actually healthy
        if not wlan.isconnected():
            connect()
            
        print(f"Connecting to {Broker}...")
        
        Create a fresh client and attempt connection
        # NOTE: If your broker requires SSL on 8883, add: ssl=True
        c = MQTTClient(Client_id, Broker, port=1883, keepalive=30) 
        
        c.connect(clean_session=True)
        c.publish(topic, payload)
        c.disconnect()
        
        print("Success: Data Published")

    except OSError as e:
        print(f"Network/Sensor Error ({e.args[0]}): Skipping this hour.")
    except Exception as e:
        print(f"General Error: {e}")
        
def syncTime():
    
    try:
        ntptime.settime()
        print("Local time after sync:", time.localtime())
    except:
        print("Error syncing time")
        
syncTime()
    
try:
    # If using Port 8883, you usually need this:
    #client = MQTTClient(Client_id, Broker, port=8883, ssl=True)
    
    client = MQTTClient(Client_id, Broker, keepalive = 60)
    client.set_callback(sub_cb)
    
    client.connect()
    print("Connected to the broker")
    
    getDataAndPublish()
    
except Exception as e:
    print(f"Error: {e}")
    
while True:
    
    if wlan.isconnected() == False:
        connect()
    
    now = time.localtime()
    
    # now[3]=hour, now[4]=minute, now[5]=second
    if now[3] == 0 and now[4] == 0: #and now[5] == 0:
        syncTime()
        time.sleep(61)
    
    if now[4] % 15 ==0: #0 and now[4] == 0\:
        getDataAndPublish()
        time.sleep(61) # Avoid double-triggering within the same second
    
    try:
        client.ping()
    except:
        pass
    
    time.sleep(5) 
     
    
    

