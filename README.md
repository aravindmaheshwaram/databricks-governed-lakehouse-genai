# Governed Lakehouse + GenAI Assistant on Databricks

An end-to-end reference project on **Databricks Free Edition** for a fictional food manufacturer selling to retailers. It builds governed margin reporting and adds an AI assistant that answers both numbers questions and policy questions

> All data in this repo is **synthetic** (generated with Python + Faker). No real company data, code or table names are used.

## What it demonstrates

| Area | What's built |
|---|---|
| Ingestion | Auto Loader on CSV/JSON files in a Unity Catalog Volume, driven by a metadata config table |
| Pipelines | Lakeflow Declarative Pipelines: Bronze → Silver → Gold, data quality expectations, AUTO CDC (SCD Type 2) for customers |
| Gold model | `fact_product_margin` (date × product × customer) |
| Governance | Unity Catalog grants, column mask on cost, row filter by region, tags |
| AI/BI | Dashboard + Genie space with trusted SQL |
| GenAI / RAG | Retrieval over policy documents (pricing rules, returns policy) + a simple agent |
| CI/CD | Databricks Asset Bundles + GitHub Actions (dev → prod) |
| Orchestration | Lakeflow Jobs with for-each over the config table |

## Naming conventions

| Level | Pattern | This project |
|---|---|---|
| Catalog | `<domain>_<env>` | `manufacturing_dev` (prod: `manufacturing_prod`) |
| Schema | medallion layer | `bronze`, `silver`, `gold`, `config` |
| Volume | landing zone | `manufacturing_dev.bronze.landing` |

## Architecture

_Diagram coming soon._

```
landing volume (CSV/JSON)
      │  Auto Loader
      ▼
  BRONZE  ──expectations──▶  SILVER (SCD2 customers)  ──▶  GOLD fact_product_margin
                                                              │
                                   Unity Catalog masks / row filters
                                                              │
                                     AI/BI Dashboard · Genie · RAG assistant
```

## Repo structure

```
├── setup/                 ← catalog, schemas and volume (run first)
├── data_generator/        ← synthetic data (Faker)
├── config/                ← metadata-driven ingestion config
├── pipelines/             ← Lakeflow Declarative Pipelines
├── governance/            ← grants, masks, row filters
├── genai/                 ← chunking, embeddings, vector index, agent
├── dashboards/            ← AI/BI dashboard export + Genie instructions
├── tests/                 ← PyTest for transformations
├── .github/workflows/     ← CI: tests + bundle validate/deploy
└── databricks.yml         ← Asset Bundle (added in week 2)
```

## How to run

1. Clone this repo into Databricks as a **Git folder** (Workspace → Create → Git folder).
2. Run `setup/00_setup_catalog` to create the `manufacturing_dev` catalog, schemas and landing volume.
3. Run `data_generator/generate_data` to write 7 days of synthetic files.
4. _Pipeline, governance and GenAI steps are added as the project progresses._

## Progress

- [x] Repo structure
- [ ] Synthetic data generator
- [ ] Config table + Bronze (Auto Loader)
- [ ] Silver (expectations, SCD2) + Gold
- [ ] Governance (masks, row filters, grants)
- [ ] AI/BI dashboard + Genie space
- [ ] Asset Bundle + GitHub Actions
- [ ] RAG assistant over policy docs
- [ ] Architecture diagram + screenshots
