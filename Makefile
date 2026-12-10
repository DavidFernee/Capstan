# Capstan build. `make` bootstraps the self-hosted compiler and verifies the fixpoint.
CC      ?= cc
CFLAGS  ?= -O2 -std=gnu11 -Wall -Wno-unused-function -Wno-unused-variable -Wno-unused-but-set-variable -Wno-parentheses-equality
HARDEN_FLAGS = -fstack-protector-strong -fPIE -fno-optimize-sibling-calls
ifeq ($(shell uname -s),Linux)
HARDEN_FLAGS += -pie -D_FORTIFY_SOURCE=2
endif
SRC      = compiler/ast.cap compiler/lexer.cap compiler/parser.cap compiler/checker.cap compiler/ranges.cap compiler/codegen.cap compiler/native.cap compiler/seachest_embed.cap lib/seachest/sha256.cap compiler/seachest_pin.cap compiler/termination.cap compiler/main.cap
RT       = runtime/capstan_rt.h runtime/capstan_gc.h

.PHONY: all bootstrap native fmt lsp test clean

all: bootstrap fmt lsp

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
LSP_SRC  = compiler/ast.cap compiler/lexer.cap compiler/parser.cap compiler/checker.cap compiler/ranges.cap compiler/codegen.cap compiler/seachest_embed.cap lib/seachest/sha256.cap compiler/seachest_pin.cap tools/lsp.cap
build/capstan-lsp: build/capstanc $(LSP_SRC) $(RT)
	./build/capstanc build --seachest-tests -o build/lsp.c $(LSP_SRC)
	$(CC) $(CFLAGS) $(HARDEN_FLAGS) -Iruntime build/lsp.c -o $@

lsp: build/capstan-lsp

test: build/capstanc build/capstanfmt build/capstan-lsp
	./tests/run.sh

clean:
	rm -rf build
