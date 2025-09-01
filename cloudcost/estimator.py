from __future__ import annotations
import json
from typing import Dict, Any, List, Tuple
from .pricing import PricingDB
from .utils import HOURS_PER_MONTH

# Types
Resource = Dict[str, Any]
LineItem = Dict[str, Any]

def _get(attr: Dict[str, Any], key: str, default=None):
    return attr.get(key, default)

def _get_nested_block(attr: Dict[str, Any], block_name: str) -> Dict[str, Any] | None:
    raw = attr.get(block_name)
    if isinstance(raw, dict):
        return raw
    if isinstance(raw, str):
        # crude parse of nested block content
        # support simple "key = value" pairs inside the nested block
        d: Dict[str, Any] = {}
        for line in raw.splitlines():
            if '=' in line:
                k, v = line.split('=', 1)
                k = k.strip()
                v = v.strip().strip('"')
                # try number
                try:
                    if '.' in v:
                        d[k] = float(v)
                    else:
                        d[k] = int(v)
                except Exception:
                    d[k] = v
        return d
    return None

# ---- Cost functions (AWS) ----

def cost_ec2_instance(res: Resource, pricing: PricingDB, region: str) -> List[LineItem]:
    attrs = res.get('attributes', {})
    instance_type = _get(attrs, 'instance_type') or _get(attrs, 'instance_type_override')
    if not instance_type:
        return [{
            'resource': f"{res['type']}.{res['name']}",
            'detail': 'EC2 (unknown instance_type)',
            'monthly_cost': 0.0,
            'notes': 'No instance_type found; set instance_type in IaC.'
        }]
    key = f"EC2_{instance_type}_per_hour"
    price = pricing.get('aws', region, key, default=0.0)
    monthly = price * HOURS_PER_MONTH

    items: List[LineItem] = [{
        'resource': f"{res['type']}.{res['name']}",
        'detail': f'EC2 {instance_type} @hour * 730',
        'monthly_cost': monthly,
        'notes': key
    }]

    # root_block_device (optional)
    rbd = _get_nested_block(attrs, 'root_block_device')
    if rbd:
        size = rbd.get('volume_size', 0)
        vtype = rbd.get('volume_type', 'gp3')
        k = f"EBS_{vtype}_per_gb_month"
        p = pricing.get('aws', region, k, default=0.0)
        items.append({
            'resource': f"{res['type']}.{res['name']}",
            'detail': f'Root EBS {vtype} {size}GB @gb-month',
            'monthly_cost': p * float(size),
            'notes': k
        })
    return items

def cost_ebs_volume(res: Resource, pricing: PricingDB, region: str) -> List[LineItem]:
    attrs = res.get('attributes', {})
    size = float(_get(attrs, 'size', 0))
    vtype = _get(attrs, 'type', 'gp3')
    k = f"EBS_{vtype}_per_gb_month"
    p = pricing.get('aws', region, k, default=0.0)
    return [{
        'resource': f"{res['type']}.{res['name']}",
        'detail': f'EBS {vtype} {size}GB @gb-month',
        'monthly_cost': p * size,
        'notes': k
    }]

def cost_s3_bucket(res: Resource, pricing: PricingDB, region: str, usage: Dict[str, Any]|None=None) -> List[LineItem]:
    rid = f"{res['type']}.{res['name']}"
    u = usage.get(rid) if usage else None
    s3_def = usage.get('s3_default', {}) if usage else {}
    storage_gb = float((u or {}).get('storage_gb', (s3_def or {}).get('storage_gb', 0)))
    req_million = float((u or {}).get('monthly_requests_millions', (s3_def or {}).get('monthly_requests_millions', 0)))

    items: List[LineItem] = []
    if storage_gb > 0:
        p = pricing.get('aws', region, 'S3_Standard_per_gb_month', default=0.0)
        items.append({
            'resource': rid,
            'detail': f'S3 Standard {storage_gb} GB @gb-month',
            'monthly_cost': p * storage_gb,
            'notes': 'S3_Standard_per_gb_month'
        })
    if req_million > 0:
        p = pricing.get('aws', region, 'S3_Requests_per_million', default=0.0)
        items.append({
            'resource': rid,
            'detail': f'S3 Requests {req_million} million @million-requests',
            'monthly_cost': p * req_million,
            'notes': 'S3_Requests_per_million'
        })
    if not items:
        items.append({
            'resource': rid,
            'detail': 'S3 (no usage provided)',
            'monthly_cost': 0.0,
            'notes': 'Add storage_gb in usage.json'
        })
    return items

