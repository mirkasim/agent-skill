"""Parse the YAML-style frontmatter at the top of a SKILL.md file."""

import re
from typing import Tuple


def parse_skill_metadata(skill_md: str) -> Tuple[str, str, str]:
    """Return (name, description, body) for a SKILL.md.

    Expects frontmatter of the form:

        ---
        name: <slug>
        description: <one-line description>
        ---

        # SKILL: ...

    If no frontmatter is present, returns defaults and the original text as the body.
    """
    m = re.match(r"^---\s*\n(.*?)\n---\s*\n?(.*)$", skill_md, re.DOTALL)
    if not m:
        return "skill", "(no description provided)", skill_md
    frontmatter, body = m.group(1), m.group(2)
    name_m = re.search(r"^name:\s*(.+?)\s*$", frontmatter, re.MULTILINE)
    desc_m = re.search(r"^description:\s*(.+?)\s*$", frontmatter, re.MULTILINE)
    return (
        name_m.group(1).strip() if name_m else "skill",
        desc_m.group(1).strip() if desc_m else "(no description provided)",
        body.strip(),
    )
