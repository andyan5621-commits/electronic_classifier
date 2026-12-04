#pragma once
void actuate(int pin, int angle);

class Servo {
 public:
  bool attached() const { return pin >= 0; }
  void writeMicroseconds(int pulse) { initialPulse = pulse; }
  void attach(int output, int minimum, int maximum) {
    pin = output;
    actuate(pin, (initialPulse - minimum) * 180 / (maximum - minimum));
  }
  void write(int angle) { if (attached()) actuate(pin, angle); }
 private:
  int pin = -1;
  int initialPulse = 1500;
};
