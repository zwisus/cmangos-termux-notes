#!/usr/bin/env bash
# Apply the shared module autoloader + the combat-spread WorldSession hook,
# then copy modules/mod-combat-spread into an existing core checkout.
set -euo pipefail

if [ "$#" -ne 1 ]; then
    echo "Usage: bash $0 /path/to/Eluna-CMaNGOS-Classic" >&2
    exit 2
fi

NOTES_ROOT="$(cd "$(dirname "$0")/.." && pwd)"
CORE_ROOT="$(cd "$1" 2>/dev/null && pwd)" || { echo "Target directory not found: $1" >&2; exit 2; }
AUTOLOAD="$NOTES_ROOT/patches/eluna-cmangos/modules/0001-autoload-modules.patch"
HOOK="$NOTES_ROOT/patches/eluna-cmangos/mod-combat-spread/0001-outgoing-packet-hook.patch"
MODULE_SRC="$NOTES_ROOT/modules/mod-combat-spread"
MODULE_DST="$CORE_ROOT/modules/mod-combat-spread"

[ -f "$CORE_ROOT/CMakeLists.txt" ] || { echo "Not a core checkout: $CORE_ROOT" >&2; exit 2; }
git -C "$CORE_ROOT" rev-parse --is-inside-work-tree >/dev/null 2>&1 || { echo "Target must be a git checkout: $CORE_ROOT" >&2; exit 2; }
[ -d "$MODULE_SRC" ] || { echo "Missing module source: $MODULE_SRC" >&2; exit 2; }
[ -f "$AUTOLOAD" ] || { echo "Missing shared autoload patch: $AUTOLOAD" >&2; exit 2; }
[ -f "$HOOK" ] || { echo "Missing hook patch: $HOOK" >&2; exit 2; }
if [ -e "$MODULE_DST" ]; then
    echo "Refusing to overwrite existing module directory: $MODULE_DST" >&2
    exit 2
fi

if git -C "$CORE_ROOT" apply --reverse --check "$AUTOLOAD" >/dev/null 2>&1; then
    echo "Shared module autoloader already present"
else
    echo "Checking shared module autoloader"
    git -C "$CORE_ROOT" apply --check "$AUTOLOAD"
    git -C "$CORE_ROOT" apply "$AUTOLOAD"
    echo "Applied shared module autoloader"
fi

if git -C "$CORE_ROOT" apply --reverse --check "$HOOK" >/dev/null 2>&1; then
    echo "Combat-spread WorldSession hook already present"
else
    echo "Checking combat-spread WorldSession hook"
    git -C "$CORE_ROOT" apply --check "$HOOK"
    git -C "$CORE_ROOT" apply "$HOOK"
    echo "Applied combat-spread WorldSession hook"
fi

mkdir -p "$CORE_ROOT/modules"
cp -a "$MODULE_SRC" "$MODULE_DST"
echo "Installed modules/mod-combat-spread into $CORE_ROOT"
echo "Reconfigure with -DBUILD_ELUNA=ON; look for: Module mod-combat-spread: enabled"
echo "cmake --install also copies the module's lua/combat rules into bin/lua_scripts/combat"
