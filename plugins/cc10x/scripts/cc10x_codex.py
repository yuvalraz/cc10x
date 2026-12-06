#!/usr/bin/env python3
"""Opt-in Codex event adapter and canonical prompt/context helpers (Python 3.9+)."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time

from cc10x_hooklib import configured_native_state_root, git_checkout_root, load_mode, log_event

PLUGIN = Path(__file__).resolve().parents[1]
EVENTS = {"SessionStart", "PostToolUse", "PreCompact", "PostCompact", "Stop",
          "SubagentStop", "PostModelRequest"}


def context(cwd: str, session: str) -> dict:
    if not isinstance(session, str) or not session.strip():
        raise ValueError("a non-empty session_id is required; no shared-state fallback")
    if not isinstance(cwd, str) or not cwd or not Path(cwd).is_absolute() or not Path(cwd).is_dir():
        raise ValueError("cwd must be an existing absolute directory")
    project = (git_checkout_root(Path(cwd)) or Path(cwd)).resolve()
    root = project / ".cc10x" / "codex" / hashlib.sha256(session.encode()).hexdigest()
    os.environ["CLAUDE_PROJECT_DIR"] = str(project)
    os.environ["CLAUDE_PLUGIN_ROOT"] = str(PLUGIN)
    os.environ["CC10X_STATE_ROOT"] = str(root)
    os.environ.pop("CLAUDE_PLUGIN_DATA", None)
    if os.environ.get("PLUGIN_DATA"):
        os.environ["CLAUDE_PLUGIN_DATA"] = os.environ["PLUGIN_DATA"]
    configured_native_state_root(project)
    return {"project": str(project), "session_id": session, "state_root": str(root),
            "relative_state_root": str(root.relative_to(project)), "plugin_root": str(PLUGIN)}


def run_shared(script: str, data: dict, *args: str, timeout: float = 8) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(PLUGIN / "scripts" / script), *args],
                          input=json.dumps(data), text=True, capture_output=True,
                          cwd=data["cwd"], timeout=timeout)


def forward(result: subprocess.CompletedProcess) -> int:
    sys.stdout.write(result.stdout)
    sys.stderr.write(result.stderr)
    return result.returncode


def patch_operations(command: str) -> list[tuple[str, str, str | None]]:
    """Read native operation headers without stripping update context prefixes.

    Matches rust-v0.174.0 parser.rs lenient boundaries and streaming_parser.rs:
    header states trim both ends; update hunks trim only the right end, since
    a leading space denotes file content rather than another operation.
    """
    lines = command.strip().splitlines()
    if (len(lines) >= 4 and lines[0] in ("<<EOF", "<<'EOF'", '<<"EOF"')
            and lines[-1].endswith("EOF")):
        lines = lines[1:-1]
    if not lines or lines[0].strip() != "*** Begin Patch" or lines[-1].strip() != "*** End Patch":
        raise ValueError("unrecognized apply_patch envelope")
    operations: list[tuple[str, str, str | None]] = []
    mode = None
    for line in lines[1:-1]:
        metadata = line.rstrip() if mode == "Update" else line.strip()
        match = re.match(r"^\*\*\* (Add|Update|Delete) File: (.+)$", metadata)
        if match:
            operations.append((match[1], match[2], None))
            mode = match[1]
        elif metadata.startswith("*** Move to: "):
            if not operations or operations[-1][0] != "Update" or operations[-1][2] is not None:
                raise ValueError("unrecognized apply_patch move")
            kind, path, _ = operations[-1]
            operations[-1] = (kind, path, metadata[len("*** Move to: "):])
    return operations


def tool_failed(response: object) -> bool:
    # Explicit errors only. Shell hook stdout has no guaranteed exit envelope;
    # absence of an error is never proof of successful mutation.
    if isinstance(response, dict):
        return response.get("isError") is True or response.get("success") is False
    return isinstance(response, str) and response.startswith(("apply_patch verification failed:", "Failed to apply patch"))


def post_tool(data: dict, scope: dict) -> int:
    # Leave headroom under the registered 15-second host hook timeout. A long
    # patch must not lose already-produced integrity feedback to host timeout.
    deadline = time.monotonic() + 10
    inputs = data.get("tool_input")
    if not isinstance(inputs, dict) or tool_failed(data.get("tool_response")):
        return 0
    command = inputs.get("command")
    if not isinstance(command, str):
        return 0
    if data.get("tool_name") == "Bash":
        # Existing heuristic/audit-only guarantee, without inferring exit status.
        relative = scope["relative_state_root"] + "/workflows/"
        normalized = command.replace(scope["state_root"] + "/workflows/", ".cc10x/workflows/")
        normalized = normalized.replace(str(Path(data["cwd"]) / relative), ".cc10x/workflows/")
        normalized = normalized.replace(relative, ".cc10x/workflows/")
        if normalized != command:
            return forward(run_shared("cc10x_posttooluse_artifact_guard.py",
                                      {**data, "tool_input": {"command": normalized}}))
        return 0
    if data.get("tool_name") != "apply_patch":
        return 0
    try:
        operations = patch_operations(command)
    except ValueError as exc:
        print(f"CC10X Codex hook skipped: {exc}", file=sys.stderr)
        return 0
    workflow_dir = Path(scope["state_root"]) / "workflows"
    targets: dict[Path, str] = {}
    for kind, source, destination in operations:
        original = (Path(data["cwd"]) / source).resolve()
        target = (Path(data["cwd"]) / (destination or source)).resolve()
        if original.parent == workflow_dir and original.suffix == ".json":
            targets[original] = "removed" if kind == "Delete" or destination else "written"
        if destination and target.parent == workflow_dir and target.suffix == ".json":
            targets[target] = "written"
            if original != target:
                targets.pop(original, None)
    result_code = 0
    for index, (target, operation) in enumerate(targets.items()):
        try:
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise TimeoutError("PostToolUse validation budget exhausted")
            if operation == "removed" and not target.exists():
                log_event("plugin_codex_artifact_removed", {"event": "artifact_removed", "path": str(target), "decision": "audit"})
                if load_mode().get("artifactIntegrity") == "block":
                    print(f"CC10X workflow artifact {target.name} was removed. The operation already happened; confirm the removal was intended or restore its workflow state.", file=sys.stderr)
                    result_code = 2
                continue
            if not target.exists():
                continue  # no-op/failed patch: never substitute the newest artifact
            checked = run_shared("cc10x_posttooluse_artifact_guard.py", {
                **data, "tool_name": "Write", "tool_input": {"file_path": str(target)},
                "cc10x_codex_audit_only": True,
            }, timeout=min(8, remaining))
            forward(checked)
            if checked.returncode:
                result_code = 2 if checked.returncode == 2 else max(result_code, 1)
        except (ValueError, TypeError, OSError, subprocess.TimeoutExpired) as exc:
            print(f"CC10X Codex validation failed for {target.name}: {exc}. "
                  f"This target and {len(targets) - index - 1} remaining target(s) are unvalidated.", file=sys.stderr)
            return max(result_code, 1)
    return result_code


def hook(event: str) -> int:
    try:
        data = json.loads(sys.stdin.read())
        if not isinstance(data, dict):
            raise ValueError("hook input must be an object")
        if data.get("hook_event_name", event) != event:
            raise ValueError("hook event does not match the configured handler")
        scope = context(data.get("cwd"), data.get("session_id"))
    except (ValueError, TypeError, OSError) as exc:
        print(f"CC10X Codex hook skipped: {exc}", file=sys.stderr)
        return 0  # invalid/foreign input must never fall back to shared state
    try:
        if event == "SessionStart":
            result = run_shared("cc10x_sessionstart_context.py", data)
            message = (f"CC10X Codex session: state_root={scope['state_root']}; session_id={scope['session_id']}. "
                       f"Read {PLUGIN / 'codex' / 'HOST.md'} before using cc10x. "
                       "Source .cc10x paths refer to this session root; do not hydrate another host/session's tasks.")
            if result.stdout.strip():
                shared = json.loads(result.stdout)
                message += "\n" + shared.get("hookSpecificOutput", {}).get("additionalContext", "")
            sys.stderr.write(result.stderr)
            print(json.dumps({"hookSpecificOutput": {"hookEventName": event, "additionalContext": message}}))
            return result.returncode
        if event == "PostToolUse":
            return post_tool(data, scope)
        if event in ("PreCompact", "Stop"):
            return forward(run_shared("cc10x_state_persist.py", data, "precompact" if event == "PreCompact" else "stop"))
        if event == "PostCompact":
            return forward(run_shared("cc10x_event_logger.py", data, "postcompact"))
        if event == "SubagentStop":
            message = data.get("last_assistant_message")
            log_event("plugin_codex_subagent_stop", {
                "event": "subagent_stop", "agent_id": data.get("agent_id"),
                "agent_type": data.get("agent_type"), "decision": "audit",
                "reason": "report_available" if isinstance(message, str) and message else "report_unavailable",
                "contract_found": isinstance(message, str) and "CONTRACT {" in message,
            })
        elif event == "PostModelRequest" and data.get("status") in ("failed", "cancelled"):
            log_event("plugin_codex_model_request_failed", {"event": "model_request_failed", "decision": "audit", "status": data["status"]})
        return 0
    except (ValueError, TypeError, OSError, subprocess.TimeoutExpired) as exc:
        print(f"CC10X Codex hook failed: {exc}", file=sys.stderr)
        return 1  # execution failure is not a successful or skipped check


def role_prompt(role: str, state: str) -> str:
    source = PLUGIN / "agents" / (role + ".md")
    if not re.fullmatch(r"[a-z][a-z0-9-]*", role) or not source.is_file():
        raise ValueError(f"unknown cc10x role: {role}")
    root = Path(state)
    if len(root.parents) < 3:
        raise ValueError("invalid native state root")
    os.environ["CC10X_STATE_ROOT"] = state
    configured_native_state_root(root.parents[2])
    header, body = source.read_text(encoding="utf-8").split("---", 2)[1:]
    skills = re.findall(r"^\s+- cc10x:([a-z0-9-]+)\s*$", header, re.MULTILINE)
    paths = [PLUGIN / "skills" / skill / "SKILL.md" for skill in skills]
    if not all(path.is_file() for path in paths):
        raise ValueError("a role's declared preload skill is missing")
    return (f"Read {PLUGIN / 'codex' / 'HOST.md'} first and apply its host translation.\n"
            f"Native state root: {state}. Original role source: {source}.\n"
            "Read these canonical preload skills (resolve references from their source directories):\n"
            + "\n".join(str(path) for path in paths)
            + "\n\nDo not inherit Claude frontmatter models, tools or effort. Use the parent Codex settings.\n"
            + "Return your role contract through the actual native agent result; no Claude Task/Handback tools.\n\n"
            + body.strip() + "\n")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    events = commands.add_parser("hook")
    events.add_argument("event", choices=sorted(EVENTS))
    ctx = commands.add_parser("context")
    ctx.add_argument("--cwd", default=str(Path.cwd()))
    ctx.add_argument("--session-id", default=os.environ.get("CODEX_THREAD_ID"))
    ctx.add_argument("--init", action="store_true", help="explicitly initialize this session's state directory")
    role = commands.add_parser("role")
    role.add_argument("role", choices=sorted(path.stem for path in (PLUGIN / "agents").glob("*.md")))
    role.add_argument("--state-root", required=True)
    args = parser.parse_args()
    if args.command == "hook":
        return hook(args.event)
    try:
        if args.command == "context":
            value = context(args.cwd, args.session_id)
            if args.init:
                Path(value["state_root"]).mkdir(parents=True, exist_ok=True)
            print(json.dumps(value))
        else:
            print(role_prompt(args.role, args.state_root), end="")
        return 0
    except (OSError, ValueError) as exc:
        print(f"CC10X Codex: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
