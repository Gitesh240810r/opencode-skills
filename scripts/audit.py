#!/usr/bin/env python3
"""Audit the vendored skills bundle and generate INVENTORY.md + ATTRIBUTION.md.

Deterministic, standard-library-only scan of ``skills/``:

- per-skill file count, total bytes, and licence evidence;
- secret scan over every file < 2 MB (larger files are skipped and counted),
  with fixture/real classification exactly as specified in the task brief;
- home-path scan for the real prefix ``/home/gitesh`` (must be zero) and the
  example prefixes ``/home/user/`` and ``/Users/`` (preserved fixtures);
- oversize scan for files >= 100 MB.

Prints a one-line JSON summary to stdout, writes ``INVENTORY.md`` and
``ATTRIBUTION.md`` at the repo root regardless of the result, and exits 1 if
any real secret hit, real home-path hit, or oversize file is found;
otherwise exits 0.
"""

import fnmatch
import json
import os
import re
import subprocess
import sys
from datetime import date
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
REPO_ROOT = SCRIPT_DIR.parent
SKILLS_DIR = REPO_ROOT / "skills"
SCRUB_LOG = SCRIPT_DIR / "scrub-log.txt"
INVENTORY_PATH = REPO_ROOT / "INVENTORY.md"
ATTRIBUTION_PATH = REPO_ROOT / "ATTRIBUTION.md"

# Superpowers v7.0.2 skills vendored into this bundle. Provenance: the cache
# snapshot's package-lock resolved entry
# git+ssh://git@github.com/obra/superpowers.git#522986dabe61efd8bee711a6ffe30df679cf6195
# (the snapshot itself carries no .git/gitHead).
SUPERPOWERS_COMMIT = "522986dabe61efd8bee711a6ffe30df679cf6195"
SUPERPOWERS_RESOLVED = (
    "git+ssh://git@github.com/obra/superpowers.git#" + SUPERPOWERS_COMMIT
)
SUPERPOWERS_SKILLS = {
    "brainstorming",
    "diagnosing-superpowers",
    "dispatching-parallel-agents",
    "executing-plans",
    "finishing-a-development-branch",
    "receiving-code-review",
    "requesting-code-review",
    "subagent-driven-development",
    "systematic-debugging",
    "test-driven-development",
    "using-git-worktrees",
    "using-superpowers",
    "verification-before-completion",
    "writing-plans",
    "writing-skills",
}

GOOGLE_SKILLS = {"modern-web-guidance", "chrome-extensions"}

SECRET_PATTERNS = [
    re.compile(r"sk-[A-Za-z0-9]{20,}"),
    re.compile(r"ghp_[A-Za-z0-9]{20,}"),
    re.compile(r"AKIA[0-9A-Z]{16}"),
    re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
    re.compile(r"(?i)(api[_-]?key|secret|token|password)\s*[:=]\s*['\"][^'\"\s]{8,}['\"]"),
]

SECRET_SCAN_LIMIT = 2 * 1024 * 1024  # files >= this size are skipped (and counted)
OVERSIZE_LIMIT = 100 * 1024 * 1024  # files >= this size are oversize
REAL_HOME_PREFIX = "/home/gitesh"
EXAMPLE_HOME_PREFIXES = ["/home/user/", "/Users/"]
FIXTURE_FILE_SUFFIX = "task-observer/scripts/validate-skill-bundle.py"


def source_label(skill_name):
    if skill_name in SUPERPOWERS_SKILLS:
        return "superpowers-v7.1.0"
    if skill_name in GOOGLE_SKILLS:
        return "google-modern-web-guidance"
    return "agents"


def iter_files(root):
    """Yield every file under root in deterministic (sorted) order."""
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames.sort()
        for filename in sorted(filenames):
            yield Path(dirpath) / filename


def licence_evidence(skill_dir):
    """LICENSE/COPYING file at the skill root, else frontmatter, else none."""
    candidates = []
    for entry in sorted(skill_dir.iterdir(), key=lambda p: p.name):
        if not entry.is_file():
            continue
        if entry.name == "COPYING" or entry.name == "LICENSE" or entry.name.startswith("LICENSE."):
            candidates.append(entry)
    # Deterministic priority: LICENSE, then LICENSE.*, then COPYING.
    def rank(p):
        if p.name == "LICENSE":
            return (0, p.name)
        if p.name.startswith("LICENSE."):
            return (1, p.name)
        return (2, p.name)

    if candidates:
        chosen = sorted(candidates, key=rank)[0]
        for line in chosen.read_text(encoding="utf-8", errors="ignore").splitlines():
            if line.strip():
                return f"LICENSE file `{chosen.name}`: {line.strip()}"
        return f"LICENSE file `{chosen.name}`: (no non-empty lines)"

    skill_md = skill_dir / "SKILL.md"
    if skill_md.is_file():
        text = skill_md.read_text(encoding="utf-8", errors="ignore")
        stripped = text.lstrip("﻿ \t\r\n")
        if stripped.startswith("---"):
            end = stripped.find("\n---", 3)
            frontmatter = stripped[:end] if end != -1 else stripped
            for line in frontmatter.splitlines():
                if line.lower().startswith("license:"):
                    value = line.split(":", 1)[1].strip()
                    return f"SKILL.md frontmatter: `license: {value}`"
    return "none found"


