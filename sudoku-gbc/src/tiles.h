/* Automatisch erzeugt von tools/gen_tiles.py */
#ifndef TILES_H
#define TILES_H
#include <stdint.h>

#define FONT_ORDER " ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789:!>-./?,"
#define T_HLINE 45
#define CELL_BASE 46
#define PANEL_L 206
#define PANEL_R 219
#define GAME_TILE_COUNT 231
#define TITLE_TILE_COUNT 20
#define TITLE_LETTERS "SUDOK"
#define SPR_TILE_COUNT 37

extern const uint8_t bg_tiles[];
extern const uint8_t title_tiles[];
extern const uint8_t spr_tiles[];

#endif
