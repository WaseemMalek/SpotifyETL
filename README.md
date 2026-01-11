# Spotify → Kaggle → BigQuery ETL Pipeline

## Overview
This project implements an end-to-end data engineering pipeline that:
- Extracts artist track metadata from the Spotify Web API
- Enriches tracks using a public Kaggle Spotify audio-features dataset
- Loads the transformed data into Google BigQuery for analytics

The pipeline demonstrates real-world ETL patterns including API ingestion, dataset joins, schema alignment, and cloud data warehouse loading.

## Tech Stack
- Python
- Spotify Web API
- KaggleHub
- Pandas
- Google BigQuery
- Google Cloud IAM (Service Accounts)

## Pipeline Steps
1. Authenticate with Spotify using Client Credentials
2. Fetch artist albums and tracks
3. Download and load Kaggle audio-features dataset
4. Join datasets on Spotify track ID
5. Persist output locally (CSV)
6. Load final dataset into BigQuery

## Example Use Case
The pipeline was tested using Drake as the artist due to coverage in the Kaggle dataset.
