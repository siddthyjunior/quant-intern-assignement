import os
import boto3
import pandas as pd
from io import BytesIO

# --- CONFIGURATION ---
R2_ENDPOINT_URL = "https://cbabd13f6c54798a9ec05df5b8070a6e.r2.cloudflarestorage.com"
ACCESS_KEY = "5c8ea9c516abfc78987bc98c70d2868a"
SECRET_KEY = "0cf64f9f0b64f6008cf5efe1529c6772daa7d7d0822f5db42a7c6a1e41b3cadf"
BUCKET_NAME = "desiquant"
PREFIX = "data/candles/BANKNIFTY/2024-01-10/"
LOCAL_DOWNLOAD_DIR = "data_downloaded"
OUTPUT_DIR = "5min_candles"

# --- PART 1: DOWNLOAD DATA ---
def download_data():
    print("Step 1: Connecting to Cloud Storage...")
    s3_client = boto3.client(
        "s3",
        endpoint_url=R2_ENDPOINT_URL,
        aws_access_key_id=ACCESS_KEY,
        aws_secret_access_key=SECRET_KEY
    )
    
    if not os.path.exists(LOCAL_DOWNLOAD_DIR):
        os.makedirs(LOCAL_DOWNLOAD_DIR)

    print(f"Listing files in {BUCKET_NAME}/{PREFIX}")
    response = s3_client.list_objects_v2(Bucket=BUCKET_NAME, Prefix=PREFIX)
    
    downloaded_files = []
    
    if 'Contents' in response:
        for obj in response['Contents']:
            file_key = obj['Key']
            filename = os.path.basename(file_key)
            
            if not filename: continue
                
            local_path = os.path.join(LOCAL_DOWNLOAD_DIR, filename)
            
            # Only download if we haven't already (saves time)
            if not os.path.exists(local_path):
                print(f"Downloading {filename}...")
                s3_client.download_file(BUCKET_NAME, file_key, local_path)
            else:
                print(f"File {filename} already exists. Skipping download.")
                
            downloaded_files.append(local_path)
    else:
        print("No files found!")
        
    return downloaded_files

# --- PART 2: PROCESS CANDLES ---
def process_file(filepath):
    print(f"Processing {filepath}...")
    
    # --- FIX IS HERE: Use read_parquet instead of read_csv ---
    try:
        df = pd.read_parquet(filepath, engine='pyarrow')
    except Exception as e:
        print(f"CRITICAL ERROR reading {filepath}: {e}")
        return

    # 1. Standardize Column Names (Lowercase them)
    df.columns = [c.lower() for c in df.columns]
    
    # 2. Find Timestamp Column
    time_col = None
    for col in df.columns:
        if 'time' in col or 'date' in col:
            time_col = col
            break
            
    # Fallback if no specific name found
    if not time_col: 
        time_col = df.columns[0] 

    # 3. Filter for Jan 10th
    df[time_col] = pd.to_datetime(df[time_col])
    target_date = "2024-01-10"
    df = df[df[time_col].dt.date == pd.to_datetime(target_date).date()]
    
    if df.empty:
        print(f"Skipping {filepath} (No data for {target_date})")
        return

    # 4. Set Index for Resampling
    df = df.set_index(time_col)
    
    # 5. Resample to 5 Minutes
    # We map the columns dynamically
    agg_dict = {}
    if 'open' in df.columns: agg_dict['open'] = 'first'
    if 'high' in df.columns: agg_dict['high'] = 'max'
    if 'low' in df.columns: agg_dict['low'] = 'min'
    if 'close' in df.columns: agg_dict['close'] = 'last'
    
    # If columns are missing, we skip resampling to avoid crash
    if not agg_dict:
        print(f"Skipping {filepath} - could not find Open/High/Low/Close columns")
        return

    df_5min = df.resample('5min').agg(agg_dict)
    df_5min = df_5min.dropna()
    
    # 6. Save to CSV (Assignment Requirement)
    if not os.path.exists(OUTPUT_DIR):
        os.makedirs(OUTPUT_DIR)
        
    output_filename = os.path.basename(filepath).split('.')[0] + "_5min.csv"
    output_path = os.path.join(OUTPUT_DIR, output_filename)
    df_5min.to_csv(output_path)
    print(f"Saved: {output_path}")

    # --- PART 3: BONUS (Fibonacci) ---
    calculate_fibonacci_pivots(df, os.path.basename(filepath))

def calculate_fibonacci_pivots(daily_df, filename):
    # Check if we have the right columns
    if not {'high', 'low', 'close'}.issubset(daily_df.columns):
        return

    day_high = daily_df['high'].max()
    day_low = daily_df['low'].min()
    day_close = daily_df['close'].iloc[-1]
    
    P = (day_high + day_low + day_close) / 3
    diff = day_high - day_low
    
    print(f"\n--- FIBONACCI PIVOTS for {filename} ---")
    print(f"Pivot: {P:.2f}")
    print(f"R1: {P + 0.382 * diff:.2f} | S1: {P - 0.382 * diff:.2f}")
    print(f"R2: {P + 0.618 * diff:.2f} | S2: {P - 0.618 * diff:.2f}")
    print(f"R3: {P + diff:.2f}       | S3: {P - diff:.2f}")
    print("---------------------------------------\n")

if __name__ == "__main__":
    files = download_data()
    for f in files:
        process_file(f)