# Capstan build. `make` bootstraps the self-hosted compiler and verifies the fixpoint.
CC      ?= cc
CFLAGS  ?= -O2 -std=gnu11 -Wall -Wno-unused-function -Wno-unused-variable -Wno-unused-but-set-variable -Wno-parentheses-equality
HARDEN_FLAGS = -fstack-protector-strong -fPIE -fno-optimize-sibling-calls
ifeq ($(shell uname -s),Linux)
HARDEN_FLAGS += -pie -D_FORTIFY_SOURCE=2
endif
# The compiler's privileged modules (option A, docs/proposals/CSOURCE-V0.2.md sections 11 and 12):
# only a module whose text is pinned here may build or write C (CSource) or call the format
# encoders file_bytes() and json_text(). The table is written for every build from these lists
# (tools/privileged_table.py) and compiled into the compiler; it pins each module's SHA-256, so a
# module is privileged by its content, never by its path. PRIV_COMPILER is the compiler itself
# (every privilege); the others are the encoders section 5.5 of SINK-TYPES-PATHS-V0.1 lists.
PRIV_COMPILER   = compiler/ast.cap compiler/lexer.cap compiler/parser.cap compiler/checker.cap compiler/ranges.cap compiler/codegen.cap compiler/native.cap compiler/seachest_embed.cap lib/seachest/sha256.cap compiler/seachest_pin.cap compiler/privileged_pin.cap compiler/main.cap
# The native drivers bin/capstan builds, and the verification modules built into them (the
# aggregate driver imports the CCAM aggregate programs from ccam_aggregate_native_checked_entry.cap),
# write native images and vectors with file_bytes().
PRIV_FILE_BYTES = tools/fmt.cap tools/native_driver.cap tools/native_aggregate_driver.cap verification/ccam_native_x64.cap lib/shroud/png.cap \
                  verification/ccam_aggregate_native_arena_lifecycle.cap \
                  verification/ccam_aggregate_native_arena_reserve.cap \
                  verification/ccam_aggregate_native_arena_slots.cap \
                  verification/ccam_aggregate_native_join.cap \
                  verification/ccam_aggregate_native_log_bridge.cap \
                  verification/ccam_aggregate_native_log_escape.cap \
                  verification/ccam_aggregate_native_process_argv.cap \
                  verification/ccam_aggregate_native_record_boundary.cap \
                  verification/ccam_aggregate_native_scalar_list.cap \
                  verification/ccam_aggregate_native_scalar_record.cap \
                  verification/ccam_aggregate_native_stdout.cap \
                  verification/ccam_aggregate_native_string_conversion.cap \
                  verification/ccam_aggregate_native_taint_validation.cap \
                  verification/ccam_aggregate_native_tainted_list.cap \
                  verification/ccam_aggregate_native_tainted_slice.cap
PRIV_JSON_TEXT  = lib/shroud/a11y.cap
# In a build that passes --seachest-tests (never with --release), the files that may reach Seachest's
# internals, also pinned by content (compiler/checker.cap, seachest_internals_granted): the compiler
# modules that call sc_sha256, and Seachest's own tests that need its internals, its test services or
# its clock and jitter controls. A file's path grants nothing, so tests/seachest/evil.cap is an
# ordinary program. Adding a file to either list is a change of authority and is reviewed as one.
PRIV_SEACHEST_COMPILER = compiler/native.cap compiler/seachest_pin.cap compiler/privileged_pin.cap
PRIV_SEACHEST_TESTS = tests/seachest/acvp/runner.cap \
                  tests/seachest/api/api_test.cap \
                  tests/seachest/bignum/bignum.cap \
                  tests/seachest/builtins/indicator_failed.cap \
                  tests/seachest/jitter/capture.cap \
                  tests/seachest/jitter/health.cap \
                  tests/seachest/jitter/once.cap \
                  tests/seachest/kw/kw.cap \
                  tests/seachest/l1b-sha2-hmac-kdf/l1b.cap \
                  tests/seachest/l2-drbg/l2.cap \
                  tests/seachest/l3-aes-gcm/aes_gcm.cap \
                  tests/seachest/l4-ecc/ecc.cap \
                  tests/seachest/l5-pqc/keccak_test.cap \
                  tests/seachest/l5-pqc/mldsa_test.cap \
                  tests/seachest/l5-pqc/mlkem_test.cap \
                  tests/seachest/process/process_test.cap \
                  tests/seachest/services.cap \
                  tests/seachest/timer/capture.cap \
                  tests/seachest/timer/timer.cap \
                  tests/seachest/timer/variants.cap \
                  tests/seachest/timing/timing.cap \
                  tests/seachest/zeroise/zeroise.cap
