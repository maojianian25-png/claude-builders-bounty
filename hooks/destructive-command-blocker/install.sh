#!/usr/bin/env bash
# Installer for the destructive-command-blocker Claude Code hook
# Usage: bash install.sh

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
HOOK_DIR="${HOME}/.claude/hooks"
SETTINGS_FILE="${HOME}/.claude/settings.json"
BLOCK_SCRIPT="${HOOK_DIR}/destructive-command-blocker.py"

echo "==> Installing destructive-command-blocker hook..."

# 1. Create hooks directory
mkdir -p "$HOOK_DIR"

# 2. Copy the block script
cp "${SCRIPT_DIR}/block.py" "$BLOCK_SCRIPT"
chmod +x "$BLOCK_SCRIPT"
echo "    Copied block.py -> ${BLOCK_SCRIPT}"

# 3. Determine python3 command
PYTHON_CMD=""
if command -v python3 &>/dev/null; then
  PYTHON_CMD="python3"
elif command -v python &>/dev/null; then
  PYTHON_CMD="python"
else
  echo "    ERROR: Python 3 is required but not found."
  exit 1
fi
echo "    Using Python: ${PYTHON_CMD}"

# 4. Create or update settings.json with the hook configuration
HOOK_ENTRY=$(cat <<ENTRY_EOF
{
  "matcher": "Bash",
  "hooks": [
    {
      "type": "command",
      "command": "${PYTHON_CMD} ${BLOCK_SCRIPT}"
    }
  ]
}
ENTRY_EOF
)

if [ -f "$SETTINGS_FILE" ]; then
  # Use python to merge the hook entry into existing settings
  TEMP_FILE=$(mktemp)
  "${PYTHON_CMD}" -c "
import json, sys
settings_path = '${SETTINGS_FILE}'
temp_path = '${TEMP_FILE}'
hook_entry = json.loads(sys.argv[1])
with open(settings_path, 'r') as f:
    settings = json.load(f)
if 'hooks' not in settings:
    settings['hooks'] = {}
if 'PreToolUse' not in settings['hooks']:
    settings['hooks']['PreToolUse'] = []
settings['hooks']['PreToolUse'].append(hook_entry)
with open(temp_path, 'w') as f:
    json.dump(settings, f, indent=2)
" "$HOOK_ENTRY" 2>/dev/null
  if [ $? -eq 0 ] && [ -f "$TEMP_FILE" ]; then
    mv "$TEMP_FILE" "$SETTINGS_FILE"
    echo "    Updated ${SETTINGS_FILE} with hook configuration"
  else
    rm -f "$TEMP_FILE"
    echo "    WARNING: Could not merge settings. Please manually add the hook config."
    echo "    See README.md for the configuration JSON."
  fi
else
  # Create new settings file
  mkdir -p "$(dirname "$SETTINGS_FILE")"
  cat > "$SETTINGS_FILE" <<SETTINGS_EOF
{
  "hooks": {
    "PreToolUse": [
      {
        "matcher": "Bash",
        "hooks": [
          {
            "type": "command",
            "command": "${PYTHON_CMD} ${BLOCK_SCRIPT}"
          }
        ]
      }
    ]
  }
}
SETTINGS_EOF
  echo "    Created ${SETTINGS_FILE} with hook configuration"
fi

echo ""
echo "==> Installation complete!"
echo "    Hook script: ${BLOCK_SCRIPT}"
echo "    Settings:    ${SETTINGS_FILE}"
echo "    Log file:    ${HOME}/.claude/hooks/blocked.log"
echo ""
echo "    The hook will now block destructive bash commands in Claude Code."
