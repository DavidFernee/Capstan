# Capstan build. `make` bootstraps the self-hosted compiler and verifies the fixpoint.
CC      ?= cc
CFLAGS  ?= -O2 -std=gnu11 -Wall -Wno-unused-function -Wno-unused-variable -Wno-unused-but-set-variable -Wno-parentheses-equality
# ASLR and DEP are mandatory (decisions 4, 5 and 9 of 15 December 2026): the toolchain is linked by
# tools/capstan-cc, as bin/capstan links every program: static-pie against musl on Linux (musl-gcc,
# or CAPSTAN_MUSL_CC; Debian and Ubuntu: apt-get install musl-tools), so no dynamic loader or
# preloaded library runs before its start-up check; on macOS PIE and signed with the hardened
# runtime. Each is then checked as bin/capstan checks its output (tools/aslr_dep_check.py), and
# refuses to run otherwise (runtime/capstan_platform.h).
LINK = CC="$(CC)" tools/capstan-cc
CHECK = python3 -I -S tools/aslr_dep_check.py
# The compiler's privileged modules (option A, docs/proposals/CSOURCE-V0.2.md sections 11 and 12):
# only a module whose text is pinned here may build or write C (CSource) or call the format
# encoders file_bytes() and json_text(). The table is written for every build from these lists
# (tools/privileged_table.py) and compiled into the compiler; it pins each module's SHA-256, so a
# module is privileged by its content, never by its path. PRIV_COMPILER is the compiler itself
# (every privilege); the others are the encoders section 5.5 of SINK-TYPES-PATHS-V0.1 lists.
PRIV_COMPILER   = compiler/ast.cap compiler/lexer.cap compiler/parser.cap compiler/checker.cap compiler/ranges.cap compiler/codegen.cap compiler/native.cap compiler/seachest_embed.cap lib/seachest/sha256.cap compiler/seachest_pin.cap compiler/privileged_pin.cap compiler/authority_production.cap compiler/main.cap
# The test toolchain's authority module (option B, CSOURCE-V0.2 section 12): a compiler module, so
# the production compiler can build the test compiler; it is in no production build (SRC).
PRIV_COMPILER_TEST = compiler/authority_test.cap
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
PRIV_JSON_TEXT  = lib/shroud/a11y.cap tools/lsp.cap lib/std/json.cap
# A pinned module keeps a privilege only while every declaration it uses is pinned too (the closure
# rule, compiler/checker.cap privilege_closure; review rv37). The modules the file_bytes() and
# json_text() modules use, which have no privilege of their own, are pinned here as their
# dependencies: their text is fixed, and they may use those encoders no more than any program may.
PRIV_DEPENDENCIES = lib/std/core.cap \
                  lib/std/collections.cap \
                  lib/std/utf8.cap \
                  lib/shroud/color.cap \
                  lib/shroud/compose.cap \
                  lib/shroud/compose_table.cap \
                  lib/shroud/geom.cap \
                  lib/shroud/host_errors.cap \
                  lib/shroud/keyboard.cap \
                  lib/shroud/layout.cap \
                  lib/shroud/paint.cap \
                  lib/shroud/path.cap \
                  lib/shroud/raster.cap \
                  lib/shroud/text.cap \
                  lib/shroud/theme.cap \
                  lib/shroud/ttf.cap \
                  lib/shroud/ui.cap \
                  lib/shroud/view.cap \
                  lib/shroud/wayland_client.cap \
                  lib/shroud/wayland_wire.cap \
                  lib/shroud/wayland_wire_protocol.cap \
                  lib/shroud/wayland_wire_registry.cap \
                  lib/shroud/xkb.cap \
                  lib/shroud/xkb_keysyms.cap \
                  verification/ccam_aggregate_block.cap \
                  verification/ccam_aggregate_branch.cap \
                  verification/ccam_aggregate_byte_buffer.cap \
                  verification/ccam_aggregate_calls.cap \
                  verification/ccam_aggregate_cfg.cap \
                  verification/ccam_aggregate_checked_source.cap \
                  verification/ccam_aggregate_cursor.cap \
                  verification/ccam_aggregate_dispatch.cap \
                  verification/ccam_aggregate_elf_header.cap \
                  verification/ccam_aggregate_elf_ident.cap \
                  verification/ccam_aggregate_elf_image.cap \
                  verification/ccam_aggregate_elf_segment.cap \
                  verification/ccam_aggregate_executor.cap \
                  verification/ccam_aggregate_exit_code.cap \
                  verification/ccam_aggregate_fixedpoint.cap \
                  verification/ccam_aggregate_flow.cap \
                  verification/ccam_aggregate_frames.cap \
                  verification/ccam_aggregate_invoke.cap \
                  verification/ccam_aggregate_machine.cap \
                  verification/ccam_aggregate_movimm.cap \
                  verification/ccam_aggregate_native_checked_entry.cap \
                  verification/ccam_aggregate_native_direct_calls.cap \
                  verification/ccam_aggregate_native_map.cap \
                  verification/ccam_aggregate_native_record_lowering.cap \
                  verification/ccam_aggregate_native_reference_list.cap \
                  verification/ccam_aggregate_native_reg.cap \
                  verification/ccam_aggregate_native_string_copy.cap \
                  verification/ccam_aggregate_nominal_call.cap \
                  verification/ccam_aggregate_padding.cap \
                  verification/ccam_aggregate_patch32.cap \
                  verification/ccam_aggregate_program.cap \
                  verification/ccam_aggregate_rel32.cap \
                  verification/ccam_aggregate_schema.cap \
                  verification/ccam_aggregate_sealed_program.cap \
                  verification/ccam_aggregate_stack.cap \
                  verification/ccam_aggregate_syscall.cap \
                  verification/ccam_aggregate_transfer.cap \
                  verification/ccam_aggregate_u16.cap \
                  verification/ccam_aggregate_u32.cap \
                  verification/ccam_aggregate_u64.cap \
                  verification/ccam_calls.cap \
                  verification/ccam_core.cap \
                  verification/ccam_direct_elf.cap \
                  verification/ccam_heap.cap \
                  verification/ccam_lowering.cap \
                  verification/ccam_memory_reservation.cap \
                  verification/ccam_memory_store_model.cap \
                  verification/ccam_memory_unwind_model.cap \
                  verification/native_alu_encoding.cap \
                  verification/native_binary_fields.cap \
                  verification/native_elf64.cap \
                  verification/native_link_model.cap \
                  verification/native_rel32.cap
