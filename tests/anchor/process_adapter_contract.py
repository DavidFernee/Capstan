#!/usr/bin/env python3
"""Deterministic, test-only contract model for Anchor A1 process supervision.

This is not a process launcher and never creates an OS child. It exercises the
adapter contract against a fake backend so that a future Capstan-native backend
can be checked against the same cases.
"""
from __future__ import annotations

import json
import re
import unittest
from dataclasses import dataclass, field
from enum import Enum, auto


MAX_FRAME_BYTES = 16 * 1024 * 1024
MAX_HEADER_BYTES = 4096
MAX_HEADER_FIELDS = 16
MAX_READ_CHUNK = 64 * 1024
MAX_RETAINED_OUTPUT = 64 * 1024
MAX_JSON_DEPTH = 64
MAX_JSON_INTEGER_DIGITS = 128
MAX_PENDING_REQUESTS = 256
MAX_OPEN_DOCUMENTS = 1000
MAX_DIAGNOSTICS = 1000
MAX_ACTIVE_PROCESSES = 4
MAX_ARG_COUNT = 128
MAX_ARG_BYTES = 64 * 1024
ALLOWED_ENV = frozenset({"LANG", "LC_ALL", "TZ"})
FORBIDDEN_ENV = frozenset({"PATH", "LD_PRELOAD", "LD_LIBRARY_PATH", "DYLD_INSERT_LIBRARIES"})


class ContractError(Exception):
    pass


def _reject_json_constant(value):
    raise ContractError("non-standard JSON numeric constant")


def _bounded_json_integer(value):
    if len(value.lstrip("-")) > MAX_JSON_INTEGER_DIGITS:
        raise ContractError("JSON integer exceeds configured limit")
    return int(value)


def _unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ContractError("duplicate JSON object key")
        result[key] = value
    return result


def _check_json_depth(raw):
    depth = 0
    in_string = False
    escaped = False
    for byte in raw:
        if in_string:
            if escaped:
                escaped = False
            elif byte == 92:
                escaped = True
            elif byte == 34:
                in_string = False
        elif byte == 34:
            in_string = True
        elif byte in (123, 91):
            depth += 1
            if depth > MAX_JSON_DEPTH:
                raise ContractError("JSON nesting exceeds configured limit")
        elif byte in (125, 93):
            depth -= 1


def _valid_rpc_message(message):
    if not isinstance(message, dict) or message.get("jsonrpc") != "2.0":
        raise ContractError("JSON-RPC message must be an object with jsonrpc 2.0")
    has_method = "method" in message
    has_result = "result" in message
    has_error = "error" in message
    if has_method:
        if not isinstance(message["method"], str) or not message["method"]:
            raise ContractError("request method must be a non-empty string")
        if has_result or has_error:
            raise ContractError("request cannot also contain a response")
        if "id" in message and (isinstance(message["id"], bool) or
                                not isinstance(message["id"], (str, int))):
            raise ContractError("request id must be a string or integer")
    else:
        if "id" not in message or has_result == has_error:
            raise ContractError("response must contain id and exactly one result/error")
        if isinstance(message["id"], bool) or not isinstance(message["id"], (str, int)):
            raise ContractError("response id must be a string or integer")
        if has_error and (not isinstance(message["error"], dict) or
                          (isinstance(message["error"].get("code"), bool) or
                           not isinstance(message["error"].get("code"), int)) or
                          not isinstance(message["error"].get("message"), str)):
            raise ContractError("malformed JSON-RPC error")
    return message


