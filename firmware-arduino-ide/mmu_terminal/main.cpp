// MMU Room Terminal firmware (ESP32, Arduino framework) - v1.3.0
// Compiles on ESP32 Arduino core 2.0.x AND 3.x (LED PWM calls are chosen automatically).
//
// Flow (UC3/UC4): tap card -> POST /api/swipe -> the server decides IN or OUT:
//   first tap  = AUTHORIZED (sign in)   second tap by the same lecturer = SIGNED OUT
// If the server cannot be reached, the terminal checks its cached timetable, saves the tap to flash with an
// RTC timestamp, and uploads it when the network returns (NFR2).
//
// ---------------------------------------------------------------- SIGNALS
//   Result            LCD row 0          LED                      Buzzer
//   Signed IN         AUTHORIZED (IN)    solid GREEN              1 beep
//   Signed OUT        SIGNED OUT         solid CYAN               2 short beeps
//   Not on timetable  UNAUTHORIZED       blinking AMBER           3 quick beeps
//   Saved offline     OFFLINE*           solid AMBER              short + long beep
//   Rejected / error  CARD REJECTED      blinking RED             1 long beep
//   Idle, online      Tap your card      short green flash / 3 s  -
//   Idle, offline     OFFLINE - tap ok   slow blue blink          -
//   Key error         KEY ERROR          slow red blink           -
//   A trailing * on row 0 means the tap was saved offline.
//
// Optional settings (put them in config.h, or leave the defaults below):
//   #define LED_COMMON_ANODE 1   // RGB LED whose long leg goes to 3V3 (default 0 = common cathode, long leg to GND)
//   #define RTC_IS_DS1307    1   // you have a DS1307 / HW-111 module (default 0 = DS3231)
//   #define STARTUP_SELFTEST 0   // 1 (default) = flash red/green/blue and beep once at power-up

#include <Arduino.h>
#include <WiFi.h>
#include <WiFiClientSecure.h>
#include <HTTPClient.h>
#include <SPI.h>
#include <Wire.h>
#include <MFRC522.h>
#include <LiquidCrystal_I2C.h>
#include <RTClib.h>
#include <ArduinoJson.h>
#include <LittleFS.h>
#include <esp_system.h>
#include <vector>
#include <time.h>
#include "config.h"

#ifndef LED_COMMON_ANODE
#define LED_COMMON_ANODE 0
#endif
#ifndef RTC_IS_DS1307
#define RTC_IS_DS1307 0
#endif
#ifndef STARTUP_SELFTEST
#define STARTUP_SELFTEST 1
#endif

#define FW_VERSION "1.3.0"
#define CACHE_FILE "/cache.json"
#define QUEUE_FILE "/queue.txt"
#define QUEUE_TMP  "/queue.tmp"
#define MIN_VALID_EPOCH 1700000000UL
#define FLUSH_BUDGET_MS 8000UL         // never block the terminal longer than this while uploading the queue

// ------------------------------------------------------------------ hardware objects
MFRC522 rfid(PIN_RFID_SS, PIN_RFID_RST);
LiquidCrystal_I2C lcd(LCD_ADDR, LCD_COLS, LCD_ROWS);
#if RTC_IS_DS1307
RTC_DS1307 rtc;
#else
RTC_DS3231 rtc;
#endif
bool rtcFound = false;

// ------------------------------------------------------------------ state
struct Slot {
  String name, course;
  uint32_t start = 0, end = 0;     // seconds since local midnight
  std::vector<String> uids;        // active card UIDs of the lecturer
};
std::vector<Slot> slots;
uint32_t cacheVersion = 0;
String cacheDate = "";
uint32_t graceSec = 900;
int32_t tzOffset = TZ_OFFSET_SEC;

bool online = false;               // result of the last server call
int lastHbCode = 0;                // HTTP code of the last heartbeat (-1 = unreachable, 0 = none yet)
String occupantUid = "";           // who we believe is inside (used only for offline sign-out)
uint16_t queueLen = 0;
String lastUid = "";
unsigned long lastUidAt = 0, lastHb = 0, lastIdleDraw = 0, lastReaderCheck = 0, resultUntil = 0;
String lcdLines[4];

