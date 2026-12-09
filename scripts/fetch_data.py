"""ETF Takip - veri güncelleme script'i.

GitHub Actions bu dosyayı her gün otomatik çalıştırır.
etfs.json'daki tüm ETF'lerin fiyat geçmişini Yahoo Finance'tan (yfinance) çeker,
getirileri, RSI'ı ve momentum puanını hesaplar, data/etf_data.json'a yazar.
"""
import json
import math
import time
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
LIST_FILE = ROOT / "etfs.json"
OUT_FILE = ROOT / "data" / "etf_data.json"

PERIODS = {"1G": 1, "1H": 5, "1A": 21, "3A": 63, "6A": 126, "1Y": 252, "3Y": 756, "5Y": 1260}
SCORE_WEIGHTS = {"1A": 0.15, "3A": 0.25, "6A": 0.30, "1Y": 0.30}
DAILY_POINTS = 260     # grafikte ~1 yıl günlük
WEEKLY_POINTS = 262    # grafikte ~5 yıl haftalık


def rnd(x, n=2):
    if x is None:
        return None
    try:
        if isinstance(x, (float, np.floating)) and (math.isnan(x) or math.isinf(x)):
            return None
    except TypeError:
        return None
    return round(float(x), n)


def download_closes(tickers):
    """Kapanış (temettü düzeltilmiş) ve hacim tablolarını parça parça indirir."""
    import yfinance as yf

    closes, volumes = {}, {}
    chunk = 40
    for i in range(0, len(tickers), chunk):
        part = tickers[i:i + chunk]
        for attempt in range(4):
            try:
                df = yf.download(part, period="6y", interval="1d", auto_adjust=True,
                                 group_by="ticker", threads=True, progress=False)
                break
            except Exception as e:  # rate limit vb.
                print(f"  indirme hatası ({e}); {10 * (attempt + 1)} sn sonra tekrar")
                time.sleep(10 * (attempt + 1))
        else:
            print(f"  parça atlandı: {part}")
            continue
        for t in part:
            try:
                sub = df[t] if isinstance(df.columns, pd.MultiIndex) else df
                c = sub["Close"].dropna()
                if len(c) < 2:
                    continue
                closes[t] = c
                volumes[t] = sub["Volume"].reindex(c.index)
            except KeyError:
                continue
        time.sleep(2)
    return closes, volumes


def rsi(series, n=14):
    d = series.diff()
    up = d.clip(lower=0).ewm(alpha=1 / n, adjust=False).mean()
    dn = (-d.clip(upper=0)).ewm(alpha=1 / n, adjust=False).mean()
    rs = up / dn.replace(0, np.nan)
    return 100 - 100 / (1 + rs)


def ret(c, n):
    if len(c) <= n:
        return None
    return (c.iloc[-1] / c.iloc[-1 - n] - 1) * 100


def compute(meta, c, v):
    last = c.iloc[-1]
    row = {**meta, "price": rnd(last, 2)}
    row["r"] = {k: rnd(ret(c, n), 2) for k, n in PERIODS.items()}
    prev_year = c[c.index.year < c.index[-1].year]
    row["r"]["YBB"] = rnd((last / prev_year.iloc[-1] - 1) * 100, 2) if len(prev_year) else None
    row["rsi"] = rnd(rsi(c).iloc[-1], 1) if len(c) > 20 else None
    sma50 = c.rolling(50).mean().iloc[-1] if len(c) >= 50 else None
    sma200 = c.rolling(200).mean().iloc[-1] if len(c) >= 200 else None
    row["sma50"] = rnd((last / sma50 - 1) * 100, 2) if sma50 else None
    row["sma200"] = rnd((last / sma200 - 1) * 100, 2) if sma200 else None
    hi = c.iloc[-252:].max()
    row["hi52"] = rnd((last / hi - 1) * 100, 2)
    dr = c.pct_change().iloc[-63:].dropna()
    row["vol3a"] = rnd(dr.std() * math.sqrt(252) * 100, 1) if len(dr) > 20 else None
    if v is not None and len(v.dropna()):
        vv = v.dropna()
        row["dollarVol"] = rnd((vv.iloc[-20:] * c.reindex(vv.index).iloc[-20:]).mean() / 1e6, 1)
    row["last"] = c.index[-1].strftime("%Y-%m-%d")
    return row


def main():
    meta = json.loads(LIST_FILE.read_text(encoding="utf-8"))["etfs"]
    tickers = [m["t"] for m in meta]
    print(f"{len(tickers)} ETF indiriliyor...")
    closes, volumes = download_closes(tickers)
    print(f"{len(closes)} ETF için veri geldi.")

    old = {}
    if OUT_FILE.exists():
        try:
            prev = json.loads(OUT_FILE.read_text(encoding="utf-8"))
            old = {e["t"]: e for e in prev.get("etfs", [])}
        except Exception:
            pass

    if len(closes) < len(tickers) * 0.5 and old:
        raise SystemExit("Verilerin yarısından azı geldi; eski veri korunuyor.")

    # Ortak takvim (grafikler için)
    all_idx = sorted(set().union(*[set(c.index) for c in closes.values()]))
    daily_idx = pd.DatetimeIndex(all_idx[-DAILY_POINTS:])
    weekly_idx = pd.DatetimeIndex(pd.Series(1, index=pd.DatetimeIndex(all_idx)).resample("W-FRI").last().index[-WEEKLY_POINTS:])

    rows = []
    for m in meta:
        t = m["t"]
        if t not in closes:
            if t in old:
                print(f"  {t}: yeni veri yok, eski veri tutuldu")
                rows.append({**old[t], **m, "stale": True})
            else:
                print(f"  {t}: veri yok")
            continue
        c = closes[t]
        row = compute(m, c, volumes.get(t))
        row["d"] = [rnd(x, 2) for x in c.reindex(daily_idx).tolist()]
        wk = c.resample("W-FRI").last().reindex(weekly_idx)
        row["w"] = [rnd(x, 2) for x in wk.tolist()]
        rows.append(row)

    # Momentum puanı: 1A/3A/6A/1Y getirilerinin evren içindeki z-skorlarının ağırlıklı ortalaması → 0-100 yüzdelik
    comp = {}
    stats = {}
    for k in SCORE_WEIGHTS:
        vals = np.array([r["r"].get(k) for r in rows if r["r"].get(k) is not None], dtype=float)
        stats[k] = (vals.mean(), vals.std() or 1.0) if len(vals) else (0.0, 1.0)
    for r in rows:
        tot, wsum = 0.0, 0.0
        for k, w in SCORE_WEIGHTS.items():
            x = r["r"].get(k)
            if x is None:
                continue
            mu, sd = stats[k]
            tot += w * max(-3, min(3, (x - mu) / sd))
            wsum += w
        if wsum >= 0.5:
            comp[r["t"]] = tot / wsum
    ranked = sorted(comp, key=comp.get)
    n = len(ranked)
    for r in rows:
        r["score"] = round(100 * ranked.index(r["t"]) / (n - 1)) if r["t"] in comp and n > 1 else None

    out = {
        "updated": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "lastDate": max(r["last"] for r in rows),
        "dailyDates": [d.strftime("%Y-%m-%d") for d in daily_idx],
        "weeklyDates": [d.strftime("%Y-%m-%d") for d in weekly_idx],
        "etfs": rows,
    }
    OUT_FILE.parent.mkdir(exist_ok=True)
    OUT_FILE.write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"Yazıldı: {OUT_FILE} ({OUT_FILE.stat().st_size // 1024} KB), son tarih {out['lastDate']}")


if __name__ == "__main__":
    main()
