#!/usr/bin/env bash
set -euo pipefail
root="$(pwd)"
test "${GITHUB_REPOSITORY:-}" = YixinYe/lianping-zhou-zhi
test -n "${RUNNER_TEMP:-}"
assets="$RUNNER_TEMP/lp-claude-assets"
mkdir -p "$assets"
export CLAUDE_ASSETS="$assets"
printf 'CLAUDE_ASSETS=%s\n' "$assets" >> "$GITHUB_ENV"
#=%s\n' "$assets" >> "$GITHUB_ENV"
cp tools/claude-publication/v1.1.0-notes.md "$assets/RELEASE-NOTES.md"
python3 tools/claude-publication/build_pdfs.py "$assets"
python3 - <<'PY'
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
root = Path('Muse/md')
with ZipFile(Path(__import__('os').environ['CLAUDE_ASSETS']) / 'lianping-zhou-zhi-claude-markdown-with-images.zip', 'w', ZIP_DEFLATED, compresslevel=5) as z:
    for f in sorted(root.rglob('*')):
        if f.is_file():
            z.write(f, f.relative_to(root).as_posix())
PY
(cd "$assets" && sha256sum lianping-zhou-zhi-claude-edition-v1.1.0.pdf lianping-zhou-zhi-claude-markdown-with-images.zip > SHA256SUMS && sha256sum -c SHA256SUMS)
ls -la "$assets" Claude/pdf/章节
