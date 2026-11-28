/*
 * Nœud IoT ESP8266 / ESP32 — Projet 10 : Honeypot IoT & IDS IA
 *
 * Mode NORMAL  : publie toutes les 5 s sur iot/esp32/telemetry la température et
 *                l'humidité du DHT11 (valeur simulée et signalée si absent)
 *                (LED : flash bref à chaque envoi)
 * Mode FLOOD   : simule un objet compromis (botnet type Mirai) en envoyant des
 *                rafales MQTT à haute fréquence sur iot/esp32/attack_flood
 *                (LED : clignotement rapide)
 *
 * Un appui court sur le bouton BOOT (GPIO 0) bascule NORMAL <-> FLOOD.
 * (Plus pratique que de maintenir le bouton pendant une capture ou la démo.)
 *
 * Bibliothèques : carte « esp8266 » ou « esp32 » + PubSubClient (Nick O'Leary)
 * Moniteur série : 115200 bauds
 *
 * DHT11 : VCC -> 3V3, GND -> GND, DATA -> GPIO 5 (broche « D1 » sur NodeMCU).
 * Module 4 broches nu : ajouter une résistance de 10 kΩ entre DATA et 3V3.
 */
#ifdef ESP8266
  #include <ESP8266WiFi.h>
#else
  #include <WiFi.h>
#endif
#include <PubSubClient.h>

// --- PARAMÈTRES : à adapter dans secrets.h (voir secrets.example.h) ---
#include "secrets.h"
const char* WIFI_SSID = SECRET_WIFI_SSID;
const char* WIFI_PASS = SECRET_WIFI_PASS;
const char* MQTT_HOST = SECRET_MQTT_HOST;  // IP de la passerelle
const int   MQTT_PORT = 1883;

const int BOOT_BTN_PIN = 0;  // bouton FLASH (ESP8266) ou BOOT (ESP32)
const int LED_PIN      = 2;  // LED intégrée
const int DHT_PIN      = 5;  // DATA du DHT11 (D1 sur NodeMCU)

// La LED intégrée de l'ESP8266 est inversée (allumée à l'état bas)
#ifdef ESP8266
  const int LED_ON = LOW,  LED_OFF = HIGH;
#else
  const int LED_ON = HIGH, LED_OFF = LOW;
#endif

WiFiClient espClient;
PubSubClient client(espClient);

bool floodMode = false;
unsigned long lastMsg = 0;
unsigned long lastReconnect = 0;
unsigned long floodSeq = 0;
int lastBtn = HIGH;
unsigned long lastBtnChange = 0;

// Attend la fin d'un niveau sur la ligne DHT11 ; false si délai dépassé
bool attendreFin(int niveau, unsigned long maxUs) {
  unsigned long t = micros();
  while (digitalRead(DHT_PIN) == niveau) {
    if (micros() - t > maxUs) return false;
  }
  return true;
}

// Lecture directe du DHT11 (40 bits + somme de contrôle), sans bibliothèque
bool lireDHT11(float &temp, float &hum) {
  uint8_t d[5] = {0, 0, 0, 0, 0};
  pinMode(DHT_PIN, OUTPUT);
  digitalWrite(DHT_PIN, LOW);
  delay(20);                       // signal de démarrage
  pinMode(DHT_PIN, INPUT_PULLUP);
  noInterrupts();                  // les durées se mesurent en microsecondes
  bool ok = attendreFin(HIGH, 100) && attendreFin(LOW, 120) && attendreFin(HIGH, 120);
  for (int i = 0; ok && i < 40; i++) {
    ok = attendreFin(LOW, 100);
    unsigned long t = micros();
    ok = ok && attendreFin(HIGH, 120);
    if (micros() - t > 45) d[i / 8] |= 0x80 >> (i % 8);   // impulsion longue = 1
  }
  interrupts();
  if (!ok || (uint8_t)(d[0] + d[1] + d[2] + d[3]) != d[4]) return false;
  hum = d[0] + d[1] * 0.1;
  temp = d[2] + (d[3] & 0x7F) * 0.1;
  if (d[3] & 0x80) temp = -temp;
  return true;
}

