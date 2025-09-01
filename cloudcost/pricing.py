from __future__ import annotations
import csv
from pathlib import Path
from typing import Dict, Tuple

PriceKey = Tuple[str, str, str]  # (provider, region, key)

class PricingDB:
    def __init__(self, data_dir: str):
        self.data_dir = Path(data_dir)
        self.rows: Dict[PriceKey, float] = {}
        self._load_csv(self.data_dir / 'aws.csv')
        # Azure/GCP placeholders exist but are empty by default
        for name in ('azure.csv','gcp.csv'):
            p = self.data_dir / name
            if p.exists():
                self._load_csv(p)

    def _load_csv(self, path: Path):
        if not path.exists():
            return
        with open(path, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            for r in reader:
                provider = r['provider'].strip()
                region = r['region'].strip()
                key = r['key'].strip()
                price = float(r['price'])
                self.rows[(provider, region, key)] = price

    def get(self, provider: str, region: str, key: str, default: float|None=None) -> float:
        price = self.rows.get((provider, region, key))
        if price is None:
            if default is None:
                raise KeyError(f'No price for {(provider, region, key)}')
            return default
        return price
