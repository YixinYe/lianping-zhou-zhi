#!/usr/bin/env bash
set -euo pipefail
repo=YixinYe/lianping-zhou-zhi
dir=tools/claude-publication
request="$dir/request.json"
tag="$(jq -er .tag "$request")"
base="$(jq -er .base "$request")"
[[ "$tag" =~ ^claude-edition-v[0-9]+\.[0-9]+\.[0-9]+$ && "$base" =~ ^[a-f0-9]{40}$ ]]
test "$GITHUB_REPOSITORY" = "$repo"
test "$GITHUB_REF" = "refs/heads/publish/claude-v1.1.0"
assets="$CLAUDE_ASSETS"
(cd "$assets" && sha256sum -c SHA256SUMS)
export GH_PROMPT_DISABLED=1 GIT_TERMINAL_PROMPT=0
g() { git -c credential.helper= -c 'credential.helper=!gh auth git-credential' "$@"; }
remote="https://github.com/$repo.git"
ready="refs/heads/release-ready/claude-$tag"
test "$(g ls-remote "$remote" refs/heads/main | awk '{print $1}')" = "$base"
test -z "$(g ls-remote "$remote" "refs/tags/$tag")"
test -z "$(g ls-remote "$remote" "$ready")"
git add -- Claude/pdf
git -c user.name=YixinYe -c user.email=5714847+YixinYe@users.noreply.github.com commit -m "Build verified Muse edition PDFs for $tag"
commit="$(git rev-parse HEAD)"
g push "$remote" "HEAD:$ready"
test "$(g ls-remote "$remote" "$ready" | awk '{print $1}')" = "$commit"
jq -n --arg tag "$tag" --arg target "$commit" --arg name '《连平州志》Muse 版逐字复核 v1.1.0' --rawfile body "$assets/RELEASE-NOTES.md" \
  '{tag_name:$tag,target_commitish:$target,name:$name,body:$body,draft:true}' > "$RUNNER_TEMP/claude-release.json"
release_id=$(gh api --method POST "repos/$repo/releases" --input "$RUNNER_TEMP/claude-release.json" --jq .id)
[[ "$release_id" =~ ^[0-9]+$ ]]
for file in lianping-zhou-zhi-claude-edition-v1.1.0.pdf lianping-zhou-zhi-claude-markdown-with-images.zip SHA256SUMS; do
  path="$assets/$file"
  sha=$(sha256sum "$path" | awk '{print $1}')
  size=$(stat -c %s "$path")
  case "$file" in *.pdf) mime=application/pdf;; *.zip) mime=application/zip;; *) mime=text/plain;; esac
  curl --fail-with-body -sS --max-time 240 \
    -H "Authorization: Bearer $GH_TOKEN" -H "Content-Type: $mime" \
    -H 'Accept: application/vnd.github+json' -H 'X-GitHub-Api-Version: 2022-11-28' \
    --data-binary "@$path" "https://uploads.github.com/repos/$repo/releases/$release_id/assets?name=$file" |
    jq -e --arg file "$file" '.name==$file and .state=="uploaded"' >/dev/null
  filter=".assets[]|select(.name==\"$file\")|[.digest,.size,.state]|@tsv"
  for attempt in 1 2 3 4 5; do
    actual=$(gh api "repos/$repo/releases/$release_id" --jq "$filter")
    [[ "$actual" == "$(printf 'sha256:%s\t%s\tuploaded' "$sha" "$size")" ]] && break
    sleep 2
  done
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
{
  printf 'Verified release %s from commit %s\n\n' "$tag" "$commit"
  printf 'Ready branch: %s\n\n' "$ready"
  cat "$assets/SHA256SUMS"
} >> "$GITHUB_STEP_SUMMARY"
