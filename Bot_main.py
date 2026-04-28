import discord
from discord.ext import commands, tasks
import paho.mqtt.client as mqtt
import asyncio
import pandas as pd
import matplotlib.pyplot as plt
import io 
from datetime import datetime, time

# --- Configuration ---
TOKEN = 'apitoken'
CHANNEL_ID =   # with your channel ID
MQTT_BROKER = "localhost"       
MQTT_TOPIC = "plant/1"

# Thresholds for stats [low end , high end]
tempThresh = [18,26]
humidTresh = [60,90]
LightTresh = [1600,5000]

# Discord Bot Setup 
intents = discord.Intents.default()
bot = commands.Bot(command_prefix="!", intents=intents)

# MQTT Logic
def on_message(client, userdata, msg):
    
    postMsg = ""
    
    print(msg.topic+" "+str(msg.payload))
    message = msg.payload.decode("utf-8") 
    msgSplit = message.split(",")
    print(msgSplit)
    
    temp = round(float(msgSplit[0]),2)
    humidity = round(float(msgSplit[1]),2)
    light = round(float(msgSplit[2]))
    try: 
        if temp >= tempThresh[0] and temp <= tempThresh[1] and humidity >= humidTresh[0] and humidity <= humidTresh[1] and light >= LightTresh[0] and light <= LightTresh[1]:
            coro = send_normal_alert(temp,humidity,light)
            bot.loop.create_task(coro)
        
        else:
            
            alert_msg = stat_Check(temp, humidity, light, postMsg)
            coro = send_alert(alert_msg)
            bot.loop.create_task(coro)

        asyncio.run_coroutine_threadsafe(coro, bot.loop)
    except Exception as e:
        print(f"Error in on_message: {e}")    

        
        
def stat_Check(temp,humid,light,msg):
    
    if temp < tempThresh[0]:
        msg += f"⚠️ Your plants temperature is too low: {temp}° \n"
    
    elif temp > tempThresh[1]: 
        msg += f"⚠️ Your plants temperature is too high: {temp}° \n"
    
    else:
        msg += f"🟢 Temperature: {temp}° \n"
    
    if humid < humidTresh[0]:
        msg += f"⚠️ The humidity around your plant is too low: {humid}% \n"
    
    elif humid > humidTresh[1]: 
        msg += f"⚠️ The humidity around your plant is too high: {humid}% \n"
    
    else:
        msg += f"🟢 Humidity: {humid}% \n"
    
    if light < LightTresh[0]:
        msg += f"⚠️ Your plant is getting too little light: {light} lux \n"
    
    elif light > LightTresh[1]: 
        msg += f"⚠️ Your plant is getting to much light: {light} lux \n"
    
    else:
        msg += f"🟢 Light: {light} lux \n"
    
    return msg
    
    
    
    

async def send_alert(msg):
    channel = bot.get_channel(CHANNEL_ID)
    if channel:
        await channel.send(f"@everyone \n **Alert:** Somthing is not right with your plant! \n {msg}")
        
async def send_normal_alert(temp,humid,light):
    channel = bot.get_channel(CHANNEL_ID)
    if channel:
        await channel.send(f"🪴 All looks good! Current stats: \n Temperature: {temp}° \n Humidity: {humid}% \n Light: {light} lux")

def create_plot_buffer(df, column, title):
    """Generates a plot and returns an io.BytesIO buffer."""
    plt.figure(figsize=(8, 4))
    plt.plot(df['Date/time'], df[column], marker='o', color='green')
    plt.title(f"{title} - {datetime.now().strftime('%Y-%m-%d')}")
    plt.xlabel("Time")
    plt.ylabel(column)
    plt.grid(True)
    plt.xticks(rotation=45)
    plt.tight_layout()

    buf = io.BytesIO()
    plt.savefig(buf, format='png')
    buf.seek(0)
    plt.close()
    return buf

# Define the scheduled task
# This will run once every day at 23:55 (11:55 PM)
@tasks.loop(time=time(hour=23, minute=55))
async def daily_report():
    channel = bot.get_channel(CHANNEL_ID)

    try:
        # Load data
        df = pd.read_csv('plant_data.csv', skiprows=1, 
                         names=['Temp (c)', 'Humidity (%)', 'Light (Lux)', 'Date/time'])
        df['Date/time'] = pd.to_datetime(df['Date/time'])
        
        print(type(df['Date/time']))
        
        # Filter for today's data
        today = datetime.now().date()
        day_data = df[df['Date/time'].dt.date == today].sort_values('Date/time')

        if day_data.empty:
            await channel.send(f"No data recorded for {today}.")
            return

        #Create plot buffers
        temp_buf = create_plot_buffer(day_data, 'Temp (c)', 'Temperature ($^\circ C$)')
        humid_buf = create_plot_buffer(day_data, 'Humidity (%)', 'Humidity (%)')
        light_buf = create_plot_buffer(day_data, 'Light (Lux)', 'Light Intensity (Lux)')

        # Create Discord File objects from buffers
        files = [
            discord.File(temp_buf, filename="temp.png"),
            discord.File(humid_buf, filename="humidity.png"),
            discord.File(light_buf, filename="light.png")
        ]

        #Send to Discord
        await channel.send(content=f"**Daily Plant Report for {today}**", files=files)
        print("Report sent successfully.")

    except Exception as e:
        print(f"Error generating report: {e}")



mqtt_client = mqtt.Client()
mqtt_client.on_message = on_message

@bot.event
async def on_ready():
    print(f'Logged in as {bot.user}')
    
    channel = bot.get_channel(CHANNEL_ID)
    if channel:
        await channel.send(f"Bot online redy for plant data")
    
    # Initialize MQTT Client after bot is ready
    try:
        mqtt_client.connect(MQTT_BROKER, 1883, 60)
        mqtt_client.subscribe(MQTT_TOPIC)
        # Start the MQTT loop in a background thread
        mqtt_client.loop_start()
    except Exception as e:
        print(f"MQTT Connect Error: {e}")
    
    if not daily_report.is_running():
        daily_report.start()
        
    #await daily_report()
    
    

bot.run(TOKEN)