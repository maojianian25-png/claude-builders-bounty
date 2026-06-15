# Destructive Command Blocker Hook for Claude Code

A `PreToolUse` hook that intercepts and blocks dangerous bash commands before Claude Code executes them.

## What It Blocks

| Pattern | Examples |
|---------|----------|
| `rm -rf` | `rm -rf /`, `rm -rf node_modules` |
| `DROP TABLE` | `DROP TABLE users;` |
| `DROP DATABASE` | `DROP DATABASE production;` |
| `TRUNCATE` | `TRUNCATE TABLE orders;` |
| `DELETE FROM` (no WHERE) | `DELETE FROM users;` |
| `git push --force` | `git push --force origin main` |

## Installation

```bash
python3 hooks/destructive-command-blocker/install.sh
```

That's it. The installer copies the hook script to `~/.claude/hooks/` and configures it in `~/.claude/settings.json`.

## How It Works

1. Claude Code fires a `PreToolUse` event before executing any Bash command
2. The hook receives the command via JSON on stdin
3. The command is checked against destructive patterns using regex
4. If matched: the command is blocked, a denial reason is sent to Claude, and the attempt is logged
5. If not matched: the hook exits silently and the command proceeds normally

## Log File

Every blocked attempt is logged to `~/.claude/hooks/blocked.log` with:

- **Timestamp** (ISO 8601 UTC)
- **Project path**
- **Attempted command**
- **Matched pattern/reason**

Example log entry:
```
[2026-06-15T10:30:00Z] BLOCKED | project: /home/user/myproject | command: rm -rf node_modules | reason: Destructive file removal: rm -rf
```

## Manual Configuration

If you prefer to set up manually, add this to `~/.claude/settings.json`:

```json
{
  "hooks": {
    "PreToolUse": [
      {
        "matcher": "Bash",
        "hooks": [
          {
            "type": "command",
            "command": "python3 ~/.claude/hooks/destructive-command-blocker.py"
          }
        ]
      }
    ]
  }
}
```

Then copy `block.py` to `~/.claude/hooks/destructive-command-blocker.py` and make it executable.

## Requirements

- Python 3.6+ (no external dependencies)

## Testing

Run the test script to verify the hook works correctly:

```bash
python3 hooks/destructive-command-blocker/test_block.py
```

## Uninstall

Remove the hook entry from `~/.claude/settings.json` and delete the script:

```bash
rm ~/.claude/hooks/destructive-command-blocker.py
```
