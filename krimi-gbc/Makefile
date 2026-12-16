# Krimi-Raster fuer den Game Boy Color
# Benoetigt GBDK-2020 (https://github.com/gbdk-2020/gbdk-2020)
GBDK_HOME ?= ../gbdk
LCC = $(GBDK_HOME)/bin/lcc
PYTHON ?= python3

ROM = build/krimi.gbc
SRC = src/main.c src/tiles.c src/cases0.c src/cases1.c src/cases2.c

# -Wm-yC: nur Game Boy Color, -Wm-yn: Titel im Header
# MBC5 (-Wl-yt0x19), Bankanzahl automatisch, Faelle per -autobank in eigene Baenke
LCCFLAGS = -Wa-l -Wl-m -Wm-yC -Wm-yn"KRIMI" -Wl-yt0x19 -Wl-yoA -autobank

all: $(ROM)

src/tiles.c src/tiles.h: tools/gen_tiles.py
	$(PYTHON) tools/gen_tiles.py src/tiles.c src/tiles.h

src/cases0.c src/cases1.c src/cases2.c: tools/gen_cases.py
	$(PYTHON) tools/gen_cases.py src

$(ROM): $(SRC) src/tiles.h src/cases.h
	@mkdir -p build
	$(LCC) $(LCCFLAGS) -o $@ $(SRC)

clean:
	rm -f build/*

.PHONY: all clean
