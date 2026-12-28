"""Run the CLI's direct ELF products on the Linux x86-64 kernel."""

import os
import struct
import subprocess
import sys
import tempfile
from pathlib import Path


def valid_direct_image(image):
    """Strict current direct ET_EXEC profile, not an instruction safety proof."""
    if not 177 <= len(image) <= 1048576 + 176:
        return False
    ident, kind, machine, version, entry, phoff, shoff, flags, ehsize, phsize, phnum, shsize, shnum, shstr = struct.unpack_from("<16sHHIQQQIHHHHHH", image)
    if ident != b"\x7fELF\x02\x01\x01" + bytes(9):
        return False
    if (kind, machine, version, phoff, shoff, flags, ehsize, phsize, phnum, shsize, shnum, shstr) != (2, 62, 1, 64, 0, 0, 64, 56, 2, 0, 0, 0):
        return False
    if not 0x4000B0 <= entry < 0x400000 + len(image):
        return False
    if struct.unpack_from("<IIQQQQQQ", image, 64) != (1, 5, 0, 0x400000, 0x400000, len(image), len(image), 4096):
        return False
    return struct.unpack_from("<IIQQQQQQ", image, 120) == (0x6474E551, 6, 0, 0, 0, 0, 0, 16)


def check_image_mutations(image):
    assert valid_direct_image(image)
    for offset in (0, 4, 5, 16, 18, 20, 32, 40, 48, 52, 54, 56, 58, 60, 62, 64, 68, 72, 80, 88, 96, 104, 112, 120, 124, 128, 136, 144, 152, 160, 168):
        mutated = bytearray(image)
        mutated[offset] ^= 1
        assert not valid_direct_image(mutated), offset
    for entry in (0x400000, 0x4000AF, 0x400000 + len(image), (1 << 64) - 1):
        mutated = bytearray(image)
        struct.pack_into("<Q", mutated, 24, entry)
        assert not valid_direct_image(mutated), entry
    assert not valid_direct_image(image[:175])
    assert not valid_direct_image(image[:-1])
    assert not valid_direct_image(image + b"\0")


STARTUP_HEX = Path(__file__).resolve().parents[2] / "tools" / "ccam_startup_x64.hex"


def startup_entry_is_the_check(image, program_entry):
    """The image's only entry is the start-up check, and the check's only way on is a jump to the
    program's first instruction (program_entry)."""
    fields = dict(line.split(" ", 1) for line in STARTUP_HEX.read_text().splitlines()
                  if line.strip() and not line.startswith("#"))
    code, jump = bytes.fromhex(fields["bytes"].strip()), int(fields["jump"])
    base = 0x400000
    entry, = struct.unpack_from("<Q", image, 24)
    phnum, = struct.unpack_from("<H", image, 56)
    p_filesz, = struct.unpack_from("<Q", image, 64 + 32)
    # No other entry: the kernel starts an ET_EXEC with no PT_INTERP, PT_DYNAMIC or initialiser
    # arrays (its only headers are one read+execute PT_LOAD and PT_GNU_STACK) at e_entry alone.
    assert phnum == 2 and struct.unpack_from("<I", image, 64)[0] == 1 and struct.unpack_from("<I", image, 120)[0] == 0x6474E551
    at = entry - base
    assert program_entry < entry and at % 16 == 0, hex(entry)
    assert at + len(code) == p_filesz == len(image), (at, len(code), p_filesz, len(image))
    # The bytes at the entry are the pinned check, except for its final jump's displacement.
    assert image[at:at + jump] == code[:jump] and image[at + jump + 4:] == code[jump + 4:]
    assert image[at + jump - 1] == 0xE9
    displacement, = struct.unpack_from("<i", image, at + jump)
    assert entry + jump + 4 + displacement == program_entry, hex(entry + jump + 4 + displacement)

def run_case(executable, sink):
    assert valid_direct_image(executable.read_bytes()), executable
    result = subprocess.run(
        ["bash", "-c", 'exec "$1" 3>"$2"', "direct-elf", executable, sink],
        capture_output=True,
        check=False,
        timeout=5,
    )
    assert result.stdout == result.stderr == b"", result
    return result.returncode, sink.read_bytes()


