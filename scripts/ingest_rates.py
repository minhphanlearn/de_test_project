# scripts/ingest_rates.py

import pandas as pd
import requests
import json
import time
import os
from datetime import datetime, timezone

# --- CONFIGS ---
TRANSACTIONS_FILE = 'data/transactions.csv'
OUTPUT_DIR = 'output/raw_rates'
OUTPUT_FILE = os.path.join(OUTPUT_DIR, 'binance_rates.jsonl')
BINANCE_API_URL = 'https://api.binance.com/api/v3/klines'

# --- STEP 1: Xác định phạm vi (Tiền tệ và Thời gian) ---

print("Step 1: Analyzing transactions.csv to determine scope...")

# Đọc file transactions
try:
    df_trans = pd.read_csv(TRANSACTIONS_FILE)
except FileNotFoundError:
    print(f"Error: Make sure '{TRANSACTIONS_FILE}' exists.")
    exit()

# Ép kiểu cột created_at về datetime
df_trans['created_at'] = pd.to_datetime(df_trans['created_at'])

# 1.1: Xác định các loại tiền tệ đích (unique)
# Chúng ta chỉ lấy những loại tiền không phải là stablecoin/fiat mà ta giả định là đã có giá ~1 USD (USDT, VND)
# Trong thực tế, bạn sẽ cần một danh sách rõ ràng hơn.
currencies = df_trans['destination_currency'].unique()
target_currencies = [c for c in currencies if c not in ['USDT', 'VND']]
print(f"Target currencies to fetch rates for: {target_currencies}")

# 1.2: Xác định khoảng thời gian
start_date = df_trans['created_at'].min()
end_date = df_trans['created_at'].max()
print(f"Date range: from {start_date} to {end_date}")

# Chuyển đổi sang timestamp milliseconds cho API Binance
start_timestamp = int(start_date.timestamp() * 1000)
end_timestamp = int(end_date.timestamp() * 1000)

# --- STEP 2 & 3: Gọi API Binance và Lưu trữ ---

print("\nStep 2 & 3: Fetching data from Binance API and saving to file...")

# Tạo thư mục output nếu chưa tồn tại
os.makedirs(OUTPUT_DIR, exist_ok=True)

# Mở file để ghi dữ liệu (append mode)
with open(OUTPUT_FILE, 'w') as f:
    for currency in target_currencies:
        symbol = f"{currency}USDT"
        print(f"\nFetching data for symbol: {symbol}")

        # Binance API trả về tối đa 1000 klines/request.
        # Chúng ta cần lặp để lấy toàn bộ dữ liệu trong khoảng thời gian.
        current_start_time = start_timestamp
        while current_start_time < end_timestamp:
            try:
                params = {
                    'symbol': symbol,
                    'interval': '1h',       # Tần suất 1 giờ
                    'startTime': current_start_time,
                    'endTime': end_timestamp,
                    'limit': 1000           # Giới hạn mỗi request
                }
                
                response = requests.get(BINANCE_API_URL, params=params)
                response.raise_for_status()  # Ném lỗi nếu request không thành công
                
                klines = response.json()

                if not klines:
                    print(f"No more data for {symbol} after {datetime.fromtimestamp(current_start_time/1000, tz=timezone.utc)}")
                    break
                
                for kline in klines:
                    # Ghi từng dòng kline (dưới dạng JSON) vào file
                    record = {
                        "symbol": symbol,
                        "open_time": kline[0],
                        "open_price": kline[1],
                        "high_price": kline[2],
                        "low_price": kline[3],
                        "close_price": kline[4],
                        "volume": kline[5],
                        "close_time": kline[6],
                        # ... có thể thêm các trường khác nếu cần
                    }
                    f.write(json.dumps(record) + '\n')
                
                # Cập nhật thời gian bắt đầu cho lần gọi tiếp theo
                # Lấy thời gian mở của cây nến cuối cùng + 1ms
                last_kline_open_time = klines[-1][0]
                current_start_time = last_kline_open_time + 1

                print(f"  > Fetched {len(klines)} klines up to {datetime.fromtimestamp(last_kline_open_time/1000, tz=timezone.utc)}")

                # Tạm dừng một chút để tránh rate limiting
                time.sleep(0.5)

            except requests.exceptions.HTTPError as e:
                # Nếu cặp tiền không tồn tại (lỗi 400), bỏ qua và chuyển sang cặp tiếp theo
                if e.response.status_code == 400:
                    print(f"  > Symbol {symbol} not found on Binance. Skipping.")
                    break # Thoát khỏi vòng lặp while của currency này
                else:
                    print(f"  > An HTTP error occurred: {e}")
                    break
            except Exception as e:
                print(f"  > An unexpected error occurred: {e}")
                break

print(f"\nSuccess! Raw exchange rate data saved to '{OUTPUT_FILE}'")