import yfinance as yf
import pandas as pd
import os
import argparse
from datetime import datetime

def fetch_stock_data(ticker, period, interval, save_csv=True):
    """
    Fetches historical stock data for a given ticker, period, and interval.
    
    Args:
        ticker (str): The stock ticker symbol (e.g., '005930.KS').
        period (str): The period to download (e.g., '5Y', '3Y', '6M').
        interval (str): The data interval ('Daily', 'Weekly', 'Monthly').
        save_csv (bool): Whether to save individual CSV files.
        
    Returns:
        pd.DataFrame or None: Returns the DataFrame if save_csv is False, else None.
    """
    
    # Map friendly interval names to yfinance interval format
    interval_map = {
        'Daily': '1d',
        'Weekly': '1wk',
        'Monthly': '1mo'
    }
    
    if interval not in interval_map:
        print(f"Skipping {ticker}: Invalid interval '{interval}'. Must be one of 'Daily', 'Weekly', 'Monthly'.")
        return None
    
    yf_interval = interval_map[interval]
    
    print(f"Fetching data for {ticker} over {period} with {interval} frequency...")
    
    try:
        # Fetch data
        stock = yf.Ticker(ticker)
        history = stock.history(period=period, interval=yf_interval)
        
        if history.empty:
            print(f"No data found for {ticker}. Please check the ticker symbol and try again.")
            return None

        # In recent yfinance, history() by default has auto_adjust=True.
        # So 'Close' is Adjusted Close.
        
        data_to_save = history[['Close']].rename(columns={'Close': 'Adj Close'})
        
        # Sort index just in case, though usually sorted
        data_to_save = data_to_save.sort_index()

        # Format index to YYYY-MM-DD
        if isinstance(data_to_save.index, pd.DatetimeIndex):
            data_to_save.index = data_to_save.index.strftime('%Y-%m-%d')
        else:
            print(f"Index is not DatetimeIndex: {type(data_to_save.index)}")
            # Attempt to convert
            data_to_save.index = pd.to_datetime(data_to_save.index).strftime('%Y-%m-%d')

        # --- Add Requested Metadata ---
        try:
            info = stock.info
            
            market_cap = info.get('marketCap', 'N/A')
            company_name = info.get('longName', info.get('shortName', ticker))
            
            # 3rd Column: Market Cap (Current)
            data_to_save['Market Cap'] = market_cap
            
            # 4th Column:
            # Header (Row 1): Company Name
            # Row 2 (Data 1): Period
            # Row 3 (Data 2): Frequency
            
            # Create column with Company Name as header, initialize with empty strings
            data_to_save[company_name] = ""
            
            # Ensure we have enough rows to write metadata
            if len(data_to_save) >= 2:
                # pandas iloc uses integer position (0-based)
                # First data row (Row 2 in Excel) -> index 0
                data_to_save.iloc[0, data_to_save.columns.get_loc(company_name)] = period
                # Second data row (Row 3 in Excel) -> index 1
                data_to_save.iloc[1, data_to_save.columns.get_loc(company_name)] = interval
            else:
                 print(f"Warning: Not enough data points to add full metadata for {ticker}")

        except Exception as e_meta:
             print(f"Error fetching metadata for {ticker}: {e_meta}")
             # Add placeholder columns if metadata fetch fails
             data_to_save['Market Cap'] = 'Error'
             data_to_save['Metadata Error'] = str(e_meta)
        
        if save_csv:
            # Generate filename
            filename = f"{ticker}_{period}_{interval}.csv"
            
            # Save to CSV
            data_to_save.to_csv(filename)
            print(f"Successfully saved data to {filename}")
            return None
        else:
            # If merging, we might want to prefix columns with ticker to avoid collision
            # But the requirement says "columns separated", implying side-by-side.
            # Using MultiIndex or refactoring column names is better.
            # Let's prefix columns with ticker for clarity in merged output
            # Actually, standard concat axis=1 will align by index (Date).
            # Duplicate column names (like 'Adj Close') will handle automatically by suffixing or we rename.
            # Let's rename columns to include ticker.
            
            # Renaming columns for merged output clarity
            # Structure: Ticker_Adj Close, Ticker_Market Cap, Ticker_CompanyName ...
            # But user asked for specific 3rd/4th columns.
            # If we merge, we repeat this structure for each ticker?
            # "Same csv file, separate columns, put the list all in"
            # So: Date | Ticker1_Data... | Ticker2_Data...
            
            # To keep it simple and clean for concat:
            # We will use MultiIndex columns or just use the dataframe as is, 
            # and let pd.concat handle it. pd.concat([df1, df2], axis=1)
            # If we want to identify which ticker, we should probably add a top level column or rename.
            
            # Let's return the dataframe with columns prefixed by Ticker to be safe
            # Or better, just return as is and let the merger handle keys.
            return data_to_save

    except Exception as e:
        print(f"ERROR_DETAILS for {ticker}: {repr(e)}")
        return None