// ------------------------------------------------------------------ crash guard
// If the firmware crashes 3 times in a row, "safe mode" skips the timetable sync and the queue upload
// (the heaviest network work) so the terminal still boots and can take swipes instead of rebooting forever.
RTC_NOINIT_ATTR uint32_t crashMagic;
RTC_NOINIT_ATTR uint32_t crashCount;
bool safeMode = false;

void crashGuardInit() {
  if (crashMagic != 0xC0FFEE11UL) { crashMagic = 0xC0FFEE11UL; crashCount = 0; }
  esp_reset_reason_t r = esp_reset_reason();
  if (r == ESP_RST_PANIC || r == ESP_RST_INT_WDT || r == ESP_RST_TASK_WDT || r == ESP_RST_WDT) crashCount++;
  else if (r == ESP_RST_POWERON) crashCount = 0;
  safeMode = crashCount >= 3;
  Serial.printf("Reset reason=%d crashCount=%u safeMode=%d\n", (int)r, (unsigned)crashCount, (int)safeMode);
}

// ------------------------------------------------------------------ LED (non-blocking patterns) + buzzer
static inline uint8_t ledVal(uint8_t v) { return LED_COMMON_ANODE ? (uint8_t)(255 - v) : v; }

void ledInit() {
  const int pins[3] = {PIN_LED_R, PIN_LED_G, PIN_LED_B};
#if ESP_ARDUINO_VERSION_MAJOR >= 3
  for (int i = 0; i < 3; i++) ledcAttach(pins[i], 5000, 8);            // core 3.x: attach by pin
#else
  for (int ch = 0; ch < 3; ch++) { ledcSetup(ch, 5000, 8); ledcAttachPin(pins[ch], ch); }   // core 2.x
#endif
}

uint32_t ledLast = 0xFFFFFFFF;     // last colour written (avoids needless PWM writes)
void applyLed(uint8_t r, uint8_t g, uint8_t b) {
  uint32_t packed = ((uint32_t)r << 16) | ((uint32_t)g << 8) | b;
  if (packed == ledLast) return;
  ledLast = packed;
#if ESP_ARDUINO_VERSION_MAJOR >= 3
  ledcWrite(PIN_LED_R, ledVal(r));
  ledcWrite(PIN_LED_G, ledVal(g));
  ledcWrite(PIN_LED_B, ledVal(b));
#else
  ledcWrite(0, ledVal(r));
  ledcWrite(1, ledVal(g));
  ledcWrite(2, ledVal(b));
#endif
}

enum LedMode { LED_IDLE, LED_SOLID, LED_BLINK };
LedMode ledMode = LED_IDLE;
uint8_t blR = 0, blG = 0, blB = 0;
unsigned long blPeriod = 600;

void ledSolid(uint8_t r, uint8_t g, uint8_t b) { ledMode = LED_SOLID; applyLed(r, g, b); }
void ledBlink(uint8_t r, uint8_t g, uint8_t b, unsigned long period) { ledMode = LED_BLINK; blR = r; blG = g; blB = b; blPeriod = period; }
void ledToIdle() { ledMode = LED_IDLE; }

// Called on every pass of loop(): produces the blinking patterns without blocking.
void ledTick() {
  unsigned long ms = millis();
  switch (ledMode) {
    case LED_SOLID:
      break;
    case LED_BLINK:
      if ((ms % blPeriod) < blPeriod / 2) applyLed(blR, blG, blB); else applyLed(0, 0, 0);
      break;
    case LED_IDLE:
    default:
      if (lastHbCode == 401 || lastHbCode == 403) {            // wrong key: slow red blink
        if ((ms % 2000) < 500) applyLed(120, 0, 0); else applyLed(0, 0, 0);
      } else if (online) {                                     // healthy: brief green flash every 3 s
        if ((ms % 3000) < 80) applyLed(0, 70, 0); else applyLed(0, 0, 0);
      } else {                                                 // offline: slow blue blink
        if ((ms % 1500) < 300) applyLed(0, 0, 120); else applyLed(0, 0, 0);
      }
      break;
  }
}

