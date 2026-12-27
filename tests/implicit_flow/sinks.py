#!/usr/bin/env python3
"""No builtin that reaches outside the program takes a string computed at run time
(SINK-TYPES-V0.1, decision S6: input rebuilt into a string is closed at the sinks).

Every builtin the compiler names (builtin_names() in compiler/checker.cap) has an entry below, so a
builtin added later fails this test until someone says what it is:

- INSIDE: it reaches nothing outside the program, or takes no text at all.
- a list of templates: it reaches outside. Each template marks one place where text goes with {}. The
  compiler must accept the template with an ordinary value there, which shows that the template is
  right, and refuse it with a computed string.
- ENCODES: it takes a computed string and encodes it itself (the terminal and a log file: escape_log()
  on every computed part). tests/run.sh checks what the backends print for one; here the C is checked to call
  the encoder.
- The start_ functions of an actor (start_dir_write and so on) are not builtins. Each takes what the call
  without start_ takes, so each is tried with that call's templates.
  The transports (tcp_send, udp_send, display_send) are ordinary entries: they take Bytes, never text.

Usage: sinks.py <capstanc> <capstanc-test> <repository root>
"""
import os
import re
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor

INSIDE = """int_to_str char_str read_line args exit join url validate_ident validate_int escape_c escape_html
escape_log unmark build_source_pins trust taint secret_eq hash hash_verify hash_password verify_password
needs_rehash os_random_bytes seachest_fail_closed seachest_process_flags seachest_code_block
seachest_code_digest seachest_clock_ns seachest_jitter_steps seachest_darwin seachest_test_build
escape_csv c_ident c_digits c_string bytes bytes_of_text bytes_of_list byte_buffer Bytes ByteBuffer
ByteInt text_of_bytes validate_path validate_name path_join path_text validate_range to_text
wrapping_add wrapping_sub wrapping_mul wrapping_shl read_bytes flush escape_json taint_char destroy
host_display host_shm host_clock host_close clock_now_ms display_receive display_status
display_expect_fd display_read_fd shm_create shm_write_pixels host_boot_clock host_wall_clock
boot_clock_now_ms wall_clock_read host_stdout host_temp_directory arg_name dir_error json_text
file_bytes path_name path_parent net_deadline_after net_deadline_left_ms tcp_connect tcp_receive
net_status tcp_open net_bytes udp_open udp_receive host_arg_address assert""".split()

# Removed from the language: naming one is an error whatever it is given.
REMOVED = """read_file write_file write_html_file write_log_file write_csv_file workspace_open
workspace_read_file workspace_close host_directory""".split()

# builtin -> its call with a computed string
ENCODES = {"print": "print(made());", "println": "println(made());",
           "dir_write_log": 'if (let d = host_start_directory("write,create")) { println(int_to_str(dir_write_log(d, "a.log", made()))); }'}

DIR = 'if (let d = host_start_directory("read,write,create,list")) { %s }'
CALL = "println(int_to_str(%s));"


