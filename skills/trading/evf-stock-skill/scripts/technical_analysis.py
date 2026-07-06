"""
Technical analysis indicators calculator for stock trading assistant.
Input: list of K-line dicts from opentdx MCP tools.
Output: pandas DataFrame with all indicators appended.
"""
import pandas as pd
import numpy as np


def kline_to_df(kline_data: list[dict]) -> pd.DataFrame:
    """Convert opentdx kline list to DataFrame."""
    df = pd.DataFrame(kline_data)
    if 'date_time' in df.columns:
        df['date'] = pd.to_datetime(df['date_time'], format='%Y%m%d', errors='coerce')
        df.set_index('date', inplace=True)
    for col in ['open', 'high', 'low', 'close', 'vol', 'amount']:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors='coerce')
    return df


def calc_ma(df: pd.DataFrame, periods=(5, 10, 20, 60, 120, 250)) -> pd.DataFrame:
    """Moving averages."""
    for p in periods:
        if len(df) >= p:
            df[f'MA{p}'] = df['close'].rolling(p).mean()
    return df


def calc_ema(df: pd.DataFrame, periods=(5, 10, 20, 60)) -> pd.DataFrame:
    """Exponential moving averages."""
    for p in periods:
        df[f'EMA{p}'] = df['close'].ewm(span=p).mean()
    return df


def calc_macd(df: pd.DataFrame, fast=12, slow=26, signal=9) -> pd.DataFrame:
    """MACD indicator: DIF, DEA, MACD histogram."""
    ema_fast = df['close'].ewm(span=fast).mean()
    ema_slow = df['close'].ewm(span=slow).mean()
    df['DIF'] = ema_fast - ema_slow
    df['DEA'] = df['DIF'].ewm(span=signal).mean()
    df['MACD'] = (df['DIF'] - df['DEA']) * 2
    return df


def calc_rsi(df: pd.DataFrame, periods=(6, 12, 24)) -> pd.DataFrame:
    """RSI indicator."""
    delta = df['close'].diff()
    for p in periods:
        gain = delta.where(delta > 0, 0).rolling(p).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(p).mean()
        rs = gain / loss.replace(0, np.nan)
        df[f'RSI{p}'] = 100 - (100 / (1 + rs))
    return df


def calc_kdj(df: pd.DataFrame, n=9) -> pd.DataFrame:
    """KDJ indicator."""
    low_n = df['low'].rolling(n).min()
    high_n = df['high'].rolling(n).max()
    rsv = (df['close'] - low_n) / (high_n - low_n) * 100
    df['K'] = rsv.ewm(com=2).mean()
    df['D'] = df['K'].ewm(com=2).mean()
    df['J'] = 3 * df['K'] - 2 * df['D']
    return df


def calc_boll(df: pd.DataFrame, n=20, k=2) -> pd.DataFrame:
    """Bollinger Bands."""
    df['BOLL_MID'] = df['close'].rolling(n).mean()
    std = df['close'].rolling(n).std()
    df['BOLL_UP'] = df['BOLL_MID'] + k * std
    df['BOLL_DN'] = df['BOLL_MID'] - k * std
    df['BOLL_WIDTH'] = (df['BOLL_UP'] - df['BOLL_DN']) / df['BOLL_MID']
    return df


def calc_vol_analysis(df: pd.DataFrame) -> pd.DataFrame:
    """Volume analysis: VMA, volume ratio."""
    df['VOL_MA5'] = df['vol'].rolling(5).mean()
    df['VOL_MA10'] = df['vol'].rolling(10).mean()
    df['VOL_MA20'] = df['vol'].rolling(20).mean()
    df['VOL_RATIO'] = df['vol'] / df['VOL_MA5'].replace(0, np.nan)
    return df


def calc_support_resistance(df: pd.DataFrame, window=20) -> pd.DataFrame:
    """Simple support/resistance levels."""
    df['RESISTANCE'] = df['high'].rolling(window).max()
    df['SUPPORT'] = df['low'].rolling(window).min()
    return df


def calc_all(kline_data: list[dict]) -> pd.DataFrame:
    """Calculate all technical indicators at once."""
    df = kline_to_df(kline_data)
    calc_ma(df)
    calc_ema(df)
    calc_macd(df)
    calc_rsi(df)
    calc_kdj(df)
    calc_boll(df)
    calc_vol_analysis(df)
    calc_support_resistance(df)
    return df


def summarize(df: pd.DataFrame) -> dict:
    """Generate a trading summary from the latest bar."""
    if df.empty:
        return {}
    last = df.iloc[-1]
    prev = df.iloc[-2] if len(df) > 1 else last

    summary = {
        'price': last.get('close'),
        'change_pct': round((last['close'] - prev['close']) / prev['close'] * 100, 2) if prev['close'] else None,
    }

    # Trend
    if 'MA5' in last and 'MA20' in last and not pd.isna(last['MA5']) and not pd.isna(last['MA20']):
        summary['trend_short'] = 'UP' if last['MA5'] > last['MA20'] else 'DOWN'
    if 'MA20' in last and 'MA60' in last and not pd.isna(last['MA20']) and not pd.isna(last['MA60']):
        summary['trend_mid'] = 'UP' if last['MA20'] > last['MA60'] else 'DOWN'

    # MACD signal
    if 'DIF' in last and 'DEA' in last and not pd.isna(last['DIF']):
        summary['macd_signal'] = 'GOLDEN_CROSS' if last['DIF'] > last['DEA'] and prev.get('DIF', 0) <= prev.get('DEA', 0) else \
                                 'DEATH_CROSS' if last['DIF'] < last['DEA'] and prev.get('DIF', 0) >= prev.get('DEA', 0) else \
                                 'BULLISH' if last['DIF'] > last['DEA'] else 'BEARISH'

    # RSI
    if 'RSI6' in last and not pd.isna(last['RSI6']):
        summary['rsi'] = round(last['RSI6'], 1)
        summary['rsi_status'] = 'OVERBOUGHT' if last['RSI6'] > 80 else 'OVERSOLD' if last['RSI6'] < 20 else 'NEUTRAL'

    # KDJ
    if 'J' in last and not pd.isna(last['J']):
        summary['kdj_j'] = round(last['J'], 1)

    # Bollinger
    if 'BOLL_UP' in last and not pd.isna(last['BOLL_UP']):
        summary['boll_position'] = 'ABOVE_UPPER' if last['close'] > last['BOLL_UP'] else \
                                   'BELOW_LOWER' if last['close'] < last['BOLL_DN'] else \
                                   'MIDDLE'
        summary['boll_width'] = round(last.get('BOLL_WIDTH', 0) * 100, 2)

    # Volume
    if 'VOL_RATIO' in last and not pd.isna(last['VOL_RATIO']):
        summary['vol_ratio'] = round(last['VOL_RATIO'], 2)
        summary['vol_status'] = 'SURGE' if last['VOL_RATIO'] > 2 else 'SHRINK' if last['VOL_RATIO'] < 0.5 else 'NORMAL'

    # Support/Resistance
    if 'SUPPORT' in last and not pd.isna(last['SUPPORT']):
        summary['support'] = round(last['SUPPORT'], 2)
        summary['resistance'] = round(last['RESISTANCE'], 2)
        summary['price_position'] = round((last['close'] - last['SUPPORT']) / (last['RESISTANCE'] - last['SUPPORT']) * 100, 1) if last['RESISTANCE'] != last['SUPPORT'] else 50

    return summary