# tcp_receive() and udp_receive() (raw network bytes) belong to the network library, pinned by
# content with the same closure rule, never by a lib/net/ path. The network client tests that
# exercise the raw receive are pinned in the test table only, gated on --privileged-tests
# (PRIV_NET_RECEIVE_TESTS, option B), so no production program can use one as a back door.
PRIV_NET_RECEIVE = lib/net/address.cap lib/net/net_errors.cap lib/net/sealed.cap lib/net/sealed_actor.cap
PRIV_NET_RECEIVE_TESTS = tests/net/tcp4_client.cap tests/net/tcp_client.cap tests/net/udp_client.cap \
                  tests/net/tcp_client_ipv4.cap tests/net/udp_client_ipv4.cap tests/net/actor_client.cap \
                  tests/net/actor_client_ipv4.cap
# The files that may reach Seachest's internals, pinned by content (compiler/checker.cap,
# seachest_internals_granted): the compiler modules that call sc_sha256 (a production privilege),
# and Seachest's own tests that need its internals, its test services or its clock and jitter
# controls, which only the test table pins (PRIV_TABLE_TEST), for the test compiler's
# --seachest-tests. A file's path grants nothing, so tests/seachest/evil.cap is an ordinary
# program. Adding a file to either list is a change of authority and is reviewed as one.
PRIV_SEACHEST_COMPILER = compiler/native.cap compiler/seachest_pin.cap compiler/privileged_pin.cap
PRIV_SEACHEST_TESTS = tests/seachest/acvp/runner.cap \
                  tests/seachest/api/api_test.cap \
                  tests/seachest/bignum/bignum.cap \
                  tests/seachest/builtins/indicator_failed.cap \
                  tests/seachest/jitter/capture.cap \
                  tests/seachest/jitter/health.cap \
                  tests/seachest/jitter/once.cap \
                  tests/seachest/jitter/platform.cap \
                  tests/seachest/kat.cap \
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
# The Aldis known-answer tests need Seachest's known-answer-test handle (a test service, CWE-489:
# its DRBG is seeded from their own bytes) to make reproducible keys, and secrets of chosen bytes
# (seachest_secret_import_for_test, made in tests/aldis/agree_double.cap), and nothing else of
# Seachest's test authority: pinned in the test table only, for the test services alone
# (PRIV_SEACHEST_TEST_SERVICES), not Seachest's internals, clock or jitter controls.
PRIV_SEACHEST_TEST_SERVICES = tests/aldis/agree_double.cap tests/aldis/p4_fail_closed.cap tests/aldis/p4_handshake.cap \
                  tests/aldis/p4_kat.cap tests/aldis/p5_kat.cap tests/aldis/p5_ratchet.cap \
                  tests/seachest/secrets/secrets.cap
