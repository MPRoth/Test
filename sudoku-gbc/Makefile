# Sudoku fuer den Game Boy Color
# Benoetigt GBDK-2020 (https://github.com/gbdk-2020/gbdk-2020)
GBDK_HOME ?= ../gbdk
LCC = $(GBDK_HOME)/bin/lcc
PYTHON ?= python3

ROM = build/sudoku.gbc
SRC = src/main.c src/tiles.c src/puzzles.c

# -Wm-yc: Game Boy Color mit DMG-Kompatibilitaet, -Wm-yn: Titel im Header
LCCFLAGS = -Wa-l -Wl-m -Wm-yc -Wm-yn"SUDOKU" -Wm-yt0x00

all: $(ROM)

src/tiles.c src/tiles.h: tools/gen_tiles.py
	$(PYTHON) tools/gen_tiles.py src/tiles.c src/tiles.h

src/puzzles.c: tools/gen_puzzles.py
	$(PYTHON) tools/gen_puzzles.py src/puzzles.c

$(ROM): $(SRC) src/tiles.h src/puzzles.h
	@mkdir -p build
	$(LCC) $(LCCFLAGS) -o $@ $(SRC)

clean:
	rm -f build/*

.PHONY: all clean
