# RunPKG-NG launcher
#
#   make PS5_PAYLOAD_SDK=/path/to/sdk KSTUFF_ELF=... BACKPORK_ELF=...
#
# HOST_TEST=1 builds the same sources with the host compiler so that the
# protocol can be tested on a PC (see tests/loopback_test.py).
# LOADER_PORT, PAUSE_MS and CONNECT_TRIES can be overridden for tests.

KSTUFF_ELF ?= build/kstuff.elf
BACKPORK_ELF ?= build/ps5-backpork.elf
ELF        ?= RunPKG-NG.elf

ifdef HOST_TEST
CFLAGS += -DRG_HOST_TEST -Werror
else
PS5_PAYLOAD_SDK ?= /opt/ps5-payload-sdk
include $(PS5_PAYLOAD_SDK)/toolchain/prospero.mk
endif

CFLAGS += -O2 -Wall -Wextra -std=gnu11

ifdef LOADER_PORT
CFLAGS += -DLOADER_PORT=$(LOADER_PORT)
endif
ifdef PAUSE_MS
CFLAGS += -DPAUSE_MS=$(PAUSE_MS)
endif
ifdef CONNECT_TRIES
CFLAGS += -DCONNECT_TRIES=$(CONNECT_TRIES)
endif

all: $(ELF)

main.o: main.c
	$(CC) $(CFLAGS) -c $< -o $@

payloads.o: payloads.S $(KSTUFF_ELF) $(BACKPORK_ELF)
	$(CC) -DKSTUFF_ELF=\"$(KSTUFF_ELF)\" -DBACKPORK_ELF=\"$(BACKPORK_ELF)\" -c $< -o $@

$(ELF): main.o payloads.o
	$(CC) $^ -o $@

clean:
	rm -f $(ELF) main.o payloads.o

.PHONY: all clean
