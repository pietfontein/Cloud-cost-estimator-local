from __future__ import annotations
import re
from typing import Dict, Any

HOURS_PER_MONTH = 730

def parse_kv_lines(block: str) -> Dict[str, Any]:
    """Parse simple Terraform key=value lines in a block.
    - Works for strings, numbers, booleans.
    - Ignores nested blocks except returns their raw text under the nested block name.
    """
    result: Dict[str, Any] = {}
    i = 0
    n = len(block)
    # simple line-based approach with awareness of nested blocks
    while i < n:
        # skip whitespace/newlines
        while i < n and block[i] in " \t\r\n":
            i += 1
        if i >= n:
            break
        # capture identifier
        m = re.match(r"([A-Za-z0-9_\.\-]+)\s*=\s*", block[i:])
        if m:
            key = m.group(1)
            i += m.end()
            # capture value up to newline unless starts with quote or block
            if i < n and block[i] == '"':
                # string
                i += 1
                start = i
                while i < n and block[i] != '"':
                    # handle escaped quotes
                    if block[i] == '\\' and i+1 < n:
                        i += 2
                    else:
                        i += 1
                value = block[start:i]
                i += 1  # skip closing quote
                result[key] = value
            elif i < n and block[i] == '{':
                # nested block value
                brace = 1
                i += 1
                start = i
                while i < n and brace > 0:
                    if block[i] == '{':
                        brace += 1
                    elif block[i] == '}':
                        brace -= 1
                    i += 1
                nested = block[start:i-1].strip()
                result[key] = nested
            else:
                # bare value until newline or comment
                start = i
                while i < n and block[i] not in "\r\n#":
                    i += 1
                value = block[start:i].strip()
                # coerce
                if value.lower() in ("true","false"):
                    result[key] = value.lower() == "true"
                else:
                    try:
                        if '.' in value:
                            result[key] = float(value)
                        else:
                            result[key] = int(value)
                    except Exception:
                        result[key] = value
        else:
            # Could be a nested block like: ebs_block_device { ... }
            m2 = re.match(r"([A-Za-z0-9_\.\-]+)\s*\{", block[i:])
            if m2:
                name = m2.group(1)
                i += m2.end()
                brace = 1
                start = i
                while i < n and brace > 0:
                    if block[i] == '{':
                        brace += 1
                    elif block[i] == '}':
                        brace -= 1
                    i += 1
                nested = block[start:i-1].strip()
                result[name] = nested
            else:
                # skip to next line
                while i < n and block[i] not in "\r\n":
                    i += 1
                i += 1
    return result

def format_money(x: float) -> str:
    return f"${x:,.2f}"
