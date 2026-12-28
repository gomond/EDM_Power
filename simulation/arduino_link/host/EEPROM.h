#pragma once
struct EepromStub { template <class T> void get(int, T &v) { v = 0; } template <class T> void put(int, T) {} }; static EepromStub EEPROM;
