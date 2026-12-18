CORE=../../firmware/components/tricore
CFLAGS=-std=c11 -D_POSIX_C_SOURCE=200809L -O1 -g -Wall -Wextra -Wshadow -I$(CORE)/include
test: test_core
	./test_core
	python3 check_jsonl.py /tmp/tri_out.jsonl
test_core: test_core.c $(CORE)/src/*.c
	$(CC) $(CFLAGS) -fsanitize=address,undefined -o $@ test_core.c $(CORE)/src/*.c -lm
clean:
	rm -f test_core /tmp/tri_out.jsonl
sim_device: sim_device.c $(CORE)/src/*.c
	$(CC) $(CFLAGS) -o $@ sim_device.c $(CORE)/src/*.c -lm
