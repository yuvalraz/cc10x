"""Exercise admission and process ownership through the heavy-check CLI."""
from __future__ import annotations

import os
import fcntl
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest

RUNNER = Path(__file__).resolve().parents[1] / "tools" / "heavy_check.py"


class HeavyCheckTest(unittest.TestCase):
    def setUp(self):
        self.assertTrue(RUNNER.exists(), "shared heavy-check runner is missing")
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.env = dict(os.environ, CC10X_HEAVY_DIR=str(self.root / "locks"))
        self.children = []
        self.addCleanup(self.cleanup)

    def cleanup(self):
        for child in self.children:
            if child.poll() is None:
                child.terminate()
            child.communicate(timeout=10)

    def start(self, code, *options):
        child = subprocess.Popen(
            [sys.executable, str(RUNNER), *options, "--", sys.executable, "-c", code],
            env=self.env, cwd=self.root, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            text=True,
        )
        self.children.append(child)
        return child

    def wait_for(self, predicate):
        deadline = time.monotonic() + 5
        while time.monotonic() < deadline:
            if predicate():
                return
            time.sleep(0.02)
        self.fail("condition did not become true within 5 seconds")

    def test_exit_status_cwd_and_release_after_failure(self):
        for code, expected in [("from pathlib import Path; Path('ran').touch()", 0),
                               ("raise SystemExit(7)", 7), ("pass", 0)]:
            child = self.start(code, "--slots", "1")
            _, err = child.communicate(timeout=10)
            self.assertEqual(child.returncode, expected, err)
        self.assertTrue((self.root / "ran").exists())

    def test_default_two_slots_and_bounded_wait(self):
        code = "from pathlib import Path; import os,time; Path(str(os.getpid())).touch(); time.sleep(30)"
        first, second = self.start(code), self.start(code)
        self.wait_for(lambda: len(list(self.root.glob('[0-9]*'))) == 2 or first.poll() is not None or second.poll() is not None)
        for child in (first, second):
            if child.poll() is not None:
                self.fail("slot holder exited early: " + child.communicate()[1])
        third = self.start("from pathlib import Path; Path('third').touch()", "--wait", "0.2")
        _, err = third.communicate(timeout=5)
        self.assertEqual(third.returncode, 75, err)
        self.assertIn("admission", err)
        self.assertFalse((self.root / "third").exists())
        first.terminate()
        first.communicate(timeout=5)
        next_child = self.start("from pathlib import Path; Path('third').touch()")
        _, err = next_child.communicate(timeout=5)
        self.assertEqual(next_child.returncode, 0, err)
        self.assertIsNone(second.poll())

    def test_timeout_and_signal_clean_only_owned_descendants(self):
        unrelated = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(30)"])
        self.children.append(unrelated)
        for terminate in (False, True):
            marker = self.root / ('signal.pid' if terminate else 'timeout.pid')
            grandchild = "import os,time; from pathlib import Path; Path(%r).write_text(str(os.getpid())); time.sleep(30)" % str(marker)
            code = "import subprocess,sys,time; subprocess.Popen([sys.executable,'-c',%r]); time.sleep(30)" % grandchild
            child = self.start(code, "--timeout", "1" if not terminate else "30")
            self.wait_for(lambda: marker.exists() and marker.read_text())
            if terminate:
                child.terminate()
            _, err = child.communicate(timeout=8)
            self.assertEqual(child.returncode, 143 if terminate else 124, err)
            pid = int(marker.read_text())
            def gone():
                try:
                    os.kill(pid, 0)
                    return False
                except ProcessLookupError:
                    return True
            self.wait_for(gone)
            self.assertIsNone(unrelated.poll(), "another lane's process was killed")
        child = self.start("pass", "--slots", "1")
        _, err = child.communicate(timeout=5)
        self.assertEqual(child.returncode, 0, err)

    def test_rejects_unsafe_lock_directory_and_invalid_limits(self):
        unsafe = self.root / "unsafe"
        unsafe.mkdir(mode=0o777)
        unsafe.chmod(0o777)
        (self.root / "locks").symlink_to(unsafe, target_is_directory=True)
        child = self.start("raise SystemExit(99)")
        _, err = child.communicate(timeout=5)
        self.assertEqual(child.returncode, 2, err)
        self.assertIn("private", err)
        child = self.start("pass", "--slots", "0")
        _, err = child.communicate(timeout=5)
        self.assertEqual(child.returncode, 2, err)

    def test_capacity_admission_is_bounded_and_conflicting_limits_fail(self):
        locks = self.root / "locks"
        locks.mkdir(mode=0o700)
        capacity = locks / "capacity"
        capacity.touch(mode=0o600)
        with capacity.open('r+') as owner:
            fcntl.flock(owner, fcntl.LOCK_EX)
            child = self.start("raise SystemExit(99)", "--wait", "0.2")
            try:
                _, err = child.communicate(timeout=2)
            except subprocess.TimeoutExpired:
                self.fail("capacity admission ignored --wait")
            self.assertEqual(child.returncode, 75, err)
        first = self.start("from pathlib import Path; import time; Path('ready').touch(); time.sleep(30)", "--slots", "1")
        self.wait_for(lambda: (self.root / "ready").exists())
        second = self.start("raise SystemExit(99)", "--slots", "2")
        _, err = second.communicate(timeout=5)
        self.assertEqual(second.returncode, 2, err)
        self.assertIn("slot limit", err)
        self.assertIsNone(first.poll())

    def test_concurrent_capacity_choices_cannot_run_with_different_limits(self):
        code = "from pathlib import Path; import os,time; Path('active-%s-' + str(os.getpid())).touch(); time.sleep(30)"
        children = [(slots, self.start(code % slots, "--slots", str(slots), "--wait", "0.2"))
                    for slots in [1, 2] * 5]
        self.wait_for(lambda: any(self.root.glob('active-*')))
        self.wait_for(lambda: all(child.poll() is not None or any(self.root.glob('active-' + str(slots) + '-*'))
                                 for slots, child in children))
        # Admission failures settle while admitted commands remain alive, so markers are simultaneous occupants.
        for _, child in children:
            try:
                child.wait(timeout=0.5)
            except subprocess.TimeoutExpired:
                pass
        markers = list(self.root.glob('active-*'))
        limits = {int(path.name.split('-')[1]) for path in markers}
        self.assertEqual(len(limits), 1, markers)
        self.assertLessEqual(len(markers), next(iter(limits)))

    def test_nested_release_gate_cleans_a_term_resistant_child(self):
        marker = self.root / 'nested.pid'
        sleeper = "import os,time,signal; from pathlib import Path; signal.signal(signal.SIGTERM,signal.SIG_IGN); Path(%r).write_text(str(os.getpid())); time.sleep(30)" % str(marker)
        driver = "import sys; sys.path.insert(0,%r); import release_gate as gate; gate.GATE_STEPS=(('nested',[sys.executable,'-c',%r]),); sys.exit(gate.main([]))" % (str(RUNNER.parent), sleeper)
        child = self.start(driver, '--timeout', '0.5')
        self.wait_for(lambda: marker.exists() and marker.read_text())
        pid = int(marker.read_text())
        try:
            try:
                _, err = child.communicate(timeout=5)
            except subprocess.TimeoutExpired:
                self.fail('nested release step outlived bounded cleanup')
            self.assertEqual(child.returncode, 124, err)
            with self.assertRaises(ProcessLookupError):
                os.kill(pid, 0)
        finally:
            try:
                os.kill(pid, 9)
            except ProcessLookupError:
                pass

    def test_cancellation_owns_child_during_startup_and_cleanup(self):
        for caller in ('heavy', 'gate'):
            for window in ('startup', 'cleanup'):
                for signum in (15, 2, 1):
                    with self.subTest(caller=caller, window=window, signum=signum):
                        marker = self.root / ('%s-%s-%s.pid' % (caller, window, signum))
                        sleeper = "import os,time; from pathlib import Path; Path(%r).write_text(str(os.getpid())); time.sleep(30)" % str(marker)
                        driver = '''import os, signal, subprocess, sys, time
from pathlib import Path
sys.path.insert(0, %r)
import release_gate as gate
import heavy_check as heavy
signals = (signal.SIGTERM, signal.SIGINT, signal.SIGHUP)
before = [signal.getsignal(sig) for sig in signals]
real_popen, real_cleanup = subprocess.Popen, gate.kill_group
def spawn(*args, **kwargs):
    child = real_popen(*args, **kwargs, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    deadline = time.monotonic() + 3
    while not Path(%r).exists() and time.monotonic() < deadline:
        time.sleep(.01)
    if %r == 'startup':
        os.kill(os.getpid(), %d)
    return child
def cleanup(*args, **kwargs):
    if %r == 'cleanup':
        os.kill(os.getpid(), %d)
    return real_cleanup(*args, **kwargs)
subprocess.Popen, gate.kill_group = spawn, cleanup
gate.STEP_TIMEOUT_S = .1
command = [sys.executable, '-c', %r]
gate.GATE_STEPS = (('owned', command),)
try:
    code = heavy.main(['--slots', '1', '--timeout', '.1', '--', *command]) if %r == 'heavy' else gate.main([])
except SystemExit as exc:
    code = exc.code
except KeyboardInterrupt:
    code = 130
finally:
    print('HANDLERS_RESTORED=' + str(before == [signal.getsignal(sig) for sig in signals]), flush=True)
sys.exit(code)
''' % (str(RUNNER.parent), str(marker), window, signum, window, signum, sleeper, caller)
                        child = subprocess.Popen([sys.executable, '-c', driver], env=self.env,
                                                 cwd=self.root, stdout=subprocess.PIPE,
                                                 stderr=subprocess.PIPE, text=True)
                        self.children.append(child)
                        pid = None
                        try:
                            out, err = child.communicate(timeout=8)
                            self.assertTrue(marker.exists(), out + err)
                            pid = int(marker.read_text())
                            self.assertEqual(child.returncode, 128 + signum, out + err)
                            self.assertIn('HANDLERS_RESTORED=True', out)
                            try:
                                os.kill(pid, 0)
                            except ProcessLookupError:
                                pass
                            else:
                                self.fail('startup/cleanup cancellation left the owned child alive')
                        finally:
                            if pid is None and marker.exists():
                                pid = int(marker.read_text())
                            if pid is not None:
                                try:
                                    os.kill(pid, 9)
                                except ProcessLookupError:
                                    pass


if __name__ == "__main__":
    unittest.main()
