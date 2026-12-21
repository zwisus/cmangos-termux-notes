#!/usr/bin/env bash
# Apply the modular AoE-loot core patches and copy modules/mod-aoe-loot into
# an existing Eluna-CMaNGOS-Classic checkout. Requires git and bash.
set -euo pipefail

if [ "$#" -ne 1 ]; then
    echo "Usage: bash $0 /path/to/Eluna-CMaNGOS-Classic" >&2
    exit 2
fi

NOTES_ROOT="$(cd "$(dirname "$0")/.." && pwd)"
CORE_ROOT="$(cd "$1" 2>/dev/null && pwd)" || { echo "Target directory not found: $1" >&2; exit 2; }
PATCH_DIR="$NOTES_ROOT/patches/eluna-cmangos/modules"
MODULE_SRC="$NOTES_ROOT/modules/mod-aoe-loot"
MODULE_DST="$CORE_ROOT/modules/mod-aoe-loot"

[ -f "$CORE_ROOT/CMakeLists.txt" ] || { echo "Not a core checkout: $CORE_ROOT" >&2; exit 2; }
git -C "$CORE_ROOT" rev-parse --is-inside-work-tree >/dev/null 2>&1 || { echo "Target must be a git checkout: $CORE_ROOT" >&2; exit 2; }
[ -d "$MODULE_SRC" ] || { echo "Missing module source: $MODULE_SRC" >&2; exit 2; }
if [ -e "$MODULE_DST" ]; then
    echo "Refusing to overwrite existing module directory: $MODULE_DST" >&2
    exit 2
fi

shopt -s nullglob
PATCHES=("$PATCH_DIR"/[0-9][0-9][0-9][0-9]-*.patch)
[ "${#PATCHES[@]}" -gt 0 ] || { echo "No core patches found in $PATCH_DIR" >&2; exit 2; }

# Check all patches before changing the checkout. If a patch is already
# present, the check fails and the script does not apply a partial set.
for patch in "${PATCHES[@]}"; do
    echo "Checking $(basename "$patch")"
    git -C "$CORE_ROOT" apply --check "$patch"
done

for patch in "${PATCHES[@]}"; do
    echo "Applying $(basename "$patch")"
    git -C "$CORE_ROOT" apply "$patch"
done

mkdir -p "$CORE_ROOT/modules"
cp -a "$MODULE_SRC" "$MODULE_DST"
echo "Installed modules/mod-aoe-loot into $CORE_ROOT"
echo "Reconfigure CMake, then look for: Module mod-aoe-loot: enabled"
