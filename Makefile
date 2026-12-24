DK ?= $(HOME)/.devkitsms
CF = -mz80 -I$(DK)/include --peep-file $(DK)/include/peep-rules.txt --opt-code-speed --max-allocs-per-node 20000
SRC = main stream sound data
all: havoc_helix.sms
src/data.c: tools/build.py tools/track.py tools/cars.py tools/art.py tools/font.py tools/encode.py tools/enc.c tools/rast.c tools/music.py
	cd tools && gcc -O3 -march=native -ffast-math -shared -fPIC -o librast.so rast.c -lm && gcc -O3 -march=native -DFL=1 -shared -fPIC -o libenc.so enc.c && python3 build.py
gen/%.rel: src/%.c src/data.c src/game.h
	sdcc -c $(CF) $< -o $@
havoc_helix.sms: $(SRC:%=gen/%.rel) tools/mkrom.py
	cp $(DK)/lib/crt0_sms.rel $(DK)/lib/SMSlib.lib gen/
	cd gen && sdcc -o game.ihx -mz80 --no-std-crt0 --data-loc 0xC000 crt0_sms.rel $(SRC:%=%.rel) SMSlib.lib
	cd gen && $(DK)/bin/ihx2sms game.ihx code.sms && python3 ../tools/mkrom.py code.sms bank_data.bin ../havoc_helix.sms
test: havoc_helix.sms
	$(DK)/bin/smstest havoc_helix.sms tests/playtest.txt
