#!/usr/bin/env bash
set -euo pipefail
root="$(pwd)"
test "${GITHUB_REPOSITORY:-}" = YixinYe/lianping-zhou-zhi
test -n "${RUNNER_TEMP:-}"
work=$(mktemp -d "$RUNNER_TEMP/lp-gpt.XXXXXXXX")
printf 'GPT_BUILD_DIR=%s\n' "$work" >>"$GITHUB_ENV"
ln -s "$root" "$work/lp-final-release"
mkdir -p "$work"/{lp-final-work/pdf/approved,lp-release-assets}
cp tools/gpt-publication/v1.1.0-notes.md "$work/lp-release-assets/RELEASE-NOTES.md"
cp tools/gpt-publication/{rebuild.py,figure_notes.py,optimize.py} "$work/lp-final-work/pdf/"
cp tools/gpt-publication/verify.py "$work/"
cd "$work"
stage=lp-final-work/pdf
curl -fLSs --retry 3 --max-time 180 'https://github.com/YixinYe/lianping-zhou-zhi/releases/download/v1.0.0/lianping-zhou-zhi-annotated.pdf' -o "$stage/old-bound.pdf"
printf '%s  %s\n' 5cde46778d5dc9fc4ef1f56bd4d7fdb82c6e68ba69340b5ca5379dd22de68613 "$stage/old-bound.pdf" | sha256sum -c -
python - <<'PY'
from pathlib import Path
from zipfile import ZipFile,ZIP_DEFLATED
import shutil
root=Path('lp-final-release/GPT/md')
files=list((root/'章节').glob('*/*.md'))
assert len(files)==80 and {int(p.name[:2]) for p in files}==set(range(1,81))
for p in files:
 if int(p.name[:2]) not in (31,37,44):
  shutil.copyfile(p,Path('lp-final-work/pdf/approved')/p.name)
with ZipFile('lp-release-assets/lianping-zhou-zhi-markdown-with-images.zip','w',ZIP_DEFLATED,compresslevel=5) as z:
 for f in sorted(root.rglob('*')):
  if f.is_file(): z.write(f,f.relative_to(root).as_posix())
PY
python "$stage/rebuild.py" chapters --repo lp-final-release --edits "$stage/approved" --out "$stage/final-linear"
python "$stage/rebuild.py" bound --repo lp-final-release --original "$stage/old-bound.pdf" --patch "$stage/final-linear" --out "$stage/bound-linear.pdf"
python "$stage/figure_notes.py"
python "$stage/optimize.py" lp-release-assets/lianping-zhou-zhi-annotated.pdf "$stage/optimized.pdf"
mv "$stage/optimized.pdf" lp-release-assets/lianping-zhou-zhi-annotated.pdf
cp -a "$stage/final-linear/." "$root/GPT/pdf/章节/"
cp -a "$stage/figure-chapters/." "$root/GPT/pdf/章节/"
(cd lp-release-assets && sha256sum lianping-zhou-zhi-annotated.pdf lianping-zhou-zhi-markdown-with-images.zip > SHA256SUMS && sha256sum -c SHA256SUMS)
python verify.py
