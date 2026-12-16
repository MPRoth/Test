#ifndef CASES_H
#define CASES_H
#include <stdint.h>

#define CASES_PER_LEVEL 40
#define CASE_SIZE 68

/* Objekte */
#define O_NONE   0
#define O_CHAIR  1
#define O_BED    2
#define O_CARPET 3
#define O_PLANT  4
#define O_TABLE  5
#define O_SHELF  6
#define O_TV     7

/* Hinweistypen */
#define C_NONE    0
#define C_ROOM    1
#define C_NOTROOM 2
#define C_ON      3
#define C_BESIDE  4
#define C_ROW     5
#define C_COL     6
#define C_ALONE   7
#define C_WITH    8
#define C_FLOOR   9

extern const uint8_t case_data[3][CASES_PER_LEVEL][CASE_SIZE];

#endif
