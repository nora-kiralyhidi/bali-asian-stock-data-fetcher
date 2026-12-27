import sys
import pandas as pd
import yfinance as yf
from bali_memory import init_database, save_report

# Bali - Asian stock market data fetcher
# Target markets: Hongkong, China and American-listed Chinese companies

portfolio = [
    # --- Hongkong Stock Exchange ---
    {"Sector": "Tech / AI", "Company": "Tencent", "Ticker": "0700.HK"},
    {"Sector": "Tech / AI", "Company": "Alibaba", "Ticker": "9988.HK"},
    {"Sector": "Tech / AI", "Company": "Xiaomi", "Ticker": "1810.HK"},
    {"Sector": "Tech / AI", "Company": "Baidu", "Ticker": "9888.HK"},
    {"Sector": "Tech / AI", "Company": "Meituan", "Ticker": "3690.HK"},
    {"Sector": "Tech / AI", "Company": "NetEase", "Ticker": "9999.HK"},
    {"Sector": "Tech / AI", "Company": "Kuaishou", "Ticker": "1024.HK"},
    {"Sector": "Semiconductors", "Company": "SMIC", "Ticker": "0981.HK"},
    {"Sector": "Automotive", "Company": "BYD", "Ticker": "1211.HK"},
    {"Sector": "Automotive", "Company": "NIO", "Ticker": "9866.HK"},
    {"Sector": "Automotive", "Company": "Li Auto", "Ticker": "2015.HK"},
    {"Sector": "Telecom", "Company": "China Mobile", "Ticker": "0941.HK"},
    {"Sector": "Energy", "Company": "CNOOC", "Ticker": "0883.HK"},
    {"Sector": "Finance", "Company": "China Construction Bank", "Ticker": "0939.HK"},
    {"Sector": "Finance", "Company": "ICBC", "Ticker": "1398.HK"},
    {"Sector": "Finance", "Company": "Ping An Insurance", "Ticker": "2318.HK"},
     
    # --- Shanghai Stock Exchange ---
    {"Sector": "Consumer goods", "Company": "Kweichow Moutai", "Ticker": "600519.SS"},
    {"Sector": "Finance", "Company": "Ping An Insurance", "Ticker": "601318.SS"},
    {"Sector": "Finance", "Company": "China Merchants Bank", "Ticker": "600036.SS"},
    {"Sector": "Mining", "Company": "Zijin Mining", "Ticker": "601899.SS"},
    {"Sector": "Semiconductors", "Company": "SMIC", "Ticker": "688981.SS"},
    {"Sector": "Energy", "Company": "China Yangtze Power", "Ticker": "600900.SS"},
    {"Sector": "Renewable energy", "Company": "LONGi Green Energy", "Ticker": "601012.SS"},
    {"Sector": "Finance", "Company": "Industrial Bank", "Ticker": "601166.SS"},
    {"Sector": "Healthcare", "Company": "Hengrui Medicine", "Ticker": "600276.SS"},

    # --- Shenzhen Stock Exchange ---
    {"Sector": "Automotive", "Company": "CATL", "Ticker": "300750.SZ"},
    {"Sector": "Automotive", "Company": "BYD", "Ticker": "002594.SZ"},
    {"Sector": "Technology", "Company": "Midea Group", "Ticker": "000333.SZ"},
    {"Sector": "Finance / Fintech", "Company": "East Money", "Ticker": "300059.SZ"},
    {"Sector": "Technology", "Company": "Hikvision", "Ticker": "002415.SZ"},
    {"Sector": "Renewable energy", "Company": "Sungrow", "Ticker": "300274.SZ"},
    {"Sector": "Consumer goods", "Company": "Wuliangye", "Ticker": "000858.SZ"},
    {"Sector": "Finance", "Company": "Ping An Bank", "Ticker": "000001.SZ"},
    {"Sector": "Tech / AI", "Company": "iFlytek", "Ticker": "002230.SZ"},

    # --- Chinese companies listed on American exchanges ---
    {"Sector": "Tech / AI", "Company": "Alibaba", "Ticker": "BABA"},
    {"Sector": "Tech / AI", "Company": "Baidu", "Ticker": "BIDU"},
    {"Sector": "E-commerce", "Company": "JD.com", "Ticker": "JD"},
    {"Sector": "E-commerce", "Company": "PDD Holdings", "Ticker": "PDD"},
    {"Sector": "Automotive", "Company": "NIO", "Ticker": "NIO"},
    {"Sector": "Automotive", "Company": "XPeng", "Ticker": "XPEV"},
    {"Sector": "Automotive", "Company": "Li Auto", "Ticker": "LI"},
    {"Sector": "Digital media", "Company": "Bilibili", "Ticker": "BILI"},
    {"Sector": "Travel", "Company": "Trip.com", "Ticker": "TCOM"},
    {"Sector": "Logistics", "Company": "ZTO Express", "Ticker": "ZTO"},
    {"Sector": "Fintech", "Company": "Futu Holdings", "Ticker": "FUTU"},
    {"Sector": "Real estate", "Company": "KE Holdings", "Ticker": "BEKE"},
]
report_data = []
failed_tickers = []
init_database()  # Initialize the database and create the table if it doesn't exist
print("--- Bali (Data Fetcher) is starting the sector-specific data collection ---")
for item in portfolio:
    name = item["Company"]
    ticker = item["Ticker"]
    sector = item["Sector"]

    try:
        # Download data for the last 5 days
        print(f"Bali is now downloading data for: {ticker} - {name}")
        data = yf.download(ticker, period="5d", progress=False)
        print(f"Ticker: {ticker} | Empty data: {data.empty}")
    
        if not data.empty:
            # Make sure we treat the 'Close' column correctly, whether it's a DataFrame or Series
            close_data = data['Close']
            if isinstance(close_data, pd.DataFrame):
                close_data = close_data.iloc[:, 0]

            first_close = float(close_data.iloc[0])
            last_close = float(close_data.iloc[-1])

            if pd.isna(first_close) or pd.isna(last_close):
                print(f"WARNING: Missing price (NaN) for {name} ({ticker})")
                failed_tickers.append(ticker)
                continue

            change_pct = ((last_close - first_close) / first_close) * 100
            print(name, first_close, last_close, change_pct)

            report_data.append({
                "Sector": sector,
                "Company": name,
                "Ticker": ticker,
                "Current price (local currency)": round(last_close, 2),
                "5-day change (%)": round(change_pct, 2)
            })
            save_report(sector, name, ticker, round(last_close, 2), round(change_pct, 2))
        else:
            print(f"WARNING: No data available for {name} ({ticker})")
            failed_tickers.append(ticker)
    except Exception as e:
        print(f"Error occurred while fetching data for {name} ({ticker}): {e}")
        failed_tickers.append(ticker)
print("Failed tickers:", failed_tickers)
if not report_data:
    print("ERROR: No valid data collected, report skipped.")
    sys.exit(1)
# Create the pandas DataFrame from the collected report data, sort it by sector, and reset the index
report_df = pd.DataFrame(report_data)
report_df = report_df.sort_values(by="Sector").reset_index(drop=True)
print("Successfully processed stocks:", len(report_df))

print("Columns:", report_df.columns.tolist())
print("Number of data rows:", len(report_df))

print("\n" + report_df.to_string(index=False))
if failed_tickers:
    print(f"\n--- Bali finished with missing data: {len(report_df)} of {len(portfolio)} stocks saved ---")
    sys.exit(2)
print(f"\n--- Bali successfully completed: all {len(portfolio)} stocks saved ---")