void beep(int ms) { digitalWrite(PIN_BUZZER, HIGH); delay(ms); digitalWrite(PIN_BUZZER, LOW); }

// The five result signals (LED + buzzer together).
void signalIn()     { ledSolid(0, 255, 0);        beep(200); }
void signalOut()    { ledSolid(0, 160, 255);      beep(100); delay(90); beep(100); }
void signalDenied() { ledBlink(255, 90, 0, 300);  beep(70); delay(70); beep(70); delay(70); beep(70); }
void signalSaved()  { ledSolid(255, 90, 0);       beep(80); delay(80); beep(300); }
void signalError()  { ledBlink(255, 0, 0, 300);   beep(700); }

// ------------------------------------------------------------------ LCD
// Writes up to 4 lines; extra lines are ignored on a 16x2. Only changed rows are redrawn (no flicker).
void show(const String& a, const String& b = "", const String& c = "", const String& d = "") {
  const String in[4] = {a, b, c, d};
  for (int i = 0; i < LCD_ROWS && i < 4; i++) {
    String s = in[i];
    if (s.length() > LCD_COLS) s = s.substring(0, LCD_COLS);
    while (s.length() < LCD_COLS) s += ' ';
    if (s != lcdLines[i]) { lcd.setCursor(0, i); lcd.print(s); lcdLines[i] = s; }
  }
}

// ------------------------------------------------------------------ time
uint32_t nowUtc() {
  if (rtcFound) { uint32_t t = rtc.now().unixtime(); if (t > MIN_VALID_EPOCH) return t; }
  time_t t = time(nullptr);
  return t > (time_t)MIN_VALID_EPOCH ? (uint32_t)t : 0;
}
String hhmm(uint32_t utc) {
  if (!utc) return "--:--";
  uint32_t s = (utc + tzOffset) % 86400;
  char b[6]; snprintf(b, sizeof b, "%02u:%02u", (unsigned)(s / 3600), (unsigned)((s % 3600) / 60));
  return String(b);
}
String localDateStr(uint32_t utc) {
  time_t t = (time_t)(utc + tzOffset); struct tm tmv; gmtime_r(&t, &tmv);
  char b[11]; strftime(b, sizeof b, "%Y-%m-%d", &tmv);
  return String(b);
}
// Trust the server clock if the RTC drifted (campus networks often block NTP).
void adjustRtc(uint32_t serverTime) {
  if (!rtcFound || !serverTime) return;
  uint32_t cur = rtc.now().unixtime();
  long diff = (long)serverTime - (long)cur;
  if (cur < MIN_VALID_EPOCH || diff > 5 || diff < -5) {
    rtc.adjust(DateTime(serverTime));
    Serial.println("RTC adjusted from server time");
  }
}
// If the RTC is blank/lost power but NTP worked, copy NTP time into the RTC.
void seedRtcFromNtp() {
  if (!rtcFound) return;
  if (rtc.now().unixtime() > MIN_VALID_EPOCH) return;
  time_t t = time(nullptr);
  if (t > (time_t)MIN_VALID_EPOCH) { rtc.adjust(DateTime((uint32_t)t)); Serial.println("RTC set from NTP"); }
}

// ------------------------------------------------------------------ HTTP
// One shared plain client, always closed explicitly, HTTP/1.0 and no keep-alive: this avoids the
// "assert failed: pbuf_free" crash that happens when sockets are opened/closed back to back on core 3.x.
// Returns the HTTP status, or -1 when the network/server is unreachable.
static WiFiClient netClient;

