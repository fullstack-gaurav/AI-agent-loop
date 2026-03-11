import os 
from pathlib import Path
from typing import List
import yaml
from agent.skills.skill_prompt import SKILL_PROMPT
from pydantic import ConfigDict

class SkillDetail:
    name: str
    description: str
    path: str

class Skill:
    model_config = ConfigDict(frozen=True)

    detail: List[SkillDetail]
    text: str

class SkillLoader:

    def __init__(self):
        self.skill_path: Path = Path(__file__).resolve().parents[3] / "resources"
        self.skill_catalog = self._read_all_skills()        


    def _skill_paths(self) -> List[str]:
        skills= []

        files = self.skill_path.glob("*")
        for file in files:            
            skills.append(file)
        return skills
    
    def _read_all_skills(self):
        
        skill_paths = self._skill_paths()
        catalog: dict[str, dict] = {}

        for skill_path in skill_paths:
            path = Path(skill_path)
            skill = path.read_text(encoding="utf-8")
            frontmatter, _ = self._extract_frontmatter(skill, path)
            metadata = yaml.safe_load(frontmatter) or {}
            
            name = metadata.get("name")
            description = metadata.get("description")

            if not isinstance(name, str) or not name.strip():
                raise ValueError(f"Skill {skill_path!r} at {path} has no name")
            if not isinstance(description, str) or not description.strip():
                raise ValueError(f"Skill {name!r} at {path} has no description")

            catalog[name] = {
                "description": description.strip(),
                "metadata": metadata.get("metadata", {}),
                "path": path,
            }
        return catalog

    def get_skill_description(self, user_prompt: str) -> str:
        descriptions = "\n".join(
            f"- {name}: {skill['description']}"
            for name, skill in self.skill_catalog.items()
        )
        return SKILL_PROMPT.format(
            user_prompt=user_prompt,
            skill_descriptions=descriptions,
        )


    def load_specific_skills(self, skill_list: List[str]) -> List[str]:

        if not skill_list:
            raise ValueError(f"Skill list is blank")

        skill_paths = [self.skill_catalog[skill_name].get("path") for skill_name in skill_list]         
        skill_description: List[str] = []

        for skill_path in skill_paths:
            if skill_path:
                skill_context = skill_path.read_text(encoding="utf-8")
                frontmatter, body = self._extract_frontmatter(skill_context, skill_path)
                metadata = yaml.safe_load(frontmatter) or {}
                skill_description.append(f"## Skill: {metadata.get('name')}\n Description: {metadata.get('description')}\n Body: {body.strip()}\n {'=' * 10}")
        
        return skill_description
        # return Skill(detail = ,
        #              text = skill_description
        #              )


    @staticmethod
    def _extract_frontmatter(content: str, path: Path) -> tuple[str, str]:
        if not content.startswith("---"):
            raise ValueError(f"Skill file {path} must begin with YAML frontmatter")
        parts = content.split("---", 2)        

        if len(parts) < 3:
            raise ValueError(f"Skill file {path} has incomplete YAML frontmatter")        
        return parts[1], parts[2]

# skill_loader = SkillLoader()
# print(skill_loader.load_specific_skill(['Kubernetes','Risk']))


    