from __future__ import annotations
import csv, json
from typing import List, Dict, Any
from .utils import format_money

def print_summary(items: List[Dict[str, Any]], total: float) -> None:
    # Find column widths
    cols = ['resource','detail','monthly_cost']
    widths = {c: max(len(c), *(len(str(row[c])) for row in items)) for c in cols}
    widths['monthly_cost'] = max(widths['monthly_cost'], len('$0.00'))
    print('-' * (sum(widths.values()) + 8))
    print(f"{ 'RESOURCE'.ljust(widths['resource']) }  { 'DETAIL'.ljust(widths['detail']) }  {'MONTHLY'.rjust(widths['monthly_cost']) }")
    print('-' * (sum(widths.values()) + 8))
    for row in items:
        print(f"{ str(row['resource']).ljust(widths['resource']) }  { str(row['detail']).ljust(widths['detail']) }  { format_money(row['monthly_cost']).rjust(widths['monthly_cost']) }")
    print('-' * (sum(widths.values()) + 8))
    print(f"TOTAL: {format_money(total)}")

def save_csv(path: str, items: List[Dict[str, Any]]) -> None:
    with open(path, 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=['resource','detail','monthly_cost','notes'])
        w.writeheader()
        for row in items:
            w.writerow(row)

def save_json(path: str, items: List[Dict[str, Any]], total: float) -> None:
    with open(path, 'w', encoding='utf-8') as f:
        json.dump({'items': items, 'total_monthly': total}, f, indent=2)
