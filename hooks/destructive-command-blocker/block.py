#!/usr/bin/env python3
"""Claude Code PreToolUse Hook: Block destructive bash commands.

Intercepts dangerous commands before execution and logs blocked attempts.

Input:  JSON on stdin with tool_name and tool_input fields
Output: JSON decision on stdout (deny) or exit 0 (allow)
"""

import json
import sys
import os
import re
from datetime import datetime, timezone

# --- Configuration ---
LOG_FILE = os.path.expanduser("~/.claude/hooks/blocked.log")

# --- Destructive patterns ---
# Each entry: (compiled_regex, human_readable_reason)
DESTRUCTIVE_PATTERNS = [
    # File system destruction
    (re.compile(r'\brm\s+-rf\b'), "Destructive file removal: rm -rf"),
    (re.compile(r'\brm\s+-r\s+-f\b'), "Destructive file removal: rm -r -f"),
    (re.compile(r'\brm\s+-fr\b'), "Destructive file removal: rm -fr"),
    (re.compile(r'\brm\s+--recursive\s+--force\b'), "Destructive file removal: rm --recursive --force"),
    # Git force push
    (re.compile(r'\bgit\s+push\s+(-f|--force)\b'), "Destructive git operation: git push --force"),
    (re.compile(r'\bgit\s+push\s+--force-with-lease\b'), "Destructive git operation: git push --force-with-lease"),
    # SQL destructive operations (case-insensitive)
    (re.compile(r'\bDROP\s+TABLE\b', re.IGNORECASE), "Destructive SQL operation: DROP TABLE"),
    (re.compile(r'\bDROP\s+DATABASE\b', re.IGNORECASE), "Destructive SQL operation: DROP DATABASE"),
    (re.compile(r'\bDROP\s+SCHEMA\b', re.IGNORECASE), "Destructive SQL operation: DROP SCHEMA"),
    (re.compile(r'\bTRUNCATE\b', re.IGNORECASE), "Destructive SQL operation: TRUNCATE"),
    # DELETE FROM without WHERE clause
    (re.compile(r'\bDELETE\s+FROM\b', re.IGNORECASE), None),  # handled specially below
]

# Pattern for DELETE FROM with WHERE (safe)
DELETE_FROM_WITH_WHERE = re.compile(r'\bDELETE\s+FROM\b.*\bWHERE\b', re.IGNORECASE | re.DOTALL)


def main():
    # Read hook input from stdin
    try:
        input_data = json.load(sys.stdin)
    except (json.JSONDecodeError, EOFError):
        sys.exit(0)

    # Extract tool name and command
    tool_name = input_data.get("tool_name", "")
    tool_input = input_data.get("tool_input", {})
    command = tool_input.get("command", "")

    # Only act on Bash tool calls
    if tool_name != "Bash" or not command:
        sys.exit(0)

    # Check against destructive patterns
    blocked_reason = None

    for pattern, reason in DESTRUCTIVE_PATTERNS:
        if pattern.search(command):
            if reason is not None:
                blocked_reason = reason
                break
            else:
                # Special case: DELETE FROM - check if WHERE is present
                if not DELETE_FROM_WITH_WHERE.search(command):
                    blocked_reason = "Destructive SQL operation: DELETE FROM without WHERE clause"
                break

    # If no match, allow the command through
    if blocked_reason is None:
        sys.exit(0)

    # Log the blocked attempt
    timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    session = input_data.get("session", {})
    project_path = session.get("project_path", "unknown")

    log_dir = os.path.dirname(LOG_FILE)
    if log_dir:
        os.makedirs(log_dir, exist_ok=True)

    with open(LOG_FILE, "a", encoding="utf-8") as f:
        f.write(f"[{timestamp}] BLOCKED | project: {project_path} | "
                f"command: {command} | reason: {blocked_reason}\n")

    # Return deny decision as JSON
    output = {
        "hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": "deny",
            "permissionDecisionReason": (
                f"Destructive command blocked by hook: {blocked_reason}. "
                "This command could cause irreversible damage. "
                "If this was intentional, please use the Claude Code UI to override."
            )
        }
    }
    json.dump(output, sys.stdout, indent=2)
    sys.stdout.write("\n")


if __name__ == "__main__":
    main()
