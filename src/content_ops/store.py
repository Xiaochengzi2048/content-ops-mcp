"""Local per-user storage. Nothing here leaves the machine."""
from __future__ import annotations

import json
import os
from pathlib import Path

import yaml

DEFAULT_PERSONA = {
    "name": "",
    "role": "",
    "company": "",
    "audience": "",
    "markets": "",
    "expertise": [],
    "goal": "",
    "tone": "专业但像人说话，有观点，不用营销腔",
    "languages": ["zh"],
    "signature": "",
    "avoid_topics": [],
    "blocked_terms": [],
    "pillars": [
        {"name": "数据洞察", "weight": 40},
        {"name": "方法教程", "weight": 25},
        {"name": "行业观点", "weight": 20},
        {"name": "个人成长", "weight": 15},
    ],
    "cadence": {"linkedin": 3, "x": 3, "wechat": 0, "jike": 0, "maimai": 0},
}


def home() -> Path:
    p = Path(os.environ.get("CONTENT_OPS_HOME", Path.home() / ".content-ops"))
    p.mkdir(parents=True, exist_ok=True)
    return p


def load_persona() -> dict:
    f = home() / "persona.yaml"
    data = yaml.safe_load(f.read_text()) if f.exists() else {}
    return {**DEFAULT_PERSONA, **(data or {})}


def persona_exists() -> bool:
    return (home() / "persona.yaml").exists()


def save_persona(data: dict) -> dict:
    merged = {**load_persona(), **{k: v for k, v in data.items() if k in DEFAULT_PERSONA}}
    (home() / "persona.yaml").write_text(
        yaml.safe_dump(merged, allow_unicode=True, sort_keys=False)
    )
    return merged


def load_ideas() -> list[dict]:
    f = home() / "ideas.json"
    return json.loads(f.read_text()) if f.exists() else []


def save_idea(idea: dict) -> None:
    ideas = load_ideas()
    ideas.append(idea)
    (home() / "ideas.json").write_text(json.dumps(ideas, ensure_ascii=False, indent=2))
