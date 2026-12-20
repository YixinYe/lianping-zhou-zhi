#!/usr/bin/env bash
set -euo pipefail
repo=YixinYe/lianping-zhou-zhi
dir=tools/gpt-publication
request="$dir/request.json"
tag="$(jq -er .tag "$request")"
base="$(jq -er .base "$request")"
[[ "$tag" =~ ^v[0-9]+\.[0-9]+\.[0-9]+$ && "$base" =~ ^[a-f0-9]{40}$ ]]
test "$GITHUB_REPOSITORY" = "$repo"
test "$GITHUB_REF" = "refs/heads/publish/gpt-$tag"
test "$(git rev-parse HEAD)" = "$GITHUB_SHA"
assets="$GPT_BUILD_DIR/lp-release-assets"
(cd "$assets" && sha256sum -c SHA256SUMS)
export GH_PROMPT_DISABLED=1 GIT_TERMINAL_PROMPT=0
g() { git -c credential.helper= -c 'credential.helper=!gh auth git-credential' "$@"; }
authored_commit() {
 git -c user.name=YixinYe -c user.email=5714847+YixinYe@users.noreply.github.com commit "$@"
}
remote="https://github.com/$repo.git"
ready="refs/heads/release-ready/gpt-$tag"
test "$(g ls-remote "$remote" refs/heads/main | awk '{print $1}')" = "$base"
test -z "$(g ls-remote "$remote" "refs/tags/$tag")"
release_id=$(jq -r '.resume_draft.id // empty' "$request")
if [[ -n "$release_id" ]]; then
 [[ "$release_id" =~ ^[0-9]+$ ]]
 commit=$(jq -er .resume_draft.target "$request")
 [[ "$commit" =~ ^[a-f0-9]{40}$ ]]
 test "$(g ls-remote "$remote" "$ready" | awk '{print $1}')" = "$commit"
 gh api "repos/$repo/releases/$release_id" |
  jq -e --arg tag "$tag" --arg commit "$commit" '.draft==true and .tag_name==$tag and .target_commitish==$commit' >/dev/null
 cp "$dir/publish.sh" "$GPT_BUILD_DIR/maintained-publish.sh"
 jq 'del(.resume_draft)' "$request" > "$GPT_BUILD_DIR/maintained-request.json"
else
 test -z "$(g ls-remote "$remote" "$ready")"
 test -z "$(git diff --name-only -- . ':(exclude)GPT/pdf/章节/**')"
 g fetch --depth 1 "$remote" refs/heads/main
 test "$(git rev-parse FETCH_HEAD)" = "$base"
 git reset --soft "$base"
 git add -- GPT/pdf/章节
 test "$(git diff --cached --name-only -- GPT/pdf/章节 | wc -l)" -eq 80
 authored_commit -m "Build verified GPT edition PDFs for $tag"
 commit="$(git rev-parse HEAD)"
 test "$(git rev-parse HEAD^)" = "$base"
 g push "$remote" "HEAD:$ready"
 test "$(g ls-remote "$remote" "$ready" | awk '{print $1}')" = "$commit"
 jq -n --arg tag "$tag" --arg target "$commit" --arg name '《连平州志》GPT 版逐字校订' --rawfile body "$assets/RELEASE-NOTES.md" \
   '{tag_name:$tag,target_commitish:$target,name:$name,body:$body,draft:true}' > "$GPT_BUILD_DIR/new-release.json"
 release_id=$(gh api --method POST "repos/$repo/releases" --input "$GPT_BUILD_DIR/new-release.json" --jq .id)
 [[ "$release_id" =~ ^[0-9]+$ ]]
fi
for file in lianping-zhou-zhi-annotated.pdf lianping-zhou-zhi-markdown-with-images.zip SHA256SUMS; do
 path="$assets/$file"
 sha=$(sha256sum "$path" | awk '{print $1}')
 size=$(stat -c %s "$path")
 filter=".assets[]|select(.name==\"$file\")|[.digest,.size,.state]|@tsv"
 actual=$(gh api "repos/$repo/releases/$release_id" --jq "$filter")
 if [[ -z "$actual" ]]; then
  case "$file" in *.pdf) mime=application/pdf;; *.zip) mime=application/zip;; *) mime=text/plain;; esac
  curl --fail-with-body -sS --max-time 240 \
   -H "Authorization: Bearer $GH_TOKEN" -H "Content-Type: $mime" \
   -H 'Accept: application/vnd.github+json' -H 'X-GitHub-Api-Version: 2022-11-28' \
   --data-binary "@$path" "https://uploads.github.com/repos/$repo/releases/$release_id/assets?name=$file" |
   jq -e --arg file "$file" '.name==$file and .state=="uploaded"' >/dev/null
  for attempt in 1 2 3 4 5; do
   actual=$(gh api "repos/$repo/releases/$release_id" --jq "$filter")
   [[ "$actual" == "$(printf 'sha256:%s\t%s\tuploaded' "$sha" "$size")" ]] && break
   sleep 2
  done
 fi
 test "$actual" = "$(printf 'sha256:%s\t%s\tuploaded' "$sha" "$size")"
 printf 'Verified %s, %s bytes, SHA-256 %s\n' "$file" "$size" "$sha"
done
test "$(g ls-remote "$remote" refs/heads/main | awk '{print $1}')" = "$base"
gh api --method PATCH "repos/$repo/releases/$release_id" -F draft=false --jq .html_url
for attempt in 1 2 3 4 5; do
 test "$(g ls-remote "$remote" "refs/tags/$tag" | awk '{print $1}')" = "$commit" && break
 sleep 2
done
test "$(g ls-remote "$remote" "refs/tags/$tag" | awk '{print $1}')" = "$commit"
if [[ -f "$GPT_BUILD_DIR/maintained-publish.sh" ]]; then
 # Keep the Release tag on its verified edition commit. Advance only the ready
 # branch with the durable publisher fix, without changing that edition's text.
 g fetch --depth 2 "$remote" "$ready"
 test "$(git rev-parse FETCH_HEAD)" = "$commit"
 git reset --hard FETCH_HEAD
 cp "$GPT_BUILD_DIR/maintained-publish.sh" "$dir/publish.sh"
 cp "$GPT_BUILD_DIR/maintained-request.json" "$request"
 git add -- "$dir/publish.sh" "$request"
 authored_commit -m 'Persist resumable GitHub Release uploads'
 g push "$remote" "HEAD:$ready"
fi
{
 printf 'Verified release %s from commit %s\n\n' "$tag" "$commit"
 printf 'Ready branch: %s (%s)\n\n' "$ready" "$(git rev-parse HEAD)"
 cat "$assets/SHA256SUMS"
} >>"$GITHUB_STEP_SUMMARY"
