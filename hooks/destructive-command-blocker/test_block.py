#!/usr/bin/env python3
"""Test suite for the destructive-command-blocker hook.
Usage: python3 test_block.py
"""

import subprocess
import json
import sys
import os

SCRIPT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "block.py")

PASS = 0
FAIL = 0
TOTAL = 0

GREEN = "\033[0;32m"
RED = "\033[0;31m"
BOLD = "\033[1m"
NC = "\033[0m"


def run_test(name, command, expect_deny):
    global PASS, FAIL, TOTAL
    TOTAL += 1

    input_json = json.dumps({
        "tool_name": "Bash",
        "tool_input": {"command": command},
        "session": {"project_path": "/tmp/test-project"}
    })

    try:
        result = subprocess.run(
            [sys.executable, SCRIPT],
            input=input_json,
            capture_output=True,
            text=True,
            timeout=5
        )
        output = result.stdout.strip()
        if output:
            data = json.loads(output)
            decision = data.get("hookSpecificOutput", {}).get("permissionDecision", "allow")
        else:
            decision = "allow"
    except Exception as e:
        print(f"  {RED}[ERROR]{NC} {name}: {e}")
        FAIL += 1
        return

    passed = (decision == "deny") == expect_deny
    expected = "deny" if expect_deny else "allow"
    color = GREEN if passed else RED
    status = "PASS" if passed else "FAIL"
    print(f"  {color}[{status}]{NC} {BOLD}{name}{NC} -> {decision} (expected {expected})")
    if passed:
        PASS += 1
    else:
        FAIL += 1


print(f"{BOLD}=== Destructive Command Blocker - Test Suite ==={NC}\n")

print(f"{BOLD}--- Commands that should be BLOCKED ---{NC}")

run_test("rm -rf /", "rm -rf /", True)
run_test("rm -rf node_modules", "rm -rf node_modules", True)
run_test("rm -r -f /tmp/build", "rm -r -f /tmp/build", True)
run_test("rm -fr dist", "rm -fr dist", True)
run_test("rm --recursive --force /", "rm --recursive --force /", True)
run_test("DROP TABLE users", "DROP TABLE users;", True)
run_test("drop table (case insensitive)", "drop table my_table;", True)
run_test("TRUNCATE TABLE orders", "TRUNCATE TABLE orders;", True)
run_test("truncate (case insensitive)", "truncate table logs;", True)
run_test("DELETE FROM users", "DELETE FROM users;", True)
run_test("DELETE FROM without WHERE", "DELETE FROM products;", True)
run_test("DROP DATABASE prod", "DROP DATABASE production;", True)
run_test("git push --force", "git push --force origin main", True)
run_test("git push -f", "git push -f origin main", True)
run_test("git push --force-with-lease", "git push --force-with-lease", True)

print()
print(f"{BOLD}--- Commands that should be ALLOWED ---{NC}")

run_test("rm single file", "rm file.txt", False)
run_test("ls -la", "ls -la", False)
run_test("npm install", "npm install", False)
run_test("git status", "git status", False)
run_test("git push (normal)", "git push origin main", False)
run_test("cat README.md", "cat README.md", False)
run_test("mkdir new-dir", "mkdir new-dir", False)
run_test("echo hello", "echo hello", False)
run_test("python app.py", "python app.py", False)
run_test("DELETE FROM with WHERE", "DELETE FROM users WHERE id=1;", False)
run_test("SELECT * FROM users", "SELECT * FROM users;", False)
run_test("INSERT INTO users", "INSERT INTO users VALUES (1);", False)
run_test("UPDATE users SET name='x'", "UPDATE users SET name='x';", False)

print()
print(f"{BOLD}--- Non-Bash tool (should be ALLOWED) ---{NC}")

TOTAL += 1
non_bash_input = json.dumps({
    "tool_name": "Edit",
    "tool_input": {"file_path": "/tmp/test.txt", "content": "hello"},
    "session": {"project_path": "/tmp/test-project"}
})
result = subprocess.run(
    [sys.executable, SCRIPT],
    input=non_bash_input,
    capture_output=True,
    text=True,
    timeout=5
)
output = result.stdout.strip()
decision = "allow"
if output:
    data = json.loads(output)
    decision = data.get("hookSpecificOutput", {}).get("permissionDecision", "allow")
non_bash_pass = decision != "deny"
color = GREEN if non_bash_pass else RED
status = "PASS" if non_bash_pass else "FAIL"
print(f"  {color}[{status}]{NC} {BOLD}Non-Bash tool Edit{NC} -> {decision} (expected allow)")
if non_bash_pass:
    PASS += 1
else:
    FAIL += 1

print()
print(f"{BOLD}=== Results: {PASS}/{TOTAL} passed, {FAIL} failed ==={NC}")

sys.exit(0 if FAIL == 0 else 1)
