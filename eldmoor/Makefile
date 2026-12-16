# ELDMOOR - Build fuer GBA / Analog Pocket
# Voraussetzungen: rustup (Nightly wird ueber rust-toolchain.toml automatisch geholt)
#                  cargo install agb-gbafix
#                  python3 + Pillow (nur zum Neuerzeugen der Grafiken)

ELF = target/thumbv4t-none-eabi/release/eldmoor
ROM = build/eldmoor.gba

all: $(ROM)

$(ROM): FORCE
	cargo build --release
	mkdir -p build
	agb-gbafix $(ELF) -o $(ROM)

assets:
	python3 tools/gen_world.py
	python3 tools/gen_sprites.py

run: $(ROM)
	mgba-qt $(ROM)

clean:
	cargo clean
	rm -f $(ROM)

FORCE:
.PHONY: all assets run clean FORCE
