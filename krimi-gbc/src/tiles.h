/* Automatisch erzeugt von tools/gen_tiles.py */
#ifndef TILES_H
#define TILES_H
#include <stdint.h>

#define FONT_ORDER " ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789:!>-./?,<"
#define T_HLINE 46
#define CELL_BASE 47
#define GAME_TILE_COUNT 239
#define TITLE_TILE_COUNT 32
#define TITLE_LETTERS "KRIMASTE"
#define SPR_TILE_COUNT 54
#define SPR_TOKEN 2
#define SPR_SKULL 50
#define TOKEN_LETTERS "ABCDEFGHIJLM"

extern const uint8_t bg_tiles[];
extern const uint8_t title_tiles[];
extern const uint8_t spr_tiles[];

#endif
