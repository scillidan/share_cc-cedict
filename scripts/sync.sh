#!/usr/bin/env bash
set -euo pipefail

ROOT=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
DOWNLOAD="$ROOT/download"
mkdir -p "$DOWNLOAD"
cd "$ROOT"

if (($#)); then
	echo "unknown argument: $1 (sync does not accept a version)" >&2
	exit 2
fi

page="$DOWNLOAD/cc-cedict.html"
curl -fsSL --retry 3 'https://www.mdbg.net/chinese/dictionary?page=cedict' -o "$page"
release_full=$(grep -o 'Latest release: <strong>[^<]*' "$page" | head -n 1 | sed 's/Latest release: <strong>//' || true)
expected_date=$(printf '%s\n' "$release_full" | cut -d' ' -f1)
[[ "$expected_date" =~ ^[0-9]{4}-[0-9]{2}-[0-9]{2}$ ]] || {
	echo "failed to detect the CC-CEDICT release date" >&2
	exit 1
}
version=${expected_date//-/}
[[ "$version" =~ ^[0-9]{8}$ ]] || {
	echo "invalid CC-CEDICT version: $version" >&2; exit 1
}

check_source_date() {
	local file=$1 first_line header_date
	IFS= read -r first_line <"$file" || true
	header_date=$(printf '%s\n' "$first_line" | sed -n 's/^#! date=\([0-9]\{4\}-[0-9]\{2\}-[0-9]\{2\}\).*/\1/p')
	[[ -n "$header_date" && "$header_date" == "$expected_date" ]] || {
		echo "date mismatch in $(basename "$file"): expected $expected_date ($version), got '${first_line:-<empty>}'" >&2
		return 1
	}
}

archive="$DOWNLOAD/cedict_1_0_ts_utf-8_mdbg-$version.zip"
source="$DOWNLOAD/cedict_ts-$version.u8"
archive_tmp="$archive.tmp"
source_tmp="$source.tmp"
api_tmp="$DOWNLOAD/.releases-latest.$$.json"
trap 'rm -f "$archive_tmp" "$source_tmp" "$api_tmp"' EXIT

if [[ -s "$source" ]] && check_source_date "$source"; then
	echo "already downloaded and verified: ${source#"$ROOT/"}" >&2
else
	curl -fL --retry 3 'https://www.mdbg.net/chinese/export/cedict/cedict_1_0_ts_utf-8_mdbg.zip' -o "$archive_tmp"
	unzip -p "$archive_tmp" cedict_ts.u8 >"$source_tmp"
	check_source_date "$source_tmp"
	mv -f "$archive_tmp" "$archive"
	mv -f "$source_tmp" "$source"
fi

version_tmp="$DOWNLOAD/.version.tmp"
printf '%s\n' "$version" >"$version_tmp"
mv -f "$version_tmp" "$DOWNLOAD/.version"

repo=${GITHUB_REPOSITORY:-}
if [[ -z "$repo" ]]; then
	remote=$(git -C "$ROOT" remote get-url origin)
	repo=$(printf '%s\n' "$remote" | sed -E 's#.*github\.com[:/]##; s#\.git$##')
fi
api=(curl -sS -L --retry 3 -H 'Accept: application/vnd.github+json')
if [[ -n "${GH_TOKEN:-}" ]]; then
	api+=(-H "Authorization: Bearer $GH_TOKEN")
fi
if ! http_code=$("${api[@]}" -o "$api_tmp" -w '%{http_code}' "https://api.github.com/repos/$repo/releases/latest"); then
	echo "GitHub Release query failed (network/timeout error)" >&2
	exit 1
fi

new_release=true
if [[ "$http_code" == "404" ]]; then
	echo "No GitHub Release exists yet; a first release is allowed." >&2
elif [[ "$http_code" == "200" ]]; then
	latest=$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1], encoding="utf-8"))["tag_name"])' "$api_tmp" 2>/dev/null || true)
	[[ "$latest" =~ ^[0-9]{8}$ ]] || {
		echo "invalid latest Release tag in GitHub response (HTTP $http_code)" >&2; exit 1
	}
	if ((version > latest)); then
		new_release=true
	else
		new_release=false
	fi
	echo "Upstream $version compared with latest GitHub Release $latest: higher=$new_release" >&2
else
	echo "GitHub Release query failed with HTTP $http_code" >&2
	exit 1
fi

printf '%s\n' "$new_release" >"$DOWNLOAD/.new-release"
if [[ -n "${GITHUB_OUTPUT:-}" ]]; then
	{
		printf 'version=%s\n' "$version"
		printf 'new_release=%s\n' "$new_release"
	} >>"$GITHUB_OUTPUT"
fi
printf '%s\n' "$version"