# What the Aldis known-answer tests run besides Seachest: pinned, in the test table only, as
# dependencies without a privilege of their own (PRIV_DEPENDENCY), so that the tests keep their
# Seachest test role under the closure rule (compiler/checker.cap, privilege_closure).
PRIV_SEACHEST_TEST_DEPENDENCIES = lib/aldis/agree.cap lib/aldis/bytes.cap lib/aldis/encoding.cap \
                  lib/aldis/handshake.cap lib/aldis/prekeys.cap lib/aldis/ratchet.cap \
                  lib/aldis/schedule.cap lib/aldis/validate.cap
PRIV_TABLE      = build/privileged_table.cap
# The CCAM v0.2-M validator's module pins (amendment 1, G2-4c), written by the same run of
# tools/privileged_table.py as PRIV_TABLE, from the same lists: one source of truth.
CCAM_PINS       = build/ccam_pins.cap
CCAM_PINS_TEST  = build/ccam_pins_test.cap
# The reviewed digests of the CCAM modules that are pinned (amendment 1, G2-4c).
CCAM_FRAGMENT_PINS = tools/ccam-fragment-pins.txt
SRC      = compiler/ast.cap compiler/lexer.cap compiler/parser.cap compiler/checker.cap compiler/ranges.cap compiler/codegen.cap compiler/native.cap compiler/seachest_embed.cap lib/seachest/sha256.cap compiler/seachest_pin.cap compiler/privileged_pin.cap build/privileged_table.cap compiler/authority_production.cap compiler/main.cap
# The test toolchain (option B, CSOURCE-V0.2 section 12): the same compiler with the test authority
# module and the test table, which adds Seachest's tests. Nothing released is built from it.
PRIV_TABLE_TEST = build/privileged_table_test.cap
TEST_SRC = $(subst compiler/authority_production.cap,compiler/authority_test.cap,$(subst $(PRIV_TABLE),$(PRIV_TABLE_TEST),$(SRC)))
RT       = runtime/capstan_rt.h runtime/capstan_gc.h

.PHONY: all bootstrap native fmt lsp test-toolchain ccam-compiler test clean

# The test toolchain is not part of `all` (option B): `make test-toolchain` builds it, and
# tests/run.sh does so itself.
all: bootstrap fmt lsp $(CCAM_PINS)

$(PRIV_TABLE): Makefile tools/privileged_table.py $(CCAM_FRAGMENT_PINS) $(PRIV_COMPILER) $(PRIV_COMPILER_TEST) $(PRIV_FILE_BYTES) $(PRIV_JSON_TEXT) $(PRIV_SEACHEST_COMPILER) $(PRIV_DEPENDENCIES) $(PRIV_NET_RECEIVE)
	@mkdir -p build
	python3 -I tools/privileged_table.py $@ --compiler $(PRIV_COMPILER) $(PRIV_COMPILER_TEST) --file-bytes $(PRIV_FILE_BYTES) --json-text $(PRIV_JSON_TEXT) \
	    --seachest-compiler $(PRIV_SEACHEST_COMPILER) \
	    --dependencies $(PRIV_DEPENDENCIES) --net-receive $(PRIV_NET_RECEIVE) --ccam-out $(CCAM_PINS) \
	    --ccam-fragment-pins $(CCAM_FRAGMENT_PINS)

