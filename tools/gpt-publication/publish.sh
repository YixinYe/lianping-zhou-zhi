#!/usr/bin/env bash
set -euo pipefail
repo=YixinYe/lianping-zhou-zhi
tag="$(jq -er .tag tools/gpt-publication/request.json)"
base="$(jq -er .base tools/gpt-publication/request.json)"
[[ "$tag" =~ ^v[0-9]+\.[0-9]+\.[0-9]+$ && "$base" =~ ^[a-f0-9]{40}$ ]]
test "$GITHUB_REPOSITORY" = "$repo"
test "$GITHUB_REF" = "refs/heads/publish/gpt-$tag"
test "$(git rev-parse HEAD)" = "$GITHUB_SHA"
assets="$GPT_BUILD_DIR/lp-release-assets"
(cd "$assets" && sha256sum -c SHA256SUMS)
test -z "$(git diff --name-only -- . ':(exclude)GPT/pdf/章节/**')"
export GH_PROMPT_DISABLED=1 GIT_TERMINAL_PROMPT=0
g() { git -c credential.helper= -c 'credential.helper=!gh auth git-credential' "$@"; }
remote="https://github.com/$repo.git"
test "$(g ls-remote "$remote" refs/heads/main | awk '{print $1}')" = "$base"
g fetch --depth 1 "$remote" refs/heads/main
test "$(git rev-parse FETCH_HEAD)" = "$base"
git reset --soft "$base"
git add -- GPT/pdf/章节
test "$(git diff --cached --name-only -- GPT/pdf/章节 | wc -l)" -eq 80
git -c user.name=YixinYe -c user.email=5714847+YixinYe@users.noreply.github.com commit -m "Build verified GPT edition PDFs for $tag"
commit="$(git rev-parse HEAD)"
test "$(git rev-parse HEAD^)" = "$base"
ready="refs/heads/release-ready/gpt-$tag"
test "$(g ls-remote "$remote" refs/heads/main | awk '{print $1}')" = "$base"
test -z "$(g ls-remote "$remote" "$ready" "refs/tags/$tag")"
g push --atomic "$remote" "HEAD:$ready"
test "$(g ls-remote "$remote" "$ready" | awk '{print $1}')" = "$commit"
gh release create "$tag" --repo "$repo" --target "$commit" --title '《连平州志》GPT 版逐字校订' --notes-file "$assets/RELEASE-NOTES.md" --draft
release_id="$(gh api "repos/$repo/releases?per_page=50" --jq ".[]|select(.tag_name==\"$tag\" and .draft==true)|.id")"
[[ "$release_id" =~ ^[0-9]+$ ]]
for file in lianping-zhou-zhi-annotated.pdf lianping-zhou-zhi-markdown-with-images.zip SHA256SUMS; do
 path="$assets/$file"
 sha=$(sha256sum "$path" | awk '{print $1}')
 size=$(stat -c %s "$path")
 gh release upload "$tag" --repo "$repo" "$path"
 actual=$(gh api "repos/$repo/releases/$release_id" --jq ".assets[]|select(.name==\"$file\")|[.digest,.size,.state]|@tsv")
 test "$actual" = "$(printf 'sha256:%s\t%s\tuploaded' "$sha" "$size")"
done
test "$(g ls-remote "$remote" refs/heads/main | awk '{print $1}')" = "$base"
gh release edit "$tag" --repo "$repo" --draft=false
test "$(g ls-remote "$remote" "refs/tags/$tag" | awk '{print $1}')" = "$commit"
{
 printf 'Verified release %s from commit %s\n\n' "$tag" "$commit"
 printf 'Ready branch: %s\n\n' "$ready"
 cat "$assets/SHA256SUMS"
} >>"$GITHUB_STEP_SUMMARY"
