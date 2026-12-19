#!/usr/bin/env bash
# Download the three public datasets into data/ and check their SHA-256 checksums.
#
# Usage:
#   scripts/download_data.sh          download what is missing, then check all files
#   scripts/download_data.sh --check  only check the files that are already there
#   scripts/download_data.sh otto     download only the named datasets (otto, retailrocket, criteo)
#
# No login is needed. Kaggle currently serves public datasets through its API
# without credentials (it redirects to a signed Google Cloud Storage URL).
# If Kaggle starts to require a login, see data/README.md for the manual steps;
# for OTTO the script then falls back to a byte-identical Hugging Face copy.
#
# Each file is downloaded to <name>.tmp, checked, and only then moved into place.
# A file that is already present with the right checksum is not downloaded again.

set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
DATA="$ROOT/data"
SUMS="$DATA/checksums.sha256"
CHECK_ONLY=0
WANT=()
for arg in "$@"; do
  case "$arg" in
    --check) CHECK_ONLY=1 ;;
    otto|retailrocket|criteo) WANT+=("$arg") ;;
    *) echo "unknown argument: $arg" >&2; exit 2 ;;
  esac
done
[[ ${#WANT[@]} -eq 0 ]] && WANT=(otto retailrocket criteo)

KAGGLE=https://www.kaggle.com/api/v1/datasets/download

# OTTO train set, one zip file with one member, otto-recsys-train.jsonl (11.3 GB unpacked).
OTTO_URL="$KAGGLE/otto/recsys-dataset/otto-recsys-train.jsonl"
# Same bytes (same size and SHA-256) as the Kaggle file, pinned to a commit.
OTTO_MIRROR="https://huggingface.co/datasets/hazemessam/otto-recsys/resolve/f76af96fbcd24ee3bc18c3d9191a33e3f445376e/train.jsonl"
# RetailRocket events.csv; Kaggle sends it as a zip with one member.
RR_URL="$KAGGLE/retailrocket/ecommerce-dataset/events.csv"
# Criteo attribution dataset, official Criteo account on Hugging Face, pinned to a commit.
CRITEO_URL="https://huggingface.co/datasets/criteo/criteo-attribution-dataset/resolve/904188a63cbad78bee43cd26ff5ee4ac77903986/criteo_attribution_dataset.tsv.gz"

sha256() {
  if command -v sha256sum >/dev/null; then sha256sum "$1" | cut -d' ' -f1
  else shasum -a 256 "$1" | cut -d' ' -f1; fi
}

expected() {  # expected checksum of a path relative to data/
  awk -v p="$1" '$2 == p { print $1 }' "$SUMS"
}

is_ok() {  # true if data/<rel> exists and has the expected checksum
  local rel="$1" want
  want="$(expected "$rel")"
  [[ -n "$want" && -f "$DATA/$rel" && "$(sha256 "$DATA/$rel")" == "$want" ]]
}

fetch() {  # fetch <url> <output file>
  echo "  downloading $1"
  curl -fL --retry 3 --retry-delay 5 -o "$2" "$1"
}

finish() {  # check <tmp file> against the checksum of <rel>, then move it into place
  local tmp="$1" rel="$2" want got
  want="$(expected "$rel")"
  got="$(sha256 "$tmp")"
  if [[ "$got" != "$want" ]]; then
    echo "  checksum mismatch for $rel: got $got, want $want" >&2
    rm -f "$tmp"
    return 1
  fi
  mv "$tmp" "$DATA/$rel"
  echo "  ok $rel"
}

get_otto() {
  local rel=otto/otto-recsys-train.zip tmp="$DATA/otto/otto-recsys-train.zip.tmp"
  is_ok "$rel" && { echo "ok $rel (already present)"; return; }
  echo "OTTO train set (about 2.0 GB download)"
  mkdir -p "$DATA/otto"
  if fetch "$OTTO_URL" "$tmp" && finish "$tmp" "$rel"; then return; fi
  echo "  Kaggle download failed, trying the Hugging Face copy"
  fetch "$OTTO_MIRROR" "$tmp" && finish "$tmp" "$rel"
}

get_retailrocket() {
  local rel=retailrocket/events.csv dir="$DATA/retailrocket"
  is_ok "$rel" && { echo "ok $rel (already present)"; return; }
  echo "RetailRocket events (about 34 MB download)"
  mkdir -p "$dir"
  fetch "$RR_URL" "$dir/events.csv.zip.tmp"
  unzip -p "$dir/events.csv.zip.tmp" events.csv > "$dir/events.csv.tmp"
  rm -f "$dir/events.csv.zip.tmp"
  finish "$dir/events.csv.tmp" "$rel"
}

get_criteo() {
  local rel=criteo/criteo.tsv.gz tmp="$DATA/criteo/criteo.tsv.gz.tmp"
  is_ok "$rel" && { echo "ok $rel (already present)"; return; }
  echo "Criteo attribution dataset (about 653 MB download)"
  mkdir -p "$DATA/criteo"
  fetch "$CRITEO_URL" "$tmp"
  finish "$tmp" "$rel"
}

if [[ "$CHECK_ONLY" == 0 ]]; then
  for d in "${WANT[@]}"; do "get_$d"; done
fi

echo "Checking all files against data/checksums.sha256"
status=0
while read -r want rel; do
  [[ -z "$rel" ]] && continue
  if [[ ! -f "$DATA/$rel" ]]; then echo "MISSING $rel"; status=1
  elif [[ "$(sha256 "$DATA/$rel")" == "$want" ]]; then echo "OK      $rel"
  else echo "BAD     $rel"; status=1; fi
done < "$SUMS"
exit $status
