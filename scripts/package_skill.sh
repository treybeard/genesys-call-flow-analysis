#!/bin/bash
# Package the call-flow-analysis skill into a self-contained zip archive.
# Usage: bash scripts/package_skill.sh [output_dir]
#
# This bundles SKILL.md + all reference files into a stable zip archive
# that can be copied to any system and installed into ~/.hermes/skills/.
#
# The archive is versioned with a timestamp for reproducibility.

set -e

SKILL_DIR="$(cd "$(dirname "$0")/.." && pwd)"
OUTPUT_DIR="${1:-$SKILL_DIR}"
TIMESTAMP=$(date +%Y%m%d_%H%M%S)
PACKAGE_NAME="skill-call-flow-analysis_${TIMESTAMP}.zip"
PACKAGE_PATH="${OUTPUT_DIR}/${PACKAGE_NAME}"

cd "$SKILL_DIR"

# Collect all files to include (SKILL.md + everything in references/)
FILES=(SKILL.md)
for f in references/*; do
    FILES+=("$f")
done

# Create zip archive
zip -j "$PACKAGE_PATH" "${FILES[@]}"

echo "Package created: $PACKAGE_PATH"
echo "Contents:"
unzip -l "$PACKAGE_PATH" | tail -n +4 | head -n -2
