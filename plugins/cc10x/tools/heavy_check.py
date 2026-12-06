#!/usr/bin/env python3
"""Bound heavy checks across local Claude/Codex sessions; no daemon or dependencies."""
from __future__ import annotations

import argparse
from contextlib import ExitStack
import fcntl
import math
import os
from pathlib import Path
import signal
import stat
import sys
import time

from release_gate import TIMED_OUT_RC, raise_exit, run


def positive(value):
    number = float(value)
    if not math.isfinite(number) or number <= 0:
        raise argparse.ArgumentTypeError("must be finite and positive")
    return number


def private_file(directory, name):
    # Darwin can return ENOENT for concurrent O_CREAT|O_NOFOLLOW; separate creation from opening.
    try:
        fd = os.open(name, os.O_RDWR | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600, dir_fd=directory)
    except FileExistsError:
        fd = os.open(name, os.O_RDWR | os.O_NOFOLLOW, dir_fd=directory)
    info = os.fstat(fd)
    if not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid() or info.st_mode & 0o077 or info.st_nlink != 1:
        os.close(fd)
        raise ValueError("heavy-check locks must be private regular files")
    return os.fdopen(fd, "r+")


def pause_for_admission(deadline):
    remaining = deadline - time.monotonic()
    if remaining <= 0:
        raise TimeoutError("heavy-check admission timed out; command was not started")
    time.sleep(min(0.05, remaining))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--slots", type=int, default=os.environ.get("CC10X_HEAVY_SLOTS", "2"))
    parser.add_argument("--timeout", type=positive, default=600, help="command deadline in seconds")
    parser.add_argument("--wait", type=positive, default=600, help="admission deadline in seconds")
    parser.add_argument("command", nargs=argparse.REMAINDER)
    args = parser.parse_args(argv)
    command = args.command[1:] if args.command[:1] == ["--"] else args.command
    if args.slots < 1 or not command:
        parser.error("positive --slots and a command after -- are required")
    # A host-independent path: neither plugin version, worktree, TMPDIR nor session ID participates.
    root = Path(os.environ.get("CC10X_HEAVY_DIR", f"/tmp/cc10x-heavy-{os.getuid()}"))
    previous = {sig: signal.signal(sig, raise_exit) for sig in (signal.SIGTERM, signal.SIGHUP, signal.SIGINT)}
    try:
        deadline = time.monotonic() + args.wait
        with ExitStack() as stack:
            root.mkdir(mode=0o700, parents=True, exist_ok=True)
            info = root.lstat()
            if not stat.S_ISDIR(info.st_mode) or info.st_uid != os.getuid() or info.st_mode & 0o077:
                raise ValueError("heavy-check directory must be private and owned by this user")
            directory = os.open(root, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
            stack.callback(os.close, directory)
            capacity = stack.enter_context(private_file(directory, "capacity"))
            try:
                fcntl.flock(capacity, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                pass
            else:
                capacity.write(str(args.slots))
                capacity.truncate()
                capacity.flush()
            while True:
                try:
                    fcntl.flock(capacity, fcntl.LOCK_SH | fcntl.LOCK_NB)
                    break
                except BlockingIOError:
                    pause_for_admission(deadline)
            # EX-to-SH conversion can release the lock: validate after acquiring SH on both paths.
            capacity.seek(0)
            if capacity.read().strip() != str(args.slots):
                raise ValueError("slot limit differs from active checks; change it only when idle")
            slots = [stack.enter_context(private_file(directory, f"slot-{n}")) for n in range(args.slots)]
            while True:
                for slot in slots:
                    try:
                        fcntl.flock(slot, fcntl.LOCK_EX | fcntl.LOCK_NB)
                    except BlockingIOError:
                        continue
                    rc = run(command, cwd=Path.cwd(), timeout=args.timeout, forward_termination=True)
                    if rc == TIMED_OUT_RC:
                        print(f"heavy-check command timed out after {args.timeout:g}s", file=sys.stderr)
                        return 124
                    return 128 - rc if rc < 0 else rc
                pause_for_admission(deadline)
    except TimeoutError as exc:
        print(str(exc), file=sys.stderr)
        return 75
    except (OSError, ValueError) as exc:
        print(f"heavy-check: {exc}", file=sys.stderr)
        return 2
    finally:
        for sig, handler in previous.items():
            signal.signal(sig, handler)


if __name__ == "__main__":
    sys.exit(main())
