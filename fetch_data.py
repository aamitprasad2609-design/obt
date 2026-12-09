"""Fetch daily candles and fundamentals from Yahoo Finance and save data.json."""
import json, time, datetime as dt
import pandas as pd, yfinance as yf

syms = [s.strip() for s in open("symbols.txt") if s.strip() and not s.startswith("#")]
tk = lambda s: s + ".NS"
rnd = lambda x: None if x is None else round(float(x), 1)
pct = lambda x: None if x is None else round(float(x) * 100, 1)

candles = {}
for i in range(0, len(syms), 40):
    batch = syms[i:i + 40]
    try:
        df = yf.download([tk(s) for s in batch], period="1y", interval="1d",
                         group_by="ticker", auto_adjust=True, progress=False, threads=True)
    except Exception as e:
        print("batch failed:", e); continue
    for s in batch:
        try:
            d = df[tk(s)] if isinstance(df.columns, pd.MultiIndex) else df
            d = d.dropna(subset=["Close"])
            if len(d) < 60: print("too little data:", s); continue
            candles[s] = [[round(float(r.Open), 2), round(float(r.High), 2), round(float(r.Low), 2),
                           round(float(r.Close), 2), int(r.Volume)] for r in d.tail(150).itertuples()]
        except Exception:
            print("no price data:", s)

def fund(s):
    for _ in range(2):
        try:
            i = yf.Ticker(tk(s)).info
            de = i.get("debtToEquity")
            pg = i.get("earningsGrowth")
            if pg is None: pg = i.get("earningsQuarterlyGrowth")
            return {"pe": rnd(i.get("trailingPE")), "roe": pct(i.get("returnOnEquity")),
                    "de": rnd(de / 100) if de is not None else None,
                    "rg": pct(i.get("revenueGrowth")), "pg": pct(pg),
                    "pr": pct(i.get("heldPercentInsiders"))}
        except Exception:
            time.sleep(2)
    return {}

out = []
for s in candles:
    out.append({"s": s, "c": candles[s], "fd": fund(s)})
    time.sleep(0.4)

ist = dt.datetime.now(dt.timezone.utc) + dt.timedelta(hours=5, minutes=30)
json.dump({"updated": ist.strftime("%d %b %Y %H:%M IST"), "stocks": out},
          open("data.json", "w"), separators=(",", ":"))
print(len(out), "stocks saved;", len(syms) - len(out), "skipped")
