#!/usr/bin/env bash
set -euo pipefail

# Initialize the upstream ArrowOS Android 13.1 source tree.
# Run this from a dedicated empty ROM workspace, NOT inside the kernel source tree.
: "${ARROW_WORKSPACE:=$PWD/arrowos-13.1}"
mkdir -p "$ARROW_WORKSPACE"
cd "$ARROW_WORKSPACE"

if [ -e .repo ]; then
  echo "ERROR: $ARROW_WORKSPACE already contains .repo; refusing to overwrite it." >&2
  exit 2
fi

repo init -u https://github.com/ArrowOS/android_manifest.git -b arrow-13.1
cat <<'EOF'
ArrowOS 13.1 manifest initialized.
Next: add only verified Beryllium device/common/vendor local manifests,
pin all revisions, then run repo sync. Do not guess repository URLs or branches.
EOF
