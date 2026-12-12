#!/usr/bin/env bash
# Build a standalone "client" repo from demo-app, shaped like a customer's project:
# its own a11y.config.json at the root, the line-tagging plugin loaded from A11Y_DATA_SRC_PLUGIN.
# Used to test the reusable Action (action.yml) and --repo on a repo that is not this one.
set -euo pipefail
SRC="$(cd "$(dirname "$0")/.." && pwd)"
DEST="${1:?usage: make-client-fixture.sh DEST}"
mkdir -p "$DEST"
tar -C "$SRC/demo-app" --exclude=node_modules --exclude=dist -cf - . | tar -C "$DEST" -xf -
jq '.app_dir="." | .src_dir="src"' "$SRC/a11y.config.json" > "$DEST/a11y.config.json"
mkdir -p "$DEST/.a11y" && cp "$SRC/.a11y/repo_memory.json" "$DEST/.a11y/" 2>/dev/null || true
python3 - "$DEST/vite.config.ts" <<'PY'
import sys
p = sys.argv[1]; s = open(p).read()
s = s.replace("import dataSrc from '../babel-plugin-data-src/index.js'\n", "")
s = s.replace("function a11yDataSrc(): Plugin {\n  return {", "async function a11yDataSrc(): Promise<Plugin> {\n  const { default: dataSrc } = await import(process.env.A11Y_DATA_SRC_PLUGIN!)\n  return {")
s = s.replace("export default defineConfig({\n  plugins: [...(process.env.A11Y_DATA_SRC === '1' ? [a11yDataSrc()] : []), react()],", "export default defineConfig(async () => ({\n  plugins: [...(process.env.A11Y_DATA_SRC === '1' ? [await a11yDataSrc()] : []), react()],")
s = s.rstrip()
assert s.endswith("})"), s[-40:]
s = s + ")\n"
open(p, "w").write(s)
PY
cd "$DEST" && git init -q && git add -A && git -c user.name=fixture -c user.email=fixture@example.invalid commit -qm "client fixture" && echo "client fixture ready in $DEST"
