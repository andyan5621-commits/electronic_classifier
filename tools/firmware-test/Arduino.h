#pragma once
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <iomanip>
#include <iostream>
#include <string>

using std::max;
using std::min;
using __FlashStringHelper = char;
#define F(text) text
#define PROGMEM
#define pgm_read_dword(pointer) (*(pointer))
enum { LOW, HIGH, OUTPUT, INPUT, INPUT_PULLUP };
enum { A0 = 14, A1, A2, A3, A4, A5 };
unsigned long millis();
unsigned long micros();
void delay(int ms);
int digitalRead(int pin);
void digitalWrite(int pin, int value);
int analogRead(int pin);
void pinMode(int pin, int mode);
inline long map(long v, long a, long b, long c, long d) {
  return c + (v - a) * (d - c) / (b - a);
}

class SerialFixture {
 public:
  std::string input;
  void begin(int) {}
  int available() { return static_cast<int>(input.size()); }
  int availableForWrite() { return 64; }
  char read() {
    char ch = input.front();
    input.erase(0, 1);
    return ch;
  }
  template<class T> void print(T value) { std::cout << value; }
  void print(uint8_t value) { std::cout << int(value); }
  void print(float value, uint8_t digits) {
    std::cout << std::fixed << std::setprecision(digits) << value;
  }
  template<class T> void println(T value) {
    print(value);
    std::cout << std::endl;
  }
};
extern SerialFixture Serial;
