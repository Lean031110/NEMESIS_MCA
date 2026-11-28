#!/usr/bin/env python3
"""Validate NÉMESIS OMEGA repository instruction wiring (Python standard library only)."""

from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
SKILL = ".agents/skills/nemesis-omega/SKILL.md"
REQUIRED = {
    "AGENTS.md": "primary agent instructions",
    "docs/AGENT_START_HERE.md": "agent onboarding",
    "docs/OMEGA_INTEGRATION.md": "integration guide",
    "CLAUDE.md": "Claude Code adapter",
    "GEMINI.md": "Gemini CLI adapter",
    ".github/copilot-instructions.md": "GitHub Copilot adapter",
    ".cursor/rules/nemesis-omega.mdc": "Cursor adapter",
    ".windsurfrules": "Windsurf adapter",
    ".clinerules/01-nemesis-omega.md": "Cline adapter",
}

def main() -> int:
    errors = []
    skill_path = ROOT / SKILL
    if not skill_path.is_file():
        errors.append(f"Missing canonical skill: {SKILL}")
    else:
        body = skill_path.read_text(encoding="utf-8")
        for marker in ("Mode A", "Mode B", "Mode C", "Mode D", "Evidence grading",
                       "NÉMESIS-specific review lenses", "Anti-patterns"):
            if marker not in body:
                errors.append(f"Canonical skill is missing expected section marker: {marker}")

    for relative, label in REQUIRED.items():
        path = ROOT / relative
        if not path.is_file():
            errors.append(f"Missing {label}: {relative}")
            continue
        content = path.read_text(encoding="utf-8")
        if relative != "docs/OMEGA_INTEGRATION.md" and SKILL not in content:
            errors.append(f"{label} does not reference canonical skill path: {relative}")

    if errors:
        print("NÉMESIS OMEGA integration: FAILED")
        for error in errors:
            print(f" - {error}")
        return 1

    print("NÉMESIS OMEGA integration: OK")
    print(f"Canonical skill: {SKILL}")
    print(f"Instruction entry points checked: {len(REQUIRED)}")
    print("No external dependencies required.")
    print("Note: this validates repository wiring, not provider-side skill loading.")
    return 0

if __name__ == "__main__":
    sys.exit(main())