PRIV_TABLE      = build/privileged_table.cap
SRC      = compiler/ast.cap compiler/lexer.cap compiler/parser.cap compiler/checker.cap compiler/ranges.cap compiler/codegen.cap compiler/native.cap compiler/seachest_embed.cap lib/seachest/sha256.cap compiler/seachest_pin.cap compiler/privileged_pin.cap build/privileged_table.cap compiler/main.cap
RT       = runtime/capstan_rt.h runtime/capstan_gc.h

.PHONY: all bootstrap native fmt lsp test clean

all: bootstrap fmt lsp

$(PRIV_TABLE): Makefile tools/privileged_table.py $(PRIV_COMPILER) $(PRIV_FILE_BYTES) $(PRIV_JSON_TEXT) $(PRIV_SEACHEST_COMPILER) $(PRIV_SEACHEST_TESTS)
	@mkdir -p build
	python3 -I tools/privileged_table.py $@ --compiler $(PRIV_COMPILER) --file-bytes $(PRIV_FILE_BYTES) --json-text $(PRIV_JSON_TEXT) \
	    --seachest-compiler $(PRIV_SEACHEST_COMPILER) --seachest-tests $(PRIV_SEACHEST_TESTS)

# Stage 0 (Python) translates the compiler so it can run once.
build/stage1.py: bootstrap/capstan0.py $(SRC)
	@mkdir -p build
	python3 bootstrap/capstan0.py $@ $(SRC)

# Stage 1 (the Capstan compiler, running under Python) compiles itself to C.
build/stage2.c: build/stage1.py
	python3 build/stage1.py build --seachest-tests -o $@ $(SRC)

build/capstanc2: build/stage2.c $(RT)
	$(CC) $(CFLAGS) $(HARDEN_FLAGS) -Iruntime $< -o $@

# Stage 2 (native) compiles itself again; the output must be identical.
build/stage3.c: build/capstanc2 $(SRC)
	./build/capstanc2 build --seachest-tests -o $@ $(SRC)

build/capstanc: build/stage3.c $(RT)
	@cmp build/stage2.c build/stage3.c && echo "fixpoint reached: the compiler reproduces itself exactly"
	$(CC) $(CFLAGS) $(HARDEN_FLAGS) -Iruntime $< -o $@

bootstrap: build/capstanc

# The C-free compiler (Linux x86-64, docs/NATIVE-BACKEND.md). The native backend
# compiles the compiler; that executable compiles it again, and the result must
# compile itself to an identical file: a native fixpoint with no C compiler,
# assembler, linker or C library in the loop.
NATIVE_RT = lib/native/rt.cap
build/capstanc-native: build/capstanc $(SRC) $(NATIVE_RT)
	./build/capstanc native --seachest-tests -o build/capstanc-n1 --rt $(NATIVE_RT) $(SRC)
	chmod 755 build/capstanc-n1
	./build/capstanc-n1 native --seachest-tests -o build/capstanc-n2 --rt $(NATIVE_RT) $(SRC)
	chmod 755 build/capstanc-n2
	./build/capstanc-n2 native --seachest-tests -o build/capstanc-n3 --rt $(NATIVE_RT) $(SRC)
	@cmp build/capstanc-n2 build/capstanc-n3 && echo "native fixpoint reached: the native compiler reproduces itself exactly"
	mv -f build/capstanc-n3 build/capstanc-native
	chmod 755 build/capstanc-native
	rm -f build/capstanc-n1 build/capstanc-n2

native: build/capstanc-native

# The formatter, written in Capstan. Building it reports one AUDIT warning: the
# single trust() that lets it write a verified source file back.
build/capstanfmt: build/capstanc tools/fmt.cap $(RT)
	./build/capstanc build -o build/fmt.c tools/fmt.cap
	$(CC) $(CFLAGS) $(HARDEN_FLAGS) -Iruntime build/fmt.c -o $@

fmt: build/capstanfmt

# The language server, written in Capstan and built together with the compiler's front
# end so that it reports exactly what the compiler reports.
# Seachest's pins (seachest_embed, sha256, seachest_pin) let it tell which files are Seachest,
# as the compiler does; seachest_pin.cap reaches sha256.cap's internals, hence --seachest-tests.
# The privileged table and privileged_pin let it tell which files are the compiler's privileged
# modules, as the compiler does (option A).
LSP_SRC  = compiler/ast.cap compiler/lexer.cap compiler/parser.cap compiler/checker.cap compiler/ranges.cap compiler/codegen.cap compiler/seachest_embed.cap lib/seachest/sha256.cap compiler/seachest_pin.cap compiler/privileged_pin.cap $(PRIV_TABLE) tools/lsp.cap
build/capstan-lsp: build/capstanc $(LSP_SRC) $(RT)
	./build/capstanc build --seachest-tests -o build/lsp.c $(LSP_SRC)
	$(CC) $(CFLAGS) $(HARDEN_FLAGS) -Iruntime build/lsp.c -o $@

lsp: build/capstan-lsp

test: build/capstanc build/capstanfmt build/capstan-lsp
	./tests/run.sh

clean:
	rm -rf build
