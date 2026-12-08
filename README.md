# Governed Lakehouse + GenAI Assistant on Databricks

An end-to-end Databricks medallion lakehouse (Bronze → Silver → Gold) for a food manufacturer selling to retailers. It covers data engineering, data governance with Unity Catalog, CI/CD, and Generative AI: governed margin reporting on Delta Lake, an AI/BI Genie assistant for numbers questions, and a RAG (retrieval-augmented generation) assistant for policy questions.

**Tech stack:** Databricks · Unity Catalog · Delta Lake · Lakeflow Declarative Pipelines (Delta Live Tables) · Auto Loader · PySpark · SQL · AI/BI Dashboards · Genie · LLM embeddings · Databricks Asset Bundles · GitHub Actions · pytest

## What it demonstrates

| Area | What's built |
|---|---|
| Ingestion | Auto Loader on CSV/JSON files in a Unity Catalog volume, driven by a metadata config table (YAML → `config.ingestion_feeds`) |
| Pipelines | Lakeflow Declarative Pipelines (DLT): Bronze → Silver → Gold, data quality expectations, AUTO CDC / change data capture (SCD Type 1 products, SCD Type 2 customers) |
| Gold model | `fact_product_margin` (order date × product × customer) with a point-in-time join to customer history, `dim_customer` |
| Governance | Row filter by region and column masks on cost/margin, using Unity Catalog groups |
| AI/BI | Dashboard + Genie space with instructions, measures and trusted SQL examples |
| GenAI / RAG | Policy documents chunked and embedded with `databricks-gte-large-en`; answers by Llama 3.3 70B with cited sources and an evaluation set |
| CI/CD | Databricks Asset Bundles + GitHub Actions: tests and validation on every PR, auto-deploy to dev, manual deploy to qa/prod (prod needs approval) |
| Testing | 24 pytest unit tests (config validation, margin logic, chunking and similarity) |

## Architecture

![Architecture](docs/images/architecture.png)

Diagram source: `docs/architecture.mmd` (Mermaid).

## Environments

| Level | Pattern | This project |
|---|---|---|
| Catalog | `<domain>_<env>` | `manufacturing_dev`, `manufacturing_qa`, `manufacturing_prod` |
| Schema | layer / purpose | `bronze`, `silver`, `gold`, `config`, `governance`, `genai` |
| Volume | landing zone | `<catalog>.bronze.landing` |

Environments are separated by catalog within one workspace. The same bundle deploys to each target; only the catalog changes.

## Results

| Check | Result |
|---|---|
| Pipeline (dev and qa) | 200 customers (230 SCD2 versions), 80 products, 3.5K order lines, 105 returns |
| Data quality | 28 planted bad rows dropped by expectations |
| Dev vs QA totals | Identical: net revenue $671,548.67, gross margin $209,838.49 |
| Genie validation | 6/6 test questions pass (see `dashboards/genie_space.md`) |
| RAG retrieval hit@1 | 14/14 |
| RAG answer accuracy | 14/14, plus 2/2 out-of-scope questions refused |

## Screenshots

### Pipeline (Bronze → Silver → Gold)

![Pipeline (Bronze → Silver → Gold)](docs/images/pipeline.png)

### Job run (qa)

![Job run (qa)](docs/images/job_qa.png)

### AI/BI dashboard

![AI/BI dashboard](docs/images/dashboard.png)

### Data quality

![Data quality](docs/images/data_quality.png)

### Genie

![Genie](docs/images/genie.png)

### RAG evaluation

![RAG evaluation](docs/images/rag_eval.png)

### CI/CD (GitHub Actions)

![CI/CD (GitHub Actions)](docs/images/github_actions.png)

## Design decisions

- **Metadata-driven ingestion.** New feeds are added in `config/tables.yml`, not in pipeline code.
- **Point-in-time join.** Revenue is reported by the customer's region at order time; the current-region view is a separate, explicit join.
- **Group-based policies.** Row filters and masks call `is_account_group_member`, so Genie and the dashboard need no entitlement table.
- **Retrieval on a Delta table.** With 14 chunks, cosine similarity in Python is enough; Vector Search is the production option at scale.
- **Deterministic synthetic data.** Pinned Faker version and a private seeded RNG, so every environment gets the same data.

## Repo structure

```
├── setup/                 ← catalog, schemas and volume
├── data_generator/        ← synthetic data (Faker)
├── config/                ← ingestion config (YAML) and loader
├── pipelines/             ← bronze, silver, gold + shared transforms
├── governance/            ← row filter and column mask functions
├── monitoring/            ← data quality, pipeline events, SCD2 and access checks
├── dashboards/            ← AI/BI dashboard export + Genie configuration
├── genai/                 ← policy docs, index build, assistant + evaluation
├── tests/                 ← pytest unit tests
├── resources/             ← bundle job and pipeline definitions
├── .github/workflows/     ← CI/CD
└── databricks.yml         ← Asset Bundle targets (dev, qa, prod)
```

## How to run

Prerequisites: a Databricks workspace with Unity Catalog and serverless compute.

1. Clone this repo into Databricks as a Git folder (Workspace → Create → Git folder).
2. Create these groups (Settings → Identity and access → Groups) and add yourself to `margin_admins`:
   `margin_admins`, `finance_analysts`, `region_midwest`, `region_northeast`, `region_southeast`, `region_west`.
   Without a group, the row filter returns no rows and cost and margin are masked.
3. In `databricks.yml`, replace the `host` URL in each target with your workspace URL.
4. Open the Web Terminal in the repo folder, then deploy and run the job:
   ```
   databricks bundle deploy -t dev
   databricks bundle run lakehouse_job -t dev
   ```
   The job takes about 6 minutes. It creates the catalog, policies and config, generates the data, runs the pipeline, builds the policy index and runs the RAG evaluation.
5. Check the result:
   ```sql
   SELECT ROUND(SUM(net_revenue), 2) AS net_revenue
   FROM manufacturing_dev.gold.fact_product_margin;   -- expected 671548.67
   ```
6. Import the dashboard from `dashboards/` and set up the Genie space as described in `dashboards/genie_space.md`.

CI/CD (optional): add `DATABRICKS_HOST` and `DATABRICKS_TOKEN` as GitHub repository secrets, and create `qa` and `prod` environments (prod with a required reviewer).

## Data

All data is generated by `data_generator/` (Python + Faker).