#!/usr/bin/env python3
"""Copy the 59 OpenCode skills into ./skills and scrub absolute home paths.

Copies each top-level skill directory from two sources verbatim (ignoring
runtime/version-control junk), then rewrites every UTF-8 text file containing
the real home path "/home/gitesh" to "$HOME", logging one line per file.
Standard library only.
"""

import fnmatch
import os
import shutil
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
REPO_ROOT = SCRIPT_DIR.parent

SRC_A = Path.home() / ".agents/skills"
SRC_B = Path.home() / (
    ".cache/opencode/npm/git-superpowers-0958a5557860/1796728470131"
    "/node_modules/superpowers/skills"
)
DEST = REPO_ROOT / "skills"
SCRUB_LOG = SCRIPT_DIR / "scrub-log.txt"

REAL_HOME = "/home/gitesh"
SCRUB_TARGET = "$HOME"

IGNORE_NAMES = {
    ".git",
    "node_modules",
    "__pycache__",
    ".bug-hunter",
}
IGNORE_PATTERNS = ("*.pyc", "*.log", ".DS_Store")


def ignore_entries(directory, names):
    return [
        name
        for name in names
        if name in IGNORE_NAMES or any(fnmatch.fnmatch(name, p) for p in IGNORE_PATTERNS)
    ]


def skill_dirs(src):
    """The exact set of top-level skill directories that will be copied.

    This single function is used both for the disjointness guard and for the
    copy itself, so the counted set and the copied set can never diverge
    (e.g. a hidden or ignored-named top-level directory).
    """
    return sorted(
        entry
        for entry in src.iterdir()
        if entry.is_dir()
        and not entry.name.startswith(".")
        and entry.name not in IGNORE_NAMES
        and not any(fnmatch.fnmatch(entry.name, p) for p in IGNORE_PATTERNS)
    )


def scrub_tree(root):
    """Replace the real home path with $HOME in UTF-8 text files.

    Returns a list of "relative/path: N replacements" log lines.
    """
    lines = []
    for dirpath, _dirnames, filenames in os.walk(root):
        for filename in sorted(filenames):
            path = Path(dirpath) / filename
            try:
                raw = path.read_bytes()
            except OSError:
                continue
            try:
                text = raw.decode("utf-8")
            except UnicodeDecodeError:
                # Never touch files that do not decode as UTF-8.
                continue
            if REAL_HOME not in text:
                continue
            count = text.count(REAL_HOME)
            path.write_bytes(raw.replace(REAL_HOME.encode("utf-8"), SCRUB_TARGET.encode("utf-8")))
            lines.append(f"{path.relative_to(root)}: {count} replacements")
    return lines


def main():
    if not SRC_A.is_dir():
        sys.exit(f"ERROR: source A not found: {SRC_A}")
    if not SRC_B.is_dir():
        sys.exit(f"ERROR: source B not found: {SRC_B}")

    names_a = {d.name for d in skill_dirs(SRC_A)}
    names_b = {d.name for d in skill_dirs(SRC_B)}
    overlap = sorted(names_a & names_b)
    if overlap:
        sys.exit("ERROR: skill name overlap between sources: " + ", ".join(overlap))

    if DEST.exists():
        shutil.rmtree(DEST)
    DEST.mkdir(parents=True)

    # Copy exactly the skill directories that were checked for overlap.
    for src in (SRC_A, SRC_B):
        for child in skill_dirs(src):
            shutil.copytree(child, DEST / child.name, ignore=ignore_entries)

    lines = scrub_tree(DEST)
    if lines:
        SCRUB_LOG.write_text(
            "# path: N replacements\n" + "\n".join(lines) + "\n",
            encoding="utf-8",
        )
    else:
        SCRUB_LOG.write_text("# no /home/gitesh scrubs required\n", encoding="utf-8")

    total = len(names_a) + len(names_b)
    print(f"copied A={len(names_a)} B={len(names_b)} total={total}")
    skill_md = sum(1 for _ in DEST.rglob("SKILL.md"))
    print(f"SKILL.md files: {skill_md}")


if __name__ == "__main__":
    main()