# builtin -> (template, an ordinary value for the marked place)
SINKS = {
    "stdout_write": [("if (let o = host_stdout()) { %s }" % (CALL % "stdout_write(o, {})"), '"abc"')],
    "run": [('run({}, "a");', '"ls"'), ('run("ls", {});', '"a"'), ('run("ls", "--", {});', '"a"')],
    "sql_query": [("sql_query({});", '"select 1"')],
    "secret_env": [('if (let v = secret_env({}, 64)) { if (secret_eq(v, "b")) { println("x"); } }', '"TOKEN"')],
    "host_env": [('if (let e = host_env({})) { host_close(e); }', '"HOME"')],
    "dir_write_log": [(DIR % (CALL % 'dir_write_log(d, {}, "abc")'), '"a.log"')],
    "env_get": [('if (let e = host_env("HOME")) { if (let _v = env_get(e, {}, 64)) { println("x"); } }', '"HOME"')],
    "tcp_send": [('if (let t = host_tcp(net_address("[::1]:80"), 10, 1, "loopback")) { if (let k = host_clock()) { NetDeadline w = net_deadline_after(k, 5); TcpStream c = tcp_connect(t, w); %s } }' % (CALL % "tcp_send(c, {}, w)"), 'bytes("abc")')],
    "udp_send": [('if (let t = host_udp(net_address("[::1]:80"), 10, 1, "loopback")) { if (let k = host_clock()) { NetDeadline w = net_deadline_after(k, 5); UdpChannel c = udp_open(t); %s } }' % (CALL % "udp_send(c, {}, w)"), 'bytes("abc")')],
    "display_send": [("if (let c = host_display()) { %s }" % (CALL % "display_send(c, {}, none, 100)"), 'bytes("abc")')],
    "net_address": [("NetAddress a = net_address({}); println(\"x\");", '"[::1]:80"')],
    "host_tcp": [('if (let t = host_tcp(net_address("[::1]:80"), 10, 1, {})) { host_close(t); }', '"loopback"')],
    "host_udp": [('if (let t = host_udp(net_address("[::1]:80"), 10, 1, {})) { host_close(t); }', '"loopback"')],
    "host_tcp4": [('if (let t = host_tcp4(net_address("127.0.0.1:80"), 10, 1, {})) { host_close(t); }', '"loopback"')],
    "host_udp4": [('if (let t = host_udp4(net_address("127.0.0.1:80"), 10, 1, {})) { host_close(t); }', '"loopback"')],
    "host_start_directory": [("if (let d = host_start_directory({})) { host_close(d); }", '"read"')],
    "host_arg_directory": [("if (let d = host_arg_directory(0, {})) { host_close(d); }", '"read"')],
    "host_arg_parent": [("if (let d = host_arg_parent(0, {})) { host_close(d); }", '"read"')],
    "dir_sub": [(DIR % 'if (let e = dir_sub(d, {}, "read")) { host_close(e); }', '"a"'),
                (DIR % 'if (let e = dir_sub(d, "a", {})) { host_close(e); }', '"read"')],
    "dir_read": [(DIR % 'if (let _t = dir_read(d, {}, 10)) { println("x"); }', '"a"')],
    "dir_list": [(DIR % 'if (let _t = dir_list(d, {}, 10)) { println("x"); }', '"a"')],
    "dir_make": [(DIR % (CALL % "dir_make(d, {})"), '"a"')],
    "dir_remove": [(DIR % (CALL % "dir_remove(d, {})"), '"a"')],
    "dir_remove_dir": [(DIR % (CALL % "dir_remove_dir(d, {})"), '"a"')],
    "arg_write": [(CALL % "arg_write(0, {})", 'file_bytes("x")')],
    "arg_write_c": [(CALL % "arg_write_c(0, {})", '"int x;\\n"')],
}
# The writers: the name and the content.
for name, ext, good in [("dir_write", "txt", '"abc"'), ("dir_create", "txt", '"abc"'), ("dir_write_html", "html", '"<p>x</p>"'),
                        ("dir_write_csv", "csv", '"abc"'), ("dir_write_json", "json", '"1"'),
                        ("dir_write_c", "c", '"int x;\\n"'), ("dir_write_png", "png", 'file_bytes("x")'),
                        ("dir_write_bin", "bin", 'file_bytes("x")'), ("dir_write_asm", "s", 'file_bytes("x")'),
                        ("dir_write_cap", "cap", 'file_bytes("x")'), ("dir_write_exec", "", 'file_bytes("x")')]:
    path = '"a.%s"' % ext if ext else '"a"'
    SINKS[name] = [(DIR % (CALL % (name + "(d, " + path + ", {})")), good), (DIR % (CALL % (name + "(d, {}, " + good + ")")), path)]

# A sink's call in a template, with what its answer is used for, and an actor that starts it instead. The
# call stays on line 5, where main() has it.
ANSWERS = {"dir_read": "FileRead", "dir_list": "FileNames"}
ACTOR = """actor struct Main {
    behaviour done(Answer<%s> _a) {} void started(StartOutcome o) { if (o != StartOutcome.Started) { set_exit_status(1); } } new () {
    string s = made(); println(s);
    %s
    }
}
"""


def started(name, text):
    """The template `text` of `name` as an actor's, or what cannot be found in it."""
    for use in (r'println\(int_to_str\(%s\((.*?)\)\)\);', r'if \(let _t = %s\((.*?)\)\) \{ println\("x"\); \}'):
        out, n = re.subn(use % name, lambda m: "self.started(start_%s(%s, reply_to(done)));" % (name, m[1]), text)
        if n == 1:
            return ACTOR % (ANSWERS.get(name, "int"), out)
    raise SystemExit("no call of %s in its template: %s" % (name, text))


COMPUTED = 'string made() { List<string> l = new List<string>(); l.push(char_str(97)); return join(l, ""); }\n'