# Written as a side output of PRIV_TABLE's rule; if it is missing, that rule runs again.
$(CCAM_PINS): $(PRIV_TABLE)
	@test -f $@ || { rm -f $(PRIV_TABLE) && $(MAKE) -s $(PRIV_TABLE); }
# Which CCAM module a text is (tools/ccam_modules.py): from the compiler's pinned modules and the
# library's files, by their text. Its own rule, so that a library edit does not rebuild the compiler.
CCAM_MODULES = build/ccam_modules.cap
LIB_CAP := $(shell find lib -name '*.cap' 2>/dev/null)
# The directories too: deleting a file changes its directory, so the table is written again.
LIB_DIRS := $(shell find lib -type d 2>/dev/null)
$(CCAM_MODULES): Makefile tools/ccam_modules.py $(PRIV_COMPILER) $(PRIV_COMPILER_TEST) $(PRIV_FILE_BYTES) $(PRIV_JSON_TEXT) $(PRIV_SEACHEST_COMPILER) $(PRIV_DEPENDENCIES) $(PRIV_NET_RECEIVE) $(LIB_CAP) $(LIB_DIRS)
	@mkdir -p build
	python3 -I tools/ccam_modules.py $@ $(PRIV_COMPILER) $(PRIV_COMPILER_TEST) $(PRIV_FILE_BYTES) $(PRIV_JSON_TEXT) \
	    $(PRIV_SEACHEST_COMPILER) $(PRIV_DEPENDENCIES) $(PRIV_NET_RECEIVE)

# The compiler as a CCAM v0.2-M program (migration plan, step 2.13; decision 16 and amendment 1, G2-15).
# The program is lowered once for its digest, and the driver is built again with a validator that pins
# exactly that program whole. Nothing in the toolchain is built with it yet: `make ccam-compiler`.
CCAM_DRIVER_SRC = compiler/ast.cap compiler/lexer.cap compiler/parser.cap compiler/checker.cap compiler/seachest_embed.cap \
                  lib/seachest/sha256.cap compiler/seachest_pin.cap compiler/privileged_pin.cap $(PRIV_TABLE) \
                  verification/ccam_lowering_m.cap $(CCAM_MODULES)
CCAM_DRIVER_DEPS = $(CCAM_DRIVER_SRC) $(wildcard verification/ccam_m*.cap) verification/ccam_core.cap verification/ccam_calls.cap \
                  verification/ccam_lowering.cap tools/ccam_m_eval.cap build/capstanc $(RT)
CCAM_COMPILER_PIN = build/ccam_compiler.pin
CCAM_PINS_COMPILER = build/ccam_pins_compiler.cap
ccam-compiler: build/ccam_m_compiler

build/ccam_m_eval: $(CCAM_DRIVER_DEPS) $(CCAM_PINS)
	./build/capstanc build -o $@.c --stdlib lib/std $(CCAM_DRIVER_SRC) $(CCAM_PINS) tools/ccam_m_eval.cap
	$(LINK) $(CFLAGS) -Iruntime $@.c -o $@

$(CCAM_COMPILER_PIN): build/ccam_m_eval $(SRC)
	$(LAUNCH) ./build/ccam_m_eval --describe $(SRC) </dev/null >$@.out || { cat $@.out; exit 1; }
	sed -n 's/^@@ccam-program \([0-9a-f]*\) .*/\1/p' $@.out >$@

$(CCAM_PINS_COMPILER): $(CCAM_COMPILER_PIN) $(PRIV_TABLE)
	python3 -I tools/privileged_table.py $@.unused --compiler $(PRIV_COMPILER) $(PRIV_COMPILER_TEST) --file-bytes $(PRIV_FILE_BYTES) --json-text $(PRIV_JSON_TEXT) \
	    --seachest-compiler $(PRIV_SEACHEST_COMPILER) \
	    --dependencies $(PRIV_DEPENDENCIES) --net-receive $(PRIV_NET_RECEIVE) --ccam-out $@ \
	    --ccam-fragment-pins $(CCAM_FRAGMENT_PINS) --ccam-program-pin $(CCAM_COMPILER_PIN)

build/ccam_m_compiler: $(CCAM_DRIVER_DEPS) $(CCAM_PINS_COMPILER)
	./build/capstanc build -o $@.c --stdlib lib/std $(CCAM_DRIVER_SRC) $(CCAM_PINS_COMPILER) tools/ccam_m_eval.cap
	$(LINK) $(CFLAGS) -Iruntime $@.c -o $@