int request(const char* method, const String& path, const String& body, String& resp, uint16_t timeoutMs) {
  if (WiFi.status() != WL_CONNECTED) return -1;
  String url = String(API_BASE) + path;
  HTTPClient http;
  http.setReuse(false);
  http.useHTTP10(true);
  WiFiClientSecure* secure = nullptr;
  if (url.startsWith("https")) {
    secure = new WiFiClientSecure();
#if USE_INSECURE_TLS
    secure->setInsecure();
#else
    secure->setCACert(ROOT_CA);
#endif
    http.begin(*secure, url);
  } else {
    netClient.stop();
    http.begin(netClient, url);
  }
  http.setTimeout(timeoutMs);
  http.setConnectTimeout(timeoutMs);
  http.addHeader("Content-Type", "application/json");
  http.addHeader("Connection", "close");
  http.addHeader("X-Room-Code", ROOM_CODE);
  http.addHeader("X-Device-Key", DEVICE_KEY);
  int code = (strcmp(method, "GET") == 0) ? http.GET() : http.POST(body);
  if (code > 0) resp = http.getString();
  http.end();
  if (secure) { secure->stop(); delete secure; } else { netClient.stop(); }
  delay(60);                                   // let lwIP release its buffers before the next request
  return code;
}

// Body for /swipe. client_id lets the server ignore a tap it has already processed
// (a reply that arrives after our timeout would otherwise be counted twice when the queue is uploaded).
String swipeBody(const String& uid, uint32_t epoch, bool queued) {
  String id = uid + "-" + String(epoch ? (unsigned long)epoch : (unsigned long)millis());
  String b = "{\"card_uid\":\"" + uid + "\",\"client_id\":\"" + id + "\"";
  if (queued) b += ",\"queued\":true,\"timestamp\":" + String((unsigned long)epoch);
  b += "}";
  return b;
}

// ------------------------------------------------------------------ timetable cache (FR2)
bool applyCache(const String& raw) {
  JsonDocument doc;
  if (deserializeJson(doc, raw)) return false;
  slots.clear();
  cacheVersion = doc["version"] | 0;
  cacheDate = doc["date"].as<String>();
  graceSec = doc["grace_sec"] | 900;
  tzOffset = doc["tz_offset_sec"] | TZ_OFFSET_SEC;
  for (JsonObject s : doc["slots"].as<JsonArray>()) {
    Slot sl;
    sl.name = s["name"].as<String>();
    sl.course = s["course"].as<String>();
    sl.start = s["start"] | 0;
    sl.end = s["end"] | 0;
    for (JsonVariant u : s["uids"].as<JsonArray>()) sl.uids.push_back(u.as<String>());
    slots.push_back(sl);
  }
  return true;
}

bool syncCache() {
  String resp;
  int code = request("GET", "/timetable/sync", "", resp, 4000);
  if (code != 200 || !applyCache(resp)) { Serial.printf("Cache sync failed (HTTP %d)\n", code); return false; }
  File f = LittleFS.open(CACHE_FILE, FILE_WRITE);
  if (f) { f.print(resp); f.close(); }
  crashCount = 0;                               // a full sync worked: the crash loop (if any) is over
  Serial.printf("Cache synced: v%u, %u slots\n", (unsigned)cacheVersion, (unsigned)slots.size());
  return true;
}

void loadCacheFromFlash() {
  File f = LittleFS.open(CACHE_FILE, FILE_READ);
  if (!f) return;
  String raw = f.readString();
  f.close();
  applyCache(raw);
}

// Offline check against the cache: same rule as the server (start - grace <= now <= end).
const Slot* matchCache(const String& uid, uint32_t utc) {
  if (!utc || cacheDate != localDateStr(utc)) return nullptr;
  uint32_t sod = (utc + tzOffset) % 86400;
  const Slot* best = nullptr;
  for (const Slot& s : slots) {
    bool mine = false;
    for (const String& u : s.uids) if (u == uid) { mine = true; break; }
    if (!mine) continue;
    if (sod + graceSec >= s.start && sod <= s.end && (!best || s.start > best->start)) best = &s;
  }
  return best;
}

// ------------------------------------------------------------------ store-and-forward queue (NFR2)
void queueRecover() {                       // power loss in the middle of a queue rewrite
  if (!LittleFS.exists(QUEUE_FILE) && LittleFS.exists(QUEUE_TMP)) LittleFS.rename(QUEUE_TMP, QUEUE_FILE);
  else if (LittleFS.exists(QUEUE_TMP)) LittleFS.remove(QUEUE_TMP);
}

