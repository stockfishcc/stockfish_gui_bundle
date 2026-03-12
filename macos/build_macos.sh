#!/usr/bin/env bash
# ============================================================================
# Stockfish Chess Bundle — macOS installer builder
#
# Creates a .pkg installer and (optionally) a .dmg containing:
#   - Stockfish engine binary  (/usr/local/bin/stockfish)
#   - Cute Chess.app           (/Applications)
#   - En Croissant.app         (/Applications)
#   - SCID vs. PC.app          (/Applications)
#
# Usage:
#   bash build_macos.sh <staging_dir> <output_dir> <version>
# ============================================================================
set -euo pipefail

STAGING_DIR="${1:?Usage: build_macos.sh <staging_dir> <output_dir> <version>}"
OUTPUT_DIR="${2:?}"
VERSION="${3:?}"

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
WORK_DIR="$(mktemp -d)"
PKG_ROOT="${WORK_DIR}/pkg_root"
COMPONENTS_DIR="${WORK_DIR}/components"
PKG_OUTPUT="${OUTPUT_DIR}/StockfishChessBundle-${VERSION}.pkg"
DMG_OUTPUT="${OUTPUT_DIR}/StockfishChessBundle-${VERSION}.dmg"

APP_ID="org.stockfish.chessbundle"

trap 'rm -rf "${WORK_DIR}"' EXIT

log() { echo "[macos] $*"; }

mkdir -p "${OUTPUT_DIR}" "${PKG_ROOT}" "${COMPONENTS_DIR}"

# --------------------------------------------------------------------------
# 1. Stockfish engine -> /usr/local/bin
# --------------------------------------------------------------------------
log "Preparing Stockfish engine..."
STOCKFISH_PKG_ROOT="${PKG_ROOT}/stockfish"
mkdir -p "${STOCKFISH_PKG_ROOT}/usr/local/bin"

SF_BIN=""
for candidate in \
    "${STAGING_DIR}/stockfish/stockfish" \
    "${STAGING_DIR}/stockfish/stockfish-macos-x86-64-avx2" \
    "${STAGING_DIR}/stockfish/stockfish-macos-x86-64" \
    ; do
    if [ -f "$candidate" ]; then
        SF_BIN="$candidate"
        break
    fi
done

if [ -z "$SF_BIN" ]; then
    SF_BIN="$(find "${STAGING_DIR}/stockfish" -type f -perm +111 2>/dev/null | head -1 || true)"
fi

if [ -n "$SF_BIN" ]; then
    cp "$SF_BIN" "${STOCKFISH_PKG_ROOT}/usr/local/bin/stockfish"
    chmod 755 "${STOCKFISH_PKG_ROOT}/usr/local/bin/stockfish"
    log "  Engine binary: $(basename "$SF_BIN")"
else
    log "  WARNING: No Stockfish binary found in staging."
fi

pkgbuild \
    --root "${STOCKFISH_PKG_ROOT}" \
    --identifier "${APP_ID}.engine" \
    --version "${VERSION}" \
    --install-location "/" \
    "${COMPONENTS_DIR}/stockfish.pkg"

# --------------------------------------------------------------------------
# 2. GUI applications -> /Applications
# --------------------------------------------------------------------------
prepare_gui_pkg() {
    local key="$1"
    local display_name="$2"
    local gui_root="${PKG_ROOT}/${key}"
    mkdir -p "${gui_root}/Applications"

    local found=false

    # Look for .app bundles in staging
    while IFS= read -r -d '' app_bundle; do
        cp -R "$app_bundle" "${gui_root}/Applications/"
        found=true
        log "  Found app bundle: $(basename "$app_bundle")"
    done < <(find "${STAGING_DIR}/${key}" -maxdepth 2 -name "*.app" -print0 2>/dev/null || true)

    # If component has a .dmg, try mounting and extracting
    if ! $found; then
        local dmg_file
        dmg_file="$(find "${STAGING_DIR}/${key}" -name "*.dmg" -print -quit 2>/dev/null || true)"
        if [ -n "$dmg_file" ]; then
            local mount_point="${WORK_DIR}/mount_${key}"
            mkdir -p "$mount_point"
            if hdiutil attach "$dmg_file" -mountpoint "$mount_point" -nobrowse -quiet 2>/dev/null; then
                while IFS= read -r -d '' app_bundle; do
                    cp -R "$app_bundle" "${gui_root}/Applications/"
                    found=true
                    log "  Extracted from DMG: $(basename "$app_bundle")"
                done < <(find "$mount_point" -maxdepth 2 -name "*.app" -print0 2>/dev/null || true)
                hdiutil detach "$mount_point" -quiet 2>/dev/null || true
            fi
        fi
    fi

    # If component has a standalone .pkg installer, include it directly
    if ! $found; then
        local pkg_file
        pkg_file="$(find "${STAGING_DIR}/${key}" -name "*.pkg" -print -quit 2>/dev/null || true)"
        if [ -n "$pkg_file" ]; then
            cp "$pkg_file" "${COMPONENTS_DIR}/${key}.pkg"
            log "  Including standalone .pkg: $(basename "$pkg_file")"
            return 0
        fi
    fi

    if ! $found; then
        # Place raw files in an application subdirectory
        if [ -d "${STAGING_DIR}/${key}" ] && [ "$(ls -A "${STAGING_DIR}/${key}" 2>/dev/null)" ]; then
            mkdir -p "${gui_root}/Applications/${display_name}"
            cp -R "${STAGING_DIR}/${key}/"* "${gui_root}/Applications/${display_name}/"
            found=true
            log "  Installed as folder: ${display_name}"
        fi
    fi

    if $found; then
        pkgbuild \
            --root "${gui_root}" \
            --identifier "${APP_ID}.${key}" \
            --version "${VERSION}" \
            --install-location "/" \
            "${COMPONENTS_DIR}/${key}.pkg"
    else
        log "  WARNING: Nothing found for ${display_name}, skipping."
    fi
}