$(CCAM_PINS_TEST): $(PRIV_TABLE_TEST)
	@test -f $@ || { rm -f $(PRIV_TABLE_TEST) && $(MAKE) -s $(PRIV_TABLE_TEST); }

# The fixed test modules of the compiler's own tests (option B), pinned in the test table only with
# every option-A privilege; one path a line in tests/privileged-test-modules.txt, reviewed as a list.
PRIV_TEST_MODULES = $(shell grep -v '^\#' tests/privileged-test-modules.txt)

# The test table: the production table, Seachest's tests (PRIV_SEACHEST_TESTS) and the fixed test
# modules (PRIV_TEST_MODULES). Only the test toolchain is built with it.
$(PRIV_TABLE_TEST): Makefile tools/privileged_table.py $(CCAM_FRAGMENT_PINS) tests/privileged-test-modules.txt $(PRIV_COMPILER) $(PRIV_COMPILER_TEST) $(PRIV_FILE_BYTES) $(PRIV_JSON_TEXT) $(PRIV_SEACHEST_COMPILER) $(PRIV_SEACHEST_TESTS) $(PRIV_SEACHEST_TEST_SERVICES) $(PRIV_SEACHEST_TEST_DEPENDENCIES) $(PRIV_DEPENDENCIES) $(PRIV_NET_RECEIVE) $(PRIV_NET_RECEIVE_TESTS) $(PRIV_TEST_MODULES)
	@mkdir -p build
	python3 -I tools/privileged_table.py $@ --compiler $(PRIV_COMPILER) $(PRIV_COMPILER_TEST) --file-bytes $(PRIV_FILE_BYTES) --json-text $(PRIV_JSON_TEXT) \
	    --seachest-compiler $(PRIV_SEACHEST_COMPILER) --seachest-tests $(PRIV_SEACHEST_TESTS) \
	    --seachest-test-services $(PRIV_SEACHEST_TEST_SERVICES) \
	    --dependencies $(PRIV_DEPENDENCIES) $(PRIV_SEACHEST_TEST_DEPENDENCIES) --net-receive $(PRIV_NET_RECEIVE) \
	    --net-receive-tests $(PRIV_NET_RECEIVE_TESTS) --test-modules $(PRIV_TEST_MODULES) \
	    --ccam-out $(CCAM_PINS_TEST) --ccam-fragment-pins $(CCAM_FRAGMENT_PINS) --ccam-test-toolchain

# Stage 0 (Python) translates the compiler so it can run once.
build/stage1.py: bootstrap/capstan0.py $(SRC)
	@mkdir -p build
	python3 bootstrap/capstan0.py $@ $(SRC)

# Stage 1 (the Capstan compiler, running under Python) compiles itself to C. Every compiled
# program, the compiler included, reaches the files its command line names only through
# directories that bin/capstan-launch opens and passes (decision 18): LAUNCH runs one.
LAUNCH   = python3 -I -S bin/capstan-launch
# Each toolchain program is built as build/NAME.bin, and build/NAME is tools/launch-wrapper.sh,
# which runs it through the launcher, so every existing command line keeps working.
WRAP     = install -m 755 tools/launch-wrapper.sh
build/stage2.c: build/stage1.py bin/capstan-launch
	$(LAUNCH) --command-words 2 python3 build/stage1.py build -o $@ $(SRC)

build/capstanc2: build/stage2.c $(RT)
	$(LINK) $(CFLAGS) -Iruntime $< -o $@
	$(CHECK) $@

# Stage 2 (native) compiles itself again; the output must be identical.
build/stage3.c: build/capstanc2 $(SRC)
	$(LAUNCH) ./build/capstanc2 build -o $@ $(SRC)

build/capstanc: build/stage3.c $(RT) tools/launch-wrapper.sh bin/capstan-launch
	@cmp build/stage2.c build/stage3.c && echo "fixpoint reached: the compiler reproduces itself exactly"
	$(LINK) $(CFLAGS) -Iruntime $< -o $@.bin
	$(CHECK) $@.bin
	$(WRAP) $@

bootstrap: build/capstanc

