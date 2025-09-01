from __future__ import annotations
import json
import re
from pathlib import Path
from typing import Dict, List, Any, Iterable
from .utils import parse_kv_lines

Resource = Dict[str, Any]

def _extract_hcl_resources(text: str) -> List[Resource]:
    resources: List[Resource] = []
    i = 0
    n = len(text)
    while True:
        m = re.search(r'\bresource\s+"([^"]+)"\s+"([^"]+)"\s*\{', text[i:])
        if not m:
            break
        res_type = m.group(1)
        res_name = m.group(2)
        start = i + m.end()  # position after '{'
        # find matching closing brace for this block
        brace = 1
        j = start
        while j < n and brace > 0:
            if text[j] == '{':
                brace += 1
            elif text[j] == '}':
                brace -= 1
            j += 1
        body = text[start:j-1]
        attrs = parse_kv_lines(body)
        resources.append({
            'type': res_type,
            'name': res_name,
            'attributes': attrs
        })
        i = j
    return resources

def _extract_json_resources(obj: Dict[str, Any]) -> List[Resource]:
    resources: List[Resource] = []
    res_root = obj.get('resource', {})
    if isinstance(res_root, dict):
        for rtype, defs in res_root.items():
            if isinstance(defs, dict):
                for rname, rattrs in defs.items():
                    resources.append({
                        'type': rtype,
                        'name': rname,
                        'attributes': rattrs if isinstance(rattrs, dict) else {}
                    })
    return resources

def parse_terraform(path: str | Path) -> List[Resource]:
    path = Path(path)
    resources: List[Resource] = []
    files: Iterable[Path] = list(path.rglob('*.tf')) + list(path.rglob('*.tf.json'))
    for p in files:
        try:
            if p.suffix == '.json':
                with open(p, 'r', encoding='utf-8') as f:
                    obj = json.load(f)
                resources.extend(_extract_json_resources(obj))
            else:
                with open(p, 'r', encoding='utf-8') as f:
                    text = f.read()
                resources.extend(_extract_hcl_resources(text))
        except Exception as e:
            # Keep going even if one file fails
            print(f"[WARN] Failed to parse {p}: {e}")
    return resources
