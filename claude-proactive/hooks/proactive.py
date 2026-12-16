import json
from pathlib import Path
import re
import sys


POLICY = Path(__file__).resolve().parents[1] / "guidance" / "always-on.md"
START = r"(?:^|(?<=[.!?;])\s+)\s*(?:(?:then|next|now)\s+)?"
ACTION = r"(?:run|execute|download|install|fetch|open|click|paste|print|upload|copy|check|verify|look up)"
HANDOFF = re.compile(
    START
    + r"(?:"
    + rf"(?:you(?: (?:can|could|should|must|may want to|need to|will need to)|['’]ll need to)|please|just|simply)\s+{ACTION}\b"
    + r"|let me know if you (?:want|would like) me to\b"
    + r"|once you(?:['’]ve| have) (?:done|run|downloaded|pasted|checked)\b"
    + r"|i (?:could|can) .{1,100}\bbut i['’]ll let you decide\b"
    + r")",
    re.IGNORECASE,
)
FENCE = re.compile(r"^\s*(`{3,}|~{3,})")
LIST_MARK = re.compile(r"^\s*(?:(?:[-*+]|\d+[.)])\s+)+")
HEADING_MARK = re.compile(r"^\s*#{1,6}\s+")
INLINE = re.compile(r"(`+).*?\1|“[^”]*”|\"[^\"\n]*\"")
EXPECTED_HANDOFF = re.compile(r"^(?:optional(?:\s+for you)?|approval required|blocked|tried)\s*:", re.IGNORECASE)


def prose_lines(message):
    fence = None
    for line in message.splitlines():
        fence_line = line if fence else LIST_MARK.sub("", line)
        marker = FENCE.match(fence_line)
        if marker:
            chars = marker.group(1)
            remainder = fence_line[marker.end():]
            if fence is None and (chars[0] == "~" or "`" not in remainder):
                fence = chars
                continue
            if fence and chars[0] == fence[0] and len(chars) >= len(fence) and not remainder.strip():
                fence = None
                continue
        if fence or line.lstrip().startswith(">"):
            continue
        line = HEADING_MARK.sub("", LIST_MARK.sub("", line)).replace("**", "").strip()
        if line:
            yield line


def decision(payload):
    event = payload.get("hook_event_name")
    if event == "SessionStart":
        return {"hookSpecificOutput": {
            "hookEventName": "SessionStart",
            "additionalContext": POLICY.read_text(encoding="utf-8").strip(),
        }}
    if event != "Stop" or payload.get("stop_hook_active") is True:
        return None
    message = payload.get("last_assistant_message")
    if not isinstance(message, str):
        return None
    lines = list(prose_lines(message))
    if lines and lines[0].lower().startswith("teaching:"):
        return None
    for line in lines:
        if not EXPECTED_HANDOFF.match(line) and HANDOFF.search(INLINE.sub(" ", line)):
            return {
                "decision": "block",
                "reason": (
                    "The reply hands a possible next step to the user. "
                    "If reversible and authorized, use the available tools to do and verify it. "
                    "If it really requires approval, owner-only access or an unavailable input, "
                    "state the blocker and permitted alternatives tried; never bypass a control. "
                    "Use Teaching: only for an explicitly requested tutorial."
                ),
            }
    return None


def main():
    try:
        payload = json.load(sys.stdin)
    except (ValueError, UnicodeError):
        return
    if isinstance(payload, dict):
        result = decision(payload)
        if result is not None:
            print(json.dumps(result))


if __name__ == "__main__":
    main()