class BoundedFrameDecoder:
    """Incremental strict Content-Length decoder with a fixed per-frame ceiling."""

    def __init__(self, max_body=MAX_FRAME_BYTES):
        if not 0 < max_body <= MAX_FRAME_BYTES:
            raise ValueError("invalid frame limit")
        self.max_body = max_body
        self.buffer = bytearray()

    def feed(self, chunk):
        if not isinstance(chunk, (bytes, bytearray)):
            raise TypeError("wire input must be bytes")
        if len(chunk) > MAX_READ_CHUNK:
            raise ContractError("transport read exceeds configured chunk limit")
        if len(self.buffer) + len(chunk) > self.max_body + MAX_HEADER_BYTES + MAX_READ_CHUNK:
            raise ContractError("buffer exceeds the maximum incomplete frame plus one read")
        self.buffer.extend(chunk)
        messages = []
        while True:
            marker = self.buffer.find(b"\r\n\r\n")
            if marker < 0:
                if len(self.buffer) > MAX_HEADER_BYTES:
                    raise ContractError("header exceeds configured limit")
                break
            if marker > MAX_HEADER_BYTES:
                raise ContractError("header exceeds configured limit")
            raw_headers = bytes(self.buffer[:marker])
            try:
                lines = raw_headers.decode("ascii").split("\r\n") if raw_headers else []
            except UnicodeDecodeError as exc:
                raise ContractError("header is not ASCII") from exc
            if not 1 <= len(lines) <= MAX_HEADER_FIELDS:
                raise ContractError("invalid header field count")
            lengths = []
            seen_content_type = False
            for line in lines:
                if ":" not in line or any(ord(char) < 32 and char != "\t" or
                                           ord(char) == 127 for char in line):
                    raise ContractError("malformed header field")
                name, value = line.split(":", 1)
                if name.lower() == "content-length":
                    lengths.append(value.strip(" \t"))
                elif name.lower() == "content-type":
                    if seen_content_type:
                        raise ContractError("duplicate Content-Type")
                    seen_content_type = True
                    if value.strip(" \t").lower() not in ("application/vscode-jsonrpc; charset=utf-8",
                                                      "application/json; charset=utf-8",
                                                      "application/vscode-jsonrpc"):
                        raise ContractError("unsupported content type")
                else:
                    raise ContractError("unsupported header")
            if len(lengths) != 1 or not re.fullmatch(r"[0-9]{1,10}", lengths[0]):
                raise ContractError("missing, duplicate or malformed Content-Length")
            size = int(lengths[0])
            if size > self.max_body:
                raise ContractError("frame body exceeds configured limit")
            body_start = marker + 4
            frame_end = body_start + size
            if len(self.buffer) < frame_end:
                break
            raw_body = bytes(self.buffer[body_start:frame_end])
            del self.buffer[:frame_end]
            try:
                _check_json_depth(raw_body)
                body = raw_body.decode("utf-8")
                message = json.loads(body, object_pairs_hook=_unique_object,
                                     parse_int=_bounded_json_integer,
                                     parse_constant=_reject_json_constant)
            except (UnicodeDecodeError, ValueError) as exc:
                raise ContractError("invalid UTF-8 or JSON body") from exc
            messages.append(_valid_rpc_message(message))
        return messages

    def finish(self):
        if self.buffer:
            raise ContractError("truncated frame at end of stream")


