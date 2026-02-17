import ast
import json
import logging
import re
from typing import Any

logger = logging.getLogger("JsonUtils")


def parse_json_robustly(text: Any) -> dict[str, Any] | list[Any] | None:
    """
    Robustly extracts and parses JSON from LLM output.
    Handles markdown wrappers, comments, single quotes, and trailing commas.
    """
    if text is None:
        return None
    if not isinstance(text, str):
        text = str(text)
    if not text.strip():
        return None

    # 1. Basic cleanup
    text = text.strip()

    # 2. Handle markdown code blocks
    # Remove ```json ... ``` or ```python ... ``` or just ``` ... ```
    if "```" in text:
        # Try to extract content between ```json and ```
        match = re.search(r"```(?:json|python|javascript|js)?\s*(.*?)\s*```", text, re.DOTALL)
        if match:
            text = match.group(1).strip()
        else:
            # Fallback: just strip all ```
            text = re.sub(r"```(?:json|python|javascript|js)?\s*", "", text)
            text = re.sub(r"\s*```", "", text)
    text = text.strip()

    # 3. Try standard JSON parse first
    try:
        parsed = json.loads(text)
        return parsed if isinstance(parsed, dict | list) else None
    except json.JSONDecodeError:
        pass

    # 4. Extract first {...} or [...] block
    # We look for the first { and try to find a matching }
    # A simpler but effective way is to find the first { and last }
    # but for multiple blocks, we should try to find the smallest valid JSON block.

    potential_blocks = []

    # Find all { ... }
    for match in re.finditer(r"\{.*\}", text, re.DOTALL):
        potential_blocks.append(match.group(0))

    # Find all [ ... ]
    for match in re.finditer(r"\[.*\]", text, re.DOTALL):
        potential_blocks.append(match.group(0))

    # Sort by length (shortest first) - often the actual JSON is the most compact
    potential_blocks.sort(key=len)

    for block in potential_blocks:
        try:
            # Clean and try to parse
            cleaned_block = _clean_json_string(block)
            parsed = json.loads(cleaned_block)
            if isinstance(parsed, dict | list):
                return parsed
        except Exception:
            continue

    # Fallback to the old "first { to last }" method if regex failed
    start_brace = text.find("{")
    end_brace = text.rfind("}")
    start_bracket = text.find("[")
    end_bracket = text.rfind("]")

    object_slice = (
        text[start_brace : end_brace + 1] if start_brace != -1 and end_brace != -1 and end_brace > start_brace else ""
    )
    array_slice = (
        text[start_bracket : end_bracket + 1]
        if start_bracket != -1 and end_bracket != -1 and end_bracket > start_bracket
        else ""
    )

    if array_slice and object_slice:
        # Prefer the earliest enclosing JSON-looking block in mixed free text outputs.
        json_str = array_slice if start_bracket < start_brace else object_slice
    elif array_slice:
        json_str = array_slice
    elif object_slice:
        json_str = object_slice
    else:
        json_str = text

    # 5. Clean common LLM artifacts
    json_str = _clean_json_string(json_str)

    # 6. Try parsing again after cleaning
    try:
        parsed = json.loads(json_str)
        return parsed if isinstance(parsed, dict | list) else None
    except json.JSONDecodeError:
        pass

    # 7. Advanced: Handle single quotes and trailing commas
    try:
        cleaned = _aggressive_clean(json_str)
        parsed = json.loads(cleaned)
        return parsed if isinstance(parsed, dict | list) else None
    except Exception:
        # 8. Final attempt: literal_eval
        try:
            # literal_eval handles single quotes and True/False/None natively
            data = ast.literal_eval(json_str)
            if isinstance(data, dict | list):
                return data
        except Exception:
            pass

    # Only log at debug level if it fails - the caller can decide if it's a warning
    logger.debug(f"Failed to parse JSON from text: {text[:100]}...")
    return None


def _clean_json_string(s: str) -> str:
    """Helper to strip comments from JSON-like string."""
    # Strip C-style line comments (// ...)
    s = re.sub(r"//.*$", "", s, flags=re.MULTILINE)
    # Strip C-style block comments (/* ... */)
    s = re.sub(r"/\*.*?\*/", "", s, flags=re.DOTALL)
    return s.strip()


def _aggressive_clean(s: str) -> str:
    """More aggressive cleaning for non-compliant JSON."""
    # Replace single quotes with double quotes for keys/values
    # This is risky but often helps with non-compliant LLMs
    cleaned = s
    # Keys: 'key': -> "key":
    cleaned = re.sub(r"\'(\w+)\'\s*:", r'"\1":', cleaned)
    # String values: : 'value' -> : "value"
    cleaned = re.sub(r":\s*\'(.*?)\'(?=\s*[,\}])", r': "\1"', cleaned)

    # Remove trailing commas before closing braces/brackets
    cleaned = re.sub(r",\s*\}", "}", cleaned)
    cleaned = re.sub(r",\s*\]", "]", cleaned)
    return cleaned
