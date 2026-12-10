#!/usr/bin/env bash
set -u

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
INSTALL="$ROOT/install.sh"
T="$(mktemp -d)"
trap 'rm -rf "$T"' EXIT

fail() {
    echo "FAIL: $*"
    exit 1
}

count_dirs() {
    # $1 = dir to count immediate subdirectories in
    find "$1" -mindepth 1 -maxdepth 1 -type d 2>/dev/null | wc -l | tr -d ' '
}

# (a) dry-run: 59 WOULD COPY lines; target not created
out="$("$INSTALL" --target "$T/a" --dry-run 2>&1)"
n="$(printf '%s\n' "$out" | grep -c '^WOULD COPY ' || true)"
[ "$n" = "59" ] || fail "a dry-run WOULD COPY count=$n expected 59"
[ ! -e "$T/a" ] || fail "a dry-run created target"
echo "PASS a"

# (b) copy with spaces: 59 dirs; every SKILL.md exists
out="$("$INSTALL" --target "$T/my skills" 2>&1)"
rc=$?
[ "$rc" -eq 0 ] || fail "b exit=$rc out=$out"
n="$(count_dirs "$T/my skills")"
[ "$n" = "59" ] || fail "b dir count=$n expected 59"
for d in "$ROOT"/skills/*/; do
    name="$(basename "$d")"
    [ -f "$T/my skills/$name/SKILL.md" ] || fail "b missing $T/my skills/$name/SKILL.md"
done
echo "PASS b"

# (c) --without-superpowers into empty target: 44 dirs, brainstorming absent, ponytail present
out="$("$INSTALL" --target "$T/c" --without-superpowers 2>&1)"
rc=$?
[ "$rc" -eq 0 ] || fail "c exit=$rc out=$out"
n="$(count_dirs "$T/c")"
[ "$n" = "44" ] || fail "c dir count=$n expected 44"
[ ! -e "$T/c/brainstorming" ] || fail "c brainstorming present"
[ -f "$T/c/ponytail/SKILL.md" ] || fail "c ponytail missing"
echo "PASS c"

# (d) re-run (b): final line installed=0 skipped=59 total=59, exit 0
out="$("$INSTALL" --target "$T/my skills" 2>&1)"
rc=$?
[ "$rc" -eq 0 ] || fail "d exit=$rc expected 0"
last="$(printf '%s\n' "$out" | tail -n 1)"
[ "$last" = "installed=0 skipped=59 total=59" ] || fail "d final line '$last'"
echo "PASS d"

# (e) sentinel: no-force keeps SKIP + sentinel intact; --force backs sentinel up, installs fresh
mkdir -p "$T/e/ponytail"
printf 'sentinel\n' > "$T/e/ponytail/SENTINEL"
out="$("$INSTALL" --target "$T/e" 2>&1)"
rc=$?
[ "$rc" -eq 0 ] || fail "e no-force exit=$rc out=$out"
printf '%s\n' "$out" | grep -Fxq 'SKIP ponytail (exists)' || fail "e no-force missing SKIP ponytail"
[ "$(cat "$T/e/ponytail/SENTINEL")" = "sentinel" ] || fail "e no-force sentinel changed"
out="$("$INSTALL" --target "$T/e" --force 2>&1)"
rc=$?
[ "$rc" -eq 0 ] || fail "e force exit=$rc out=$out"
found=0
for f in "$T/e"/.backup-*/ponytail/SENTINEL; do
    [ -e "$f" ] && found=1
done
[ "$found" -eq 1 ] || fail "e force sentinel not in backup"
[ -f "$T/e/ponytail/SKILL.md" ] || fail "e force ponytail SKILL.md missing"
echo "PASS e"

