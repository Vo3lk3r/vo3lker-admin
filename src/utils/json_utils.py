import ast
import json
import logging
import re
from typing import Any

logger = logging.getLogger("JsonUtils")


def parse_json_robustly(text: str) -> dict[str, Any] | None:
    """
    Robustly extracts and parses JSON from LLM output.
    Handles markdown wrappers, comments, single quotes, and trailing commas.
    """
    if not text:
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
        return json.loads(text)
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
            return json.loads(cleaned_block)
        except Exception:
            continue

    # Fallback to the old "first { to last }" method if regex failed
    start_brace = text.find("{")
    end_brace = text.rfind("}")

    if start_brace != -1 and end_brace != -1 and end_brace > start_brace:
        json_str = text[start_brace : end_brace + 1]
    else:
        # Try finding array if no object
        start_bracket = text.find("[")
        end_bracket = text.rfind("]")
        if start_bracket != -1 and end_bracket != -1 and end_bracket > start_bracket:
            json_str = text[start_bracket : end_bracket + 1]
        else:
            json_str = text

    # 5. Clean common LLM artifacts
    json_str = _clean_json_string(json_str)

    # 6. Try parsing again after cleaning
    try:
        return json.loads(json_str)
    except json.JSONDecodeError:
        pass

    # 7. Advanced: Handle single quotes and trailing commas
    try:
        cleaned = _aggressive_clean(json_str)
        return json.loads(cleaned)
    except Exception:
        # 8. Final attempt: literal_eval
        try:
            # literal_eval handles single quotes and True/False/None natively
            data = ast.literal_eval(json_str)
            if isinstance(data, (dict, list)):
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