for key_name in \
    "cutechess:Cute Chess" \
    "encroissant:En Croissant" \
    "scidvspc:SCID vs. PC" \
    ; do
    key="${key_name%%:*}"
    name="${key_name#*:}"
    if [ -d "${STAGING_DIR}/${key}" ]; then
        log "Preparing ${name}..."
        prepare_gui_pkg "$key" "$name"
    else
        log "Skipping ${name} (not found in staging)."
    fi
done

# --------------------------------------------------------------------------
# 3. Build combined .pkg installer
# --------------------------------------------------------------------------
log "Building combined .pkg installer..."

COMPONENT_PKGS=()
for pkg in "${COMPONENTS_DIR}"/*.pkg; do
    [ -f "$pkg" ] && COMPONENT_PKGS+=("--package" "$pkg")
done

if [ ${#COMPONENT_PKGS[@]} -eq 0 ]; then
    log "ERROR: No component packages were created."
    exit 1
fi

# Generate Distribution.xml
DIST_XML="${WORK_DIR}/Distribution.xml"
cat > "$DIST_XML" <<XMLEOF
<?xml version="1.0" encoding="utf-8"?>
<installer-gui-script minSpecVersion="2">
    <title>Stockfish Chess Bundle</title>
    <welcome file="welcome.html" />
    <license file="license.txt" />
    <options customize="allow" require-scripts="false" />
    <choices-outline>
        <line choice="engine" />
XMLEOF

for pkg in "${COMPONENTS_DIR}"/*.pkg; do
    [ -f "$pkg" ] || continue
    base="$(basename "$pkg" .pkg)"
    [ "$base" = "stockfish" ] && continue
    echo "        <line choice=\"${base}\" />" >> "$DIST_XML"
done

cat >> "$DIST_XML" <<XMLEOF
    </choices-outline>

    <choice id="engine"
            title="Stockfish Engine"
            description="The strongest open-source chess engine"
            enabled="false"
            selected="true">
        <pkg-ref id="${APP_ID}.engine" />
    </choice>
XMLEOF

for pkg in "${COMPONENTS_DIR}"/*.pkg; do
    [ -f "$pkg" ] || continue
    base="$(basename "$pkg" .pkg)"
    [ "$base" = "stockfish" ] && continue
    title="${base}"
    cat >> "$DIST_XML" <<CHOICEEOF
    <choice id="${base}"
            title="${title}"
            description="Chess GUI: ${title}"
            selected="true">
        <pkg-ref id="${APP_ID}.${base}" />
    </choice>
CHOICEEOF
done

for pkg in "${COMPONENTS_DIR}"/*.pkg; do
    [ -f "$pkg" ] || continue
    base="$(basename "$pkg" .pkg)"
    fname="$(basename "$pkg")"
    cat >> "$DIST_XML" <<REFEOF
    <pkg-ref id="${APP_ID}.${base}" version="${VERSION}" installKBytes="0">${fname}</pkg-ref>
REFEOF
done

echo "</installer-gui-script>" >> "$DIST_XML"

# Create resources
RESOURCES_DIR="${WORK_DIR}/resources"
mkdir -p "$RESOURCES_DIR"

cat > "${RESOURCES_DIR}/welcome.html" <<'HTMLEOF'
<!DOCTYPE html>
<html>
<body style="font-family: -apple-system, Helvetica Neue, sans-serif;">
<h2>Stockfish Chess Bundle</h2>
<p>This installer will set up the <strong>Stockfish chess engine</strong>
and popular chess GUIs on your Mac.</p>
<p>Included applications:</p>
<ul>
<li><strong>Stockfish</strong> — the strongest open-source chess engine</li>
<li><strong>Cute Chess</strong> — lightweight and fast GUI</li>
<li><strong>En Croissant</strong> — modern chess analysis toolkit</li>
<li><strong>SCID vs. PC</strong> — powerful chess database</li>
</ul>
</body>
</html>
HTMLEOF

cp "${SCRIPT_DIR}/../windows/license.txt" "${RESOURCES_DIR}/license.txt" 2>/dev/null || \
    echo "See individual component licenses." > "${RESOURCES_DIR}/license.txt"

productbuild \
    --distribution "$DIST_XML" \
    --resources "$RESOURCES_DIR" \
    --package-path "$COMPONENTS_DIR" \
    "$PKG_OUTPUT"

log "Created: ${PKG_OUTPUT}"

# --------------------------------------------------------------------------
# 4. Optionally create a .dmg as well
# --------------------------------------------------------------------------
if command -v hdiutil &>/dev/null; then
    log "Creating DMG..."
    DMG_STAGING="${WORK_DIR}/dmg_staging"
    mkdir -p "$DMG_STAGING"
    cp "$PKG_OUTPUT" "$DMG_STAGING/"

    hdiutil create \
        -volname "Stockfish Chess Bundle" \
        -srcfolder "$DMG_STAGING" \
        -ov \
        -format UDZO \
        "$DMG_OUTPUT"

    log "Created: ${DMG_OUTPUT}"
fi

log "macOS build complete!"
