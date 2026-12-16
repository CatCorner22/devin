import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from zipfile import ZipFile


ROOT = Path(__file__).resolve().parents[1] / "claude-proactive"


class ProactiveHooks(unittest.TestCase):
    def run_hook(self, event, extra=None, raw=None):
        config = json.loads((ROOT / "hooks" / "hooks.json").read_text())
        command = config["hooks"][event][0]["hooks"][0]["command"]
        result = subprocess.run(
            command,
            shell=True,
            cwd=ROOT.parent,
            env=dict(os.environ, CLAUDE_PLUGIN_ROOT=str(ROOT)),
            input=raw if raw is not None else json.dumps({"hook_event_name": event, **(extra or {})}),
            text=True,
            capture_output=True,
            check=True,
        )
        self.assertEqual(result.stderr, "")
        return json.loads(result.stdout) if result.stdout else None

    def test_session_start_injects_gate(self):
        result = self.run_hook("SessionStart", {"source": "startup"})
        self.assertEqual(result["hookSpecificOutput"], {
            "hookEventName": "SessionStart",
            "additionalContext": (ROOT / "guidance" / "always-on.md").read_text().strip(),
        })

    def test_stop_blocks_handoffs(self):
        for message in (
            "I reviewed the code. You can run the test.",
            "- **You’ll need to** download the attachment.",
            "You'll need to print the file.",
            "Let me know if you want me to finish.",
            "Then please paste the output.",
            "Simply open the report.",
        ):
            with self.subTest(message=message):
                result = self.run_hook("Stop", {"last_assistant_message": message, "stop_hook_active": False})
                self.assertEqual(result["decision"], "block")
                self.assertIn("never bypass a control", result["reason"])

    def test_stop_allows_legitimate_endings(self):
        for message in (
            "I ran the test and attached the result.",
            "Teaching: Run the script.\nYou can run the examples afterward.",
            "Approval required: Please open the authorization dialog.",
            "Blocked: You’ll need to upload the source only you can access.",
            "Optional: You can run it again later.",
            "Examples:\n```text\nYou can run the tests.\n```",
            '> You can run the tests.\n“You can run it” was the text I found.',
        ):
            with self.subTest(message=message):
                self.assertIsNone(self.run_hook("Stop", {"last_assistant_message": message}))

    def test_stop_ignores_list_code_fences_then_resumes_scanning(self):
        for opening, closing in (("- ```bash", "  ```"), ("1. ~~~text", "   ~~~"), ("  ```", "  ```")):
            with self.subTest(opening=opening):
                message = f"{opening}\n- {closing.strip()}\nYou can run this example.\n{closing}"
                self.assertIsNone(self.run_hook("Stop", {"last_assistant_message": message}))
                message += "\n\nYou’ll need to run the actual test."
                result = self.run_hook("Stop", {"last_assistant_message": message})
                self.assertEqual(result["decision"], "block")

    def test_stop_scans_after_inline_triple_backtick_span(self):
        message = "- ```npm test``` runs tests.\n\nYou can run the tests yourself."
        result = self.run_hook("Stop", {"last_assistant_message": message})
        self.assertEqual(result["decision"], "block")

    def test_stop_does_not_loop_or_read_missing_message(self):
        self.assertIsNone(self.run_hook("Stop", {"stop_hook_active": True, "last_assistant_message": "You can run it."}))
        self.assertIsNone(self.run_hook("Stop"))
        self.assertIsNone(self.run_hook("Stop", raw="{broken"))


class ProactiveArchives(unittest.TestCase):
    def test_bundles_match_the_skill_sources(self):
        for name in ("proactive-agency", "verify-deliverables"):
            with self.subTest(name=name), ZipFile(ROOT / "dist" / f"{name}.zip") as archive:
                member = f"{name}/SKILL.md"
                self.assertEqual(archive.namelist(), [member])
                self.assertIsNone(archive.testzip())
                self.assertEqual(archive.read(member), (ROOT / "skills" / member).read_bytes().replace(b"\r\n", b"\n"))

    def test_check_and_build_with_crlf_skill_sources(self):
        with tempfile.TemporaryDirectory() as tmp:
            checkout = Path(tmp) / "claude-proactive"
            for folder in ("dist", "scripts", "skills"):
                shutil.copytree(ROOT / folder, checkout / folder)
            for skill in (checkout / "skills").glob("*/SKILL.md"):
                source = skill.read_bytes().replace(b"\r\n", b"\n")
                skill.write_bytes(source.replace(b"\n", b"\r\n"))

            command = [sys.executable, str(checkout / "scripts" / "package.py")]
            for args in (["--check"], []):
                result = subprocess.run(command + args, capture_output=True, text=True)
                self.assertEqual(result.returncode, 0, result.stderr)

            for expected in (ROOT / "dist").glob("*.zip"):
                self.assertEqual((checkout / "dist" / expected.name).read_bytes(), expected.read_bytes())


class ProactiveSettings(unittest.TestCase):
    def test_routine_commands_do_not_require_bypass_mode(self):
        permissions = json.loads((ROOT / "guidance" / "settings.example.json").read_text())["permissions"]
        self.assertEqual(permissions["defaultMode"], "acceptEdits")
        allow, ask, deny = (set(permissions[key]) for key in ("allow", "ask", "deny"))
        self.assertFalse(allow & (ask | deny))
        self.assertTrue({"WebFetch", "WebSearch", "Bash(npm test)", "Bash(pnpm run build)", "Bash(yarn run dev)"} <= allow)
        self.assertTrue({"Bash(git push *)", "Bash(vercel --prod *)"} <= ask)
        self.assertTrue({"Bash(rm -rf *)", "Bash(git push --force *)", "Bash(sudo *)"} <= deny)
