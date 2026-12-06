#!/usr/bin/env python3
"""Install cc10x into disposable Codex data and verify real discovery, without a model turn."""
from __future__ import annotations

import json
import os
from pathlib import Path
import queue
import subprocess
import tempfile
import threading

PLUGIN = Path(__file__).resolve().parents[1]
REPO = PLUGIN.parents[1]


def main() -> int:
    with tempfile.TemporaryDirectory(prefix="cc10x-codex-smoke-") as temporary:
        root = Path(temporary)
        working = root / "workspace"
        working.mkdir()
        config = root / "codex-data"
        config.mkdir()
        env = {**os.environ, "CODEX_HOME": str(config)}
        for command in (
            ["codex", "plugin", "marketplace", "add", str(REPO), "--json"],
            ["codex", "plugin", "add", "cc10x@cc10x-branded", "--json"],
        ):
            result = subprocess.run(command, cwd=working, env=env, capture_output=True, text=True, timeout=60)
            if result.returncode:
                raise RuntimeError(f"{command[:4]} failed: {result.stderr} {result.stdout}")
        process = subprocess.Popen(["codex", "app-server", "--stdio"], cwd=working, env=env,
                                   stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                   stderr=subprocess.DEVNULL, text=True, bufsize=1)
        replies = queue.Queue()

        def read_lines():
            for line in process.stdout:
                replies.put(json.loads(line))
            replies.put(None)

        threading.Thread(target=read_lines, daemon=True).start()

        def send(method, params, request_id=None):
            message = {"method": method, "params": params}
            if request_id is not None:
                message["id"] = request_id
            process.stdin.write(json.dumps(message) + "\n")
            process.stdin.flush()

        def receive(request_id):
            while True:
                message = replies.get(timeout=30)
                if message is None:
                    raise RuntimeError("Codex app-server closed before responding")
                if message.get("id") == request_id:
                    if "error" in message:
                        raise RuntimeError(str(message["error"]))
                    return message["result"]

        try:
            send("initialize", {"clientInfo": {"name": "cc10x-native-smoke", "version": "1"},
                                "capabilities": {"experimentalApi": True, "explicitGatewayOauth": True}}, 1)
            receive(1)
            send("initialized", {})
            send("skills/list", {"cwds": [str(working)], "forceReload": True}, 2)
            skills = receive(2)
            send("hooks/list", {"cwds": [str(working)]}, 3)
            hooks = receive(3)
            plugin_id = "cc10x@cc10x-branded"
            selected_skills = [s for row in skills["data"] for s in row["skills"] if s.get("pluginId") == plugin_id]
            selected_hooks = [h for row in hooks["data"] for h in row["hooks"] if h.get("pluginId") == plugin_id]
            expected_skills = {"cc10x:" + p.parent.name for p in (PLUGIN / "skills").glob("*/SKILL.md")}
            expected_hooks = set(json.loads((PLUGIN / "codex" / "hooks.json").read_text())["hooks"])
            errors = [e for response in (skills, hooks) for row in response["data"] for e in row.get("errors", [])]
            if errors or {s["name"] for s in selected_skills} != expected_skills or not all(s["enabled"] for s in selected_skills):
                raise RuntimeError(f"Skill discovery mismatch: {errors}; found {[s['name'] for s in selected_skills]}")
            actual_hooks = {h["eventName"] for h in selected_hooks}
            # RPC returns lowerCamelCase enum names.
            if actual_hooks != {name[0].lower() + name[1:] for name in expected_hooks}:
                raise RuntimeError(f"Hook discovery mismatch: {actual_hooks}")
            if not all(h.get("trustStatus") == "untrusted" for h in selected_hooks):
                raise RuntimeError("Smoke check must not trust hooks")
            print(json.dumps({"skills": sorted(expected_skills), "hooks": sorted(actual_hooks),
                              "trust": "untrusted", "model_turns": 0, "errors": errors}, indent=2))
            return 0
        finally:
            process.terminate()
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()


if __name__ == "__main__":
    raise SystemExit(main())
