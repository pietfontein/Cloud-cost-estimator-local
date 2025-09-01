# Cloud Cost Estimator (Local Data)

A dependency-free Python CLI that estimates monthly cloud costs from **Terraform IaC** files using **local CSV pricing** (no internet required).  
Tested with Python 3.10+ and standard library only.

**Highlights**
- Parses Terraform HCL (`.tf`) and Terraform JSON (`.tf.json`) for a practical subset of AWS resources.
- Uses local pricing CSVs stored in `cost_data/` — easy to edit for your environment.
- No third-party Python packages or network access required.
- Outputs a human-readable console summary **and** CSV/JSON reports.
- Safe defaults with a `usage.json` file to capture workload-dependent metrics (e.g., S3 storage, Lambda invocations, data transfer).

> ✨ Initial focus is **AWS** resources commonly seen in small/medium stacks. Extendable to Azure/GCP by updating mappings and CSVs.

---

## Quick Start (TL;DR)

```bash
# 1) Unzip the project
unzip cloud-cost-estimator-local.zip
cd cloud-cost-estimator-local

# 2) Run the sample estimate (AWS Terraform)
python cloudcost/cli.py estimate   --path samples/terraform_aws   --provider aws   --region us-east-1   --usage samples/terraform_aws/usage.json   --out report.csv

# 3) See outputs
# - Console summary
# - report.csv in the project root
# - report.json in the project root
```

---

## What It Calculates

- **EC2 instances** (`aws_instance`): on‑demand Linux hourly rate → monthly (730 hours)
- **EBS volumes** (`aws_ebs_volume`, `root_block_device` on instances): GB‑month by type (gp3/gp2)
- **S3 buckets** (`aws_s3_bucket`): from `usage.json` storage GB and request counts
- **Application Load Balancer** (`aws_lb` with `load_balancer_type = "application"`): hourly
- **RDS (MySQL)** (`aws_db_instance`): hourly by instance class
- **Lambda** (`aws_lambda_function`): requests + GB‑seconds from `usage.json`
- **Data Transfer Out** (Internet): from `usage.json` GB out

> 🧮 Monthly hours fixed at **730**. Prices are **sample/demo** values; update `cost_data/aws.csv` to match your negotiated rates/regions.

---

## Supported IaC & Files

- **Terraform HCL (`.tf`)** – basic parser included (no external libs)
- **Terraform JSON (`.tf.json`)** – standard `json` parsing
- **Usage overrides** – JSON at `--usage` (see `samples/terraform_aws/usage.json`)

> ⚠️ CloudFormation YAML is not parsed in this starter (no PyYAML). If needed, export your CFN to JSON or convert YAML → JSON first and point the tool at the JSON files.

---

## Step-by-Step: Point at Your IaC and Estimate Costs

1. **Prepare your IaC folder** (Terraform `.tf` or `.tf.json`).
2. **Set provider/region**:
   - This starter ships with **AWS us-east-1** sample prices only.
   - Edit `cost_data/aws.csv` to add more regions or change numbers.
3. **Create a `usage.json`** (optional but recommended):
   - Provide workload-dependent values (S3 storage GB, Lambda requests, avg duration, internet egress GB).
   - Use the resource address format `resource_type.resource_name` for per‑resource usage.
4. **Run the CLI**:

   ```bash
   python cloudcost/cli.py estimate      --path YOUR_IAC_DIR      --provider aws      --region us-east-1      --usage YOUR_USAGE.json      --out report.csv
   ```

5. **Open outputs**:
   - `report.csv` – per-resource monthly cost breakdown
   - `report.json` – same info as JSON
   - Console shows a summary table and grand total

---

## Usage File Schema (`usage.json`)

Top-level keys can be **global** or **resource-specific**.

```json
{
  "data_transfer_gb_out": 200,
  "s3_default": { "storage_gb": 500, "monthly_requests_millions": 1 },
  "lambda_default": { "monthly_requests": 1000000, "avg_duration_ms": 100 },

  "aws_s3_bucket.assets": { "storage_gb": 800 },
  "aws_lambda_function.fn": { "monthly_requests": 2000000, "avg_duration_ms": 120 }
}
```

- `data_transfer_gb_out`: Internet egress, applied once to the stack.
- `s3_default`: default applied to all S3 buckets unless overridden per‑resource.
- `lambda_default`: default applied to all Lambda functions unless overridden per‑resource.
- `aws_s3_bucket.NAME`: per‑bucket override.
- `aws_lambda_function.NAME`: per‑function override.

---

## Extend/Customize

- **Add instance types** or regions: edit `cost_data/aws.csv`
- **Add new services**: add new pricing keys and implement small cost functions in `cloudcost/estimator.py`
- **Support other IaC**: add new parsers under `cloudcost/` and map to the same estimator API.

---

## No External Dependencies

- Uses only the Python standard library. No `pip install` required.
- If you want to parse YAML, add `pyyaml` and a tiny adapter in `parser_tf.py` (guide comments included).

---

## Limitations (and why)

- HCL parsing is pragmatic (regex + brace matching) and covers common patterns; deeply dynamic expressions or modules aren’t evaluated.
- Prices are example values for demonstration. Always replace with your real price sheet.
- Resource coverage is intentionally small but easy to grow.

---

## Project Tree

```
cloud-cost-estimator-local/
├─ cloudcost/
│  ├─ __init__.py
│  ├─ cli.py
│  ├─ estimator.py
│  ├─ parser_tf.py
│  ├─ pricing.py
│  ├─ report.py
│  └─ utils.py
├─ cost_data/
│  ├─ aws.csv
│  ├─ azure.csv
│  └─ gcp.csv
├─ mappings/
│  ├─ terraform_aws.json
│  ├─ terraform_azure.json
│  └─ terraform_gcp.json
├─ samples/
│  └─ terraform_aws/
│     ├─ main.tf
│     └─ usage.json
├─ LICENSE
└─ README.md
```

---

## Troubleshooting

- **No resources detected**: ensure files end with `.tf` or `.tf.json` and include `resource "..." "..." { ... }` blocks.
- **Unknown instance type**: add the key to `cost_data/aws.csv` (e.g., `EC2_m5_large_per_hour`).
- **Non‑AWS resources**: extend mappings and `estimator.py`, and add prices to `azure.csv`/`gcp.csv`.

---

## License

MIT – see `LICENSE`.