RESULT_HEADER = struct.Struct("<8sHHIqQIIII")
RECORD_TRAPS = {
    "integer_overflow": 1,
    "division_by_zero": 2,
    "step_limit_exceeded": 6,
    "call_depth_exceeded": 7,
    "explicit_trap": 8,
}


def decode_record(record, status=0, function_count=1):
    """Validate the experimental single-function record, not a production ABI."""
    if status != 0 or not RESULT_HEADER.size <= len(record) <= 1136:
        raise ValueError("invalid termination or record size")
    magic, version, kind, code, value, steps, function, pc, name_len, detail_len = (
        RESULT_HEADER.unpack_from(record)
    )
    if (magic != b"CCAMRES\0" or version != 1 or name_len > 1024
            or detail_len > 64 or len(record) != RESULT_HEADER.size + name_len + detail_len):
        raise ValueError("invalid record framing")
    name_end = RESULT_HEADER.size + name_len
    name = record[RESULT_HEADER.size:name_end]
    detail = record[name_end:]
    if kind in (0, 1):
        if (kind == 1 and value != 0) or (code, function, pc, name_len, detail_len) != (0, 0xFFFFFFFF, 0xFFFFFFFF, 0, 0):
            raise ValueError("invalid return fields")
    elif kind == 2:
        if (code not in RECORD_TRAPS.values() or value != 0 or function >= function_count
                or pc >= 252 or not name or (code != 8 and detail)):
            raise ValueError("invalid trap fields")
    else:
        raise ValueError("unsupported outcome kind")
    return kind, code, value, steps, function, pc, name, detail


def check_record_mutations():
    good = RESULT_HEADER.pack(b"CCAMRES\0", 1, 0, 0, 42, 2,
                              0xFFFFFFFF, 0xFFFFFFFF, 0, 0)
    assert decode_record(good)[2] == 42

    def reject(record, status=0):
        try:
            decode_record(record, status)
        except ValueError:
            return
        raise AssertionError("accepted invalid terminal record")

    for offset in (0, 8, 10, 12, 32, 36, 40, 44):
        mutated = bytearray(good)
        mutated[offset] ^= 1
        reject(mutated)
    for length in range(len(good)):
        reject(good[:length])
    void = RESULT_HEADER.pack(b"CCAMRES\0", 1, 1, 0, 0, 1,
                              0xFFFFFFFF, 0xFFFFFFFF, 0, 0)
    assert decode_record(void)[:4] == (1, 0, 0, 1)
    for offset in (12, 16, 32, 36):
        mutated = bytearray(void)
        mutated[offset] ^= 1
        reject(mutated)
    reject(good + b"\0")
    reject(bytes(1137))
    for status in (76, 77, -9, -11):
        reject(good, status)
    trap = RESULT_HEADER.pack(b"CCAMRES\0", 1, 2, 8, 0, 1, 0, 0, 4, 1) + b"mainx"
    assert decode_record(trap)[-2:] == (b"main", b"x")
    for offset in (12, 16, 32):
        mutated = bytearray(trap)
        mutated[offset] ^= 1
        reject(mutated)
    mutated = bytearray(trap)
    struct.pack_into("<I", mutated, 36, 252)
    reject(mutated)
    mutated = bytearray(trap)
    struct.pack_into("<I", mutated, 12, 1)
    reject(mutated)  # non-explicit trap cannot carry detail
    reject(trap[:-1])
    check_i03_vectors(reject)


