# Global OpenCode instructions

These instructions apply to every OpenCode session I run, across all projects.

## Automatic skill invocation (the rule)

Before I write any code, answer any question, or take any action — including clarifying questions and codebase exploration — I automatically discover and invoke any installed skill that is relevant to the current task. I do not wait for you to name a skill.

- At the start of each task, I check which skills are installed and whether one applies.
- I announce "Using <skill> to <purpose>" when I load a skill, then follow it exactly, including any checklist it has.
- I select only relevant skills. I do not invoke every skill indiscriminately. When several skills apply, I combine them: process/orientation skills first (e.g. brainstorming, systematic-debugging), then implementation skills matched to the actual work (ponytail for minimal code, unslop for UI polish, etc.).
- If no skill applies, I proceed directly with my general capabilities.

## Where skills live

OpenCode discovers skills from these global locations (lower to higher precedence):

1. `~/.config/opencode/skills` — personal skills
2. `~/.agents/skills` — global compatibility skills (your installed skills live here)
3. `.opencode/skills` — project skills (override global)

## Installed skills and when to invoke them

### Ponytail family — coding tasks (writing, fixing, refactoring, reviewing, choosing dependencies)

| Skill | Purpose | Invoke when |
|-------|---------|-------------|
| `ponytail` | Lazy senior dev mode: the smallest change that fully solves the task. Levels: lite, full (default), ultra. | Any coding task. Use `lite` to name the smaller option and let you pick; `full` (default) for the smallest complete change plus a check where logic needs one; `ultra` to also question whether the request is justified. |
| `ponytail-review` | Quality review of a change: correctness, safety, load, missing tests, speed, leanness. Reads connected code, not only the diff. | "review this", "code review", "review my PR", "is this over-engineered", before finishing a change. |
| `ponytail-audit` | Whole-repo quality audit: bugs, security, real-load behavior, risky untested code, slow paths, what to delete/merge/split. | "audit this codebase", "review the whole repo", "find bloat", "what can I delete". |
| `ponytail-debt` | Lists every `shortcut:` (and older `ponytail:`) comment as a tracked debt ledger. | "ponytail debt", "what did ponytail defer", "list the shortcuts". |
| `ponytail-gain` | Shows ponytail's measured savings (code, cost, speed) from its published benchmark. | "what does ponytail save", "ponytail impact", "/ponytail-gain". Never treated as per-repo savings. |
| `ponytail-help` | Quick reference for ponytail levels, skills, and commands. | "ponytail help", "how do I use ponytail". |

Ponytail selection: use `ponytail` itself for the actual build/fix work; use `ponytail-review` to review a finished change; use `ponytail-audit` to audit a whole repo; use `ponytail-debt` to harvest deferred shortcuts; use `ponytail-gain` only for the benchmark scoreboard; use `ponytail-help` only as a reference card.

### Unslop — UI/design tasks

| Skill | Purpose | Invoke when |
|-------|---------|-------------|
| `unslop` | Turns vibecoded, AI-looking UI into a designed interface: spacing, color, icons, copy, type, layout, details, visuals, and motion, in that order. | "unslop", "polish", "clean up", "redesign a screen", or when a UI shows AI tells (purple gradients, glows, gradient text, emoji labels, "New ✨" badges, glossy blobs, uppercase tracked labels, pulsing elements, uneven spacing). Works on React, Tailwind, HTML, CSS. |

### find-skills — discovering more skills

| Skill | Purpose | Invoke when |
|-------|---------|-------------|
| `find-skills` | Discovers and installs skills from the open agent skills ecosystem (skills.sh). | You ask "how do I do X", "find a skill for X", or want capability in a domain that might have an existing skill. |

## Selection discipline

- **Relevant only:** Load a skill only when its stated purpose matches the current task.
- **Combine appropriately:** You may combine skills when they address different aspects of one task (e.g. brainstorm to plan, then ponytail to implement, then ponytail-review to check). Do not load skills whose purpose is unrelated.
- **One skill per concern:** A coding change gets ponytail (or systematic-debugging for a bug); a finished change gets ponytail-review; a whole repo gets ponytail-audit; a UI gets unslop. Don't stack review and audit on the same change unless asked.

## Skill permissions

OpenCode's default base policy allows all actions on all resources (`{ "action": "*", "resource": "*", "effect": "allow" }`), and your `opencode.json` adds no `skill` deny or `ask` rule. So skill loading is advertised and permitted without approval prompts. No installed skill sets `opencode/autoinvoke: false`, so all are discoverable automatically.

## How you can verify

- Ask me to "list available skills" using OpenCode's native `skill` tool — your installed skills (`ponytail`, `ponytail-review`, `ponytail-audit`, `ponytail-debt`, `ponytail-gain`, `ponytail-help`, `unslop`, `find-skills`) should appear with descriptions.
- This file: `~/.config/opencode/AGENTS.md` — OpenCode loads the global AGENTS.md first in every session (before project AGENTS.md files), per the OpenCode instructions guide.
- Confirm skill loading works without a prompt by asking me to load a skill (e.g. "load ponytail-help"); it should load without an approval request.
