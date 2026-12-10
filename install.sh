#!/usr/bin/env bash

usage() {
    cat <<'EOF'
Usage: install.sh [--harness opencode|claude|codex|agents|custom] [--target DIR] [--dry-run] [--copy|--link] [--force] [--without-superpowers] [-h|--help]

Install the skills from the skills/ directory next to this script into a target directory.

  --harness NAME   opencode|claude|codex|agents|custom (default: agents)
                   opencode, agents -> $HOME/.agents/skills
                   claude           -> $HOME/.claude/skills
                   codex            -> $HOME/.codex/skills
                   custom           -> requires --target
  --target DIR     target directory (overrides --harness default)
  --dry-run        print WOULD COPY/LINK lines, create nothing
  --copy           copy skills with cp -R (default)
  --link           symlink skills instead of copying
  --force          back up existing skills to .backup-<timestamp>/ and reinstall
  --without-superpowers
                   skip names listed in superpowers-skills.txt
  -h, --help       show this help and exit
EOF
}

die() {
    printf 'install.sh: error: %s\n' "$*" >&2
    exit 1
}

harness=""
target=""
mode=""
dry_run=0
force=0
without_superpowers=0

while [ "$#" -gt 0 ]; do
    case "$1" in
        -h|--help)
            usage
            exit 0
            ;;
        --harness)
            [ "$#" -ge 2 ] || die "--harness requires an argument"
            [ -n "$2" ] || die "--harness requires a non-empty argument"
            harness="$2"
            shift 2
            ;;
        --target)
            [ "$#" -ge 2 ] || die "--target requires an argument"
            [ -n "$2" ] || die "--target requires a non-empty argument"
            target="$2"
            shift 2
            ;;
        --dry-run)
            dry_run=1
            shift
            ;;
        --copy)
            [ -z "$mode" ] || [ "$mode" = "copy" ] || die "--copy and --link are mutually exclusive"
            mode="copy"
            shift
            ;;
        --link)
            [ -z "$mode" ] || [ "$mode" = "link" ] || die "--copy and --link are mutually exclusive"
            mode="link"
            shift
            ;;
        --force)
            force=1
            shift
            ;;
        --without-superpowers)
            without_superpowers=1
            shift
            ;;
        *)
            printf 'install.sh: error: unknown option: %s\n' "$1" >&2
            usage >&2
            exit 1
            ;;
    esac
done

set -euo pipefail

[ -n "$mode" ] || mode="copy"
[ -n "$harness" ] || harness="agents"

case "$harness" in
    opencode|agents|claude|codex|custom) ;;
    *) die "unknown harness: $harness (expected opencode|claude|codex|agents|custom)" ;;
esac

if [ -z "$target" ]; then
    case "$harness" in
        opencode|agents) target="${HOME:-}/.agents/skills" ;;
        claude)          target="${HOME:-}/.claude/skills" ;;
        codex)           target="${HOME:-}/.codex/skills" ;;
        custom)          die "--harness custom requires --target DIR" ;;
    esac
    [ -n "${HOME:-}" ] || die "HOME is not set; pass --target DIR"
fi

repo_root="$(cd -- "$(dirname -- "${BASH_SOURCE[0]:-$0}")" && pwd)"
skills_dir="$repo_root/skills"
[ -d "$skills_dir" ] || die "missing skills/ directory: $skills_dir"

super_file="$repo_root/superpowers-skills.txt"
have_super_file=0
if [ "$without_superpowers" -eq 1 ]; then
    if [ -f "$super_file" ]; then
        have_super_file=1
    else
        printf 'install.sh: warning: %s not found; treating superpowers list as empty\n' "$super_file" >&2
    fi
fi

backup_dir="$target/.backup-$(date '+%Y%m%d-%H%M%S')"
installed=0
would=0
skipped=0
total=0
failed=0

for src in "$skills_dir"/*/; do
    [ -d "$src" ] || continue
    src="${src%/}"
    name="$(basename -- "$src")"

    if [ "$without_superpowers" -eq 1 ] && [ "$have_super_file" -eq 1 ]; then
        if grep -Fxq -- "$name" "$super_file"; then
            continue
        fi
    fi

    total=$((total + 1))
    dest="$target/$name"

    if { [ -e "$dest" ] || [ -L "$dest" ]; } && [ "$force" -eq 0 ]; then
        printf 'SKIP %s (exists)\n' "$name"
        skipped=$((skipped + 1))
        continue
    fi

    if [ "$dry_run" -eq 1 ]; then
        if [ "$mode" = "link" ]; then
            printf 'WOULD LINK %s -> %s\n' "$name" "$dest"
        else
            printf 'WOULD COPY %s -> %s\n' "$name" "$dest"
        fi
        would=$((would + 1))
        continue
    fi

    mkdir -p -- "$target" || die "cannot create target directory: $target"

    if [ -e "$dest" ] || [ -L "$dest" ]; then
        if ! mkdir -p -- "$backup_dir" || ! mv -- "$dest" "$backup_dir/$name"; then
            printf 'install.sh: error: failed to back up %s to %s\n' "$dest" "$backup_dir/$name" >&2
            failed=1
            continue
        fi
    fi

    if [ "$mode" = "link" ]; then
        if ! ln -s -- "$src" "$dest"; then
            printf 'install.sh: error: failed to link %s -> %s\n' "$src" "$dest" >&2
            failed=1
            continue
        fi
    else
        if ! cp -R -- "$src" "$dest"; then
            printf 'install.sh: error: failed to copy %s -> %s\n' "$src" "$dest" >&2
            failed=1
            continue
        fi
    fi
    installed=$((installed + 1))
done

[ "$total" -ne 0 ] || die "no skills found in $skills_dir (empty bundle)"

if [ "$dry_run" -eq 1 ]; then
    printf 'installed=%s skipped=%s total=%s would=%s\n' "$installed" "$skipped" "$total" "$would"
else
    printf 'installed=%s skipped=%s total=%s\n' "$installed" "$skipped" "$total"
fi
exit "$failed"
