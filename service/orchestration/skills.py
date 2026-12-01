"""发现项目自带的客服技能，为模型提供目录和按名称读取正文的工具。"""

import re
from pathlib import Path

import yaml
from langchain_core.tools import tool


def discover_skills(directory: Path):
    descriptions = []
    instructions = {}
    for path in sorted(directory.glob("*/SKILL.md")):
        parts = re.split(r"^---[ \t]*$", path.read_text(encoding="utf-8"), maxsplit=2, flags=re.MULTILINE)
        if len(parts) != 3 or parts[0] or not parts[2].strip():
            raise ValueError(f"{path} 缺少 YAML 头部或技能正文")
        try:
            metadata = yaml.safe_load(parts[1])
        except yaml.YAMLError as error:
            raise ValueError(f"{path} 的 YAML 头部无效") from error
        name = path.parent.name
        if (not isinstance(metadata, dict) or metadata.get("name") != name or len(name) > 64
                or not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", name)):
            raise ValueError(f"{path} 需要合法且与目录名一致的 name")
        description = metadata.get("description")
        if not isinstance(description, str) or not 1 <= len(description.strip()) <= 1024:
            raise ValueError(f"{path} 需要 1 到 1024 个字符的 description")
        descriptions.append(f"- {name}：{description.strip()}")
        instructions[name] = parts[2].strip()

    @tool
    def load_skill(name: str) -> str:
        """按技能目录中的名称加载办理步骤。读取步骤后再选择业务工具。"""
        return instructions.get(name, "未找到该技能，请核对技能目录中的名称。")

    return "\n".join(descriptions), load_skill
