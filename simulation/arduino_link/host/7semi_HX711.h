#pragma once
enum { GAIN_128 }; extern float hostGrams;
struct HX711_7semi { HX711_7semi(int, int) {} void begin() {} void setGain(int) {} void setTimeout(int) {} void setScale(float) {} void tare() {} float getWeight(int) { return hostGrams; } long readRaw() { return 0; } bool isReady() { return true; } };