# (f) unrelated skill untouched by install and by --force install
mkdir -p "$T/f/my-own-skill"
printf 'original content\n' > "$T/f/my-own-skill/SKILL.md"
out="$("$INSTALL" --target "$T/f" 2>&1)"
rc=$?
[ "$rc" -eq 0 ] || fail "f install exit=$rc out=$out"
out="$("$INSTALL" --target "$T/f" --force 2>&1)"
rc=$?
[ "$rc" -eq 0 ] || fail "f force exit=$rc out=$out"
[ -f "$T/f/my-own-skill/SKILL.md" ] || fail "f my-own-skill missing"
[ "$(cat "$T/f/my-own-skill/SKILL.md")" = "original content" ] || fail "f my-own-skill content changed"
echo "PASS f"

# (g) link: <target>/ponytail is a symlink and its SKILL.md resolves
out="$("$INSTALL" --target "$T/g" --link 2>&1)"
rc=$?
[ "$rc" -eq 0 ] || fail "g exit=$rc out=$out"
[ -L "$T/g/ponytail" ] || fail "g ponytail is not a symlink"
[ -f "$T/g/ponytail/SKILL.md" ] || fail "g ponytail SKILL.md does not resolve"
echo "PASS g"

# (h) broken bundle: install.sh alone, no skills/ beside it -> nonzero, stderr mentions skills/
mkdir -p "$T/h-bundle"
cp "$INSTALL" "$T/h-bundle/install.sh" || fail "h could not copy install.sh"
chmod +x "$T/h-bundle/install.sh"
"$T/h-bundle/install.sh" --target "$T/h-target" >"$T/h.out" 2>"$T/h.err"
rc=$?
[ "$rc" -ne 0 ] || fail "h exit=0 expected nonzero"
grep -q 'skills/' "$T/h.err" || fail "h stderr does not mention skills/"
[ ! -e "$T/h-target" ] || fail "h target was touched"
echo "PASS h"

# (i) empty flag values: --target '' and --harness '' exit nonzero, stderr names flag, nothing created
out="$(env HOME="$T/fakehome" "$INSTALL" --harness claude --target '' --dry-run 2>&1)"
rc=$?
[ "$rc" -ne 0 ] || fail "i --target '' exit=0 expected nonzero"
printf '%s\n' "$out" | grep -q -- '--target' || fail "i --target '' stderr does not mention --target: $out"
[ ! -e "$T/fakehome/.claude/skills" ] || fail "i --target '' created \$HOME/.claude/skills"
out="$(env HOME="$T/fakehome" "$INSTALL" --harness '' --dry-run 2>&1)"
rc=$?
[ "$rc" -ne 0 ] || fail "i --harness '' exit=0 expected nonzero"
printf '%s\n' "$out" | grep -q -- '--harness' || fail "i --harness '' stderr does not mention --harness: $out"
[ ! -e "$T/fakehome/.claude/skills" ] || fail "i --harness '' created \$HOME/.claude/skills"
echo "PASS i"

# (j) dry-run final line: installed=0 and would=59; target not created
out="$("$INSTALL" --target "$T/j" --dry-run 2>&1)"
rc=$?
[ "$rc" -eq 0 ] || fail "j exit=$rc out=$out"
last="$(printf '%s\n' "$out" | tail -n 1)"
printf '%s\n' "$last" | grep -q 'installed=0' || fail "j final line missing installed=0: '$last'"
printf '%s\n' "$last" | grep -q 'would=59' || fail "j final line missing would=59: '$last'"
[ ! -e "$T/j" ] || fail "j dry-run created target"
echo "PASS j"

# (k) empty bundle: install.sh + empty skills/ -> nonzero, stderr mentions no skills/empty, nothing installed
mkdir -p "$T/k-bundle/skills"
cp "$INSTALL" "$T/k-bundle/install.sh" || fail "k could not copy install.sh"
chmod +x "$T/k-bundle/install.sh"
"$T/k-bundle/install.sh" --target "$T/k-target" >"$T/k.out" 2>"$T/k.err"
rc=$?
[ "$rc" -ne 0 ] || fail "k exit=0 expected nonzero"
grep -Eqi 'no skills|empty' "$T/k.err" || fail "k stderr does not mention no skills/empty: $(cat "$T/k.err")"
[ ! -e "$T/k-target" ] || fail "k target was touched"
echo "PASS k"

echo "ALL PASS"