def check_i03_vectors(reject):
    """Decoder vectors listed in programme/native-compiler/G1-WP3-I03-CONTRACT.md (section 9).

    They pin what this experimental consumer does today; they add no check to it.
    """
    sentinel = 0xFFFFFFFF

    def build(kind, code, value, steps, function, pc, name=b"", detail=b"",
              version=1, name_len=None, detail_len=None):
        return RESULT_HEADER.pack(
            b"CCAMRES\0", version, kind, code, value, steps, function, pc,
            len(name) if name_len is None else name_len,
            len(detail) if detail_len is None else detail_len,
        ) + name + detail

    # V01: the byte-exact layout of an integer return (42 after two steps).
    canonical = bytes.fromhex(
        "4343414d52455300" "0100" "0000" "00000000"
        "2a00000000000000" "0200000000000000"
        "ffffffff" "ffffffff" "00000000" "00000000"
    )
    assert build(0, 0, 42, 2, sentinel, sentinel) == canonical and len(canonical) == 48
    assert decode_record(canonical) == (0, 0, 42, 2, sentinel, sentinel, b"", b"")
    # V02: the byte-exact layout of a located trap with a name and a detail.
    located = bytes.fromhex(
        "4343414d52455300" "0100" "0200" "08000000"
        "0000000000000000" "0100000000000000"
        "00000000" "00000000" "04000000" "01000000"
    ) + b"mainx"
    assert build(2, 8, 0, 1, 0, 0, b"main", b"x") == located
    assert decode_record(located) == (2, 8, 0, 1, 0, 0, b"main", b"x")

    # V03: signed-64 values survive unchanged, including both extremes.
    for value in (-(1 << 63), (1 << 63) - 1, -1, 0, 1, 255, 256, -(1 << 32)):
        assert decode_record(build(0, 0, value, 4, sentinel, sentinel))[2] == value

    # V04: the platform kind (3) is reserved, so the consumer rejects it in every
    # shape, as it does any other unknown kind (decision D-G1-2).
    for kind in (3, 4, 0xFFFF):
        for code in (0, 1):
            reject(build(kind, code, 0, 0, sentinel, sentinel))
            reject(build(kind, code, 0, 0, 0, 0, b"main"))
    # V05: only version 1 exists.
    for version in (0, 2, 0xFFFF):
        reject(build(0, 0, 42, 2, sentinel, sentinel, version=version))

    # V06: a return carries 0xffffffff in both location fields. Zero is a real
    # location (function 0, PC 0) and never means "none".
    for kind in (0, 1):
        for function, pc in ((0, 0), (0, sentinel), (sentinel, 0)):
            reject(build(kind, 0, 0, 1, function, pc))
    # V07: a trap is located, so it never carries the sentinel.
    for function, pc in ((sentinel, sentinel), (sentinel, 0), (0, sentinel)):
        reject(build(2, 1, 0, 1, function, pc, b"main"))
    # V08: function 0, PC 0 is a valid trap location, with zero steps (fuel zero).
    assert decode_record(build(2, 6, 0, 0, 0, 0, b"main")) == (2, 6, 0, 0, 0, 0, b"main", b"")

    # V09: the trap codes this profile admits, and those it does not.
    for code in (1, 2, 6, 7):
        assert decode_record(build(2, code, 0, 1, 0, 0, b"main"))[1] == code
        reject(build(2, code, 0, 1, 0, 0, b"main", b"x"))
    for code in (0, 3, 4, 5, 9, 10, 11, sentinel):
        reject(build(2, code, 0, 1, 0, 0, b"main"))
        reject(build(2, code, 0, 1, 0, 0, b"main", b"x"))
    # V10: a trap names its function, and carries no return value.
    reject(build(2, 1, 0, 1, 0, 0))
    reject(build(2, 1, 1, 1, 0, 0, b"main"))
    # V11: a return carries no code, name or detail.
    for kind in (0, 1):
        reject(build(kind, 1, 0, 1, sentinel, sentinel))
        reject(build(kind, 0, 0, 1, sentinel, sentinel, b"m"))
        reject(build(kind, 0, 0, 1, sentinel, sentinel, b"", b"x"))

    # V12: the largest record is 48 + 1,024 + 64 = 1,136 bytes; one byte more in
    # either string is rejected, as is a declared length that the bytes do not match.
    largest = build(2, 8, 0, 4, 0, 4, b"m" * 1024, b"t" * 64)
    assert len(largest) == 1136
    assert decode_record(largest)[-2:] == (b"m" * 1024, b"t" * 64)
    reject(largest + b"\0")
    reject(largest[:-1])
    reject(build(2, 8, 0, 4, 0, 4, b"m" * 1025, b"t"))
    reject(build(2, 8, 0, 4, 0, 4, b"m", b"t" * 65))
    reject(build(2, 8, 0, 4, 0, 4, b"main", b"x", name_len=5))
    reject(build(2, 8, 0, 4, 0, 4, b"main", b"x", detail_len=0))
    reject(build(2, 8, 0, 4, 0, 4, b"main", b"x", name_len=sentinel))
    reject(build(0, 0, 42, 2, sentinel, sentinel, detail_len=sentinel))
    reject(b"")

    # V13: nothing is accepted from a process that did not exit with status 0.
    for status in (1, 70, 71, 72, 73, 74, 76, 77, 255, -9, -11, -15):
        reject(canonical, status)
        reject(located, status)


