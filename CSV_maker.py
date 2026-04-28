import paho.mqtt.client as mqtt
import csv 
import datetime

def addToCsv(temp,humidity,light):
    dt= datetime.datetime.now().replace(microsecond = 0)
    
    with open("plant_data.csv", mode = "a", newline="") as file:
        writer = csv.writer(file)
        
        writer.writerow([temp,humidity,light,dt])
    
    print(f"Data saved: {temp}, {humidity}, {light} at {dt}")
    

def on_connect(client, userdata, flags, reason_code, properties):
    print(f"Connected with result code {reason_code}")
    
    client.subscribe("plant/1")

temp = 0
humidity = 0
light = 0

# The callback for when a PUBLISH message is received from the server.
def on_message(client, userdata, msg):
    print(msg.topic+" "+str(msg.payload))
    message = msg.payload.decode("utf-8") 
    msgSplit = message.split(",")
    print(msgSplit)
    temp = round(float(msgSplit[0]),2)
    humidity = round(float(msgSplit[1]),2)
    light = round(float(msgSplit[2]))
    
    addToCsv(temp,humidity,light) 
    
    
    

mqttc = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
mqttc.on_connect = on_connect
mqttc.on_message = on_message

mqttc.connect("localhost", 1883, 60)

mqttc.loop_forever()