def process_list_file(filename="list.txt", merged=False):
    """
    Reads tickers and settings from a file and fetches data.
    """
    if not os.path.exists(filename):
        print(f"Error: {filename} not found.")
        return

    with open(filename, 'r') as f:
        lines = [line.strip() for line in f if line.strip()]

    if not lines:
        print("Error: list.txt is empty.")
        return

    # Line 1: Tickers
    tickers = lines[0].split()
    print(f"Found tickers: {tickers}")

    # Subsequent lines: Period Frequency pairs
    settings = []
    for line in lines[1:]:
        parts = line.split()
        if len(parts) >= 2:
            period = parts[0]
            interval = parts[1]
            settings.append((period, interval))
        else:
            print(f"Skipping invalid setting line: {line}")

    if not settings:
        print("Error: No valid Period/Interval settings found.")
        return

    print(f"Found settings: {settings}")

    data_frames = []

    # Loop through all combinations
    for period, interval in settings:
        print(f"\n--- Processing Period: {period}, Interval: {interval} ---")
        for ticker in tickers:
            df = fetch_stock_data(ticker, period, interval, save_csv=not merged)
            if merged and df is not None:
                # Reset index to make Date a column so it's included side-by-side
                df = df.reset_index()
                # Ensure the column name is 'Date'
                if 'Date' not in df.columns and 'index' in df.columns:
                     df = df.rename(columns={'index': 'Date'})
                elif df.columns[0] == 'index':
                     df = df.rename(columns={'index': 'Date'})
                     
                data_frames.append(df)

    if merged and data_frames:
        print("\nMerging data...")
        # Concatenate all dataframes along columns (axis=1).
        # Since we reset_index(), they align by row number (0, 1, 2...), effectively placing them side-by-side.
        merged_df = pd.concat(data_frames, axis=1)
        
        # Generate merged filename
        timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
        merged_filename = f"merged_stock_data_{timestamp}.csv"
        
        merged_df.to_csv(merged_filename)
        print(f"Successfully saved merged data to {merged_filename}")
    elif merged:
        print("Warning: No data fetched to merge.")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Fetch historical stock data.")
    # Optional arguments
    parser.add_argument("--merged", action="store_true", help="Merge output into a single CSV file.")
    
    # We still want to support the old direct arguments if user provides them?
    # The requirement changed to reading from list.txt primarily.
    # The previous main simple called process_list_file without args.
    # But let's check if user provides arguments to maintain backward compatibility if desired,
    # OR just stick to list.txt as per recent instruction.
    # The recent instruction implies list.txt is the mode.
    # But I should probably keep the direct mode if arguments are provided? 
    # Let's keep it simple and focus on list.txt as primary, but allow args if I want to be robust.
    # Actually, the user's previous request replaced the main to ONLY use process_list_file.
    # So I will continue with that pattern.
    
    args = parser.parse_args()
    
    process_list_file(merged=args.merged)
