#!/usr/bin/env bash
set -euo pipefail

KERNEL_REPO="$(cd "$(dirname "$0")/../.." && pwd)"
WORKSPACE="${ARROW_WORKSPACE:-$KERNEL_REPO/../ArrowOS-13.1-Beryllium}"
JOBS="${REPO_JOBS:-4}"

command -v repo >/dev/null 2>&1 || { echo "Install Google's repo launcher first." >&2; exit 1; }
mkdir -p "$WORKSPACE"
cd "$WORKSPACE"
if [[ -e .repo ]]; then
    echo "ERROR: $WORKSPACE already has a .repo directory; refusing to reinitialize it." >&2
    exit 2
fi

repo init -u https://github.com/ArrowOS/android_manifest.git -b arrow-13.1
mkdir -p .repo/local_manifests
cp "$KERNEL_REPO/local_manifests/arrow-6.18.xml" .repo/local_manifests/arrow-6.18.xml
repo sync -c --no-clone-bundle --no-tags -j"$JOBS"

ANDROID_BUILD_TOP="$WORKSPACE" "$WORKSPACE/kernel/xiaomi/sdm845/scripts/arrowos/prepare-beryllium.sh"
echo "ArrowOS source sync and device overlay complete. Build kernel/ROM with scripts/arrowos/build-rom.sh."