# The C-free compiler (Linux x86-64, docs/NATIVE-BACKEND.md). The native backend
# compiles the compiler; that executable compiles it again, and the result must
# compile itself to an identical file: a native fixpoint with no C compiler,
# assembler, linker or C library in the loop.
NATIVE_RT = lib/native/rt.cap
build/capstanc-native: build/capstanc $(SRC) $(NATIVE_RT)
	./build/capstanc native -o build/capstanc-n1 --rt $(NATIVE_RT) $(SRC)
	chmod 755 build/capstanc-n1
	$(LAUNCH) ./build/capstanc-n1 native -o build/capstanc-n2 --rt $(NATIVE_RT) $(SRC)
	chmod 755 build/capstanc-n2
	$(LAUNCH) ./build/capstanc-n2 native -o build/capstanc-n3 --rt $(NATIVE_RT) $(SRC)
	@cmp build/capstanc-n2 build/capstanc-n3 && echo "native fixpoint reached: the native compiler reproduces itself exactly"
	mv -f build/capstanc-n3 build/capstanc-native.bin
	chmod 755 build/capstanc-native.bin
	$(WRAP) $@
	rm -f build/capstanc-n1 build/capstanc-n2

native: build/capstanc-native

# The formatter, written in Capstan. Building it reports one AUDIT warning: the
# single trust() that lets it write a verified source file back.
build/capstanfmt: build/capstanc tools/fmt.cap $(RT)
	./build/capstanc build -o build/fmt.c tools/fmt.cap
	$(LINK) $(CFLAGS) -Iruntime build/fmt.c -o $@.bin
	$(CHECK) $@.bin
	$(WRAP) $@

fmt: build/capstanfmt

# The language server, written in Capstan and built together with the compiler's front
# end so that it reports exactly what the compiler reports.
# Seachest's pins (seachest_embed, sha256, seachest_pin) let it tell which files are Seachest,
# as the compiler does (seachest_pin.cap reaches sha256.cap's internals by its pinned text).
# The privileged table and privileged_pin let it tell which files are the compiler's privileged
# modules, as the compiler does (option A).
LSP_SRC  = compiler/ast.cap compiler/lexer.cap compiler/parser.cap compiler/checker.cap compiler/ranges.cap compiler/codegen.cap compiler/seachest_embed.cap lib/seachest/sha256.cap compiler/seachest_pin.cap compiler/privileged_pin.cap $(PRIV_TABLE) compiler/authority_production.cap tools/lsp.cap
build/capstan-lsp: build/capstanc $(LSP_SRC) $(RT)
	./build/capstanc build -o build/lsp.c $(LSP_SRC)
	$(LINK) $(CFLAGS) -Iruntime build/lsp.c -o $@.bin
	$(CHECK) $@.bin
	$(WRAP) $@

lsp: build/capstan-lsp

# The test toolchain (option B, CSOURCE-V0.2 section 12): the test compiler and the test language
# server, the only builds that accept --seachest-tests, --privileged-tests and privilegedTests.
# Built by the production compiler from TEST_SRC; never released.
LSP_TEST_SRC = $(subst compiler/authority_production.cap,compiler/authority_test.cap,$(subst $(PRIV_TABLE),$(PRIV_TABLE_TEST),$(LSP_SRC)))
build/capstanc-test: build/capstanc $(TEST_SRC) $(RT)
	./build/capstanc build -o build/stage-test.c $(TEST_SRC)
	$(LINK) $(CFLAGS) -Iruntime build/stage-test.c -o $@.bin
	$(CHECK) $@.bin
	$(WRAP) $@

build/capstan-lsp-test: build/capstanc $(LSP_TEST_SRC) $(RT)
	./build/capstanc build -o build/lsp-test.c $(LSP_TEST_SRC)
	$(LINK) $(CFLAGS) -Iruntime build/lsp-test.c -o $@.bin
	$(CHECK) $@.bin
	$(WRAP) $@

test-toolchain: build/capstanc-test build/capstan-lsp-test $(CCAM_PINS) $(CCAM_PINS_TEST) $(CCAM_MODULES)

test: build/capstanc build/capstanfmt build/capstan-lsp build/capstanc-test build/capstan-lsp-test
	./tests/run.sh

clean:
	rm -rf build
