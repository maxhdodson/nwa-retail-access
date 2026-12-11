#!/bin/sh
# Bundle + minify the 3D app (scripts/3d/src -> docs/3d/app.js).
# Needs esbuild (npm i -g esbuild, or pass ESBUILD=/path/to/esbuild).
set -e
cd "$(dirname "$0")/../.."
${ESBUILD:-esbuild} scripts/3d/src/main.js --bundle --format=esm --minify --target=es2020 \
  --legal-comments=none --loader:.css=text --outfile=docs/3d/app.js