def compare_ccam_vectors(capstan, directory):
    repo = Path(__file__).resolve().parents[2]
    generator = directory / "generate-vectors"
    subprocess.run(
        [
            # A test of the compiler's own modules: the test CLI beside this one (option B).
            Path(capstan).parent / "capstan-test", "build", "--strict", "--privileged-tests",
            repo / "verification/ccam_direct_elf.cap",
            repo / "verification/native_arena_record.cap",
            repo / "verification/ccam_heap.cap",
            repo / "verification/ccam_aggregate_runtime_region.cap",
            repo / "tests/unit/native_direct_elf_vectors.cap",
            "-o", generator,
        ],
        check=True,
        timeout=60,
    )
    vectors = subprocess.run(
        # Decision 18: the generator reaches its output directory only as bin/capstan-launch opens it.
        [sys.executable, "-I", "-S", repo / "bin/capstan-launch", generator, directory],
        capture_output=True, text=True, check=True, timeout=10,
    ).stdout.splitlines()
    expected_trap = {
        "fuel-before-overflow": ("step_limit_exceeded", 2, 2, ""),
        "division-overflow": ("integer_overflow", 3, 2, ""),
        "fuel-before-return": ("step_limit_exceeded", 3, 3, ""),
        "remainder-by-zero": ("division_by_zero", 3, 2, ""),
        "division-by-zero": ("division_by_zero", 3, 2, ""),
        "loop-at-back-edge": ("step_limit_exceeded", 5, 3, ""),
        "loop-at-branch": ("step_limit_exceeded", 6, 2, ""),
        "fuel-before-explicit-trap": ("step_limit_exceeded", 3, 4, ""),
        "explicit-trap": ("explicit_trap", 4, 4, "chosen_stop"),
        "one-byte-reason": ("explicit_trap", 4, 4, "x"),
        "max-record": ("explicit_trap", 4, 4, "t" * 64),
    }
    expected_value = {"min-remainder": 0, "full-width-return": -(1 << 63)}
    native_status = {
        "integer_overflow": 70,
        "division_by_zero": 71,
        "explicit_trap": 72,
        "step_limit_exceeded": 73,
    }
    remaining = expected_trap.keys() | expected_value.keys()
    arena_vectors = set()
    record_vectors = set()
    for row in vectors:
        if row.startswith("record-"):
            name, status, value = row.split("\t")
            assert name not in record_vectors
            record_vectors.add(name)
            image = directory / name
            image.chmod(0o700)
            expected = struct.pack("<q", int(value)) if status == "0" else b""
            assert run_case(image, directory / "typed-record-result") == (int(status), expected), row
            continue
        if row.startswith("arena-"):
            name, offset, cursor = row.split("\t")
            assert name not in arena_vectors
            arena_vectors.add(name)
            image = directory / name
            image.chmod(0o700)
            expected = (struct.pack("<q", int(cursor)) if int(offset) < 0
                        else struct.pack("<qq", int(offset), int(cursor)))
            assert run_case(image, directory / "arena-result") == (0, expected), row
            continue
        name, trap, value, steps, function, pc, detail = row.split("\t")
        remaining.remove(name)
        if trap:
            assert (trap, int(steps), int(pc), detail) == expected_trap[name], row
            assert function == ("m" * 1024 if name == "max-record" else "main"), row
            expected = (native_status[trap], b"")
        else:
            assert int(value) == expected_value[name] and int(steps) == 4, row
            expected = (0, struct.pack("<q", int(value)))
        image = directory / name
        image.chmod(0o700)
        assert run_case(image, directory / "oracle-result") == expected, row
        record_image = directory / (name + "-record")
        record_image.chmod(0o700)
        status, record = run_case(record_image, directory / "oracle-record")
        assert status == 0, (row, status, record)
        if trap:
            expected_record = (
                2, RECORD_TRAPS[trap], 0, int(steps), 0, int(pc),
                function.encode("ascii"), detail.encode("ascii"),
            )
        else:
            expected_record = (0, 0, int(value), int(steps), 0xFFFFFFFF, 0xFFFFFFFF, b"", b"")
        assert decode_record(record, status) == expected_record, (row, record)
    assert not remaining, remaining
    assert len(arena_vectors) == 8, arena_vectors
    assert len(record_vectors) == 6, record_vectors

    partial = directory / "partial-record"
    short_write = subprocess.run(
        ["bash", "-c", 'ulimit -f 1; exec "$1" 3>"$2"', "short-record",
         directory / "max-record-record", partial],
        capture_output=True,
        timeout=5,
    )
    assert short_write.returncode == 76 and short_write.stdout == short_write.stderr == b"", short_write
    assert 0 < partial.stat().st_size < 1136
    return len(vectors)


