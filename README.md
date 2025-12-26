# Stock Data Fetcher

A simple Python script to fetch historical adjusted close prices for multiple stock tickers using `yfinance`. It supports batch processing and can merge all data into a single CSV file with a side-by-side layout.

## Features

- **Batch Processing**: Reads tickers and settings from `list.txt`.
- **Flexible Settings**: Supports multiple combinations of Period (e.g., 5Y, 3Y) and Frequency (Daily, Weekly, Monthly).
- **Rich Metadata**: output includes:
    - **Date**: Independent date column for each ticker (avoids alignment issues).
    - **Adj Close**: Adjusted close price.
    - **Market Cap**: Current market capitalization.
    - **Company Name**: Name of the company.
- **Merged Output**: Option to combine all results into a single CSV file arranged side-by-side.

## Requirements

- Python 3.x
- `pandas`
- `yfinance`

Install dependencies via:
```bash
pip install -r requirements.txt
```

## Usage

1.  **Prepare `list.txt`**:
    - **Line 1**: Space-separated list of tickers (e.g., `AAPL MSFT 005930.KS`).
    - **Subsequent Lines**: Space-separated `Period` and `Frequency` (e.g., `5Y Monthly`).
    
    **Example `list.txt`**:
    ```text
    AAPL MSFT 005930.KS
    5Y Monthly
    3Y Weekly
    ```

2.  **Run the script**:

    - **Standard Mode** (Separate CSVs for each ticker/setting):
      ```bash
      python fetch_stock_data.py
      ```

    - **Merged Mode** (One single side-by-side CSV):
      ```bash
      python fetch_stock_data.py --merged
      ```

## Output Format

### Merged CSV (`merged_stock_data_YYYYMMDDHHMMSS.csv`)
Data is stacked side-by-side for each ticker to preserve independent trading days.

| (Blank) | Date | Adj Close | Market Cap | Company Name | Date | Adj Close | ... |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **0** | 2021-01-01 | 150.00 | 2.5T | Apple Inc. | 2021-01-02 | 300.00 | ... |
| **1** | 2021-02-01 | 155.00 | 2.5T | 5Y | 2021-01-09 | 310.00 | ... |
| **2** | ... | ... | ... | Monthly | ... | ... | ... |

*Note: The 4th column for each ticker also contains the Period and Frequency metadata in the first few rows.*
