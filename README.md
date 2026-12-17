# opencode-skills

A private bundle of 61 agent skills (44 from `agents`, 15 from superpowers v7.1.0, 2 from Google modern-web-guidance) with a multi-harness installer.
See `INVENTORY.md` for the full report.

## Install

Clone this repo, then run the installer for your harness:

```bash
git clone https://github.com/Gitesh240810r/opencode-skills.git
cd opencode-skills
```

| Harness | Command |
|---|---|
| OpenCode | `./install.sh --harness opencode` |
| Claude Code | `./install.sh --harness claude` |
| Codex | `./install.sh --harness codex` |
| Other / `.agents` | `./install.sh --harness agents` |
| Custom | `./install.sh --harness custom --target DIR` |

Default targets: OpenCode and agents install to `~/.agents/skills`, Claude Code to `~/.claude/skills`, and Codex to `~/.codex/skills`. `--target DIR` overrides the harness default target directory.

Preview an install without changing anything:

```bash
./install.sh --harness opencode --dry-run
```

`--dry-run` prints `WOULD COPY` / `WOULD LINK` lines and creates nothing.

Copy is the default (`--copy`). Use `--link` only if you understand the caveat: symlinks dangle if the clone moves — prefer `--copy`.

## OpenCode superpowers note

There are two mechanisms for the 15 superpowers skills; **do not use both**:

1. **Vendored files (default)** — the 15 skills in `skills/` are installed as regular files by `install.sh`. No plugin config needed.
2. **Plugin line** — the line from `templates/opencode.json` installed via OpenCode's plugin config:

   ```json
   {"plugins": ["superpowers@git+https://github.com/obra/superpowers.git"]}
   ```

If you use the plugin mechanism, skip the vendored copies with `--without-superpowers`:

```bash
./install.sh --harness opencode --without-superpowers
```

The vendored snapshot is superpowers v7.1.0 @ `522986dabe61efd8bee711a6ffe30df679cf6195`. The unpinned plugin line above tracks upstream HEAD, so it can drift from the vendored snapshot — pinned-commit variant:

```json
{"plugins": ["superpowers@git+https://github.com/obra/superpowers.git#522986dabe61efd8bee711a6ffe30df679cf6195"]}
```

## Update

On the source machine, refresh the bundle from the live sources, audit, commit, and push:

```bash
python3 scripts/copy-skills.py && python3 scripts/audit.py
git add -A
git commit -m "skills: sync bundle to live source"
git push
```

On targets, pull and re-run the installer. Use `--force` to refresh changed skills; replaced skills are backed up into `.backup-<timestamp>/` inside the target directory:

```bash
git pull
./install.sh --harness opencode --force
```

## Licence

This is a private bundle. Per-skill licence evidence is in `ATTRIBUTION.md`; most skills carry no licence file — keep the repo private.

## Contents

```
.
├── README.md
├── INVENTORY.md
├── ATTRIBUTION.md
├── install.sh
├── superpowers-skills.txt
├── scripts/
│   ├── copy-skills.py
│   ├── audit.py
│   └── scrub-log.txt
├── skills/               # 61 top-level skill directories
├── templates/
│   ├── opencode.json     # superpowers plugin line only
│   └── AGENTS.md
└── tests/
    └── install-test.sh
```

See `INVENTORY.md` for the full report (per-skill sources, sizes, licence evidence, scrub/audit results).