def is_fixture_path(rel_posix):
    """Fixture classification exactly per brief."""
    if any(fnmatch.fnmatchcase(seg, "test*") for seg in rel_posix.split("/")):
        return True
    if "/tests/" in rel_posix:
        return True
    return rel_posix.endswith(FIXTURE_FILE_SUFFIX)


def format_size(num_bytes):
    if num_bytes >= 1024 * 1024:
        return f"{num_bytes / (1024 * 1024):.1f} MB"
    if num_bytes >= 1024:
        return f"{num_bytes / 1024:.1f} KB"
    return f"{num_bytes} B"


def escape_cell(text):
    return text.replace("|", "\\|")


def run_capture(argv):
    try:
        out = subprocess.run(argv, capture_output=True, text=True, timeout=30)
        text = (out.stdout or "").strip()
        return text.splitlines()[0].strip() if text else "unknown"
    except (OSError, subprocess.SubprocessError):
        return "unknown"


def main():
    skill_names = sorted(
        entry.name for entry in SKILLS_DIR.iterdir() if entry.is_dir()
    )
    skills = []
    fixture_hits_by_file = {}
    real_hits_by_file = {}
    real_home_hits = 0
    example_home_files = []
    oversize = []
    skipped_secret_scan = 0

    for name in skill_names:
        skill_dir = SKILLS_DIR / name
        files = list(iter_files(skill_dir))
        total_bytes = sum(p.stat().st_size for p in files)
        skills.append(
            {
                "name": name,
                "source": source_label(name),
                "files": len(files),
                "bytes": total_bytes,
                "licence": licence_evidence(skill_dir),
            }
        )
        for path in files:
            rel = path.relative_to(REPO_ROOT).as_posix()
            size = path.stat().st_size
            if size >= OVERSIZE_LIMIT:
                oversize.append(rel)
            text = path.read_bytes().decode("utf-8", errors="ignore")
            real_home_hits += text.count(REAL_HOME_PREFIX)
            if any(prefix in text for prefix in EXAMPLE_HOME_PREFIXES):
                example_home_files.append(rel)
            if size >= SECRET_SCAN_LIMIT:
                skipped_secret_scan += 1
                continue
            hits = sum(len(pattern.findall(text)) for pattern in SECRET_PATTERNS)
            if hits:
                target = fixture_hits_by_file if is_fixture_path(rel) else real_hits_by_file
                target[rel] = hits

    real_secret_hits = sum(real_hits_by_file.values())
    fixture_hits = sum(fixture_hits_by_file.values())
    summary = {
        "skills": len(skill_names),
        "real_secret_hits": real_secret_hits,
        "fixture_hits": fixture_hits,
        "real_home_hits": real_home_hits,
        "oversize": oversize,
    }

    write_inventory(
        skills, summary, fixture_hits_by_file, real_hits_by_file,
        example_home_files, skipped_secret_scan,
    )
    write_attribution(skills)

    print(json.dumps(summary))
    if real_secret_hits > 0 or real_home_hits > 0 or oversize:
        return 1
    return 0