void queueCount() {
  queueLen = 0;
  File f = LittleFS.open(QUEUE_FILE, FILE_READ);
  if (!f) return;
  while (f.available()) { if (f.readStringUntil('\n').length() > 3) queueLen++; }
  f.close();
}

bool queueAdd(uint32_t epoch, const String& uid) {
  if (queueLen >= QUEUE_MAX) return false;
  File f = LittleFS.open(QUEUE_FILE, FILE_APPEND);
  if (!f) return false;
  f.printf("%lu,%s\n", (unsigned long)epoch, uid.c_str());
  f.close();
  queueLen++;
  return true;
}

void queueFlush() {
  if (queueLen == 0) return;
  File f = LittleFS.open(QUEUE_FILE, FILE_READ);
  if (!f) { queueLen = 0; return; }
  std::vector<String> lines;
  while (f.available()) { String l = f.readStringUntil('\n'); l.trim(); if (l.length() > 3) lines.push_back(l); }
  f.close();

  unsigned long t0 = millis();
  size_t i = 0;
  for (; i < lines.size() && i < QUEUE_BATCH; i++) {
    if (millis() - t0 > FLUSH_BUDGET_MS) break;            // do not block taps for too long; continue next cycle
    int c = lines[i].indexOf(',');
    if (c < 0) continue;                                   // corrupt line: drop it
    uint32_t epoch = (uint32_t)strtoul(lines[i].substring(0, c).c_str(), nullptr, 10);
    String body = swipeBody(lines[i].substring(c + 1), epoch, true);
    String resp;
    int code = request("POST", "/swipe", body, resp, 3000);
    bool sent = code == 200;
    bool permanent = code >= 400 && code < 500 && code != 401 && code != 403 && code != 429;  // bad data: do not retry forever
    if (!(sent || permanent)) break;                       // network/server problem: keep the rest for later
  }

  // Rewrite the queue safely: write the remainder to a temp file first, then swap it in.
  if (i >= lines.size()) {
    LittleFS.remove(QUEUE_FILE);
    LittleFS.remove(QUEUE_TMP);
    queueLen = 0;
  } else if (i > 0) {
    File w = LittleFS.open(QUEUE_TMP, FILE_WRITE);
    if (w) {
      for (size_t j = i; j < lines.size(); j++) w.println(lines[j]);
      w.close();
      LittleFS.remove(QUEUE_FILE);
      LittleFS.rename(QUEUE_TMP, QUEUE_FILE);
      queueLen = lines.size() - i;
    } else {
      queueLen = lines.size();                             // could not rewrite: keep everything (may resend, never loses data)
    }
  } else {
    queueLen = lines.size();                               // nothing was sent
  }
  Serial.printf("Queue flushed, %u left\n", (unsigned)queueLen);
}

// ------------------------------------------------------------------ results on screen (FR7)
// On a 16x2 only the first two rows exist, so the important text is placed there:
// row 0 = result (a trailing * means "saved offline"), row 1 = name or reason.
// Screen first, then LED + buzzer, so the person sees the result immediately.
void render(const String& result, const String& name, const String& msg, bool offline) {
  const String star = offline ? "*" : "";
  const String tag  = offline ? "(saved offline)" : "";
  if (result == "AUTHORIZED" || result == "SIGNED_IN") {
    show("AUTHORIZED (IN)" + star, name, msg, tag);
    signalIn();
  } else if (result == "UNAUTHORIZED") {
    show("UNAUTHORIZED" + star, name.length() ? name : String("Not on timetable"), "Not on timetable", tag);
    signalDenied();
  } else if (result == "SIGNED_OUT") {
    show("SIGNED OUT" + star, name.length() ? name : String("Room available"), "Room available", tag);
    signalOut();
  } else if (result == "SAVED_OFFLINE") {
    show("OFFLINE*", "Tap saved", "Checked when", "back online");
    signalSaved();
  } else {                                                 // REJECTED / errors
    if (msg.length()) show("CARD REJECTED", msg, "", "");
    else              show("CARD NOT", "RECOGNISED", "", "");
    signalError();
  }
  resultUntil = millis() + RESULT_HOLD_MS;
}

