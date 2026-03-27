from pathlib import Path
from typing import Any, Dict, List, Optional

import yaml


def load_questions(path: Optional[str] = None) -> List[Dict[str, str]]:
    """
    Carga preguntas desde `questions.yaml`.

    Formato esperado:
    {
      "questions": [
        {"id": "...", "question": "..."}
      ]
    }
    """
    if path is None:
        # backend/agent/question_loader.py -> backend/ -> questions.yaml
        base_dir = Path(__file__).resolve().parent.parent
        path = str(base_dir / "questions.yaml")

    data: Dict[str, Any] = {}
    with open(path, "r", encoding="utf-8") as f:
        data = yaml.safe_load(f) or {}

    questions = data.get("questions") or []
    if not isinstance(questions, list):
        raise ValueError("questions.yaml: `questions` debe ser una lista")

    normalized: List[Dict[str, str]] = []
    for q in questions:
        if not isinstance(q, dict):
            continue
        q_id = q.get("id")
        q_text = q.get("question")
        if q_id and q_text:
            normalized.append({"id": str(q_id), "question": str(q_text)})

    return normalized

