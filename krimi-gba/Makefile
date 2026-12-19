# KRIMI-RASTER - Build fuer GBA / Analog Pocket
# Voraussetzungen: rustup (Nightly wird ueber rust-toolchain.toml automatisch geholt)
#                  cargo install agb-gbafix
#                  python3 + Pillow (nur zum Neuerzeugen von Grafiken und Faellen)

ELF = target/thumbv4t-none-eabi/release/krimi
ROM = build/krimi.gba

all: $(ROM)

$(ROM): FORCE
	cargo build --release
	mkdir -p build
	agb-gbafix $(ELF) -o $(ROM)

assets:
	python3 tools/gen_gfx.py
	python3 tools/gen_cases.py src/cases.rs

run: $(ROM)
	mgba-qt $(ROM)

clean:
	cargo clean
	rm -f $(ROM)

FORCE:
.PHONY: all assets run clean FORCE
