#!/bin/bash
# Build the Elastic Beanstalk upload: build_bundle.sh [output.zip]
# Only the listed items are packed, so .env and local databases stay out.
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd)
output=${1:-$root/infra/build/api.zip}
mkdir -p "$(dirname "$output")"
rm -f "$output"
cd "${BACKEND_DIR:-$root/backend}"
zip -qrX "$output" app requirements.txt Procfile .platform \
  -x '*__pycache__*' '*.env*' '*.db' '*.DS_Store'
echo "$output"
