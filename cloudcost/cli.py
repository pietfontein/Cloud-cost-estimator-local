from __future__ import annotations
import argparse, json
from pathlib import Path
from typing import Dict, Any
from .parser_tf import parse_terraform
from .pricing import PricingDB
from .estimator import estimate
from .report import print_summary, save_csv, save_json

def load_mapping(path: str) -> Dict[str, Any]:
    import json as _json
    with open(path, 'r', encoding='utf-8') as f:
        return _json.load(f)

def main():
    ap = argparse.ArgumentParser(description='Cloud Cost Estimator (Local Data)')
    sub = ap.add_subparsers(dest='cmd', required=True)

    ep = sub.add_parser('estimate', help='Estimate monthly costs')
    ep.add_argument('--path', required=True, help='Path to IaC directory (Terraform)')
    ep.add_argument('--provider', default='aws', choices=['aws','azure','gcp'])
    ep.add_argument('--region', default='us-east-1')
    ep.add_argument('--usage', default=None, help='Path to usage.json (optional)')
    ep.add_argument('--out', default='report.csv', help='Path to save CSV report')
    ep.add_argument('--json-out', default='report.json', help='Path to save JSON report')
    args = ap.parse_args()

    root = Path(__file__).resolve().parent.parent
    mapping_path = root / 'mappings' / f'terraform_{args.provider}.json'
    pricing_dir = root / 'cost_data'
    mapping = load_mapping(str(mapping_path))
    pricing = PricingDB(str(pricing_dir))

    usage: Dict[str, Any] = {}
    if args.usage:
        with open(args.usage, 'r', encoding='utf-8') as f:
            usage = json.load(f)

    if args.provider == 'aws':
        resources = parse_terraform(args.path)
    else:
        resources = []  # placeholder for future providers

    items, total = estimate(args.provider, args.region, resources, pricing, mapping, usage)
    print_summary(items, total)
    save_csv(args.out, items)
    save_json(args.json_out, items, total)

if __name__ == '__main__':
    main()