def main():
    compiler, testing, root = (os.path.abspath(a) for a in sys.argv[1:4])
    checker = open(os.path.join(root, "compiler", "checker.cap"), encoding="utf-8").read()
    body = checker[checker.index("List<string> builtin_names() {"):]
    names = set(re.findall(r'b\.push\("([A-Za-z0-9_]+)"\)', body[:body.index("\n}\n")]))
    # What an actor may start, and does with text: every operation of that name above.
    at = checker.index("string start_parameters(string fn) {")
    starts = set(re.findall(r'op == "(\w+)"', checker[at:checker.index("\n}\n", at)])) | {n for n in SINKS if n.startswith("dir_write_")}
    errors = ["start_%s() is not tried: '%s' is no sink here, nor known to take no text" % (n, n)
              for n in sorted(starts - set(SINKS) - {"tcp_connect", "tcp_receive", "udp_receive"})]
    listed = INSIDE + REMOVED + [n for n in ENCODES if n not in SINKS] + list(SINKS)
    for name in sorted(names - set(listed)):
        errors.append("builtin '%s' is not classified: say in tests/implicit_flow/sinks.py whether it reaches outside, "
                      "and if it does, that it takes no computed string" % name)
    for name in sorted(set(listed) - names):
        errors.append("'%s' is listed but is not a builtin" % name)
    if len(set(listed)) != len(listed):
        errors.append("a builtin is listed twice")

    with tempfile.TemporaryDirectory() as work:
        def check(job):
            i, text = job
            whole = text if text.startswith("actor ") else "int main() {\n    string s = made();\n    println(s);\n    " + text + "\n    return 0;\n}\n"
            path = os.path.join(work, "p%d.cap" % i)
            with open(path, "w") as f:
                f.write(COMPUTED + whole)
            p = subprocess.run([testing, "check", "--net-ipv4", "--privileged-tests", path], capture_output=True, text=True, errors="replace")
            return p.returncode == 0, p.stdout + p.stderr

        jobs = [(name, t.replace("{}", v), t.replace("{}", "s")) for name in sorted(SINKS) for t, v in SINKS[name]]
        jobs += [("start_" + name, started(name, good), started(name, bad)) for name, good, bad in jobs if name in starts]
        with ThreadPoolExecutor(4) as pool:
            results = list(pool.map(check, enumerate(x for j in jobs for x in j[1:])))
        for k, (name, good, bad) in enumerate(jobs):
            (fine, why), (accepted, said) = results[2 * k], results[2 * k + 1]
            if not fine:
                errors.append("%s: the template is refused with an ordinary value (%s): %s" % (name, good, why[:300]))
            if accepted:
                errors.append("%s takes a string computed at run time: %s" % (name, bad))
            elif not re.search(r"p%d\.cap:5:\d+: error" % (2 * k + 1), said):
                errors.append("%s: refused, but not where the computed string is used: %s" % (name, said[:300]))
        # json_text() and file_bytes() turn a computed string into what a writer takes. Only a file
        # whose text the compiler pins may call them, so a program cannot.
        for call in ("json_text(s)", "file_bytes(s)"):
            path = os.path.join(work, "maker.cap")
            with open(path, "w") as f:
                f.write(COMPUTED + 'int main() {\n    string s = made();\n    if (%s == %s) { println("x"); }\n    return 0;\n}\n' % (call, call))
            p = subprocess.run([compiler, "check", path], capture_output=True, text=True, errors="replace")
            if p.returncode == 0 or "privilege" not in p.stdout + p.stderr:
                errors.append("%s is not refused in an ordinary program: %s" % (call, (p.stdout + p.stderr)[:300]))
        for name in REMOVED:
            ok, said = check((90000, name + "(s);"))
            if ok:
                errors.append("%s is listed as removed, but the compiler accepts it" % name)
        for name, call in ENCODES.items():
            path, c = os.path.join(work, name + ".cap"), os.path.join(work, name + ".c")
            with open(path, "w") as f:
                f.write(COMPUTED + "int main() {\n    " + call + "\n    return 0;\n}\n")
            p = subprocess.run([compiler, "build", "-o", c, path], capture_output=True, text=True)
            if p.returncode != 0 or not re.search(r"escape_log\w*\([^;]*cv_fn_made\(", open(c, encoding="latin-1").read()):
                errors.append("%s(): the C does not pass a computed string through escape_log()" % name)
    if errors:
        print("\n".join(errors))
        sys.exit(1)
    print("sinks: %d builtins classified; the %d that reach outside refuse a computed string in all %d places text goes; "
          "%s encode it; so do the %d functions with which an actor starts them" % (len(names), len(SINKS), len(jobs), " and ".join(ENCODES), len(starts & set(SINKS))))


if __name__ == "__main__":
    main()
