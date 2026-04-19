"""
utils/parse_json.py
───────────────────
Robust JSON parser for LLM outputs.
Handles markdown fences, preamble text, and other common LLM quirks.
"""

from __future__ import annotations

import json
import re
from typing import Any, Dict


def parse_llm_json(raw: str) -> Dict[str, Any]:
    """
    Parse JSON from an LLM response, handling:
    - Direct JSON
    - ```json ... ``` code blocks
    - Extra text before/after the JSON object
    """
    stripped = raw.strip()

    # 1. Direct parse
    try:
        return json.loads(stripped)
    except json.JSONDecodeError:
        pass

    # 2. Extract from markdown code block
    match = re.search(r'```(?:json)?\s*([\s\S]*?)```', stripped)
    if match:
        return json.loads(match.group(1).strip())

    # 3. Find first { ... last }
    start = stripped.find("{")
    end = stripped.rfind("}")
    if start != -1 and end != -1 and end > start:
        return json.loads(stripped[start:end + 1])

    raise ValueError(f"Could not parse JSON from LLM response: {stripped[:200]}")