void setup_wifi() {
  Serial.printf("\nConnexion Wi-Fi à %s", WIFI_SSID);
  WiFi.mode(WIFI_STA);
  WiFi.begin(WIFI_SSID, WIFI_PASS);
  while (WiFi.status() != WL_CONNECTED) {
    delay(500);
    Serial.print(".");
  }
  Serial.printf("\nConnecté ! IP de la carte : %s  (à reporter dans lab.env : ESP32_IP)\n",
                WiFi.localIP().toString().c_str());
}

void callback(char* topic, byte* payload, unsigned int length) {
  Serial.print("Commande reçue [");
  Serial.print(topic);
  Serial.print("] : ");
  for (unsigned int i = 0; i < length; i++) Serial.print((char)payload[i]);
  Serial.println();
}

// Reconnexion non bloquante : si la passerelle nous a isolés (iptables),
// l'ESP32 continue de tourner et réessaie toutes les 3 s.
bool reconnect() {
  Serial.print("Connexion au broker MQTT... ");
  // Identifiant unique par carte : deux cartes peuvent fonctionner ensemble
  String id = "sensor-" + WiFi.macAddress();
  if (client.connect(id.c_str())) {
    Serial.println("OK");
    client.subscribe("iot/esp32/cmd");
    return true;
  }
  Serial.printf("échec rc=%d (isolé par l'IDS ?)\n", client.state());
  return false;
}

void checkButton() {
  int btn = digitalRead(BOOT_BTN_PIN);
  if (btn != lastBtn && millis() - lastBtnChange > 50) {  // anti-rebond
    lastBtnChange = millis();
    lastBtn = btn;
    if (btn == LOW) {
      floodMode = !floodMode;
      Serial.println(floodMode ? ">>> MODE FLOOD (objet compromis) ACTIVÉ"
                               : ">>> Retour au mode NORMAL");
    }
  }
}

void setup() {
  Serial.begin(115200);
  pinMode(BOOT_BTN_PIN, INPUT_PULLUP);
  pinMode(LED_PIN, OUTPUT);
  digitalWrite(LED_PIN, LED_OFF);
  setup_wifi();
  client.setServer(MQTT_HOST, MQTT_PORT);
  client.setCallback(callback);
}

void loop() {
  checkButton();

  if (WiFi.status() != WL_CONNECTED) {
    WiFi.reconnect();
    delay(500);
    return;
  }
  if (!client.connected()) {
    digitalWrite(LED_PIN, (millis() / 1000) % 2);  // clignotement lent = hors ligne
    if (millis() - lastReconnect > 3000) {
      lastReconnect = millis();
      reconnect();
    }
    return;
  }
  client.loop();

  if (floodMode) {
    // Rafale de 40 messages espacés de 15 ms : trafic anormal haute fréquence
    for (int i = 0; i < 40 && client.connected(); i++) {
      String p = "{\"device\":\"esp32-01\",\"flood_seq\":" + String(floodSeq++) + "}";
      client.publish("iot/esp32/attack_flood", p.c_str());
      digitalWrite(LED_PIN, i % 2);
      client.loop();
      checkButton();
      delay(15);
    }
    delay(200);
    return;
  }

  // Trafic légitime : 1 mesure toutes les 5 secondes
  if (millis() - lastMsg > 5000) {
    lastMsg = millis();
    float temp, hum;
    bool reel = lireDHT11(temp, hum);
    if (!reel) {                       // capteur absent ou illisible
      temp = 22.0 + (random(-20, 20) / 10.0);
      hum = 50.0 + random(-50, 50) / 10.0;
    }
    String payload = "{\"device\":\"esp32-01\",\"temp\":" + String(temp, 1) +
                     ",\"hum\":" + String(hum, 1) +
                     ",\"capteur\":\"" + (reel ? "dht11" : "simule") + "\"" +
                     ",\"rssi\":" + String(WiFi.RSSI()) + "}";
    client.publish("iot/esp32/telemetry", payload.c_str());
    Serial.println("Publié (normal) : " + payload);
    digitalWrite(LED_PIN, LED_ON);
    delay(50);
    digitalWrite(LED_PIN, LED_OFF);
  }
}