// ------------------------------------------------------------------ handling one tap (UC3, UC4)
void handleCard(const String& uid) {
  uint32_t t = nowUtc();
  String resp;
  int code = request("POST", "/swipe", swipeBody(uid, t, false), resp, SWIPE_TIMEOUT_MS);
  Serial.printf("Swipe HTTP code: %d\n", code);

  if (code == 200) {
    online = true;
    JsonDocument d;
    if (!deserializeJson(d, resp)) {
      String r = d["result"].as<String>();
      Serial.println("Result: " + r);
      render(r, d["name"].as<String>(), d["message"].as<String>(), false);
      if (r == "AUTHORIZED" || r == "SIGNED_IN" || r == "UNAUTHORIZED") occupantUid = uid;
      else if (r == "SIGNED_OUT") occupantUid = "";
      return;
    }
    render("REJECTED", "", "Bad reply", false);            // 200 but unreadable JSON
    return;
  }
  if (code == 401 || code == 403) {                        // wrong room code / device key
    online = true;
    show("KEY ERROR", "Check config.h", "", "");
    signalError();
    resultUntil = millis() + RESULT_HOLD_MS;
    return;
  }
  if (code > 0 && code < 500) {                            // 4xx: server rejected the request
    online = true;
    render("REJECTED", "", "Error " + String(code), false);
    return;
  }

  // ---- Offline path: check the cache, save the tap, upload later ----
  online = false;
  if (!t) { render("REJECTED", "", "Clock not set", false); return; }
  if (!queueAdd(t, uid)) { render("REJECTED", "", "Queue full", false); return; }

  if (uid == occupantUid) {                                // same person taps again = sign out
    occupantUid = "";
    render("SIGNED_OUT", "", "", true);
    return;
  }
  const Slot* s = matchCache(uid, t);
  if (s) { occupantUid = uid; render("AUTHORIZED", s->name, s->course, true); }
  else   { render("SAVED_OFFLINE", "", "", true); }
}

// ------------------------------------------------------------------ heartbeat (FR13) + re-sync (FR2)
void heartbeat() {
  if (WiFi.status() != WL_CONNECTED) {
    Serial.printf("WiFi down (status=%d), reconnecting...\n", (int)WiFi.status());
    WiFi.reconnect();
    online = false;
    lastHbCode = -1;
    return;
  }
  String resp;
  // Tell the server how healthy this terminal is: taps waiting, Wi-Fi signal, uptime, firmware version.
  String hb = "{\"queue\":" + String(queueLen) + ",\"rssi\":" + String(WiFi.RSSI()) + ",\"uptime\":" + String((unsigned long)(millis() / 1000UL)) + ",\"fw\":\"" FW_VERSION "\"}";
  int code = request("POST", "/heartbeat", hb, resp, 2500);
  lastHbCode = code;
  Serial.printf("Heartbeat HTTP code: %d\n", code);
  if (code != 200) { online = false; return; }
  online = true;
  JsonDocument d;
  if (deserializeJson(d, resp)) return;
  seedRtcFromNtp();
  adjustRtc(d["server_time"] | 0);
  if (safeMode) { Serial.println("Safe mode: skipping sync and queue upload"); return; }
  uint32_t t = nowUtc();
  bool stale = (uint32_t)(d["version"] | 0) != cacheVersion || (t && cacheDate != localDateStr(t));
  if (stale) { delay(300); syncCache(); }
  delay(100);
  queueFlush();
}

// ------------------------------------------------------------------ RFID helpers
bool readerHealthy() {
  byte v = rfid.PCD_ReadRegister(MFRC522::VersionReg);
  return v != 0x00 && v != 0xFF;
}
bool readCard(String& uid) {
  if (!rfid.PICC_IsNewCardPresent() || !rfid.PICC_ReadCardSerial()) return false;
  uid = "";
  for (byte i = 0; i < rfid.uid.size; i++) { char b[3]; snprintf(b, sizeof b, "%02X", rfid.uid.uidByte[i]); uid += b; }
  rfid.PICC_HaltA();                       // a card left on the reader is not read again until it is removed
  rfid.PCD_StopCrypto1();
  return true;
}

