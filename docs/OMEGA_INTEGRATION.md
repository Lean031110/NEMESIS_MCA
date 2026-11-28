# NÉMESIS OMEGA — integration and usage guide

## Purpose

NÉMESIS OMEGA is a repository-level specialist workflow for deep technical investigation, falsifiable conjecture development, independent review of AI-produced work, and actionable solution handoffs.

It is stored at:

` .agents/skills/nemesis-omega/SKILL.md `

(The path above is written with a leading space only for visual isolation; the actual path has no leading space.)

## How agents discover it

The repository provides several instruction entry points:

- `AGENTS.md` — primary repository-wide instructions and phase gate.
- `CLAUDE.md` — Claude Code.
- `GEMINI.md` — Gemini CLI.
- `.github/copilot-instructions.md` — GitHub Copilot.
- `.cursor/rules/nemesis-omega.mdc` — Cursor.
- `.windsurfrules` — Windsurf.
- `.clinerules/01-nemesis-omega.md` — Cline.
- `docs/AGENT_START_HERE.md` — human/agent onboarding.

Each adapter points to the same canonical skill. The adapters are intentionally short; do not fork or copy the full skill into multiple files. When adding a new agent platform, add a short adapter that points to the canonical skill and preserves the phase gate.

## When to invoke OMEGA

Load the skill before:
1. Reviewing another AI's report, commits, branch, pull request, calculations, design, or implementation.
2. Investigating an unresolved technical/scientific/mathematical problem or project blocker.
3. Searching prior art or evaluating a novelty claim.
4. Forming or assessing a conjecture, hypothesis, or experimental design.
5. Preparing a precise correction prompt or implementation handoff for another AI.

For routine edits, formatting, or straightforward tasks with no uncertainty or audit dimension, ordinary repository instructions are sufficient.

## Standard invocation prompt

Use this prompt with any agent that supports repository instructions:

> Read `AGENTS.md`, identify the active project phase, then load `.agents/skills/nemesis-omega/SKILL.md`. Apply NÉMESIS OMEGA to this task. Inspect the underlying artifacts rather than trusting summaries. Separate facts, derivations, hypotheses, assumptions, estimates, unknowns, and owner decisions. Preserve correct work, identify defects with evidence, and return prioritized corrections with objective verification criteria. Respect the current phase gate and do not implement unless the owner has explicitly authorized it.

## Tool and capability limits

The skill is an instruction set, not an autonomous background process. A model must have repository access and suitable research or execution tools to inspect files, browse sources, or run tests. If it lacks a capability, it must disclose that limitation and provide a reproducible alternative. No agent should claim that a search, test, calculation, or file inspection occurred unless it actually did.

## Validation

Run the standard-library validator from the repository root:

```bash
python3 scripts/validate_omega_integration.py
```

It checks that the canonical skill, primary instructions, onboarding guide, and platform adapters exist and reference the canonical skill. It does not certify scientific correctness or prove that a remote AI provider loaded the skill.

## Governance

- The canonical skill is the single source of truth.
- The root `AGENTS.md` and project documents retain authority over phase, scope, and owner decisions.
- OMEGA findings are independent assessments, not owner approval.
- The current repository gate remains research/design only.
- Do not add automatic workflows or background agents without separate owner approval.
