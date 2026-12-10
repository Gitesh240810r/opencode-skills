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
    return sorted(
        entry
        for entry in src.iterdir()
        if entry.is_dir() and not entry.name.startswith(".")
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
                text = path.read_text(encoding="utf-8")
            except UnicodeDecodeError:
                continue
            if REAL_HOME not in text:
                continue
            count = text.count(REAL_HOME)
            path.write_text(text.replace(REAL_HOME, SCRUB_TARGET), encoding="utf-8")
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

    # Copy each source into a staging dir, then merge into DEST so the final
    # tree contains exactly the 44 + 15 top-level skill directories.
    for src in (SRC_A, SRC_B):
        stage = REPO_ROOT / ".copy-stage"
        if stage.exists():
            shutil.rmtree(stage)
        shutil.copytree(src, stage, ignore=ignore_entries)
        for child in stage.iterdir():
            if child.is_dir():
                shutil.copytree(child, DEST / child.name, dirs_exist_ok=True)
        shutil.rmtree(stage)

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


if __name__ == "__main__":
    main()