def cost_alb(res: Resource, pricing: PricingDB, region: str) -> List[LineItem]:
    attrs = res.get('attributes', {})
    lb_type = _get(attrs, 'load_balancer_type', 'application')
    if lb_type != 'application':
        # Only ALB covered by sample pricing
        return [{
            'resource': f"{res['type']}.{res['name']}",
            'detail': f'ELB type {lb_type} (unsupported in sample)',
            'monthly_cost': 0.0,
            'notes': 'Add pricing key for NLB/GLB if needed'
        }]
    p = pricing.get('aws', region, 'ALB_per_hour', default=0.0)
    return [{
        'resource': f"{res['type']}.{res['name']}",
        'detail': 'ALB @hour * 730',
        'monthly_cost': p * HOURS_PER_MONTH,
        'notes': 'ALB_per_hour'
    }]

def cost_rds_instance(res: Resource, pricing: PricingDB, region: str) -> List[LineItem]:
    attrs = res.get('attributes', {})
    iclass = _get(attrs, 'instance_class')
    engine = _get(attrs, 'engine', 'mysql')
    if not iclass:
        return [{
            'resource': f"{res['type']}.{res['name']}",
            'detail': 'RDS (unknown instance_class)',
            'monthly_cost': 0.0,
            'notes': 'Set instance_class in IaC.'
        }]
    key = f"RDS_{engine}_" + iclass + "_per_hour"
    p = pricing.get('aws', region, key, default=0.0)
    return [{
        'resource': f"{res['type']}.{res['name']}",
        'detail': f'RDS {engine} {iclass} @hour * 730',
        'monthly_cost': p * HOURS_PER_MONTH,
        'notes': key
    }]

def cost_lambda(res: Resource, pricing: PricingDB, region: str, usage: Dict[str, Any]|None=None) -> List[LineItem]:
    rid = f"{res['type']}.{res['name']}"
    attrs = res.get('attributes', {})
    memory_mb = float(_get(attrs, 'memory_size', 128))
    u = (usage or {}).get(rid, {})
    default = (usage or {}).get('lambda_default', {})
    monthly_requests = float(u.get('monthly_requests', default.get('monthly_requests', 0)))
    avg_ms = float(u.get('avg_duration_ms', default.get('avg_duration_ms', 0)))

    items: List[LineItem] = []
    if monthly_requests > 0:
        pr = pricing.get('aws', region, 'Lambda_per_million_requests', default=0.0)
        items.append({
            'resource': rid,
            'detail': f'Lambda requests {monthly_requests} @per million',
            'monthly_cost': pr * (monthly_requests / 1_000_000.0),
            'notes': 'Lambda_per_million_requests'
        })
    if monthly_requests > 0 and avg_ms > 0:
        gb_seconds = (memory_mb / 1024.0) * (avg_ms / 1000.0) * monthly_requests
        pg = pricing.get('aws', region, 'Lambda_gb_second', default=0.0)
        items.append({
            'resource': rid,
            'detail': f'Lambda GB-seconds ({gb_seconds:.0f})',
            'monthly_cost': pg * gb_seconds,
            'notes': 'Lambda_gb_second'
        })
    if not items:
        items.append({
            'resource': rid,
            'detail': 'Lambda (no usage provided)',
            'monthly_cost': 0.0,
            'notes': 'Add monthly_requests & avg_duration_ms in usage.json'
        })
    return items

def cost_data_transfer_out(_res: Resource, pricing: PricingDB, region: str, usage: Dict[str, Any]|None=None) -> List[LineItem]:
    gb = float((usage or {}).get('data_transfer_gb_out', 0))
    if gb <= 0:
        return []
    p = pricing.get('aws', region, 'DataTransfer_out_per_gb', default=0.0)
    return [{
        'resource': 'global.data_transfer_out',
        'detail': f'Internet egress {gb} GB @gb',
        'monthly_cost': p * gb,
        'notes': 'DataTransfer_out_per_gb'
    }]

# ---- Driver ----

def estimate(provider: str, region: str, resources: List[Resource], pricing: PricingDB, mapping: Dict[str, Any], usage: Dict[str, Any]|None=None) -> Tuple[List[LineItem], float]:
    items: List[LineItem] = []
    for r in resources:
        rtype = r.get('type')
        m = mapping.get(rtype)
        if not m:
            continue
        fn_name = m['cost_fn']
        if fn_name == 'cost_s3_bucket' or fn_name == 'cost_lambda':
            li = globals()[fn_name](r, pricing, region, usage)
        else:
            li = globals()[fn_name](r, pricing, region)
        items.extend(li)

    # global usage-based items
    if mapping.get('__global_data_transfer__'):
        items.extend(cost_data_transfer_out({'type':'global','name':'data_transfer'}, pricing, region, usage))

    total = sum(x['monthly_cost'] for x in items)
    return items, total