def main(capstan):
    check_record_mutations()
    cases = [
        ("return 0;", 0, 0),
        ("return 256;", 0, 256),
        ("int divisor = 0; if (true || (1 / divisor == 1)) { return 42; } return 0;", 0, 42),
        ("int divisor = 0; if (false && (1 / divisor == 1)) { return 0; } return 42;", 0, 42),
        ("int divisor = 0; if (false || (1 / divisor == 1)) { return 0; } return 42;", 71, None),
        ("int divisor = 0; if (true && (1 / divisor == 1)) { return 0; } return 42;", 71, None),
        ("return (-9223372036854775807 - 1);", 0, -(1 << 63)),
        ("return 9223372036854775807;", 0, (1 << 63) - 1),
        ("return -1000000000000 / 3 * 4 + -13 % 5 - 7;", 0, -1333333333342),
        ("return (-9223372036854775807 - 1) % -1;", 0, 0),
        ("return 9223372036854775807 + 1;", 70, None),
        ("return (-9223372036854775807 - 1) - 1;", 70, None),
        ("return 3037000500 * 3037000500;", 70, None),
        ("return (-9223372036854775807 - 1) / -1;", 70, None),
        ("int divisor = 0; return 7 / divisor;", 71, None),
        ("int divisor = 0; return -7 % divisor;", 71, None),
        (
            "bool t = true; bool f = false; "
            "if (t == t && f == f && !(t == f) && !(f == t) "
            "&& t != f && f != t && !(t != t) && !(f != f)) { return 42; } "
            "return 0;",
            0,
            42,
        ),
        ("int divisor = 0; if (false == (7 / divisor == 0)) { return 1; } return 0;", 71, None),
        (
            "int sum = 0; "
            "if (sum == 0) { int value = 10; value += 2; sum = value; } "
            "else { bool value = sum < 0; if (value) { sum = 100; } } "
            "for (int value = 0; value < 3; value++) { sum += value; } "
            "int value = 27; return sum + value;",
            0,
            42,
        ),
        (
            "int x = 42; if (!(x == 42)) { int divisor = 0; x = x / divisor; } "
            "else { x = x * 1000; } if (x < 42001) { x += 17; } return x;",
            0,
            42017,
        ),
    ]
    with tempfile.TemporaryDirectory(prefix="capstan-direct-elf-") as directory:
        root = Path(directory)
        source = root / "main.cap"
        executable = root / "program"
        sink = root / "result"
        env = dict(os.environ, AS="/nonexistent/as", LD="/nonexistent/ld")
        command = [
            capstan, "native", "--direct", "--strict", "--root", root,
            source.name, "-o", executable,
        ]
        for body, status, value in cases:
            source.write_text(f"int main() {{ {body} }}\n", encoding="ascii")
            subprocess.run(command, env=env, check=True, timeout=60)
            actual_status, record = run_case(executable, sink)
            expected_record = b"" if value is None else struct.pack("<q", value)
            assert (actual_status, record) == (status, expected_record), (body, actual_status, record)

        image = executable.read_bytes()
        check_image_mutations(image)
        assert image[:7] == b"\x7fELF\x02\x01\x01"
        assert struct.unpack_from("<HH", image, 16) == (2, 62)  # ET_EXEC, EM_X86_64
        # Decision 17: bin/capstan wraps every --direct image so that its entry point is the ASLR
        # and DEP start-up check (runtime/capstan_startup_x64.s, whose machine code is pinned in
        # tools/ccam_startup_x64.hex). The emitter's own entry, the program's first instruction
        # right after the headers (0x4000B0), is now reached only through the check's last
        # instruction, so e_entry is no longer 0x4000B0: the check's code follows the program,
        # 16-byte aligned, at the end of the one read+execute segment.
        startup_entry_is_the_check(image, program_entry=0x4000B0)
        assert struct.unpack_from("<Q", image, 32) == (64,)
        assert struct.unpack_from("<HH", image, 54) == (56, 2)
        assert struct.unpack_from("<II", image, 64) == (1, 5)  # RX PT_LOAD
        assert struct.unpack_from("<II", image, 120) == (0x6474E551, 6)  # RW PT_GNU_STACK
        subprocess.run(command, env=env, check=True, timeout=60)
        assert executable.read_bytes() == image

        # The check runs before any program code: with ASLR off for the process, the program is
        # refused with status 104 and writes no record (its code would write one on any path).
        refused = subprocess.run(
            ["setarch", os.uname().machine, "-R", "bash", "-c", 'exec "$1" 3>"$2"', "direct-elf",
             executable, sink],
            capture_output=True,
            check=False,
            timeout=5,
        )
        assert refused.returncode == 104, refused
        assert b"capstan: refusing to run:" in refused.stderr and b"ADDR_NO_RANDOMIZE" in refused.stderr, refused
        assert sink.read_bytes() == b"", "program code ran before the start-up check refused"

        missing_fd = subprocess.run(
            ["bash", "-c", 'exec "$1" 3>&-', "direct-elf", executable],
            check=False,
            timeout=5,
        )
        assert missing_fd.returncode == 77
        full_fd = subprocess.run(
            ["bash", "-c", 'exec "$1" 3>/dev/full', "direct-elf", executable],
            check=False,
            timeout=5,
        )
        assert full_fd.returncode == 77

        # Match the reference machine's two-instruction CONST_I/RET vector.
        source.write_text("int main() { return 42; }\n", encoding="ascii")
        for limit in range(3):
            subprocess.run(command + ["--direct-steps", str(limit)], env=env, check=True, timeout=60)
            wanted = (0, struct.pack("<q", 42)) if limit == 2 else (73, b"")
            assert run_case(executable, sink) == wanted

        source.write_text(
            "int main() { int n = 1; while (n < 4) { n += 1; } return n; }\n",
            encoding="ascii",
        )
        subprocess.run(command, env=env, check=True, timeout=60)
        assert run_case(executable, sink) == (0, struct.pack("<q", 4))
        source.write_text("int main() { while (true) {} }\n", encoding="ascii")
        subprocess.run(command + ["--direct-steps", "20"], env=env, check=True, timeout=60)
        assert run_case(executable, sink) == (73, b"")

        image = executable.read_bytes()
        rejection = subprocess.run(
            command + ["--direct-steps", "10000001"], env=env,
            capture_output=True, text=True, timeout=60,
        )
        assert rejection.returncode == 2, rejection
        assert "step budget outside" in rejection.stdout, rejection
        assert executable.read_bytes() == image  # A failed compilation did not replace the artifact.
        source.write_text("int main() { return 42; }\n", encoding="ascii")
        subprocess.run(command + ["--direct-record"], env=env, check=True, timeout=60)
        status, record = run_case(executable, sink)
        assert status == 0 and decode_record(record) == (0, 0, 42, 2, 0xFFFFFFFF, 0xFFFFFFFF, b"", b"")
        for redirection in ('3>&-', '3>/dev/full'):
            broken = subprocess.run(
                ["bash", "-c", 'exec "$1" ' + redirection, "direct-record", executable],
                capture_output=True,
                timeout=5,
            )
            assert broken.returncode == 76 and broken.stdout == broken.stderr == b"", broken
        source.write_text("void main() { return; }\n", encoding="ascii")
        for limit in (0, 1):
            subprocess.run(
                command + ["--direct-record", "--direct-steps", str(limit)],
                env=env, check=True, timeout=60,
            )
            status, record = run_case(executable, sink)
            expected = (
                (2, RECORD_TRAPS["step_limit_exceeded"], 0, 0, 0, 0, b"main", b"")
                if limit == 0 else (1, 0, 0, 1, 0xFFFFFFFF, 0xFFFFFFFF, b"", b"")
            )
            assert decode_record(record, status) == expected
        raw_void = subprocess.run(command, env=env, capture_output=True, text=True, timeout=60)
        assert raw_void.returncode == 1 and "unsupported_direct_profile" in raw_void.stdout

        source.write_text(
            "int main() { touch(); if (positive(21)) { return twice(21); } return 0; } "
            "int twice(int n) { return n + n; } "
            "bool positive(int n) { return 0 < n; } "
            "void touch() { return; }",
            encoding="ascii",
        )
        subprocess.run(command, env=env, check=True, timeout=60)
        assert run_case(executable, sink) == (0, struct.pack("<q", 42))

        source.write_text(
            "int main() { return descend(1); } "
            "int descend(int value) { return descend(value); }",
            encoding="ascii",
        )
        subprocess.run(command + ["--direct-record"], env=env, check=True, timeout=60)
        status, outcome = run_case(executable, sink)
        assert decode_record(outcome, status, function_count=2) == (
            2, RECORD_TRAPS["call_depth_exceeded"], 0, 32, 1, 1, b"descend", b"",
        )

        source.write_text(
            "int main() { return divide(0); } "
            "int divide(int divisor) { return 1 / divisor; }",
            encoding="ascii",
        )
        subprocess.run(command + ["--direct-record"], env=env, check=True, timeout=60)
        status, outcome = run_case(executable, sink)
        assert decode_record(outcome, status, function_count=2) == (
            2, RECORD_TRAPS["division_by_zero"], 0, 5, 1, 2, b"divide", b"",
        )

        vector_count = compare_ccam_vectors(capstan, root)
        assert not list(root.glob("program.*"))  # A failed compilation did not leave a staging file.
    print(f"{len(cases)} direct execution cases and {vector_count} CCAM, arena, and record reference vectors passed")


