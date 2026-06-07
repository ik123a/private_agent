import os
import glob
import yaml

class SkillManager:
    def __init__(self, plugins_dir="plugins/skills"):
        self.plugins_dir = plugins_dir
        self.skills = self._load_all_skills()

    def _load_all_skills(self):
        skills = []
        # Search for SKILL.md in all subdirectories
        pattern = os.path.join(self.plugins_dir, "**", "SKILL.md")
        for filepath in glob.glob(pattern, recursive=True):
            try:
                with open(filepath, 'r', encoding='utf-8') as f:
                    content = f.read()
                    # Basic extraction of YAML frontmatter if present
                    if content.startswith("---"):
                        end_idx = content.find("---", 3)
                        if end_idx != -1:
                            frontmatter = content[3:end_idx]
                            metadata = yaml.safe_load(frontmatter)
                            if metadata:
                                skills.append({
                                    "name": metadata.get("name", os.path.basename(os.path.dirname(filepath))),
                                    "description": metadata.get("description", "No description provided."),
                                    "path": filepath
                                })
            except Exception as e:
                print(f"Error parsing skill {filepath}: {e}")
        return skills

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
