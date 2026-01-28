# Quant Internship Assignment - BankNifty Options Analysis

## Overview
This project automates the retrieval and processing of high-frequency options data. It fetches raw Parquet data from Cloudflare R2, resamples it into 5-minute OHLC candles, and calculates technical indicators (Fibonacci Pivots).

## Features
- **Automated Ingestion:** Uses `boto3` to programmatically fetch data (no manual CLI tools required).
- **Parquet Processing:** Handles binary Parquet format efficiently using PyArrow.
- **Resampling Logic:** Converts 1-minute ticks/candles into standard 5-minute OHLC format.
- **Technical Analysis:** Calculates Fibonacci Pivot Points, Resistance (R1-R3), and Support (S1-S3) levels.

## Tech Stack
- **Python 3.10+**
- **Pandas:** For time-series resampling and data manipulation.
- **Boto3:** For AWS S3 / Cloudflare R2 connectivity.
- **PyArrow:** For reading Parquet files.

## Logic Explanation
1. **Filtering:** Data is filtered strictly for `2024-01-10`.
2. **Resampling:** - Open: First value
   - High: Max value
   - Low: Min value
   - Close: Last value
3. **Fibonacci Pivots:** Calculated using the full day's High, Low, and Close.