// ------------------------------------------------------------------ idle screen
void drawIdle() {
  uint32_t t = nowUtc();
  String l0 = String(ROOM_CODE) + " " + hhmm(t);
  String l1;
  if (lastHbCode == 401 || lastHbCode == 403) l1 = "KEY ERROR";
  else if (online)                            l1 = "Tap your card";
  else if (WiFi.status() != WL_CONNECTED)     l1 = "NO WIFI-tap ok";
  else                                        l1 = "OFFLINE - tap ok";
  String l2 = safeMode ? String("SAFE MODE") : (queueLen ? "Waiting: " + String(queueLen) : String(""));
  String l3 = t ? localDateStr(t) : "Time not set";
  show(l0, l1, l2, l3);
}

// ------------------------------------------------------------------ setup / loop
void setup() {
  Serial.begin(115200);
  delay(300);
  crashGuardInit();
  pinMode(PIN_BUZZER, OUTPUT);
  digitalWrite(PIN_BUZZER, LOW);
  ledInit();
  applyLed(0, 0, 80);

  Wire.begin(PIN_SDA, PIN_SCL);
  lcd.init();
  lcd.backlight();
  show("MMU Terminal", ROOM_CODE, "Starting...", "");

#if STARTUP_SELFTEST
  // Quick hardware check: red, green, blue, then one beep.
  applyLed(255, 0, 0); delay(250);
  applyLed(0, 255, 0); delay(250);
  applyLed(0, 0, 255); delay(250);
  applyLed(0, 0, 80);
  beep(80);
#endif

  SPI.begin(PIN_SCK, PIN_MISO, PIN_MOSI, PIN_RFID_SS);
  rfid.PCD_Init();                         // default antenna gain: lower current draw, plenty of range for a tap
  if (!readerHealthy()) { show("RFID READER", "NOT FOUND", "Check wiring", ""); Serial.println("MFRC522 not responding"); delay(3000); }

  rtcFound = rtc.begin();
  if (!rtcFound) { show("RTC NOT FOUND", "Check I2C wiring", "", ""); Serial.println("RTC not found"); delay(2000); }

  if (!LittleFS.begin(true)) Serial.println("LittleFS mount failed");
  queueRecover();
  loadCacheFromFlash();
  queueCount();

  WiFi.mode(WIFI_STA);
  WiFi.setAutoReconnect(true);
  WiFi.begin(WIFI_SSID, WIFI_PASS);
  show("Connecting WiFi", WIFI_SSID, "", "");
  for (int i = 0; i < 20 && WiFi.status() != WL_CONNECTED; i++) delay(500);
  Serial.printf("WiFi status=%d IP=%s RSSI=%d\n", (int)WiFi.status(), WiFi.localIP().toString().c_str(), WiFi.RSSI());
  configTime(0, 0, "pool.ntp.org", "time.google.com");     // fallback time source if the RTC is blank

  heartbeat();
  lastHb = millis();
  ledToIdle();
  Serial.printf("Ready. online=%d cache=%u slots queue=%u\n", online, (unsigned)slots.size(), (unsigned)queueLen);
}

void loop() {
  unsigned long ms = millis();
  ledTick();

  String uid;
  if (readCard(uid) && !(uid == lastUid && ms - lastUidAt < DEBOUNCE_MS)) {
    lastUid = uid;
    lastUidAt = ms;
    Serial.println("Card: " + uid);
    handleCard(uid);
    return;
  }

  if (ms >= resultUntil) {
    if (resultUntil != 0) { resultUntil = 0; ledToIdle(); }
    if (ms - lastIdleDraw > 1000) { drawIdle(); lastIdleDraw = ms; }
    if (ms - lastHb > HEARTBEAT_MS) { heartbeat(); lastHb = millis(); }
  }

  // Stable for 2 minutes: forget earlier crashes and leave safe mode.
  if (crashCount && ms > 120000UL) { crashCount = 0; safeMode = false; }

  // The MFRC522 occasionally hangs; re-initialise if it stops answering.
  if (ms - lastReaderCheck > 30000) {
    lastReaderCheck = ms;
    if (!readerHealthy()) rfid.PCD_Init();
  }
}