def check_i06_vectors():
    """Image vectors listed in programme/native-compiler/G1-WP6-I06-CONTRACT.md (section 9).

    They pin what valid_direct_image, the test-only validator of the scalar layout, does today,
    on images built here by hand; they need no compiler and add no check to the validator.
    """
    def build(code, entry=0x4000B0, kind=2, machine=62, load=None, stack=None, phnum=2,
              ident=b"\x7fELF\x02\x01\x01" + bytes(9)):
        size = 176 + len(code)
        header = struct.pack("<16sHHIQQQIHHHHHH", ident, kind, machine, 1, entry, 64, 0, 0, 64, 56, phnum, 0, 0, 0)
        load = (1, 5, 0, 0x400000, 0x400000, size, size, 4096) if load is None else load
        stack = (0x6474E551, 6, 0, 0, 0, 0, 0, 16) if stack is None else stack
        return header + struct.pack("<IIQQQQQQ", *load) + struct.pack("<IIQQQQQQ", *stack) + code

    # W01: the byte-exact smallest image: 176 header bytes and one code byte (ret).
    smallest = bytes.fromhex(
        "7f454c46020101000000000000000000" "02003e0001000000b000400000000000"
        "40000000000000000000000000000000" "00000000400038000200000000000000"
        "0100000005000000" "0000000000000000" "0000400000000000" "0000400000000000"
        "b100000000000000" "b100000000000000" "0010000000000000"
        "51e5746406000000" + "00" * 40 + "1000000000000000"
        "c3"
    )
    assert len(smallest) == 177 and build(b"\xc3") == smallest
    assert valid_direct_image(smallest)

    # W02: the size ceilings: 1 to 1,048,576 code bytes, so 177 to 1,048,752 image bytes.
    assert not valid_direct_image(build(b""))
    assert valid_direct_image(build(bytes(1048576)))
    assert not valid_direct_image(build(bytes(1048577)))

    # W03: the entry lies in the code: first byte, last byte, one before and one past.
    four = b"\x90\x90\x90\xc3"
    assert valid_direct_image(build(four, entry=0x4000B0))
    assert valid_direct_image(build(four, entry=0x4000B3))
    assert not valid_direct_image(build(four, entry=0x4000AF))
    assert not valid_direct_image(build(four, entry=0x4000B4))
    assert not valid_direct_image(build(four, entry=0xB0))

    # W04: every bit of the 176 header bytes of the smallest image is fixed.
    for offset in range(176):
        for bit in range(8):
            mutated = bytearray(smallest)
            mutated[offset] ^= 1 << bit
            assert not valid_direct_image(mutated), (offset, bit)

    # W05: no other class, byte order, file type or machine.
    assert not valid_direct_image(build(four, ident=b"\x7fELF\x01\x01\x01" + bytes(9)))  # 32-bit
    assert not valid_direct_image(build(four, ident=b"\x7fELF\x02\x02\x01" + bytes(9)))  # big-endian
    for kind in (0, 1, 3, 4):  # none, relocatable, shared object or PIE, core
        assert not valid_direct_image(build(four, kind=kind))
    for machine in (3, 40, 183, 243):  # x86, ARM, AArch64, RISC-V
        assert not valid_direct_image(build(four, machine=machine))

    # W06: the load segment is read+execute and never writable; it is the whole file at
    # 0x400000 with no zero-filled tail; the page size is 4,096.
    size = 176 + len(four)
    for flags in (7, 6, 3, 4, 1, 0):
        assert not valid_direct_image(build(four, load=(1, flags, 0, 0x400000, 0x400000, size, size, 4096)))
    assert not valid_direct_image(build(four, load=(1, 5, 0, 0x400000, 0x400000, size, size + 1, 4096)))
    assert not valid_direct_image(build(four, load=(1, 5, 0, 0x400000, 0x400000, size - 1, size - 1, 4096)))
    assert not valid_direct_image(build(four, load=(1, 5, 0, 0x401000, 0x401000, size, size, 4096)))
    assert not valid_direct_image(build(four, load=(1, 5, 4096, 0x400000, 0x400000, size, size, 4096)))
    assert not valid_direct_image(build(four, load=(1, 5, 0, 0x400000, 0x400000, size, size, 0x200000)))

    # W07: the stack header is PT_GNU_STACK, read+write and never executable; an interpreter,
    # a dynamic section, thread-local storage or a second load segment in its place is refused,
    # and so is a third program header.
    assert not valid_direct_image(build(four, stack=(0x6474E551, 7, 0, 0, 0, 0, 0, 16)))
    for kind in (1, 2, 3, 4, 6, 7, 0x6474E550, 0x6474E552):
        assert not valid_direct_image(build(four, stack=(kind, 6, 0, 0, 0, 0, 0, 16)))
    for phnum in (0, 1, 3):
        assert not valid_direct_image(build(four, phnum=phnum))

    # W08: nothing follows the code, and nothing is cut from it.
    assert not valid_direct_image(build(four) + b"\0")
    assert not valid_direct_image(build(four)[:-1])
    assert not valid_direct_image(b"")


if __name__ == "__main__":
    check_i06_vectors()
    main(str(Path(sys.argv[1]).resolve()))
