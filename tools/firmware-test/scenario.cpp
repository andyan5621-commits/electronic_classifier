// Execute the production state machine with a virtual clock, ADC and mechanism.
#include "controller.cpp"
#include <cstdlib>

SerialFixture Serial;
unsigned long clockUs = 0, sourceStartedUs = 0, releasedUs = 0;
int activeSource = 0, sensorBit = 7, servoAngles[32] = {};
bool occupied = false, routed = false, motorOn = false;
int expectedBox = 0;
std::string mode;
const double components[] = {0, 2200, 4700, 10000, 100e-9, 1e-6, 4.7e-6};

bool benchMode() { return mode == "probe" || mode == "openProbe"; }

unsigned long micros() { return clockUs; }
unsigned long millis() { return clockUs / 1000; }
void delay(int ms) { clockUs += 1000 * ms; }

void actuate(int pin, int angle) {
  if (benchMode()) std::abort();
  servoAngles[pin] = angle;
  if (pin == GATE_SERVO && angle == GATE_EJECT_ANGLE) occupied = true;
  if (pin == TRAP_SERVO && angle == TRAP_OPEN_ANGLE) {
    occupied = false;
    releasedUs = clockUs;
  }
}

void digitalWrite(int pin, int level) {
  if (pin == SENSOR_LOAD && level == HIGH) sensorBit = 7;
  if (pin == SENSOR_CLOCK && level == HIGH) --sensorBit;
  if ((pin == COARSE_SOURCE || pin == FINE_SOURCE) && level == HIGH) {
    activeSource = pin;
    sourceStartedUs = clockUs;
  }
  if (pin == VIBRATOR) {
    motorOn = level == HIGH;
    if (benchMode() && motorOn) std::abort();
  }
}

void pinMode(int pin, int modeValue) {
  if (pin == activeSource && modeValue == INPUT) activeSource = 0;
}

int digitalRead(int pin) {
  if (pin == NEST_BEAM) return !occupied;
  if (pin == STOCK_BEAM) return LOW;
  if (pin == GATE_HOME_SWITCH) return servoAngles[GATE_SERVO] != GATE_HOME_ANGLE;
  if (pin == CLAMP_CLOSED_SWITCH) return servoAngles[CLAMP_SERVO] != CLAMP_CLOSED_ANGLE;
  if (pin == TRAP_CLOSED_SWITCH) return servoAngles[TRAP_SERVO] != TRAP_CLOSED_ANGLE;
  if (pin == SENSOR_DATA) {
    const int exitBox = mode == "wrongExit" ? (expectedBox + 1) % 7 : expectedBox;
    const auto sinceDrop = clockUs - releasedUs;
    const bool exitHit = releasedUs && sinceDrop >= 120000 && sinceDrop < 150000;
    const bool throatHit = mode != "liftJam" && (mode != "slowLift" || millis() > 4200);
    return !((sensorBit == 0 && throatHit) || (exitHit && sensorBit == exitBox + 1));
  }
  return HIGH;
}

int analogRead(int pin) {
  const auto sampleTime = clockUs + 16;
  clockUs += 104;
  if (pin == CHUTE_ADC) {
    for (int i = 0; i < 7; ++i) {
      if (servoAngles[CHUTE_SERVO] == BIN_ANGLES[i]) {
        return BIN_POSITION_ADC[i] + (mode == "selectorError" ? 6 : 0);
      }
    }
    return 0;
  }
  if (!activeSource) return 0;
  if (mode == "openProbe") return 1023;
  const double series = activeSource == COARSE_SOURCE ? 100000 : 10000;
  const double part = components[expectedBox];
  const double ratio = expectedBox < 4 ? part / (part + series)
      : -std::expm1(-double(sampleTime - sourceStartedUs) * 1e-6 / (series * part));
  return std::lround(1023 * ratio);
}

int main(int argc, char** argv) {
  if (argc != 3) return 2;
  mode = argv[1];
  expectedBox = std::atoi(argv[2]);
  if (expectedBox < 0 || expectedBox > 6) return 2;
  setupController();
  Serial.input = benchMode() ? "CAL MEASURE\n" : "START\n";
  unsigned long pingMs = 0;
  while (millis() < 35000) {
    loopController();
    if (millis() - pingMs >= 1000) {
      Serial.input += "PING\n";
      pingMs = millis();
    }
    if (state == State::AwaitingRoute && !routed) {
      std::string command;
      if (!std::getline(std::cin, command)) return 3;
      Serial.input += command + "\n";
      routed = true;
    }
    if (routed && state == State::LoadingFeed) return 0;
    if (millis() > 100 && state == State::Idle) return motorOn || activeSource ? 4 : 0;
    clockUs += 15;
  }
  return 5;
}
