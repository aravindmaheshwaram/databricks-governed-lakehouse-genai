-- Databricks notebook source
-- Phase 0: Unity Catalog objects for the project

CREATE SCHEMA IF NOT EXISTS workspace.bronze;
CREATE SCHEMA IF NOT EXISTS workspace.silver;
CREATE SCHEMA IF NOT EXISTS workspace.gold;
CREATE SCHEMA IF NOT EXISTS workspace.config;

-- COMMAND ----------

CREATE VOLUME IF NOT EXISTS workspace.bronze.landing;

-- COMMAND ----------

SHOW SCHEMAS IN workspace;
