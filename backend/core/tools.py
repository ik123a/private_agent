import os
import glob
import yaml
import re
from pathlib import Path
from collections import Counter
from backend.core.paths import PLUGINS_DIR

class SkillManager:
    def __init__(self, plugins_dir=None):
        plugins_dir = plugins_dir or str(PLUGINS_DIR / 'skills')
        self.plugins_dir = plugins_dir
        self.skills = self._load_all_skills()

    def _load_all_skills(self):
        skills = []
        # Search for SKILL.md in all subdirectories
        pattern = os.path.join(self.plugins_dir, "**", "SKILL.md")
        for filepath in sorted(glob.glob(pattern, recursive=True)):
            try:
                Path(filepath).resolve().relative_to(Path(self.plugins_dir).resolve())
                with open(filepath, 'r', encoding='utf-8') as f:
                    content = f.read()
                    # Basic extraction of YAML frontmatter if present
                    if content.startswith("---"):
                        end_idx = content.find("---", 3)
                        if end_idx != -1:
                            frontmatter = content[3:end_idx]
                            metadata = yaml.safe_load(frontmatter)
                            if isinstance(metadata, dict):
                                name = metadata.get('name', os.path.basename(os.path.dirname(filepath)))
                                if not isinstance(name, str) or not re.fullmatch(r'[a-zA-Z0-9_-]+', name):
                                    continue
                                skills.append({
                                    "name": name,
                                    "description": metadata.get("description", "No description provided."),
                                    "path": filepath
                                })
            except Exception as e:
                print(f"Error parsing skill {filepath}: {e}")
        counts = Counter(skill['name'].replace('-', '_') for skill in skills)
        # Ambiguous names must not silently select whichever file glob returned first.
        return [skill for skill in skills if counts[skill['name'].replace('-', '_')] == 1]

    def load_instructions(self, name):
        matches = [skill for skill in self.skills if skill['name'] == name]
        if len(matches) != 1:
            raise ValueError('Skill is unavailable or ambiguous.')
        path = Path(matches[0]['path']).resolve()
        try:
            path.relative_to(Path(self.plugins_dir).resolve())
        except ValueError:
            raise PermissionError('Skill path is outside the registered skills directory.') from None
        return path.read_text(encoding='utf-8')

    def get_skill_tools_format(self):
        """Returns the skills formatted as tools for an LLM."""
        tools = []
        for skill in self.skills:
            tools.append({
                "type": "function",
                "function": {
                    "name": f"execute_skill_{skill['name'].replace('-', '_')}",
                    "description": skill['description'],
                    "parameters": {"type": "object", "properties": {"query": {"type": "string", "description": "The input required for this skill"}}, "required": ["query"]}
                }
            })
        return tools

skill_manager = SkillManager()
