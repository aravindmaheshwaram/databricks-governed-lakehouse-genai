-- Databricks notebook source
-- Phase 0: Unity Catalog objects for the project
-- Cell 1: create the project catalog
CREATE CATALOG IF NOT EXISTS manufacturing_dev
COMMENT 'Governed lakehouse + GenAI project (dev)';

-- COMMAND ----------

-- Cell 2: medallion + config schemas
CREATE SCHEMA IF NOT EXISTS manufacturing_dev.bronze COMMENT 'Raw ingested data';
CREATE SCHEMA IF NOT EXISTS manufacturing_dev.silver COMMENT 'Cleansed, conformed data (SCD2 customers)';
CREATE SCHEMA IF NOT EXISTS manufacturing_dev.gold   COMMENT 'Business-ready models';
CREATE SCHEMA IF NOT EXISTS manufacturing_dev.config COMMENT 'Metadata-driven ingestion config';

-- COMMAND ----------

-- Cell 3: landing volume for raw files
CREATE VOLUME IF NOT EXISTS manufacturing_dev.bronze.landing
COMMENT 'Landing zone for synthetic CSV/JSON files';

-- COMMAND ----------

-- Cell 4: check
SHOW SCHEMAS IN manufacturing_dev;