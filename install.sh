#!/usr/bin/env sh
# Plug-and-play macOS / Linux installer for agentic-tooling (atool)
# Usage:
#   curl -LsSf https://raw.githubusercontent.com/Keith-Poncardas/agentic-tooling/main/install.sh | sh
# Optional version pin:
#   ATOOL_REF=v0.1.0 curl -LsSf https://raw.githubusercontent.com/Keith-Poncardas/agentic-tooling/main/install.sh | sh

set -eu

REPO_BASE="https://github.com/Keith-Poncardas/agentic-tooling.git"
if [ -n "${ATOOL_REF:-}" ]; then
    INSTALL_SOURCE="git+${REPO_BASE}@${ATOOL_REF}"
else
    INSTALL_SOURCE="git+${REPO_BASE}"
fi

LOCAL_BIN="${HOME}/.local/bin"
export PATH="${LOCAL_BIN}:${PATH}"

echo "==> Installing agentic-tooling (atool)..."

if ! command -v uv >/dev/null 2>&1; then
    echo "==> 'uv' not found; installing uv..."
    curl -LsSf https://astral.sh/uv/install.sh | sh
    export PATH="${LOCAL_BIN}:${PATH}"
fi

echo "==> Installing atool from ${INSTALL_SOURCE}"
uv tool install --reinstall --upgrade "${INSTALL_SOURCE}"
uv tool update-shell >/dev/null 2>&1 || true

VERSION_OUT="$("${LOCAL_BIN}/atool" --version)"
echo ""
echo "Successfully installed: ${VERSION_OUT}"

case ":${PATH}:" in
    *":${LOCAL_BIN}:"*) ;;
    *)
        echo "Note: Add '${LOCAL_BIN}' to your current shell if needed:"
        echo "  export PATH=\"${LOCAL_BIN}:\$PATH\""
        ;;
esac

echo "Quick start:"
echo "  atool init my-project --agent antigravity,claude"
echo "  atool init --here --agent antigravity"