def write_inventory(skills, summary, fixture_hits_by_file, real_hits_by_file,
                    example_home_files, skipped_secret_scan):
    scrub_text = (
        SCRUB_LOG.read_text(encoding="utf-8")
        if SCRUB_LOG.is_file()
        else "(scripts/scrub-log.txt not found)"
    )
    agents_count = sum(1 for s in skills if s["source"] == "agents")
    superpowers_count = sum(1 for s in skills if s["source"] == "superpowers-v7.0.2")
    today = date.today().isoformat()

    lines = []
    lines.append("# Skills bundle inventory")
    lines.append("")
    lines.append(f"Generated: {today}")
    lines.append("")
    lines.append(
        f"{len(skills)} skills vendored ({agents_count} from `agents`, "
        f"{superpowers_count} from superpowers v7.0.2); audit: "
        f"{summary['real_secret_hits']} real secret hits, "
        f"{summary['fixture_hits']} fixture secret hits, "
        f"{summary['real_home_hits']} real home-path hits, "
        f"{len(summary['oversize'])} oversize files."
    )
    lines.append("")
    lines.append("## Environment")
    lines.append("")
    lines.append(f"- **opencode version:** `{run_capture(['opencode', '--version'])}` (from `opencode --version`)")
    lines.append("- **Client:** TUI/desktop (OpenCode)")
    lines.append("- **Model/provider:** Not relevant")
    lines.append(f"- **OS:** `{run_capture(['uname', '-a'])}` (from `uname -a`)")
    lines.append(f"- **Terminal:** `{os.environ.get('TERM', 'unknown')}` (from `$TERM`)")
    lines.append(f"- **Shell:** `{os.environ.get('SHELL', 'unknown')}` (from `$SHELL`)")
    lines.append("- **Install/channel:** latest")
    lines.append("- **Active plugins:** `superpowers@git+https://github.com/obra/superpowers.git`")
    lines.append("")
    lines.append("Note: version `2.4.5` in any old snapshot is superseded by the version recorded above.")
    lines.append("")
    lines.append(f"## Skills ({len(skills)})")
    lines.append("")
    lines.append("| Skill | Source | Files | Size | Licence evidence |")
    lines.append("|---|---|---|---|---|")
    for s in skills:
        lines.append(
            f"| {escape_cell(s['name'])} | {s['source']} | {s['files']} | "
            f"{format_size(s['bytes'])} | {escape_cell(s['licence'])} |"
        )
    lines.append("")
    lines.append("## Scrubs and preserved fixtures")
    lines.append("")
    lines.append("Contents of `scripts/scrub-log.txt`, verbatim:")
    lines.append("")
    lines.append("```text")
    lines.append(scrub_text.rstrip("\n"))
    lines.append("```")
    lines.append("")
    lines.append(
        "Example home-path prefixes (`/home/user/`, `/Users/`) preserved as "
        "classification `preserved-fixture` in the following files:"
    )
    lines.append("")
    if example_home_files:
        for rel in example_home_files:
            lines.append(f"- `{rel}`")
    else:
        lines.append("- none found")
    lines.append("")
    lines.append("## Audit")
    lines.append("")
    lines.append("Summary JSON:")
    lines.append("")
    lines.append("```json")
    lines.append(json.dumps(summary, indent=2))
    lines.append("```")
    lines.append("")
    lines.append(f"Files skipped by the secret scan (>= 2 MB): {skipped_secret_scan}")
    lines.append("")
    lines.append(
        "Note on the key-value secret pattern: its value class excludes "
        "whitespace (`[^'\"\\s]{8,}`) to avoid string-concatenation false "
        "positives — e.g. the impeccable `live-browser.js` URL token "
        "concatenation (`?token=' + TOKEN + '…`), where the matched text is "
        "code around a runtime variable, not a literal secret. Real leaked "
        "keys/tokens are spaceless, so this guard does not weaken the scan "
        "for them; the limitation is that a quoted secret containing a "
        "space would be missed by this pattern (the other patterns are "
        "unaffected)."
    )
    lines.append("")
    lines.append("Fixture secret hits, enumerated by file:")
    lines.append("")
    if fixture_hits_by_file:
        for rel in sorted(fixture_hits_by_file):
            lines.append(f"- `{rel}`: {fixture_hits_by_file[rel]} hit(s)")
    else:
        lines.append("- none")
    lines.append("")
    lines.append("Real secret hits, enumerated by file:")
    lines.append("")
    if real_hits_by_file:
        for rel in sorted(real_hits_by_file):
            lines.append(f"- `{rel}`: {real_hits_by_file[rel]} hit(s)")
    else:
        lines.append("- none")
    lines.append("")
    lines.append("## Not vendored")
    lines.append("")
    lines.append(
        "- The built-in `report` skill is documented-not-vendored: it is "
        "registered in the opencode binary and has no on-disk source in "
        "this bundle."
    )
    lines.append(
        "- The v7.0.1 superpowers cache snapshot is excluded per R1; only "
        "the v7.0.2 snapshot is vendored."
    )
    lines.append(
        f"- Superpowers snapshot provenance: v7.0.2, commit "
        f"`{SUPERPOWERS_COMMIT}`, resolved "
        f"`{SUPERPOWERS_RESOLVED}` (the cache package-lock resolved entry; "
        f"the snapshot itself has no `.git`/`gitHead`)."
    )
    lines.append("")
    INVENTORY_PATH.write_text("\n".join(lines), encoding="utf-8")


def write_attribution(skills):
    lines = []
    lines.append("# Attribution")
    lines.append("")
    lines.append(
        "This is a private repo. Skills with no licence evidence in this "
        "repo are marked `no licence found — private repo only`. "
        "Superpowers skills carry no per-skill licence file; they are "
        "covered by the upstream MIT licence of "
        "superpowers v7.0.2 (`https://github.com/obra/superpowers.git`, "
        f"commit `{SUPERPOWERS_COMMIT}`)."
    )
    lines.append("")
    lines.append("| Skill | Source | Licence evidence |")
    lines.append("|---|---|---|")
    for s in skills:
        evidence = s["licence"]
        if evidence == "none found":
            if s["source"] == "superpowers-v7.0.2":
                evidence = (
                    "none found per-skill; covered by upstream "
                    "superpowers v7.0.2 MIT (see above)"
                )
            else:
                evidence = "no licence found — private repo only"
        lines.append(
            f"| {escape_cell(s['name'])} | {s['source']} | {escape_cell(evidence)} |"
        )
    lines.append("")
    ATTRIBUTION_PATH.write_text("\n".join(lines), encoding="utf-8")


if __name__ == "__main__":
    sys.exit(main())
