#include <Arduino.h>
#include "BluetoothSerial.h"

BluetoothSerial SerialBT;

const int relayPins[] = {11, 12, 13, 14};
const int relayCount = sizeof(relayPins) / sizeof(relayPins[0]);

void setup() {
  Serial.begin(115200);
  for (int i = 0; i < relayCount; i++) {
    pinMode(relayPins[i], OUTPUT);
    digitalWrite(relayPins[i], LOW); // default OFF
  }

  if (!SerialBT.begin("ESP32_Relay_Controller")) {
    Serial.println("Bluetooth initialization failed");
    while (true) {
      delay(1000);
    }
  }

  Serial.println("ESP32 Relay Bluetooth Interface Ready");
  Serial.println("Connect from PC and send commands like: RELAY1 ON, RELAY2 OFF");
}

void setRelay(int index, bool on) {
  if (index < 0 || index >= relayCount) {
    Serial.printf("Invalid relay index: %d\n", index);
    return;
  }
  digitalWrite(relayPins[index], on ? HIGH : LOW);
  Serial.printf("Relay %d %s\n", index + 1, on ? "ON" : "OFF");
}

void handleCommand(const String &command) {
  String msg = command;
  msg.trim();
  msg.toUpperCase();

  if (msg.length() == 0) {
    return;
  }

  if (msg == "STATUS") {
    for (int i = 0; i < relayCount; i++) {
      int state = digitalRead(relayPins[i]);
      SerialBT.printf("RELAY%d %s\n", i + 1, state == HIGH ? "ON" : "OFF");
    }
    return;
  }

  int relayIndex = -1;
  bool turnOn = false;

  if (msg.startsWith("RELAY")) {
    int spacePos = msg.indexOf(' ');
    if (spacePos > 5) {
      String relayPart = msg.substring(5, spacePos);
      String actionPart = msg.substring(spacePos + 1);

      relayIndex = relayPart.toInt() - 1;
      if (actionPart == "ON") {
        turnOn = true;
      } else if (actionPart == "OFF") {
        turnOn = false;
      } else {
        SerialBT.println("ERROR: Use ON or OFF");
        return;
      }

      if (relayIndex < 0 || relayIndex >= relayCount) {
        SerialBT.println("ERROR: Invalid relay number");
        return;
      }

      setRelay(relayIndex, turnOn);
      SerialBT.printf("OK RELAY%d %s\n", relayIndex + 1, turnOn ? "ON" : "OFF");
      return;
    }
  }

  SerialBT.println("ERROR: Invalid command");
  SerialBT.println("Commands: RELAY<n> ON, RELAY<n> OFF, STATUS");
}

void loop() {
  static String inputBuffer = "";

  while (SerialBT.available()) {
    char c = SerialBT.read();
    if (c == '\r') {
      continue;
    }
    if (c == '\n') {
      handleCommand(inputBuffer);
      inputBuffer = "";
    } else {
      inputBuffer += c;
      if (inputBuffer.length() > 128) {
        inputBuffer = inputBuffer.substring(0, 128);
      }
    }
  }

  // optional serial passthrough for debugging
  if (Serial.available()) {
    SerialBT.write(Serial.read());
  }
}
