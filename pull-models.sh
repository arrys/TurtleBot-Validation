#!/usr/bin/env bash
set -euo pipefail

repo_dir=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
models_repo="$repo_dir/navigation-case-study"
source_url=git@github.com:UoY-RoboStar/navigation-case-study.git

if [[ ! -e "$models_repo" ]]; then
    git clone --branch main --single-branch --depth 1 --sparse -- "$source_url" "$models_repo"
fi

if [[ ! -d "$models_repo/.git" || $(git -C "$models_repo" remote get-url origin) != "$source_url" ]]; then
    printf 'Expected a checkout of %s at %s\n' "$source_url" "$models_repo" >&2
    exit 1
fi

git -C "$models_repo" sparse-checkout set --no-cone '/Concept/RoboChart/'
git -C "$models_repo" pull --ff-only origin main
