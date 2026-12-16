#ifndef PUZZLES_H
#define PUZZLES_H
#include <stdint.h>

#define PUZZLES_PER_LEVEL 40

/* Bits 0-3: Loesung (1-9), Bit 4: vorgegebene Zahl */
extern const uint8_t puzzle_data[3][PUZZLES_PER_LEVEL][81];

#endif
