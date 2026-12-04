#include <Arduino.h>
#include <Servo.h>
#include <math.h>
#include <stdlib.h>
#include <string.h>

namespace {

constexpr uint8_t NEST_BEAM = 2;
constexpr uint8_t SENSOR_LOAD = 3;
constexpr uint8_t FINE_SOURCE = 4;
constexpr uint8_t COARSE_SOURCE = 5;
constexpr uint8_t DISCHARGE = 6;
constexpr uint8_t VIBRATOR = 7;
constexpr uint8_t SENSOR_CLOCK = 8;
constexpr uint8_t GATE_SERVO = 9;
constexpr uint8_t CLAMP_SERVO = 10;
constexpr uint8_t TRAP_SERVO = 11;
constexpr uint8_t CHUTE_SERVO = 12;
constexpr uint8_t STOCK_BEAM = 13;
constexpr uint8_t PROBE_ADC = A0;
constexpr uint8_t CHUTE_ADC = A1;
constexpr uint8_t GATE_HOME_SWITCH = A2;
constexpr uint8_t TRAP_CLOSED_SWITCH = A3;
constexpr uint8_t CLAMP_CLOSED_SWITCH = A4;
constexpr uint8_t SENSOR_DATA = A5;
constexpr uint8_t PULLUP_INPUTS[] = {
  NEST_BEAM, STOCK_BEAM, GATE_HOME_SWITCH, TRAP_CLOSED_SWITCH, CLAMP_CLOSED_SWITCH
};

// Calibrate these values on the assembled fixture before loading a batch.
constexpr float FINE_OHMS = 10000.0f;
constexpr float COARSE_OHMS = 100000.0f;
constexpr uint16_t FINE_OPEN_ADC = 1023;
constexpr uint16_t COARSE_OPEN_ADC = 1023;
constexpr float CAP_SCALE = 1.0f;
// FS5106B nominal 180° mapping. Verify actual motion before installing horns.
constexpr int SERVO_MIN_US = 700;
constexpr int SERVO_MAX_US = 2300;
constexpr uint8_t GATE_HOME_ANGLE = 35;
constexpr uint8_t GATE_EJECT_ANGLE = 130;
constexpr uint8_t CLAMP_OPEN_ANGLE = 30;
constexpr uint8_t CLAMP_CLOSED_ANGLE = 65;
constexpr uint8_t TRAP_CLOSED_ANGLE = 35;
constexpr uint8_t TRAP_OPEN_ANGLE = 135;
constexpr uint8_t BIN_ANGLES[] = {30, 50, 70, 90, 110, 130, 150};
constexpr uint16_t BIN_POSITION_ADC[] = {170, 285, 399, 512, 625, 739, 853};
constexpr uint16_t BIN_POSITION_TOLERANCE = 1;
constexpr uint8_t BIN_COUNT = sizeof(BIN_ANGLES) / sizeof(BIN_ANGLES[0]);

constexpr unsigned long HOST_TIMEOUT_MS = 15000;
constexpr unsigned long ROUTE_TIMEOUT_MS = 8000;
constexpr unsigned long LIFT_PRIME_MS = 6000;
constexpr unsigned long POCKET_FILL_MS = 300;
constexpr unsigned long DISCHARGE_MS = 150;
constexpr unsigned long DISCHARGE_LIMIT_MS = 2000;
constexpr int DISCHARGED_ADC_MAX = 8;
constexpr unsigned long NEST_DEBOUNCE_MS = 24;
constexpr unsigned long DROP_WINDOW_MS = 700;
constexpr unsigned long DROP_TIMEOUT_MS = 2000;
constexpr unsigned long DROP_CLEAR_MS = 125;
constexpr unsigned long SAMPLE_CAPTURE_OFFSET_US = 16;
constexpr unsigned long ADC_POLL_GUARD_US = 250;
const unsigned long COARSE_TIMES_US[] PROGMEM = {
  300, 1000, 3000, 6000, 12000, 24000, 48000, 96000,
  192000, 384000, 768000, 1500000, 3000000, 5500000
};
constexpr uint8_t COARSE_SAMPLE_COUNT = sizeof(COARSE_TIMES_US) / sizeof(COARSE_TIMES_US[0]);

enum class State : uint8_t {
  Idle, Parking, LoadingFeed, EjectingFeed, ReturningFeed, EmptyWait, Clamping,
  PreCoarseDischarge, CoarseStep, PreFineDischarge, FineStep, FinalDischarge,
  AwaitingRoute, Positioning, OpeningClamp, Dropping, ClosingTrap
};

struct SensorReadings {
  bool nest;
  bool throat;
  bool stock;
  bool gateHome;
  bool trapClosed;
  bool clampClosed;
  uint8_t exitMask;
};

struct Measurement {
  float resistance = NAN;
  float capacitance = NAN;
  float riseTime = NAN;
  float earlyRatio = NAN;
  float midRatio = NAN;
  float settledRatio = NAN;
  unsigned long earlyUs = 0;
  unsigned long midUs = 0;
  unsigned long settledUs = 0;
  const __FlashStringHelper* reviewReason = nullptr;
};

struct Trace {
  unsigned long startUs = 0;
  float minimumRatio = 2;
  float maximumRatio = -1;
  float capacitanceSum = 0;
  float minimumCapacitance = 1;
  float maximumCapacitance = 0;
  uint8_t fitCount = 0;
  uint8_t index = 0;
  bool timingOk = true;
};

Servo gate;
Servo clamp;
Servo trap;
Servo chute;
State state = State::Idle;
SensorReadings sensors = {};
Measurement measurement;
Trace trace;
unsigned long stateSinceMs;
unsigned long hostSeenMs;
unsigned long nestChangeMs;
unsigned long dropClearSinceMs;
unsigned long itemId;
int groundAdc;
float firstFineRatio = NAN;
uint8_t requestedBin;
uint8_t missedFeeds;
bool feedExpected;
bool fillingPocket;
bool checkingProbe;
unsigned long throatSeenMs;
unsigned long selectorStableMs;
bool stopRequested;
bool dropSeen;
bool trapOpened;
bool dropBeamBlocked;
bool dropBeamCleared;
char command[40];
uint8_t commandLength;
bool commandOverflow;

void enter(State next) {
  state = next;
  stateSinceMs = millis();
}

bool inStateFor(unsigned long duration) {
  return millis() - stateSinceMs >= duration;
}

void allProbePinsOff() {
  pinMode(FINE_SOURCE, INPUT);
  pinMode(COARSE_SOURCE, INPUT);
  pinMode(DISCHARGE, INPUT);
}

void discharge() {
  allProbePinsOff();
  digitalWrite(DISCHARGE, LOW);
  pinMode(DISCHARGE, OUTPUT);
}

void enableSource(uint8_t pin) {
  allProbePinsOff();
  pinMode(pin, OUTPUT);
  digitalWrite(pin, HIGH);
}

int averageAdc(uint8_t pin) {
  analogRead(pin);  // Settle the mux after changing inputs.
  int total = 0;
  for (uint8_t sample = 0; sample < 4; ++sample) total += analogRead(pin);
  return (total + 2) / 4;
}

uint8_t readSensorRegister() {
  digitalWrite(SENSOR_LOAD, LOW);
  digitalWrite(SENSOR_LOAD, HIGH);
  uint8_t bits = 0;
  for (uint8_t channel = 0; channel < 8; ++channel) {
    // QH initially presents H. Read it before each rising clock edge.
    bits = (bits << 1) | (digitalRead(SENSOR_DATA) == HIGH);
    digitalWrite(SENSOR_CLOCK, HIGH);
    digitalWrite(SENSOR_CLOCK, LOW);
  }
  return ~bits;
}

void pollSensors() {
  bool nestNow = digitalRead(NEST_BEAM) == LOW;
  if (sensors.nest != nestNow) nestChangeMs = millis();
  uint8_t sensorBits = readSensorRegister();
  sensors = {
    nestNow,
    bool(sensorBits & 1),
    digitalRead(STOCK_BEAM) == LOW,
    digitalRead(GATE_HOME_SWITCH) == LOW,
    digitalRead(TRAP_CLOSED_SWITCH) == LOW,
    digitalRead(CLAMP_CLOSED_SWITCH) == LOW,
    uint8_t(sensorBits >> 1)
  };
}

bool nestStable(bool occupied) {
  return sensors.nest == occupied && millis() - nestChangeMs >= NEST_DEBOUNCE_MS;
}

void sendReady() {
  Serial.println(F("{\"event\":\"ready\",\"protocol\":1,\"probeCheck\":true}"));
}

void sendFault(const __FlashStringHelper* message) {
  discharge();
  digitalWrite(VIBRATOR, LOW);
  if (!checkingProbe) gate.write(GATE_HOME_ANGLE);
  // Leave the trap where it is if an object may be caught in it.
  if (!checkingProbe && state != State::Dropping) trap.write(TRAP_CLOSED_ANGLE);
  checkingProbe = false;
  enter(State::Idle);
  Serial.print(F("{\"event\":\"fault\",\"message\":\""));
  Serial.print(message);
  Serial.println(F("\"}"));
}

void stopNow() {
  discharge();
  digitalWrite(VIBRATOR, LOW);
  if (!checkingProbe && state != State::Idle) {
    gate.write(GATE_HOME_ANGLE);
    trap.write(TRAP_CLOSED_ANGLE);
  }
  checkingProbe = false;
  enter(State::Idle);
  Serial.println(F("{\"event\":\"stopped\"}"));
}

void positionServo(Servo& actuator, uint8_t pin, uint8_t angle) {
  if (!actuator.attached()) {
    actuator.writeMicroseconds(map(angle, 0, 180, SERVO_MIN_US, SERVO_MAX_US));
    actuator.attach(pin, SERVO_MIN_US, SERVO_MAX_US);
  }
  actuator.write(angle);
}

void parkAxes() {
  positionServo(gate, GATE_SERVO, GATE_HOME_ANGLE);
  positionServo(clamp, CLAMP_SERVO, CLAMP_OPEN_ANGLE);
  positionServo(trap, TRAP_SERVO, TRAP_CLOSED_ANGLE);
  positionServo(chute, CHUTE_SERVO, BIN_ANGLES[0]);
}

void beginRun() {
  discharge();
  digitalWrite(VIBRATOR, LOW);
  parkAxes();
  stopRequested = false;
  missedFeeds = 0;
  hostSeenMs = millis();
  enter(State::Parking);
  Serial.println(F("{\"event\":\"started\"}"));
}

void beginFeed() {
  if (!sensors.gateHome || !sensors.trapClosed || sensors.clampClosed ||
      sensors.nest || sensors.exitMask) {
    sendFault(F("Clear the nest and exits and check the gate, clamp, and trap switches."));
    return;
  }
  feedExpected = sensors.throat || sensors.stock;
  fillingPocket = sensors.throat;
  throatSeenMs = millis();
  digitalWrite(VIBRATOR, HIGH);
  enter(State::LoadingFeed);
}

bool probeHeld() {
  // CAL MEASURE exercises only the electrical path with manually clipped leads.
  if (checkingProbe) return true;
  if (sensors.nest && sensors.gateHome && sensors.trapClosed &&
      sensors.clampClosed && !sensors.exitMask) return true;
  sendFault(F("The nest, clamp, gate, trap, or exit changed while probing."));
  return false;
}

bool dischargeComplete() {
  if (!inStateFor(DISCHARGE_MS)) return false;
  if (averageAdc(PROBE_ADC) <= DISCHARGED_ADC_MAX) return true;
  if (inStateFor(DISCHARGE_LIMIT_MS)) {
    sendFault(F("Probe voltage stayed above the discharge limit. Isolate power before clearing."));
  }
  return false;
}

float adcRatio(int value, uint16_t openAdc) {
  return max(0.0f, (value - groundAdc) / float(openAdc - groundAdc));
}

void beginCoarse() {
  if (!dischargeComplete()) return;
  groundAdc = averageAdc(PROBE_ADC);
  measurement = Measurement();
  trace = Trace();
  enableSource(COARSE_SOURCE);
  trace.startUs = micros();
  enter(State::CoarseStep);
}

void finishMeasurement(const __FlashStringHelper* reviewReason = nullptr) {
  measurement.reviewReason = reviewReason;
  discharge();
  enter(State::FinalDischarge);
}

void recordCoarseCapture(float ratio, unsigned long captureUs) {
  if (trace.index == 0) {
    measurement.earlyRatio = ratio;
    measurement.earlyUs = captureUs;
    if (captureUs < 250 || captureUs > 420) trace.timingOk = false;
  }
  if (trace.index == 2) {
    measurement.midRatio = ratio;
    measurement.midUs = captureUs;
    if (captureUs < 2950 || captureUs > 3120) trace.timingOk = false;
  }
  measurement.settledRatio = ratio;
  measurement.settledUs = captureUs;
  trace.minimumRatio = min(trace.minimumRatio, ratio);
  trace.maximumRatio = max(trace.maximumRatio, ratio);
  if (ratio >= 0.08f && ratio <= 0.80f) {
    float estimate = -(captureUs * 1.0e-6f) / (COARSE_OHMS * logf(1.0f - ratio));
    trace.capacitanceSum += estimate;
    trace.minimumCapacitance = min(trace.minimumCapacitance, estimate);
    trace.maximumCapacitance = max(trace.maximumCapacitance, estimate);
    ++trace.fitCount;
  }
}

unsigned long nextCoarseTime() {
  return pgm_read_dword(&COARSE_TIMES_US[trace.index]);
}

void measureCoarse() {
  unsigned long captureUs = micros() - trace.startUs + SAMPLE_CAPTURE_OFFSET_US;
  if (captureUs < nextCoarseTime()) return;
  float ratio = adcRatio(analogRead(PROBE_ADC), COARSE_OPEN_ADC);
  recordCoarseCapture(ratio, captureUs);
  ++trace.index;

  if (trace.index >= 3 && !trace.timingOk) {
    finishMeasurement(F("ADC samples missed the timing window."));
    return;
  }

  if (trace.index >= 7 && trace.maximumRatio - trace.minimumRatio <= 0.006f) {
    if (ratio >= 0.005f && ratio <= 0.96f) {
      discharge();
      enter(State::PreFineDischarge);
    } else {
      finishMeasurement(F("The probe read open or shorted."));
    }
    return;
  }

  if (trace.index >= 3 && ratio >= 0.985f && ratio <= 1.005f) {
    if (trace.fitCount < 2 || trace.maximumCapacitance > 1.20f * trace.minimumCapacitance) {
      finishMeasurement(F("The charge samples did not agree."));
      return;
    }
    float estimate = trace.capacitanceSum / trace.fitCount * CAP_SCALE;
    if (estimate < 47.0e-9f || estimate > 10.0e-6f) {
      finishMeasurement(F("Capacitance is outside the probe range."));
      return;
    }
    measurement.capacitance = estimate;
    measurement.riseTime = estimate * COARSE_OHMS * 1000.0f;
    finishMeasurement();
    return;
  }

  if (trace.index == COARSE_SAMPLE_COUNT) finishMeasurement(F("The charge trace did not settle."));
}

void beginFine() {
  if (!dischargeComplete()) return;
  groundAdc = averageAdc(PROBE_ADC);
  firstFineRatio = NAN;
  enableSource(FINE_SOURCE);
  enter(State::FineStep);
}

void measureFine() {
  if (isnan(firstFineRatio) && inStateFor(3)) {
    firstFineRatio = adcRatio(averageAdc(PROBE_ADC), FINE_OPEN_ADC);
    return;
  }
  if (!inStateFor(20)) return;
  float fineRatio = adcRatio(averageAdc(PROBE_ADC), FINE_OPEN_ADC);
  if (fabsf(fineRatio - firstFineRatio) > 0.006f || fineRatio >= 0.997f) {
    finishMeasurement(F("The resistance reading was unstable or open."));
    return;
  }
  float coarseRatio = measurement.settledRatio;
  float estimate = COARSE_OHMS * coarseRatio / (1.0f - coarseRatio);
  if (fineRatio <= 0.8f) {
    estimate = FINE_OHMS * fineRatio / (1.0f - fineRatio);
    if (fabsf(estimate / (estimate + COARSE_OHMS) - coarseRatio) > 0.008f) {
      finishMeasurement(F("The two resistance ranges did not agree."));
      return;
    }
  } else if (fabsf(estimate / (estimate + FINE_OHMS) - fineRatio) > 0.012f) {
    finishMeasurement(F("The two resistance ranges did not agree."));
    return;
  }
  if (estimate < 1000.0f || estimate > 1000000.0f) {
    finishMeasurement(F("Resistance is outside the probe range."));
    return;
  }
  measurement.resistance = estimate;
  finishMeasurement();
}

void printNumber(float number, uint8_t digits) {
  if (isnan(number)) Serial.print(F("null"));
  else Serial.print(number, digits);
}

void sendMeasurement() {
  ++itemId;
  Serial.print(checkingProbe ? F("{\"event\":\"probeMeasurement\",\"id\":")
                             : F("{\"event\":\"measurement\",\"id\":"));
  Serial.print(itemId);
  Serial.print(F(",\"resistanceOhms\":"));
  printNumber(measurement.resistance, 2);
  Serial.print(F(",\"capacitanceFarads\":"));
  printNumber(measurement.capacitance, 10);
  Serial.print(F(",\"earlyRatio\":"));
  printNumber(measurement.earlyRatio, 5);
  Serial.print(F(",\"midRatio\":"));
  printNumber(measurement.midRatio, 5);
  Serial.print(F(",\"settledRatio\":"));
  printNumber(measurement.settledRatio, 5);
  Serial.print(F(",\"earlyUs\":"));
  Serial.print(measurement.earlyUs);
  Serial.print(F(",\"midUs\":"));
  Serial.print(measurement.midUs);
  Serial.print(F(",\"settledUs\":"));
  Serial.print(measurement.settledUs);
  Serial.print(F(",\"riseTimeMs\":"));
  printNumber(measurement.riseTime, 3);
  if (measurement.reviewReason) {
    Serial.print(F(",\"quality\":\"review\",\"reason\":\""));
    Serial.print(measurement.reviewReason);
    Serial.println(F("\"}"));
  } else {
    Serial.println(F(",\"quality\":\"ok\",\"reason\":null}"));
  }
  enter(checkingProbe ? State::Idle : State::AwaitingRoute);
  checkingProbe = false;
}

bool selectorAtBin() {
  int feedback = averageAdc(CHUTE_ADC);
  return abs(feedback - int(BIN_POSITION_ADC[requestedBin])) <= BIN_POSITION_TOLERANCE;
}

void beginDrop() {
  if (!nestStable(true) || !sensors.gateHome || !sensors.trapClosed ||
      sensors.clampClosed || sensors.exitMask || !selectorAtBin()) {
    sendFault(F("The clamp, selector, nest, or exit is out of position for release."));
    return;
  }
  dropSeen = false;
  trapOpened = false;
  dropBeamBlocked = false;
  dropBeamCleared = false;
  trap.write(TRAP_OPEN_ANGLE);
  enter(State::Dropping);
}

void confirmDrop() {
  uint8_t expectedMask = 1 << requestedBin;
  if ((sensors.exitMask & ~expectedMask) || !sensors.gateHome || sensors.clampClosed) {
    sendFault(F("An unexpected exit or actuator changed during release. Check the bins."));
    return;
  }
  if (!sensors.trapClosed) trapOpened = true;
  if (sensors.exitMask & expectedMask) {
    if (!dropBeamBlocked && dropBeamCleared && millis() - dropClearSinceMs >= 12) {
      sendFault(F("Two separate exit pulses were detected. Check the nest and active bin."));
      return;
    }
    dropSeen = dropBeamBlocked = true;
    dropBeamCleared = false;
  } else if (dropBeamBlocked) {
    dropBeamBlocked = false;
    dropBeamCleared = true;
    dropClearSinceMs = millis();
  }

  if (inStateFor(DROP_WINDOW_MS) && dropSeen && trapOpened && nestStable(false) &&
      dropBeamCleared && millis() - dropClearSinceMs >= DROP_CLEAR_MS) {
    trap.write(TRAP_CLOSED_ANGLE);
    enter(State::ClosingTrap);
    return;
  }
  if (inStateFor(DROP_TIMEOUT_MS)) {
    sendFault(F("A single part did not clear the expected exit. Check the trap, chute, and bin."));
  }
}

void sendSorted() {
  Serial.print(F("{\"event\":\"sorted\",\"id\":"));
  Serial.print(itemId);
  Serial.print(F(",\"binId\":"));
  Serial.print(requestedBin);
  Serial.println(F("}"));
}

void updateMechanism() {
  if (state == State::Idle) return;
  if (millis() - hostSeenMs >= HOST_TIMEOUT_MS) {
    if (state == State::Dropping || state == State::ClosingTrap) stopRequested = true;
    else {
      sendFault(F("Host connection timed out. Clear the machine before restarting."));
      return;
    }
  }

  switch (state) {
    case State::Idle:
      break;
    case State::Parking:
      if (inStateFor(600)) beginFeed();
      break;
    case State::LoadingFeed: {
      if (!sensors.gateHome || !sensors.trapClosed || sensors.clampClosed || sensors.nest || sensors.exitMask) {
        sendFault(F("The feed path is out of position."));
        break;
      }
      feedExpected = feedExpected || sensors.throat || sensors.stock;
      if (sensors.throat && !fillingPocket) {
        fillingPocket = true;
        throatSeenMs = millis();
      }
      if (fillingPocket && millis() - throatSeenMs >= POCKET_FILL_MS) {
        digitalWrite(VIBRATOR, LOW);
        gate.write(GATE_EJECT_ANGLE);
        enter(State::EjectingFeed);
      } else if (!fillingPocket && inStateFor(feedExpected ? LIFT_PRIME_MS : POCKET_FILL_MS)) {
        digitalWrite(VIBRATOR, LOW);
        if (feedExpected && ++missedFeeds >= 3) sendFault(F("Stock did not reach the throat. Check the lift and return track."));
        else enter(State::EmptyWait);
      }
      break;
    }
    case State::EjectingFeed:
      feedExpected = feedExpected || sensors.throat || sensors.stock;
      if (inStateFor(400)) {
        if (sensors.gateHome) {
          sendFault(F("The feeder did not leave its home switch."));
          break;
        }
        gate.write(GATE_HOME_ANGLE);
        enter(State::ReturningFeed);
      }
      break;
    case State::ReturningFeed:
      if (!inStateFor(400)) break;
      if (!sensors.gateHome || !sensors.trapClosed || sensors.clampClosed || sensors.exitMask) {
        sendFault(F("The feeder, trap, clamp, or exits are out of position."));
      } else if (nestStable(true)) {
        missedFeeds = 0;
        clamp.write(CLAMP_CLOSED_ANGLE);
        enter(State::Clamping);
      } else if (feedExpected && ++missedFeeds >= 3) {
        sendFault(F("Three feed attempts failed while stock was detected. Clear the hopper and track."));
      } else {
        if (!feedExpected) missedFeeds = 0;
        enter(State::EmptyWait);
      }
      break;
    case State::EmptyWait:
      if (inStateFor(1200)) beginFeed();
      break;
    case State::Clamping:
      if (inStateFor(380) && probeHeld()) enter(State::PreCoarseDischarge);
      break;
    case State::PreCoarseDischarge:
      if (probeHeld()) beginCoarse();
      break;
    case State::CoarseStep:
      probeHeld();
      break;
    case State::PreFineDischarge:
      if (probeHeld()) beginFine();
      break;
    case State::FineStep:
      if (probeHeld()) measureFine();
      break;
    case State::FinalDischarge:
      if (probeHeld() && dischargeComplete()) sendMeasurement();
      break;
    case State::AwaitingRoute:
      if (probeHeld() && inStateFor(ROUTE_TIMEOUT_MS)) {
        sendFault(F("Routing timed out. The part is held in the nest."));
      }
      break;
    case State::Positioning:
      if (probeHeld()) {
        if (!selectorAtBin()) selectorStableMs = millis();
        if (inStateFor(2200)) {
          sendFault(F("The chute did not settle at the calibrated bin position."));
        } else if (inStateFor(650) && millis() - selectorStableMs >= 150) {
          if (averageAdc(PROBE_ADC) > DISCHARGED_ADC_MAX) {
            sendFault(F("Probe voltage rose again before release."));
          } else {
            clamp.write(CLAMP_OPEN_ANGLE);
            enter(State::OpeningClamp);
          }
        }
      }
      break;
    case State::OpeningClamp:
      if (inStateFor(380)) beginDrop();
      break;
    case State::Dropping:
      confirmDrop();
      break;
    case State::ClosingTrap:
      if (sensors.exitMask || sensors.nest) {
        sendFault(F("Unexpected second part or exit pulse. Check the bin before restarting."));
      } else if (inStateFor(400)) {
        sendSorted();
        if (!sensors.trapClosed) sendFault(F("The part cleared the exit but the trap did not close."));
        else if (stopRequested) stopNow();
        else beginFeed();
      }
      break;
  }
}

bool parseNumber(char*& input, unsigned long& number) {
  while (*input == ' ') ++input;
  if (*input < '0' || *input > '9') return false;
  char* end;
  number = strtoul(input, &end, 10);
  input = end;
  return true;
}

void receiveRoute(char* input) {
  unsigned long id;
  unsigned long bin;
  if (state != State::AwaitingRoute || !parseNumber(input, id) || *input != ' ' ||
      !parseNumber(input, bin) || *input || id != itemId || bin >= BIN_COUNT) return;
  if (measurement.reviewReason && bin != 0) {
    sendFault(F("An inconclusive measurement must be routed to review bin 0."));
    return;
  }
  requestedBin = uint8_t(bin);
  selectorStableMs = millis();
  chute.write(BIN_ANGLES[requestedBin]);
  enter(State::Positioning);
}

void printCalibrationStatus() {
  Serial.print(F("{\"event\":\"calibration\",\"positionAdc\":"));
  Serial.print(averageAdc(CHUTE_ADC));
  Serial.print(F(",\"probeAdc\":"));
  Serial.print(averageAdc(PROBE_ADC));
  Serial.print(F(",\"nestBlocked\":"));
  Serial.print(sensors.nest);
  Serial.print(F(",\"throatBlocked\":"));
  Serial.print(sensors.throat);
  Serial.print(F(",\"stockBlocked\":"));
  Serial.print(sensors.stock);
  Serial.print(F(",\"gateHome\":"));
  Serial.print(sensors.gateHome);
  Serial.print(F(",\"trapClosed\":"));
  Serial.print(sensors.trapClosed);
  Serial.print(F(",\"clampClosed\":"));
  Serial.print(sensors.clampClosed);
  Serial.print(F(",\"exitMask\":"));
  Serial.print(sensors.exitMask);
  Serial.println(F("}"));
}

void measureOpenReference() {
  if (sensors.nest) return;
  int zero = averageAdc(PROBE_ADC);
  if (zero > DISCHARGED_ADC_MAX) return;
  enableSource(FINE_SOURCE);
  delay(3);
  int fine = averageAdc(PROBE_ADC);
  enableSource(COARSE_SOURCE);
  delay(3);
  int coarse = averageAdc(PROBE_ADC);
  discharge();
  Serial.print(F("{\"event\":\"calibration\",\"zeroAdc\":"));
  Serial.print(zero);
  Serial.print(F(",\"fineOpenAdc\":"));
  Serial.print(fine);
  Serial.print(F(",\"coarseOpenAdc\":"));
  Serial.print(coarse);
  Serial.println(F("}"));
}

void handleCommand() {
  if (!strcmp(command, "HELLO")) {
    if (state == State::Idle) sendReady();
  } else if (!strcmp(command, "START")) {
    if (state == State::Idle) beginRun();
    else if (!checkingProbe && Serial.availableForWrite() >= 22) Serial.println(F("{\"event\":\"started\"}"));
  } else if (!strcmp(command, "STOP")) {
    if (state == State::Dropping || state == State::ClosingTrap) stopRequested = true;
    else stopNow();
  } else if (!strcmp(command, "PING")) {
    hostSeenMs = millis();
    // Avoid waiting on the UART while timed ADC samples or exit pulses are pending.
    if (Serial.availableForWrite() >= 18) Serial.println(F("{\"event\":\"pong\"}"));
  } else if (!strncmp(command, "ROUTE ", 6)) {
    receiveRoute(command + 6);
  } else if (state == State::Idle) {
    if (!strcmp(command, "CAL STATUS")) printCalibrationStatus();
    else if (!strcmp(command, "CAL PARK")) {
      parkAxes();
      Serial.println(F("{\"event\":\"calibration\",\"action\":\"parking\"}"));
    }
    else if (!strcmp(command, "CAL OPEN")) measureOpenReference();
    else if (!strcmp(command, "CAL MEASURE")) {
      checkingProbe = true;
      hostSeenMs = millis();
      discharge();
      enter(State::PreCoarseDischarge);
    }
    else if (!strncmp(command, "CAL BIN ", 8)) {
      char* argument = command + 8;
      unsigned long bin;
      if (parseNumber(argument, bin) && !*argument && bin < BIN_COUNT) {
        positionServo(chute, CHUTE_SERVO, BIN_ANGLES[bin]);
        Serial.println(F("{\"event\":\"calibration\",\"action\":\"binMoving\"}"));
      }
    }
  }
}

void pollCommands() {
  // Bound controller time spent parsing a buffered burst of input.
  for (uint8_t readCount = 0; readCount < 8 && Serial.available(); ++readCount) {
    char ch = Serial.read();
    if (ch == '\r') continue;
    if (ch == '\n') {
      if (!commandOverflow) {
        command[commandLength] = '\0';
        handleCommand();
      }
      commandLength = 0;
      commandOverflow = false;
    } else if (commandLength < sizeof(command) - 1) {
      command[commandLength++] = ch;
    } else {
      commandOverflow = true;
    }
  }
}

}  // namespace

void setupController() {
  Serial.begin(115200);
  for (uint8_t pin : PULLUP_INPUTS) {
    pinMode(pin, INPUT_PULLUP);
  }
  pinMode(SENSOR_DATA, INPUT);
  pinMode(SENSOR_LOAD, OUTPUT);
  pinMode(SENSOR_CLOCK, OUTPUT);
  pinMode(VIBRATOR, OUTPUT);
  digitalWrite(VIBRATOR, LOW);
  digitalWrite(SENSOR_LOAD, HIGH);
  digitalWrite(SENSOR_CLOCK, LOW);
  discharge();
  analogRead(PROBE_ADC);
  pollSensors();
  sendReady();
}

void loopController() {
  if (state == State::CoarseStep) {
    measureCoarse();
    // Keep optical polling and UART handling out of the brief ADC capture window.
    if (state == State::CoarseStep &&
        micros() - trace.startUs + ADC_POLL_GUARD_US >= nextCoarseTime()) return;
  }
  pollSensors();
  updateMechanism();
  pollCommands();
}