def encode_frame(message):
    body = json.dumps(message, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    if len(body) > MAX_FRAME_BYTES:
        raise ContractError("frame body exceeds configured limit")
    return b"Content-Length: " + str(len(body)).encode("ascii") + b"\r\n\r\n" + body


class RequestTracker:
    """Bounded outgoing request correlation for one process generation."""

    MAX_ID = 2147483647

    def __init__(self, max_pending=MAX_PENDING_REQUESTS):
        if type(max_pending) is not int or not 1 <= max_pending <= MAX_PENDING_REQUESTS:
            raise ValueError("invalid pending request limit")
        self.max_pending = max_pending
        self.pending = set()
        self.last_id = -1

    @staticmethod
    def _valid_id(request_id):
        return type(request_id) is int and 0 <= request_id <= RequestTracker.MAX_ID

    def begin(self, request_id):
        if not self._valid_id(request_id):
            raise ContractError("invalid outgoing request id")
        if request_id <= self.last_id:
            raise ContractError("outgoing request id must increase within a generation")
        if len(self.pending) >= self.max_pending:
            raise ContractError("pending request queue is full")
        self.pending.add(request_id)
        self.last_id = request_id

    def cancel(self, request_id):
        if not self._valid_id(request_id) or request_id not in self.pending:
            return False
        self.pending.remove(request_id)
        return True

    def resolve(self, request_id):
        if not self._valid_id(request_id) or request_id not in self.pending:
            return False
        self.pending.remove(request_id)
        return True


class DiagnosticVersions:
    """Tracks editor versions and provenance for one workspace's LSP sessions."""

    def __init__(self, max_documents=MAX_OPEN_DOCUMENTS):
        if type(max_documents) is not int or not 1 <= max_documents <= MAX_OPEN_DOCUMENTS:
            raise ValueError("invalid document limit")
        self.max_documents = max_documents
        self.documents = {}
        self.generation = 0
        self.next_instance = 0

    def restart(self):
        self.generation += 1
        return self.generation

    def open(self, uri, version):
        if not isinstance(uri, str) or not uri:
            raise ContractError("diagnostic URI must be non-empty")
        self._validate_version(version)
        if uri in self.documents:
            raise ContractError("document is already open")
        if len(self.documents) >= self.max_documents:
            raise ContractError("open-document diagnostic table is full")
        self.next_instance += 1
        self.documents[uri] = (self.next_instance, version)
        return self.next_instance

    @staticmethod
    def _validate_version(version):
        if type(version) is not int or version < 0:
            raise ContractError("diagnostic version must be a non-negative integer")

    def edit(self, uri, version):
        self._validate_version(version)
        if uri not in self.documents or version <= self.documents[uri][1]:
            raise ContractError("edit must advance an open document")
        self.documents[uri] = (self.documents[uri][0], version)

    def accept(self, uri, version, generation, instance, diagnostics):
        if not isinstance(uri, str) or not uri:
            raise ContractError("diagnostic URI must be non-empty")
        self._validate_version(version)
        if not isinstance(diagnostics, list) or len(diagnostics) > MAX_DIAGNOSTICS:
            raise ContractError("diagnostic publication exceeds configured limit")
        return (type(generation) is int and generation == self.generation and
                type(instance) is int and self.documents.get(uri) == (instance, version))

    def close(self, uri):
        self.documents.pop(uri, None)


@dataclass(frozen=True)
class StartRequest:
    executable_identity: str
    argv: tuple[str, ...]
    working_directory_grant: str
    environment: tuple[tuple[str, str], ...] = ()
    profile: str = "lsp"
    deadline_ms: int = 30_000
    output_limit: int = MAX_RETAINED_OUTPUT

    def validate(self):
        if not re.fullmatch(r"sha256:[0-9a-f]{64}", self.executable_identity):
            raise ContractError("executable must have a valid pinned SHA-256 identity")
        if (not isinstance(self.argv, tuple) or not self.argv or
                any(not isinstance(x, str) or "\x00" in x for x in self.argv) or not self.argv[0]):
            raise ContractError("argv must be a non-empty immutable vector without NUL bytes")
        if len(self.argv) > MAX_ARG_COUNT:
            raise ContractError("argument count exceeds configured limit")
        try:
            if sum(len(arg.encode("utf-8")) + 1 for arg in self.argv) > MAX_ARG_BYTES:
                raise ContractError("aggregate argument bytes exceed configured limit")
        except UnicodeEncodeError as exc:
            raise ContractError("argv must contain valid Unicode") from exc
        if not self.working_directory_grant:
            raise ContractError("working directory grant is required")
        if self.profile not in {"lsp", "check", "build", "test", "fmt"}:
            raise ContractError("unsupported command profile")
        if not 1 <= self.deadline_ms <= 3_600_000:
            raise ContractError("deadline outside profile limits")
        if not 1 <= self.output_limit <= MAX_RETAINED_OUTPUT:
            raise ContractError("output limit outside profile limits")
        if any(not isinstance(k, str) or not isinstance(v, str) or
               not k or "\x00" in k or "\x00" in v for k, v in self.environment):
            raise ContractError("environment entries must be valid NUL-free strings")
        names = [key for key, _ in self.environment]
        if len(names) != len(set(names)):
            raise ContractError("duplicate environment variable")
        if any(key in FORBIDDEN_ENV or key not in ALLOWED_ENV for key in names):
            raise ContractError("environment variable is not permitted")
        try:
            if sum(len(k.encode("utf-8")) + len(v.encode("utf-8")) + 2
                   for k, v in self.environment) > 8192:
                raise ContractError("environment profile exceeds configured limit")
        except UnicodeEncodeError as exc:
            raise ContractError("environment must contain valid Unicode") from exc


class FakeClock:
    def __init__(self):
        self.now_ms = 0

    def advance(self, delta_ms):
        if delta_ms < 0:
            raise ContractError("monotonic clock cannot move backwards")
        self.now_ms += delta_ms


class ProcessState(Enum):
    RUNNING = auto()
    TERMINATION_REQUESTED = auto()
    KILL_REQUESTED = auto()
    EXITED = auto()
    REAPED = auto()


@dataclass
class FakeChild:
    pid: int
    request: StartRequest
    parent_pid: int | None = None
    exit_code: int | None = None
    pending_exit_code: int | None = None
    state: ProcessState = ProcessState.RUNNING
    events: list[str] = field(default_factory=list)


class FakeBackend:
    """A deterministic OS boundary double. It never launches a real process."""

    def __init__(self, clock):
        self.clock = clock
        self.children = {}
        self.next_pid = 100
        self.events = []

    def spawn(self, request):
        request.validate()
        child = FakeChild(self.next_pid, request)
        self.next_pid += 1
        self.children[child.pid] = child
        self.events.append(("spawn", child.pid, request.executable_identity, request.argv))
        return child

    def spawn_descendant(self, parent):
        child = FakeChild(self.next_pid, parent.request, parent_pid=parent.pid)
        self.next_pid += 1
        self.children[child.pid] = child
        self.events.append(("spawn_descendant", child.pid, parent.pid))
        return child

    def _owned_tree(self, root):
        members = [root]
        parent_ids = {root.pid}
        changed = True
        while changed:
            changed = False
            for candidate in self.children.values():
                if candidate.parent_pid in parent_ids and candidate not in members:
                    members.append(candidate)
                    parent_ids.add(candidate.pid)
                    changed = True
        return members

    def terminate(self, child, force=False):
        event = "kill" if force else "terminate"
        for member in self._owned_tree(child):
            if member.state in (ProcessState.EXITED, ProcessState.REAPED):
                continue
            member.state = ProcessState.KILL_REQUESTED if force else ProcessState.TERMINATION_REQUESTED
            member.events.append(event)
            self.events.append((event, member.pid))
            if force:
                # A force-kill request is not an observed wait result. Make
                # completion visible only through poll_pending_exits().
                member.pending_exit_code = -9

    def poll_pending_exits(self, child):
        """Simulate a later nonblocking wait observation for the owned tree."""
        observed = []
        for member in self._owned_tree(child):
            if member.pending_exit_code is not None:
                code = member.pending_exit_code
                member.pending_exit_code = None
                self.observe_exit(member, code)
                observed.append(member.pid)
        return observed

    def observe_exit(self, child, exit_code):
        if child.state is ProcessState.REAPED:
            raise ContractError("cannot change a reaped process")
        child.exit_code = exit_code
        child.state = ProcessState.EXITED

    def has_live_descendants(self, child):
        return any(member.exit_code is None and member.state is not ProcessState.REAPED
                   for member in self._owned_tree(child)[1:])

    def reap(self, child):
        members = self._owned_tree(child)
        if any(member.exit_code is None for member in members):
            raise ContractError("cannot reap process tree before every member exits")
        if any(member.state is ProcessState.REAPED for member in members):
            raise ContractError("process tree reaped more than once")
        for member in members:
            member.state = ProcessState.REAPED
            self.events.append(("reap", member.pid, member.exit_code))
        return child.exit_code


@dataclass
class SupervisedProcess:
    child: FakeChild
    deadline_ms: int
    output_limit: int
    grace_ms: int
    retained_output: bytearray = field(default_factory=bytearray)
    terminal_reason: str | None = None
    kill_deadline_ms: int | None = None
    exit_code: int | None = None


class ProcessSupervisorModel:
    """Reference state-machine model; the production adapter is not implemented here."""

    def __init__(self, backend, clock, grace_ms=250):
        self.backend = backend
        self.clock = clock
        self.grace_ms = grace_ms
        self.active = {}

    def start(self, request):
        request.validate()
        if len(self.active) >= MAX_ACTIVE_PROCESSES:
            raise ContractError("active process budget exhausted")
        child = self.backend.spawn(request)
        process = SupervisedProcess(child, self.clock.now_ms + request.deadline_ms,
                                    request.output_limit, self.grace_ms)
        self.active[child.pid] = process
        return process

    def output(self, process, data):
        if process.child.state is not ProcessState.RUNNING:
            return
        room = process.output_limit - len(process.retained_output)
        if len(data) > room:
            process.retained_output.extend(data[:max(0, room)])
            self._request_termination(process, "output_limit")
        else:
            process.retained_output.extend(data)

    def cancel(self, process):
        if process.terminal_reason is None and process.child.state is ProcessState.RUNNING:
            self._request_termination(process, "cancelled")

    def _request_termination(self, process, reason):
        if process.terminal_reason is not None:
            return
        process.terminal_reason = reason
        process.kill_deadline_ms = self.clock.now_ms + process.grace_ms
        self.backend.terminate(process.child)

    def tick(self, process):
        if process.child.state is ProcessState.REAPED:
            return
        # The fake OS reports a killed process only on a later wait poll.
        # This keeps kill request, exit observation and reap as distinct states.
        observed_exits = self.backend.poll_pending_exits(process.child)
        if observed_exits:
            # Preserve a distinct observation state for at least one supervisor
            # turn; reaping is a separate operation on a subsequent tick.
            return
        # Observe a direct-child exit before applying its deadline. If descendants
        # remain in the owned process group, terminate and reap them as well.
        if process.child.exit_code is not None:
            if self._terminate_live_descendants(process):
                return
            self._reap(process)
            return
        if process.terminal_reason is None and self.clock.now_ms >= process.deadline_ms:
            self._request_termination(process, "timeout")
        if (process.child.state is ProcessState.TERMINATION_REQUESTED and
                process.kill_deadline_ms is not None and
                self.clock.now_ms >= process.kill_deadline_ms):
            # A kill request is not proof of exit. The backend must report the
            # eventual wait result on a later tick before the process is reaped.
            self.backend.terminate(process.child, force=True)
            return
        if process.child.exit_code is not None:
            if self._terminate_live_descendants(process):
                return
            self._reap(process)

    def _terminate_live_descendants(self, process):
        if not self.backend.has_live_descendants(process.child):
            return False
        if process.terminal_reason is None:
            process.terminal_reason = "descendant_cleanup"
            process.kill_deadline_ms = self.clock.now_ms + process.grace_ms
            self.backend.terminate(process.child)
        elif (process.kill_deadline_ms is not None and
              self.clock.now_ms >= process.kill_deadline_ms):
            # Keep the tree owned until a later observation confirms exit.
            self.backend.terminate(process.child, force=True)
            return True
        if not self.backend.has_live_descendants(process.child):
            self._reap(process)
        return True

    def _reap(self, process):
        process.exit_code = self.backend.reap(process.child)
        process.child.state = ProcessState.REAPED
        if process.terminal_reason is None:
            process.terminal_reason = "exited"
        self.active.pop(process.child.pid, None)


def restart_delay_ms(failures, base_ms=100, cap_ms=5000):
    if failures < 0:
        raise ContractError("failure count cannot be negative")
    return min(cap_ms, base_ms * (2 ** min(failures, 30)))


class RestartPolicy:
    """Bounded restart budget with reset only after a stable healthy interval."""

    def __init__(self, max_restarts=3, base_ms=100, cap_ms=5000):
        if max_restarts < 0 or base_ms < 1 or cap_ms < base_ms:
            raise ContractError("invalid restart policy limits")
        self.max_restarts = max_restarts
        self.base_ms = base_ms
        self.cap_ms = cap_ms
        self.failures = 0

    def record_failure(self):
        if self.failures >= self.max_restarts:
            return None
        delay = restart_delay_ms(self.failures, self.base_ms, self.cap_ms)
        self.failures += 1
        return delay

    def record_healthy(self):
        self.failures = 0


class ContractTests(unittest.TestCase):
    def setUp(self):
        self.clock = FakeClock()
        self.backend = FakeBackend(self.clock)
        self.supervisor = ProcessSupervisorModel(self.backend, self.clock)

    def request(self, **overrides):
        fields = dict(executable_identity="sha256:" + "a" * 64,
                      argv=("lsp", "--stdio"), working_directory_grant="workspace-root",
                      environment=(("LANG", "C.UTF-8"),), profile="lsp",
                      deadline_ms=1000, output_limit=16)
        fields.update(overrides)
        return StartRequest(**fields)

    def test_argv_is_vector_and_shell_is_not_an_execution_mode(self):
        request = self.request(argv=("check", "a file.cap", "$(touch pwned)"))
        request.validate()
        self.assertEqual(request.argv[1], "a file.cap")
        self.assertEqual(len(self.backend.events), 0)
        with self.assertRaises(ContractError):
            self.request(argv="capstan check file.cap").validate()

    def test_unpinned_executable_and_ambient_environment_rejected(self):
        with self.assertRaises(ContractError):
            self.request(executable_identity="/usr/bin/capstan").validate()
        with self.assertRaises(ContractError):
            self.request(executable_identity="sha256:not-a-digest").validate()
        with self.assertRaises(ContractError):
            self.request(argv=("capstan\x00",)).validate()
        for name in ("PATH", "LD_PRELOAD", "DYLD_INSERT_LIBRARIES"):
            with self.subTest(name=name), self.assertRaises(ContractError):
                self.request(environment=((name, "attacker-value"),)).validate()
        with self.assertRaises(ContractError):
            self.request(environment=(("LANG", "C\x00.UTF-8"),)).validate()

    def test_output_is_bounded_and_triggers_termination(self):
        process = self.supervisor.start(self.request(output_limit=8))
        self.supervisor.output(process, b"123456")
        self.supervisor.output(process, b"7890")
        self.assertEqual(bytes(process.retained_output), b"12345678")
        self.assertEqual(process.terminal_reason, "output_limit")
        self.assertEqual(process.child.events, ["terminate"])

    def test_cancel_is_not_reported_as_stopped_until_reaped(self):
        process = self.supervisor.start(self.request())
        self.supervisor.cancel(process)
        self.assertEqual(process.child.state, ProcessState.TERMINATION_REQUESTED)
        self.assertIsNone(process.exit_code)
        self.clock.advance(250)
        self.supervisor.tick(process)
        self.assertEqual(process.child.state, ProcessState.KILL_REQUESTED)
        self.assertIsNone(process.exit_code)
        self.supervisor.tick(process)
        self.assertEqual(process.child.state, ProcessState.EXITED)
        self.assertIsNone(process.exit_code)
        self.supervisor.tick(process)
        self.assertEqual(process.child.state, ProcessState.REAPED)
        self.assertEqual(process.exit_code, -9)
        self.assertEqual([e[0] for e in self.backend.events if e[0] in ("terminate", "kill", "reap")],
                         ["terminate", "kill", "reap"])

    def test_cancellation_terminates_and_reaps_owned_descendants(self):
        process = self.supervisor.start(self.request())
        child = self.backend.spawn_descendant(process.child)
        grandchild = self.backend.spawn_descendant(child)
        self.supervisor.cancel(process)
        self.clock.advance(250)
        self.supervisor.tick(process)
        self.assertEqual(process.child.state, ProcessState.KILL_REQUESTED)
        self.assertEqual(child.state, ProcessState.KILL_REQUESTED)
        self.supervisor.tick(process)  # observe the fake backend's completed kill
        self.assertEqual(process.child.state, ProcessState.EXITED)
        self.assertEqual(child.state, ProcessState.EXITED)
        self.assertEqual(grandchild.state, ProcessState.EXITED)
        self.assertIsNone(process.exit_code)
        self.supervisor.tick(process)  # reap only after the observed-exit turn
        self.assertEqual(process.child.state, ProcessState.REAPED)
        self.assertEqual(child.state, ProcessState.REAPED)
        self.assertEqual(grandchild.state, ProcessState.REAPED)
        killed = {event[1] for event in self.backend.events if event[0] == "kill"}
        self.assertEqual(killed, {process.child.pid, child.pid, grandchild.pid})

    def test_deadline_uses_monotonic_clock_and_reaps(self):
        process = self.supervisor.start(self.request(deadline_ms=20))
        self.clock.advance(19)
        self.supervisor.tick(process)
        self.assertIsNone(process.terminal_reason)
        self.clock.advance(1)
        self.supervisor.tick(process)
        self.assertEqual(process.terminal_reason, "timeout")
        self.clock.advance(250)
        self.supervisor.tick(process)
        self.assertEqual(process.child.state, ProcessState.KILL_REQUESTED)
        self.supervisor.tick(process)  # observe exit after force termination
        self.assertEqual(process.child.state, ProcessState.EXITED)
        self.assertIsNone(process.exit_code)
        self.supervisor.tick(process)
        self.assertEqual(process.child.state, ProcessState.REAPED)

    def test_natural_exit_is_observed_and_reaped_once(self):
        process = self.supervisor.start(self.request())
        self.backend.observe_exit(process.child, 7)
        self.supervisor.tick(process)
        self.assertEqual(process.exit_code, 7)
        self.assertEqual(process.terminal_reason, "exited")
        self.assertEqual(process.child.state, ProcessState.REAPED)
        with self.assertRaises(ContractError):
            self.backend.reap(process.child)

    def test_exit_wins_race_with_deadline_and_late_cancel(self):
        process = self.supervisor.start(self.request(deadline_ms=1))
        self.clock.advance(1)
        self.backend.observe_exit(process.child, 0)
        self.supervisor.cancel(process)
        self.supervisor.tick(process)
        self.assertEqual(process.terminal_reason, "exited")
        self.assertEqual(process.exit_code, 0)
        self.assertEqual(process.child.state, ProcessState.REAPED)
        self.assertFalse(any(event[0] in ("terminate", "kill") for event in self.backend.events))

    def test_parent_exit_does_not_leave_owned_descendant_running(self):
        process = self.supervisor.start(self.request())
        descendant = self.backend.spawn_descendant(process.child)
        self.backend.observe_exit(process.child, 0)
        self.supervisor.tick(process)
        self.assertEqual(process.terminal_reason, "descendant_cleanup")
        self.assertEqual(descendant.state, ProcessState.TERMINATION_REQUESTED)
        self.assertIsNone(process.exit_code)
        self.clock.advance(250)
        self.supervisor.tick(process)
        self.assertEqual(process.child.state, ProcessState.EXITED)
        self.assertEqual(descendant.state, ProcessState.KILL_REQUESTED)
        self.supervisor.tick(process)  # observe descendant exit
        self.assertEqual(process.child.state, ProcessState.EXITED)
        self.assertEqual(descendant.state, ProcessState.EXITED)
        self.assertIsNone(process.exit_code)
        self.supervisor.tick(process)  # reap the tree on a later turn
        self.assertEqual(process.child.state, ProcessState.REAPED)
        self.assertEqual(descendant.state, ProcessState.REAPED)
        self.assertEqual(process.exit_code, 0)

    def test_restart_backoff_is_bounded(self):
        delays = [restart_delay_ms(n) for n in range(8)]
        self.assertEqual(delays[:4], [100, 200, 400, 800])
        self.assertTrue(all(value <= 5000 for value in delays))
        self.assertEqual(restart_delay_ms(100), 5000)

    def test_crash_is_reaped_and_restart_budget_opens_circuit(self):
        policy = RestartPolicy(max_restarts=3)
        first = self.supervisor.start(self.request())
        self.backend.observe_exit(first.child, 1)
        self.supervisor.tick(first)
        self.assertEqual(first.child.state, ProcessState.REAPED)
        self.assertEqual(first.exit_code, 1)
        self.assertEqual(policy.record_failure(), 100)
        self.assertEqual(policy.record_failure(), 200)
        self.assertEqual(policy.record_failure(), 400)
        self.assertIsNone(policy.record_failure())
        policy.record_healthy()
        self.assertEqual(policy.record_failure(), 100)

    def test_fragmented_and_coalesced_json_rpc_frames(self):
        first = encode_frame({"jsonrpc": "2.0", "id": 1, "method": "initialize"})
        second = encode_frame({"jsonrpc": "2.0", "method": "initialized"})
        decoder = BoundedFrameDecoder()
        self.assertEqual(decoder.feed(first[:7]), [])
        self.assertEqual(decoder.feed(first[7:] + second), [
            {"jsonrpc": "2.0", "id": 1, "method": "initialize"},
            {"jsonrpc": "2.0", "method": "initialized"}])
        decoder.finish()

    def test_duplicate_length_malformed_length_and_oversize_rejected(self):
        cases = [
            b"Content-Length: 2\r\nContent-Length: 2\r\n\r\n{}",
            b"Content-Length: -1\r\n\r\n",
            b"Content-Length: 99999999999\r\n\r\n",
            b"Content-Length: 33\r\n\r\n{}",
            b"Content-Length: 2\r\nContent-Type: application/vscode-jsonrpc\r\n"
            b"content-type: application/vscode-jsonrpc\r\n\r\n{}",
            b"Content-Length: 2\n\r\n\r\n{}",
        ]
        for raw in cases:
            with self.subTest(raw=raw), self.assertRaises(ContractError):
                BoundedFrameDecoder(max_body=32).feed(raw)

    def test_bad_json_duplicate_keys_and_truncated_frames_rejected(self):
        for raw in (b"Content-Length: 1\r\n\r\n{",
                    b'Content-Length: 25\r\n\r\n{"jsonrpc":"2.0","id":1',
                    b'Content-Length: 33\r\n\r\n{"jsonrpc":"2.0","jsonrpc":"2.0"}'):
            decoder = BoundedFrameDecoder()
            with self.subTest(raw=raw), self.assertRaises(ContractError):
                decoder.feed(raw)
                decoder.finish()

    def test_nonstandard_json_numeric_constants_are_rejected(self):
        for constant in (b"NaN", b"Infinity", b"-Infinity"):
            body = b'{"jsonrpc":"2.0","method":"x","params":{"n":' + constant + b"}}"
            frame = (b"Content-Length: " + str(len(body)).encode("ascii") +
                     b"\r\n\r\n" + body)
            with self.subTest(constant=constant), self.assertRaises(ContractError):
                BoundedFrameDecoder().feed(frame)

    def test_unrepresentable_json_integer_is_a_contract_error(self):
        body = b'{"jsonrpc":"2.0","id":' + b"1" * 5000 + b',"result":null}'
        raw = b"Content-Length: " + str(len(body)).encode("ascii") + b"\r\n\r\n" + body
        with self.assertRaises(ContractError):
            BoundedFrameDecoder().feed(raw)

    def test_request_correlation_duplicate_ids_late_reply_and_queue_limit(self):
        tracker = RequestTracker(max_pending=1)
        tracker.begin(41)
        with self.assertRaises(ContractError):
            tracker.begin(42)
        with self.assertRaises(ContractError):
            tracker.begin(41)
        self.assertTrue(tracker.cancel(41))
        with self.assertRaises(ContractError):
            tracker.begin(41)
        tracker.begin(42)
        self.assertFalse(tracker.resolve(41))
        self.assertTrue(tracker.resolve(42))
        self.assertFalse(tracker.resolve(42))
        self.assertFalse(hasattr(tracker, "cancelled"))
        for request_id in range(43, 1043):
            tracker.begin(request_id)
            tracker.cancel(request_id)
        self.assertEqual(len(tracker.pending), 0)

    def test_request_id_aliases_do_not_remove_pending_requests(self):
        tracker = RequestTracker()
        tracker.begin(1)
        for invalid in (True, 1.0, "1", [], {}, None, -1):
            with self.subTest(invalid=invalid):
                self.assertFalse(tracker.cancel(invalid))
                self.assertFalse(tracker.resolve(invalid))
                self.assertEqual(tracker.pending, {1})
        self.assertTrue(tracker.resolve(1))

    def test_request_id_exhaustion_requires_new_generation(self):
        tracker = RequestTracker()
        tracker.begin(RequestTracker.MAX_ID)
        self.assertTrue(tracker.resolve(RequestTracker.MAX_ID))
        for invalid in (RequestTracker.MAX_ID, RequestTracker.MAX_ID + 1, 0):
            with self.assertRaises(ContractError):
                tracker.begin(invalid)
        self.assertEqual(tracker.pending, set())
        self.assertEqual(tracker.last_id, RequestTracker.MAX_ID)
        new_generation = RequestTracker()
        new_generation.begin(0)
        self.assertTrue(new_generation.resolve(0))

    def test_pending_limit_is_bounded_and_failed_admission_is_atomic(self):
        for invalid in (True, 0, MAX_PENDING_REQUESTS + 1):
            with self.assertRaises(ValueError):
                RequestTracker(max_pending=invalid)
        tracker = RequestTracker(max_pending=1)
        tracker.begin(0)
        with self.assertRaises(ContractError):
            tracker.begin(1)
        self.assertEqual(tracker.last_id, 0)
        self.assertEqual(tracker.pending, {0})
        self.assertTrue(tracker.resolve(0))
        tracker.begin(1)
        self.assertTrue(tracker.resolve(1))

    def test_boolean_json_rpc_error_code_is_rejected(self):
        frame = encode_frame({"jsonrpc": "2.0", "id": 1,
                              "error": {"code": True, "message": "bad"}})
        with self.assertRaises(ContractError):
            BoundedFrameDecoder().feed(frame)

    def test_stale_diagnostics_do_not_replace_newer_buffer_version(self):
        versions = DiagnosticVersions()
        uri = "file:///workspace/main.cap"
        instance = versions.open(uri, 8)
        self.assertTrue(versions.accept(uri, 8, 0, instance, []))
        versions.edit(uri, 9)
        self.assertFalse(versions.accept(uri, 8, 0, instance, []))
        self.assertFalse(versions.accept(uri, 10, 0, instance, []))
        self.assertTrue(versions.accept(uri, 9, 0, instance, []))
        versions.restart()
        self.assertFalse(versions.accept(uri, 9, 0, instance, []))
        versions.close(uri)
        self.assertFalse(versions.accept(uri, 9, 1, instance, []))
        new_instance = versions.open(uri, 9)
        self.assertFalse(versions.accept(uri, 9, 1, instance, []))
        self.assertTrue(versions.accept(uri, 9, 1, new_instance, []))
        with self.assertRaises(ContractError):
            versions.accept(uri, 9, 1, new_instance, [None] * (MAX_DIAGNOSTICS + 1))
        self.assertTrue(versions.accept(uri, 9, 1, new_instance, []))

    def test_document_table_and_process_count_are_bounded(self):
        versions = DiagnosticVersions(max_documents=1)
        versions.open("file:///one.cap", 1)
        with self.assertRaises(ContractError):
            versions.open("file:///two.cap", 1)
        processes = [self.supervisor.start(self.request()) for _ in range(MAX_ACTIVE_PROCESSES)]
        with self.assertRaises(ContractError):
            self.supervisor.start(self.request())
        for process in processes:
            self.backend.observe_exit(process.child, 0)
            self.supervisor.tick(process)

    def test_json_nesting_is_bounded(self):
        body = b'{"jsonrpc":"2.0","method":"x","params":' + b'[' * (MAX_JSON_DEPTH + 1) + b'0' + b']' * (MAX_JSON_DEPTH + 1) + b'}'
        raw = b"Content-Length: " + str(len(body)).encode("ascii") + b"\r\n\r\n" + body
        with self.assertRaises(ContractError):
            BoundedFrameDecoder().feed(raw)

    def test_monotonic_clock_cannot_move_backwards(self):
        with self.assertRaises(ContractError):
            self.clock.advance(-1)


if __name__ == "__main__":
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(ContractTests)
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    raise SystemExit(0 if result.wasSuccessful() else 1)
