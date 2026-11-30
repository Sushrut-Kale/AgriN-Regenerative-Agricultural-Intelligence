#include <Arduino.h>
#include <ArduinoJson.h>
#include <Adafruit_SSD1306.h>
#include <DallasTemperature.h>
#include <HTTPClient.h>
#include <OneWire.h>
#include <WiFi.h>
#include <WiFiClientSecure.h>
#include <Wire.h>
#include <time.h>

#if __has_include("../agrin_wokwi_config.h")
#include "../agrin_wokwi_config.h"
#else
#include "../agrin_wokwi_config.example.h"
#endif

constexpr int PIN_MOISTURE = 34;
constexpr int PIN_PH = 35;
constexpr int PIN_EC = 32;
constexpr int PIN_TEMP = 4;
constexpr int LED_OK = 26;
constexpr int LED_ALERT = 27;
constexpr char VERSION[] = "3.0.0";

OneWire oneWire(PIN_TEMP);
DallasTemperature temperatures(&oneWire);
Adafruit_SSD1306 display(128, 64, &Wire, -1);
bool displayReady = false;
uint32_t sequenceNumber = 0;
String pendingTelemetry;

struct Schedule {
  explicit Schedule(uint32_t period) : interval(period) {}
  uint32_t interval;
  uint32_t due = 0;
  uint32_t retry = 1000;

  bool ready() const { return static_cast<int32_t>(millis() - due) >= 0; }

  void finish(bool retryable) {
    due = millis() + (retryable ? retry : interval);
    retry = retryable ? min(retry * 2, uint32_t(60000)) : 1000;
  }
};

Schedule heartbeat{30000};
Schedule telemetry{15000};
Schedule wifiRetry{15000};

int post(const String &path, const String &body) {
  HTTPClient http;
  WiFiClient local;
  WiFiClientSecure tls;
  String base = AGRIN_BACKEND_URL;
  bool started = false;
  if (base.startsWith("https://") && strlen(AGRIN_ROOT_CA)) {
    tls.setCACert(AGRIN_ROOT_CA);
    started = http.begin(tls, base + path);
  } else if (base == "http://host.wokwi.internal:8000") {
    started = http.begin(local, base + path);
  }
  if (!started) return -1;
  http.setConnectTimeout(4000);
  http.setTimeout(4000);
  http.addHeader("Content-Type", "application/json");
  http.addHeader("X-Device-Token", AGRIN_DEVICE_TOKEN);
  int status = http.POST(body);
  http.end();
  Serial.printf("AgriN HTTP status %d\n", status);
  digitalWrite(LED_OK, status >= 200 && status < 300);
  digitalWrite(LED_ALERT, !(status >= 200 && status < 300));
  return status;
}

bool shouldRetry(int status) {
  return status < 0 || status == 408 || status == 429 || status >= 500;
}

void addMeasurement(JsonArray output, const char *type, const char *key, float value, const char *unit) {
  JsonObject reading = output.add<JsonObject>();
  reading["sensor_type"] = type;
  reading["parameter_name"] = key;
  reading["calibrated_value"] = value;
  reading["unit"] = unit;
  reading["quality"] = "GOOD";
  reading["data_source"] = "SYNTHETIC";
  reading["is_valid"] = true;
}

void collect(const char *timestamp) {
  const float moisture = analogRead(PIN_MOISTURE) * 100.0f / 4095;
  const float ph = 3.0f + analogRead(PIN_PH) * 7.0f / 4095;
  const float ec = analogRead(PIN_EC) * 20.0f / 4095;
  temperatures.requestTemperatures();
  const float temp = temperatures.getTempCByIndex(0);
  JsonDocument payload;
  payload["device_id"] = AGRIN_DEVICE_ID;
  payload["farm_id"] = AGRIN_FARM_ID;
  if (strlen(AGRIN_FIELD_ID)) payload["field_id"] = AGRIN_FIELD_ID;
  payload["timestamp"] = timestamp;
  payload["firmware_version"] = VERSION;
  payload["sequence_number"] = sequenceNumber++;
  payload["device_diagnostics"]["signal_rssi"] = WiFi.RSSI();
  JsonArray readings = payload["measurements"].to<JsonArray>();
  addMeasurement(readings, "SOIL_MOISTURE", "soil_moisture", moisture, "%");
  addMeasurement(readings, "SOIL_PH", "soil_ph", ph, "pH");
  addMeasurement(readings, "SOIL_EC", "soil_ec", ec, "dS/m");
  if (temp >= -10 && temp <= 60) {
    addMeasurement(readings, "SOIL_TEMP", "soil_temperature", temp, "°C");
  }
  serializeJson(payload, pendingTelemetry);
  if (displayReady) {
    display.clearDisplay();
    display.setCursor(0, 0);
    display.println("AgriSense simulation");
    display.printf("Moisture %.1f%%\npH %.2f\nEC %.2f dS/m\n", moisture, ph, ec);
    if (temp >= -10 && temp <= 60) display.printf("Temp %.1f C\n", temp);
    display.display();
  }
}

void setup() {
  Serial.begin(115200);
  pinMode(LED_OK, OUTPUT);
  pinMode(LED_ALERT, OUTPUT);
  temperatures.begin();
  displayReady = display.begin(SSD1306_SWITCHCAPVCC, 0x3c);
  if (displayReady) display.setTextColor(SSD1306_WHITE);
  WiFi.mode(WIFI_STA);
  WiFi.setAutoReconnect(true);
  WiFi.begin("Wokwi-GUEST", "", 6);
  configTime(0, 0, "pool.ntp.org", "time.google.com");
  if (!strlen(AGRIN_DEVICE_ID) || !strlen(AGRIN_DEVICE_TOKEN) || !strlen(AGRIN_FARM_ID)) {
    Serial.println("AgriN credentials are unset. Configure a registered simulation device to transmit.");
  }
}

void loop() {
  delay(50);
  if (WiFi.status() != WL_CONNECTED) {
    if (wifiRetry.ready()) {
      WiFi.reconnect();
      wifiRetry.finish(true);
    }
    return;
  }
  time_t now = time(nullptr);
  if (now < 1704067200) return;  // Wait for NTP before reporting an observation.
  if (!strlen(AGRIN_DEVICE_ID) || !strlen(AGRIN_DEVICE_TOKEN) || !strlen(AGRIN_FARM_ID)) return;
  struct tm utc;
  gmtime_r(&now, &utc);
  char timestamp[25];
  strftime(timestamp, sizeof(timestamp), "%Y-%m-%dT%H:%M:%SZ", &utc);

  if (telemetry.ready()) {
    if (pendingTelemetry.isEmpty()) collect(timestamp);
    const bool retry = shouldRetry(post("/api/telemetry/ingest", pendingTelemetry));
    if (!retry) pendingTelemetry = "";
    telemetry.finish(retry);
  }
  if (heartbeat.ready()) {
    JsonDocument payload;
    payload["timestamp"] = timestamp;
    payload["firmware_version"] = VERSION;
    payload["signal_rssi"] = WiFi.RSSI();
    payload["uptime_seconds"] = millis() / 1000;
    payload["free_memory_bytes"] = ESP.getFreeHeap();
    String body;
    serializeJson(payload, body);
    heartbeat.finish(shouldRetry(post(String("/api/devices/") + AGRIN_DEVICE_ID + "/heartbeat", body)));
  }
}
