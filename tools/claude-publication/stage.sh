#!/usr/bin/env bash
set -euo pipefail
dir=tools/claude-publication
manifest="$dir/request.json"
base=$(jq -er .base "$manifest")
checksum=$(jq -er .editorial_patch_sha256 "$manifest")
[[ "$base" =~ ^[a-f0-9]{40}$ && "$checksum" =~ ^[a-f0-9]{64}$ ]]
test "$GITHUB_REPOSITORY" = YixinYe/lianping-zhou-zhi

tmp=$(mktemp -d "$RUNNER_TEMP/lp-claude-stage.XXXXXXXX")
cat "$dir"/patch/part-[0-9][0-9] | base64 -d > "$tmp/edition.patch.xz"
printf '%s  %s\n' "$checksum" "$tmp/edition.patch.xz" | sha256sum -c -
xz -dc "$tmp/edition.patch.xz" > "$tmp/edition.patch"
python3 - "$tmp/edition.patch" <<'PY'
import subprocess,sys
data=subprocess.check_output(['git','apply','--numstat','-z',sys.argv[1]])
entries=[e for e in data.rstrip(b'\0').split(b'\0') if e]
allowed={'Muse/README.md','Muse/校勘记.md','Muse/md/连平州志译注-合订本.md','Muse/pdf/合订本/README.md'}
for item in entries:
 path=item.split(b'\t',2)[2].decode()
 assert path in allowed or (path.startswith('Muse/md/章节/') and path.endswith('.md')), path
assert len(entries) >= 80, len(entries)
PY
git apply --check --index "$tmp/edition.patch"
git apply --index --whitespace=nowarn "$tmp/edition.patch"
python3 website/build.py --out docs --base https://yixinye.github.io/lianping-zhou-zhi/ --repository https://github.com/YixinYe/lianping-zhou-zhi
git add -- docs
test -z "$(git diff --cached --name-only -- GPT sources docs/plates)"
