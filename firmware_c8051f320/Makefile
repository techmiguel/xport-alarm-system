# Open-source build with SDCC. The Keil project (.wsp) and its .hex remain the reference build.
CC     = sdcc
# 16 KB flash minus the 512 bytes reserved at the top; 256 bytes of internal RAM
CFLAGS = -mmcs51 --model-small --code-size 15872 --iram-size 256
OUT    = build

all: $(OUT)/main.hex

$(OUT)/main.ihx: main.c c8051f320_sdcc.h
	mkdir -p $(OUT)
	$(CC) $(CFLAGS) -o $(OUT)/ main.c

$(OUT)/main.hex: $(OUT)/main.ihx
	packihx $< > $@
	@echo "Code size (bytes):" $$(grep -o 'ROM/EPROM/FLASH.*' $(OUT)/main.mem)

clean:
	rm -rf $(OUT)

.PHONY: all clean
