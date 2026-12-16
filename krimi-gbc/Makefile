# Krimi-Raster fuer den Game Boy Color
# Benoetigt GBDK-2020 (https://github.com/gbdk-2020/gbdk-2020)
GBDK_HOME ?= ../gbdk
LCC = $(GBDK_HOME)/bin/lcc
PYTHON ?= python3

ROM = build/krimi.gbc
SRC = src/main.c src/tiles.c src/cases.c

# -Wm-yc: nur Game Boy Color, -Wm-yn: Titel im Header
LCCFLAGS = -Wa-l -Wl-m -Wm-yC -Wm-yn"KRIMI" -Wm-yt0x00

all: $(ROM)

src/tiles.c src/tiles.h: tools/gen_tiles.py
	$(PYTHON) tools/gen_tiles.py src/tiles.c src/tiles.h

src/cases.c: tools/gen_cases.py
	$(PYTHON) tools/gen_cases.py src/cases.c

$(ROM): $(SRC) src/tiles.h src/cases.h
	@mkdir -p build
	$(LCC) $(LCCFLAGS) -o $@ $(SRC)

clean:
	rm -f build/*

.PHONY: all clean
