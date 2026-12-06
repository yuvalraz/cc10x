"""Codex compatibility checks at the hook/CLI process boundary."""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

PLUGIN = Path(__file__).resolve().parents[1]
SCRIPTS = PLUGIN / "scripts"


class CodexTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="cc10x-codex-")
        self.addCleanup(self.tmp.cleanup)
        self.project = Path(self.tmp.name) / "project with spaces"
        self.project.mkdir()
        (self.project / ".git").mkdir()
        self.session = "codex-parent-session"
        self.native = self.project / ".cc10x" / "codex" / hashlib.sha256(self.session.encode()).hexdigest()

    def artifact(self, root, name="wf-native", **updates):
        workflows = root / "workflows"
        workflows.mkdir(parents=True, exist_ok=True)
        payload = {
            "workflow_uuid": name, "workflow_id": name, "workflow_type": "BUILD",
            "state_root": str(root.relative_to(self.project)), "phase_cursor": "build",
            "task_ids": {}, "results": {}, "intent": {}, "evidence": [], "quality": {},
            "status_history": [], "remediation_history": [], "updated_at": "2026-12-06T00:00:00Z",
        }
        payload.update(updates)
        path = workflows / (name + ".json")
        path.write_text(json.dumps(payload))
        path.with_suffix(".events.jsonl").write_text("")
        return path

    def run_script(self, script, event, *args, env=None, timeout=10):
        environment = {"PATH": os.environ.get("PATH", "/usr/bin:/bin"),
                       "HOME": self.tmp.name, "CLAUDE_PROJECT_DIR": str(self.project),
                       "CLAUDE_PLUGIN_ROOT": str(PLUGIN), **(env or {})}
        data = {"cwd": str(self.project), "session_id": self.session, **event}
        return subprocess.run([sys.executable, str(SCRIPTS / script), *args],
                              input=json.dumps(data), text=True, capture_output=True,
                              cwd=self.project, env=environment, timeout=timeout)

    def test_native_snapshot_does_not_select_newer_claude_workflow(self):
        self.artifact(self.native)
        self.artifact(self.project / ".cc10x", "wf-claude")
        result = self.run_script("cc10x_state_persist.py", {}, "stop",
                                 env={"CC10X_STATE_ROOT": str(self.native)})
        self.assertEqual(result.returncode, 0, result.stderr)
        snapshot = self.native / "stop-state.json"
        self.assertTrue(snapshot.exists(), "native Stop snapshot must stay in its session root")
        self.assertEqual(json.loads(snapshot.read_text())["workflow_uuid"], "wf-native")
        self.assertFalse((self.project / ".cc10x" / "stop-state.json").exists())

    def native_hook(self, event, **payload):
        return self.run_script("cc10x_codex.py", {"hook_event_name": event, **payload}, "hook", event)

    def test_two_native_sessions_and_claude_remain_separate(self):
        self.artifact(self.native)
        other = self.project / ".cc10x" / "codex" / hashlib.sha256(b"other").hexdigest()
        self.artifact(other, "wf-other")
        self.artifact(self.project / ".cc10x", "wf-claude")
        result = self.native_hook("SessionStart", source="resume", transcript_path=None)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("wf-native", result.stdout)
        self.assertNotIn("wf-other", result.stdout)
        self.assertNotIn("wf-claude", result.stdout)
        result = self.native_hook("Stop")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue((self.native / "stop-state.json").exists())
        self.assertFalse((other / "stop-state.json").exists())
        self.assertFalse((self.project / ".cc10x" / "stop-state.json").exists())

    def test_all_patch_artifacts_are_validated(self):
        first = self.artifact(self.native, "wf-first")
        second = self.artifact(self.native, "wf-second")
        first.write_text("{")
        second.write_text("{}")
        patch = "*** Begin Patch\n*** Update File: " + str(first) + "\n@@\n-x\n+y\n*** Add File: " + str(second) + "\n+{}\n*** End Patch"
        result = self.native_hook("PostToolUse", tool_name="apply_patch", tool_input={"command": patch}, tool_response="Success")
        self.assertEqual(result.returncode, 2, result.stderr)
        self.assertIn("wf-first.json", result.stderr)
        self.assertIn("wf-second.json", result.stderr)
        self.assertIn("already written", result.stderr)

    def test_integrity_result_survives_later_shared_timeout(self):
        first = self.artifact(self.native, "wf-first")
        middle = self.artifact(self.native, "wf-timeout")
        last = self.artifact(self.native, "wf-last")
        first.write_text("{")
        last.write_text("{")
        # Keep the first real guard; inject a subprocess failure at
        # the middle boundary so FIFO prevention cannot hide aggregation bugs.
        runner = Path(self.tmp.name) / "timeout_hook.py"
        runner.write_text(
            "import sys, subprocess\n"
            f"sys.path.insert(0, {str(SCRIPTS)!r})\n"
            "import cc10x_codex as adapter\n"
            "original = adapter.run_shared\n"
            "def fail_middle(script, data, *args, **kwargs):\n"
            "    if data.get('tool_input', {}).get('file_path', '').endswith('wf-timeout.json'):\n"
            "        print('TIMEOUT_INJECTED', file=sys.stderr)\n"
            "        raise subprocess.TimeoutExpired(['shared-guard'], 8)\n"
            "    return original(script, data, *args, **kwargs)\n"
            "adapter.run_shared = fail_middle\n"
            "raise SystemExit(adapter.hook('PostToolUse'))\n"
        )
        for targets, expected in (([first, middle, last], 2), ([middle], 1)):
            with self.subTest(expected=expected):
                patch = "*** Begin Patch\n" + "".join(f"*** Update File: {path}\n@@\n-x\n+y\n" for path in targets) + "*** End Patch"
                result = self.run_script(str(runner), {"hook_event_name": "PostToolUse", "tool_name": "apply_patch", "tool_input": {"command": patch}})
                self.assertEqual(result.returncode, expected, result.stderr)
                self.assertIn("timed out", result.stderr)
                self.assertNotIn("hook skipped", result.stderr)
                self.assertEqual(result.stderr.count("TIMEOUT_INJECTED"), 1)
                if expected == 2:
                    self.assertIn("wf-first.json", result.stderr)
                    self.assertNotIn("wf-last.json", result.stderr)
                    self.assertIn("1 remaining target(s) are unvalidated", result.stderr)

    def test_native_patch_checks_share_one_deadline(self):
        first = self.artifact(self.native, "wf-first")
        second = self.artifact(self.native, "wf-second")
        first.write_text("{")
        runner = Path(self.tmp.name) / "deadline_hook.py"
        runner.write_text(
            "import sys, subprocess\n"
            f"sys.path.insert(0, {str(SCRIPTS)!r})\n"
            "import cc10x_codex as adapter\n"
            "clock = iter([100, 100, 109.5])\n"
            "adapter.time.monotonic = lambda: next(clock)\n"
            "original = adapter.run_shared\n"
            "def limit(script, data, *args, **kwargs):\n"
            "    if data['tool_input']['file_path'].endswith('wf-second.json'):\n"
            "        print('remaining_timeout=' + str(kwargs.get('timeout')), file=sys.stderr)\n"
            "        raise subprocess.TimeoutExpired(['shared-guard'], kwargs.get('timeout', 8))\n"
            "    return original(script, data, *args, **kwargs)\n"
            "adapter.run_shared = limit\n"
            "raise SystemExit(adapter.hook('PostToolUse'))\n"
        )
        patch = "*** Begin Patch\n" + "".join(f"*** Update File: {path}\n@@\n-x\n+y\n" for path in (first, second)) + "*** End Patch"
        result = self.run_script(str(runner), {"hook_event_name": "PostToolUse", "tool_name": "apply_patch", "tool_input": {"command": patch}})
        self.assertEqual(result.returncode, 2, result.stderr)
        self.assertIn("remaining_timeout=0.5", result.stderr)
        self.assertIn("wf-first.json", result.stderr)

    def test_native_nonstandard_target_never_reads_newest_fifo(self):
        first = self.artifact(self.native, "wf-first")
        first.write_text("{")
        target = first.with_name("workflow.json")
        target.write_text("{")
        os.mkfifo(first.with_name("wf-unreadable.json"))
        patch = "*** Begin Patch\n" + "".join(f"*** Update File: {path}\n@@\n-x\n+y\n" for path in (first, target)) + "*** End Patch"
        result = self.run_script("cc10x_codex.py", {"hook_event_name": "PostToolUse", "tool_name": "apply_patch", "tool_input": {"command": patch}}, "hook", "PostToolUse", timeout=3)
        self.assertEqual(result.returncode, 2, result.stderr)
        self.assertIn("wf-first.json", result.stderr)
        self.assertIn("workflow.json", result.stderr)
        self.assertNotIn("timed out", result.stderr)

    def test_native_resume_skips_nonregular_artifacts_and_event_logs(self):
        target = self.artifact(self.native)
        os.mkfifo(target.with_name("wf-fifo.json"))
        target.with_name("wf-directory.json").mkdir()
        log = target.with_suffix(".events.jsonl")
        log.unlink()
        os.mkfifo(log)
        for event in ("SessionStart", "Stop", "PostCompact"):
            with self.subTest(event=event):
                result = self.run_script("cc10x_codex.py", {"hook_event_name": event}, "hook", event, timeout=3)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertNotIn("timed out", result.stderr)
        self.assertEqual(json.loads((self.native / "stop-state.json").read_text())["workflow_uuid"], "wf-native")

    def test_native_patch_fifo_target_is_reported_without_reading_it(self):
        first = self.artifact(self.native)
        fifo = first.with_name("wf-fifo.json")
        os.mkfifo(fifo)
        patch = f"*** Begin Patch\n*** Update File: {fifo}\n@@\n-x\n+y\n*** End Patch"
        result = self.run_script("cc10x_codex.py", {"hook_event_name": "PostToolUse", "tool_name": "apply_patch", "tool_input": {"command": patch}}, "hook", "PostToolUse", timeout=3)
        self.assertEqual(result.returncode, 2, result.stderr)
        self.assertIn("NotRegularFile", result.stderr)

    def test_native_lenient_patch_envelopes_and_headers_are_checked(self):
        target = self.artifact(self.native)
        target.write_text("{")
        baseline = f"*** Begin Patch\n*** Update File: {target}\n@@\n-x\n+y\n*** End Patch"
        variants = ["\n\n" + baseline + "\n\n", baseline.replace("*** Begin Patch", " *** Begin Patch  ").replace("*** End Patch", "  *** End Patch  "),
                    baseline.replace(str(target), str(target) + "  "),
                    baseline.replace("*** Update File:", "  *** Update File:")]
        variants.extend(marker + "\n" + baseline + "\nEOF\n" for marker in ("<<EOF", "<<'EOF'", '<<"EOF"'))
        for patch in variants:
            with self.subTest(patch=patch):
                result = self.native_hook("PostToolUse", tool_name="apply_patch", tool_input={"command": patch})
                self.assertEqual(result.returncode, 2, result.stderr)
                self.assertIn("wf-native.json", result.stderr)

    def test_trailing_space_add_move_delete_headers_and_literal_content(self):
        target = self.artifact(self.native, "wf-target")
        target.write_text("{")
        for body in (f"*** Add File: {target}   \n+{{", f"*** Update File: {target.with_name('wf-old.json')}  \n*** Move to: {target}  \n@@\n-x\n+y"):
            result = self.native_hook("PostToolUse", tool_name="apply_patch", tool_input={"command": "*** Begin Patch\n" + body + "\n*** End Patch"})
            self.assertEqual(result.returncode, 2, result.stderr)
        target.unlink()
        result = self.native_hook("PostToolUse", tool_name="apply_patch", tool_input={"command": f"*** Begin Patch\n*** Delete File: {target}  \n*** End Patch"})
        self.assertEqual(result.returncode, 2, result.stderr)
        # A context line is file content, even when its text resembles a header.
        result = self.native_hook("PostToolUse", tool_name="apply_patch", tool_input={"command": f"*** Begin Patch\n*** Update File: readme.txt\n@@\n *** Delete File: {target}\n-old\n+new\n*** End Patch"})
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_relative_patch_paths_are_resolved_from_hook_cwd(self):
        target = self.artifact(self.native)
        target.write_text("{")
        nested = self.project / "src"
        nested.mkdir()
        patch = "*** Begin Patch\n*** Update File: ../" + str(target.relative_to(self.project)) + "\n@@\n-x\n+y\n*** End Patch"
        result = self.native_hook("PostToolUse", cwd=str(nested), tool_name="apply_patch", tool_input={"command": patch})
        self.assertEqual(result.returncode, 2, result.stderr)

    def test_patch_move_validates_destination_and_delete_reports_missing_state(self):
        target = self.artifact(self.native, "wf-new")
        old = target.with_name("wf-old.json")
        patch = f"*** Begin Patch\n*** Update File: {old}\n*** Move to: {target}\n@@\n-x\n+y\n*** End Patch"
        result = self.native_hook("PostToolUse", tool_name="apply_patch", tool_input={"command": patch})
        self.assertEqual(result.returncode, 0, result.stderr)
        target.unlink()
        result = self.native_hook("PostToolUse", tool_name="apply_patch", tool_input={"command": f"*** Begin Patch\n*** Delete File: {target}\n*** End Patch"})
        self.assertEqual(result.returncode, 2, result.stderr)
        self.assertIn("removed", result.stderr)

    def test_unrelated_edit_does_not_audit_foreign_artifacts(self):
        foreign = self.artifact(self.project / ".cc10x", "wf-claude")
        foreign.write_text("{")
        before = foreign.with_suffix(".events.jsonl").read_bytes()
        result = self.native_hook("PostToolUse", tool_name="apply_patch", tool_input={"command": "*** Begin Patch\n*** Add File: readme.txt\n+x\n*** End Patch"})
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(before, foreign.with_suffix(".events.jsonl").read_bytes())
        self.assertFalse((self.project / ".cc10x" / "cc10x-hook-events.log").exists())

    def test_bad_identity_or_symlink_never_falls_back_to_claude(self):
        self.artifact(self.project / ".cc10x", "wf-claude")
        result = self.native_hook("Stop", session_id="")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("session_id", result.stderr)
        self.native.parent.mkdir(parents=True)
        self.native.symlink_to(self.project / ".cc10x", target_is_directory=True)
        result = self.native_hook("Stop")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("symlink", result.stderr)
        self.assertFalse((self.project / ".cc10x" / "stop-state.json").exists())

    def test_compaction_and_continuation_stop(self):
        self.artifact(self.native)
        self.assertEqual(self.native_hook("PreCompact").returncode, 0)
        self.assertTrue((self.native / "precompact-state.json").exists())
        self.assertEqual(self.native_hook("Stop", stop_hook_active=True).returncode, 0)
        self.assertFalse((self.native / "stop-state.json").exists())
        self.assertEqual(self.native_hook("PostCompact", trigger="auto", compact_summary="context saved").returncode, 0)
        self.assertIn("compact_occurred", (self.native / "workflows" / "wf-native.events.jsonl").read_text())

    def test_subagent_and_model_events_do_not_read_transcripts(self):
        self.artifact(self.native)
        self.assertEqual(self.native_hook("SubagentStop", agent_type="default", agent_id="child", agent_transcript_path=None, last_assistant_message=None).returncode, 0)
        self.assertEqual(self.native_hook("PostModelRequest", status="failed", error="provider unavailable").returncode, 0)
        log = (self.native / "cc10x-hook-events.log").read_text()
        self.assertIn("subagent_stop", log)
        self.assertIn("report_unavailable", log)
        self.assertIn("model_request_failed", log)
        self.assertNotIn("stop_failure", log)

    def test_helper_output_uses_native_root(self):
        plan = self.project / "plan.md"
        plan.write_text("## Phase 1\nNative phase\n")
        result = self.run_script("../tools/phase_brief.py", {}, str(plan), "1", env={"CC10X_STATE_ROOT": str(self.native)})
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue((self.native / "phase-1-brief.md").exists())
        self.assertFalse((self.project / ".cc10x" / "phase-1-brief.md").exists())

    def test_context_is_explicit_and_does_not_create_state_until_init(self):
        result = self.run_script("cc10x_codex.py", {}, "context", "--cwd", str(self.project), "--session-id", self.session)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)["state_root"], str(self.native.resolve()))
        self.assertFalse(self.native.exists())
        result = self.run_script("cc10x_codex.py", {}, "context", "--cwd", str(self.project), "--session-id", self.session, "--init")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue(self.native.is_dir())

    def test_every_role_loads_canonical_source_and_declared_skills(self):
        for role in sorted((PLUGIN / "agents").glob("*.md")):
            with self.subTest(role=role.stem):
                result = self.run_script("cc10x_codex.py", {}, "role", role.stem, "--state-root", str(self.native))
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertIn(str(role), result.stdout)
                self.assertIn("agent-common", result.stdout)
                self.assertIn(str(self.native), result.stdout)
                self.assertNotIn("model: sonnet", result.stdout)

    def test_invalid_native_override_is_rejected_without_shared_write(self):
        self.artifact(self.project / ".cc10x", "wf-claude")
        result = self.run_script("cc10x_state_persist.py", {}, "stop", env={"CC10X_STATE_ROOT": str(self.project / ".cc10x")})
        self.assertNotEqual(result.returncode, 0)
        self.assertFalse((self.project / ".cc10x" / "stop-state.json").exists())

    def test_nested_native_state_symlinks_are_rejected(self):
        self.artifact(self.project / ".cc10x", "wf-claude")
        self.native.mkdir(parents=True)
        (self.native / "workflows").symlink_to(self.project / ".cc10x" / "workflows", target_is_directory=True)
        result = self.native_hook("Stop")
        self.assertIn("symlink", result.stderr)
        self.assertFalse((self.native / "stop-state.json").exists())

    def test_workflow_event_symlink_does_not_modify_foreign_log(self):
        target = self.artifact(self.native)
        foreign = self.artifact(self.project / ".cc10x", "wf-claude").with_suffix(".events.jsonl")
        event_log = target.with_suffix(".events.jsonl")
        event_log.unlink()
        event_log.symlink_to(foreign)
        result = self.native_hook("PostCompact", trigger="auto")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(foreign.read_bytes(), b"")

    def test_successful_patch_audits_without_claiming_a_mutation(self):
        target = self.artifact(self.native)
        event_log = target.with_suffix(".events.jsonl")
        before = event_log.read_bytes()
        patch = f"*** Begin Patch\n*** Update File: {target}\n@@\n-x\n+y\n*** End Patch"
        result = self.native_hook("PostToolUse", tool_name="apply_patch", tool_input={"command": patch}, tool_response="unstructured output")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(event_log.read_bytes(), before)

    def test_explicit_failure_does_not_check_preexisting_corruption(self):
        target = self.artifact(self.native)
        target.write_text("{")
        patch = f"*** Begin Patch\n*** Update File: {target}\n@@\n-x\n+y\n*** End Patch"
        result = self.native_hook("PostToolUse", tool_name="apply_patch", tool_input={"command": patch}, tool_response={"isError": True})
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertFalse((self.native / "cc10x-hook-events.log").exists())

    def test_bash_write_is_audit_only_without_exit_status(self):
        self.artifact(self.native)
        command = f"echo '{{' > '{self.native}/workflows/wf-native.json'"
        result = self.native_hook("PostToolUse", tool_name="Bash", tool_input={"command": command}, tool_response="raw stdout")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("bash_workflow_write", (self.native / "cc10x-hook-events.log").read_text())

    def test_native_plugin_data_selects_audit_mode(self):
        target = self.artifact(self.native)
        target.write_text("{")
        data = Path(self.tmp.name) / "plugin-data"
        data.mkdir()
        (data / "hook-mode.json").write_text('{"artifactIntegrity":"audit"}')
        patch = f"*** Begin Patch\n*** Update File: {target}\n@@\n-x\n+y\n*** End Patch"
        result = self.run_script("cc10x_codex.py", {"hook_event_name": "PostToolUse", "tool_name": "apply_patch", "tool_input": {"command": patch}}, "hook", "PostToolUse", env={"PLUGIN_DATA": str(data)})
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('"decision": "audit"', (self.native / "cc10x-hook-events.log").read_text())

    def test_native_delete_rejects_fifo_mode_override_without_blocking(self):
        target = self.artifact(self.native)
        target.unlink()
        data = Path(self.tmp.name) / "plugin-data"
        data.mkdir()
        os.mkfifo(data / "hook-mode.json")
        patch = f"*** Begin Patch\n*** Delete File: {target}\n*** End Patch"
        result = self.run_script("cc10x_codex.py", {"hook_event_name": "PostToolUse", "tool_name": "apply_patch", "tool_input": {"command": patch}}, "hook", "PostToolUse", env={"PLUGIN_DATA": str(data)}, timeout=3)
        self.assertEqual(result.returncode, 2, result.stderr)
        self.assertIn("was removed", result.stderr)
        self.assertIn("invalid_hook_mode", (self.native / "cc10x-hook-events.log").read_text())

    def test_mode_marker_symlink_cannot_create_external_file(self):
        target = self.artifact(self.native)
        target.write_text("{")
        data = Path(self.tmp.name) / "plugin-data"
        data.mkdir()
        (data / "hook-mode.json").write_text("{")
        event = {"hook_event_name": "PostToolUse", "tool_name": "apply_patch", "tool_input": {"command": f"*** Begin Patch\n*** Update File: {target}\n@@\n-x\n+y\n*** End Patch"}}
        self.run_script("cc10x_codex.py", event, "hook", "PostToolUse", env={"PLUGIN_DATA": str(data)})
        marker, = (self.native / "state").glob("hook-mode-reported-*")
        marker.unlink()
        outside = Path(self.tmp.name) / "must-not-be-created"
        marker.symlink_to(outside)
        self.run_script("cc10x_codex.py", event, "hook", "PostToolUse", env={"PLUGIN_DATA": str(data)})
        self.assertFalse(outside.exists())

    def test_phase_brief_symlink_cannot_overwrite_external_file(self):
        self.native.mkdir(parents=True)
        plan = self.project / "plan.md"
        plan.write_text("## Phase 1\nNative phase\n")
        sentinel = Path(self.tmp.name) / "keep.txt"
        sentinel.write_text("keep")
        (self.native / "phase-1-brief.md").symlink_to(sentinel)
        result = self.run_script("../tools/phase_brief.py", {}, str(plan), "1", env={"CC10X_STATE_ROOT": str(self.native)})
        self.assertEqual(result.returncode, 2, result.stderr)
        self.assertEqual(sentinel.read_text(), "keep")

    def test_review_package_symlink_cannot_overwrite_external_file(self):
        def git(*args):
            return subprocess.run(["git", "-C", str(self.project), "-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid", "-c", "commit.gpgsign=false", *args], capture_output=True, text=True, check=True).stdout.strip()
        git("init", "-q")
        git("commit", "--allow-empty", "-qm", "base")
        base = git("rev-parse", "HEAD")
        git("commit", "--allow-empty", "-qm", "head")
        head = git("rev-parse", "HEAD")
        self.native.mkdir(parents=True)
        sentinel = Path(self.tmp.name) / "keep.txt"
        sentinel.write_text("keep")
        (self.native / f"review-{base[:7]}..{head[:7]}.diff").symlink_to(sentinel)
        result = self.run_script("../tools/review_package.py", {}, base, head, env={"CC10X_STATE_ROOT": str(self.native)})
        self.assertEqual(result.returncode, 2, result.stderr)
        self.assertEqual(sentinel.read_text(), "keep")

    def test_bad_payloads_are_bounded_and_do_not_create_state(self):
        for payload in ("", "{", "[]", '{"session_id":"x","cwd":"relative"}'):
            with self.subTest(payload=payload):
                result = subprocess.run([sys.executable, str(SCRIPTS / "cc10x_codex.py"), "hook", "Stop"], input=payload, text=True, capture_output=True, timeout=10)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertIn("skipped", result.stderr)
                self.assertNotIn("Traceback", result.stderr)
        self.assertFalse((self.project / ".cc10x").exists())

    def test_generated_skill_wrappers_are_current(self):
        result = subprocess.run([sys.executable, str(PLUGIN / "tools" / "codex_generate.py"), "--check"], capture_output=True, text=True, timeout=10)
        self.assertEqual(result.returncode, 0, result.stderr)
        for source in (PLUGIN / "skills").glob("*/SKILL.md"):
            wrapper = PLUGIN / "codex" / "skills" / source.parent.name / "SKILL.md"
            self.assertTrue(wrapper.is_file())

    def test_sessionstart_shell_preflight_does_not_run_context_without_python(self):
        bindir = Path(self.tmp.name) / "bin"
        bindir.mkdir()
        (bindir / "dirname").symlink_to("/usr/bin/dirname")
        (bindir / "sh").symlink_to("/bin/sh")
        result = subprocess.run(["/bin/sh", str(SCRIPTS / "cc10x_codex_sessionstart.sh")], input="{}", capture_output=True, text=True, env={"PATH": str(bindir)}, timeout=10)
        self.assertEqual(result.returncode, 0, result.stderr)
        context = json.loads(result.stdout)["hookSpecificOutput"]["additionalContext"]
        self.assertIn("python3 is missing", context)
        self.assertNotIn("not found", result.stderr)


if __name__ == "__main__":
    unittest.main()
