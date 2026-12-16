"""Multi-factor adaptive trading strategies per asset class (v196-enhanced)."""
import numpy as np
import pandas as pd
from typing import Dict, List, Any

def _rsi(series: pd.Series, period: int = 14) -> pd.Series:
    delta = series.diff()
    gain = (delta.where(delta > 0, 0)).rolling(window=period).mean()
    loss = (-delta.where(delta < 0, 0)).rolling(window=period).mean()
    rs = gain / loss.replace(0, np.nan)
    return 100 - (100 / (1 + rs))

def _macd_hist(series: pd.Series, fast: int = 12, slow: int = 26, signal: int = 9) -> pd.Series:
    ema_fast = series.ewm(span=fast, adjust=False).mean()
    ema_slow = series.ewm(span=slow, adjust=False).mean()
    macd = ema_fast - ema_slow
    signal_line = macd.ewm(span=signal, adjust=False).mean()
    return macd - signal_line

def _bollinger_pct_b(series: pd.Series, period: int = 20, std_dev: float = 2.0) -> pd.Series:
    sma = series.rolling(period).mean()
    std = series.rolling(period).std()
    upper = sma + std_dev * std
    lower = sma - std_dev * std
    return (series - lower) / (upper - lower).replace(0, np.nan)

def _stochastic(high: pd.Series, low: pd.Series, close: pd.Series, period: int = 14) -> pd.Series:
    lowest_low = low.rolling(period).min()
    highest_high = high.rolling(period).max()
    return 100 * (close - lowest_low) / (highest_high - lowest_low).replace(0, np.nan)

def _atr(high: pd.Series, low: pd.Series, close: pd.Series, period: int = 14) -> pd.Series:
    tr = pd.concat([
        high - low,
        (high - close.shift()).abs(),
        (low - close.shift()).abs()
    ], axis=1).max(axis=1)
    return tr.rolling(period).mean()

def _adx(high: pd.Series, low: pd.Series, close: pd.Series, period: int = 14) -> pd.Series:
    up = high.diff()
    down = -low.diff()
    plus_dm = np.where((up > down) & (up > 0), up, 0.0)
    minus_dm = np.where((down > up) & (down > 0), down, 0.0)
    atr = _atr(high, low, close, period)
    plus_di = 100 * pd.Series(plus_dm).rolling(period).mean() / atr.replace(0, np.nan)
    minus_di = 100 * pd.Series(minus_dm).rolling(period).mean() / atr.replace(0, np.nan)
    dx = 100 * (plus_di - minus_di).abs() / (plus_di + minus_di).replace(0, np.nan)
    return dx.rolling(period).mean()

def _cci(high: pd.Series, low: pd.Series, close: pd.Series, period: int = 20) -> pd.Series:
    tp = (high + low + close) / 3
    sma = tp.rolling(period).mean()
    mad = tp.rolling(period).apply(lambda x: np.abs(x - x.mean()).mean())
    return (tp - sma) / (0.015 * mad.replace(0, np.nan))

def _obv(close: pd.Series, volume: pd.Series) -> pd.Series:
    direction = np.sign(close.diff()).fillna(0)
    return (direction * volume).cumsum()

def _williams_r(high: pd.Series, low: pd.Series, close: pd.Series, period: int = 14) -> pd.Series:
    highest_high = high.rolling(period).max()
    lowest_low = low.rolling(period).min()
    return -100 * (highest_high - close) / (highest_high - lowest_low).replace(0, np.nan)

def _mfi(high: pd.Series, low: pd.Series, close: pd.Series, volume: pd.Series, period: int = 14) -> pd.Series:
    tp = (high + low + close) / 3
    mf = tp * volume
    positive_mf = mf.where(tp > tp.shift(1), 0).rolling(period).sum()
    negative_mf = mf.where(tp < tp.shift(1), 0).rolling(period).sum()
    mfr = positive_mf / negative_mf.replace(0, np.nan)
    return 100 - (100 / (1 + mfr))

def _aroon(high: pd.Series, low: pd.Series, period: int = 25) -> pd.Series:
    aroon_up = 100 * high.rolling(period).apply(lambda x: x.argmax()) / period
    aroon_down = 100 * low.rolling(period).apply(lambda x: x.argmin()) / period
    return aroon_up - aroon_down

def _fisher_transform(series: pd.Series, period: int = 10) -> pd.Series:
    high = series.rolling(period).max()
    low = series.rolling(period).min()
    value = 2 * ((series - low) / (high - low).replace(0, np.nan) - 0.5)
    value = value.clip(-0.999, 0.999)
    return 0.5 * np.log((1 + value) / (1 - value))

def _cmf(high: pd.Series, low: pd.Series, close: pd.Series, volume: pd.Series, period: int = 20) -> pd.Series:
    mfm = ((close - low) - (high - close)) / (high - low).replace(0, np.nan)
    mfv = mfm * volume
    return mfv.rolling(period).sum() / volume.rolling(period).sum()

def _donchian_pos(high: pd.Series, low: pd.Series, close: pd.Series, period: int = 20) -> pd.Series:
    upper = high.rolling(period).max()
    lower = low.rolling(period).min()
    return (close - lower) / (upper - lower).replace(0, np.nan)

def _keltner_pos(high: pd.Series, low: pd.Series, close: pd.Series, period: int = 20, atr_mult: float = 1.5) -> pd.Series:
    ema = close.ewm(span=period, adjust=False).mean()
    atr = _atr(high, low, close, period)
    upper = ema + atr_mult * atr
    lower = ema - atr_mult * atr
    return (close - lower) / (upper - lower).replace(0, np.nan)

def _roc(series: pd.Series, period: int = 12) -> pd.Series:
    return (series - series.shift(period)) / series.shift(period).replace(0, np.nan) * 100

def _ichimoku_strength(high: pd.Series, low: pd.Series, close: pd.Series) -> pd.Series:
    tenkan = (high.rolling(9).max() + low.rolling(9).min()) / 2
    kijun = (high.rolling(26).max() + low.rolling(26).min()) / 2
    return (tenkan - kijun) / close.replace(0, np.nan)

def _volume_profile_proxy(volume: pd.Series, close: pd.Series, period: int = 20) -> pd.Series:
    vwap_approx = (close * volume).rolling(period).sum() / volume.rolling(period).sum()
    return (close - vwap_approx) / close.replace(0, np.nan)

def _psar_proxy(high: pd.Series, low: pd.Series, close: pd.Series, af: float = 0.02, max_af: float = 0.2) -> pd.Series:
    atr = _atr(high, low, close)
    psar = close.copy()
    trend = 1
    ep = high.iloc[0]
    for i in range(1, len(close)):
        if trend == 1:
            psar.iloc[i] = psar.iloc[i-1] + af * (ep - psar.iloc[i-1])
            if low.iloc[i] < psar.iloc[i]:
                trend = -1
                psar.iloc[i] = ep
                ep = low.iloc[i]
                af = 0.02
            else:
                if high.iloc[i] > ep:
                    ep = high.iloc[i]
                    af = min(af + 0.02, max_af)
        else:
            psar.iloc[i] = psar.iloc[i-1] + af * (ep - psar.iloc[i-1])
            if high.iloc[i] > psar.iloc[i]:
                trend = 1
                psar.iloc[i] = ep
                ep = high.iloc[i]
                af = 0.02
            else:
                if low.iloc[i] < ep:
                    ep = low.iloc[i]
                    af = min(af + 0.02, max_af)
    return (close - psar) / atr.replace(0, np.nan)

def _tsi(close: pd.Series, r: int = 25, s: int = 13) -> pd.Series:
    pc = close.diff()
    double_smoothed_pc = pc.ewm(span=r, adjust=False).mean().ewm(span=s, adjust=False).mean()
    double_smoothed_abs_pc = pc.abs().ewm(span=r, adjust=False).mean().ewm(span=s, adjust=False).mean()
    return 100 * double_smoothed_pc / double_smoothed_abs_pc.replace(0, np.nan)

def _entropy_proxy(series: pd.Series, period: int = 20) -> pd.Series:
    rets = series.pct_change()
    return rets.rolling(period).std() * np.log(period)

def _supertrend_proxy(high: pd.Series, low: pd.Series, close: pd.Series, period: int = 10, multiplier: float = 3.0) -> pd.Series:
    atr = _atr(high, low, close, period)
    hl2 = (high + low) / 2
    upper_band = hl2 + multiplier * atr
    lower_band = hl2 - multiplier * atr
    direction = np.where(close > lower_band, 1.0, -1.0)
    return direction * (close - lower_band) / atr.replace(0, np.nan)

def _hull_ma_proxy(series: pd.Series, period: int = 16) -> pd.Series:
    half_period = max(1, period // 2)
    sqrt_period = max(1, int(np.sqrt(period)))
    wma_half = series.rolling(half_period).apply(lambda x: np.average(x, weights=np.arange(1, len(x)+1)), raw=True)
    wma_full = series.rolling(period).apply(lambda x: np.average(x, weights=np.arange(1, len(x)+1)), raw=True)
    raw_hull = 2 * wma_half - wma_full
    hull = raw_hull.rolling(sqrt_period).apply(lambda x: np.average(x, weights=np.arange(1, len(x)+1)), raw=True)
    return (series - hull) / series.replace(0, np.nan)

def _tema_proxy(series: pd.Series, period: int = 20) -> pd.Series:
    # Triple Exponential Moving Average proxy for reduced lag
    ema1 = series.ewm(span=period, adjust=False).mean()
    ema2 = ema1.ewm(span=period, adjust=False).mean()
    ema3 = ema2.ewm(span=period, adjust=False).mean()
    tema = 3 * ema1 - 3 * ema2 + ema3
    return (series - tema) / series.replace(0, np.nan)

def _vortex_proxy(high: pd.Series, low: pd.Series, close: pd.Series, period: int = 14) -> pd.Series:
    # Vortex Indicator proxy: +VI - -VI
    tr = pd.concat([
        high - low,
        (high - close.shift()).abs(),
        (low - close.shift()).abs()
    ], axis=1).max(axis=1)
    vm_plus = (high - low.shift()).abs()
    vm_minus = (low - high.shift()).abs()
    vi_plus = vm_plus.rolling(period).sum() / tr.rolling(period).sum().replace(0, np.nan)
    vi_minus = vm_minus.rolling(period).sum() / tr.rolling(period).sum().replace(0, np.nan)
    return vi_plus - vi_minus

def _cmo_proxy(series: pd.Series, period: int = 14) -> pd.Series:
    # Chande Momentum Oscillator proxy
    delta = series.diff()
    gain = delta.where(delta > 0, 0).rolling(period).sum()
    loss = (-delta.where(delta < 0, 0)).rolling(period).sum()
    return 100 * (gain - loss) / (gain + loss).replace(0, np.nan)

def _stoch_rsi(series: pd.Series, period: int = 14, smooth: int = 3) -> pd.Series:
    # Stochastic RSI proxy
    rsi = _rsi(series, period)
    stoch = _stochastic(rsi, rsi, rsi, period)  # reuse stochastic on RSI
    return stoch.rolling(smooth).mean()

def _ultimate_osc(high: pd.Series, low: pd.Series, close: pd.Series) -> pd.Series:
    # Ultimate Oscillator proxy (simplified 7/14/28)
    def _bp(period):
        bp = close - pd.concat([low, close.shift(1)], axis=1).min(axis=1)
        tr = pd.concat([high, close.shift(1)], axis=1).max(axis=1) - pd.concat([low, close.shift(1)], axis=1).min(axis=1)
        return bp.rolling(period).sum() / tr.rolling(period).sum().replace(0, np.nan)
    avg7 = _bp(7)
    avg14 = _bp(14)
    avg28 = _bp(28)
    return 100 * (4 * avg7 + 2 * avg14 + avg28) / 7

def _volume_delta_proxy(volume: pd.Series, close: pd.Series, period: int = 10) -> pd.Series:
    # Enhanced volume delta: signed volume change relative to price direction
    direction = np.sign(close.diff()).fillna(0)
    delta = (direction * volume).rolling(period).sum() / volume.rolling(period).sum().replace(0, np.nan)
    return delta

def _regime(df: pd.DataFrame) -> str:
    atr = _atr(df["high"], df["low"], df["close"])
    atr_pct = (atr / df["close"]).iloc[-1] if not atr.empty else 0
    vol = df["close"].pct_change().rolling(20).std().iloc[-1] if len(df) > 20 else 0
    trend = abs(df["close"].iloc[-1] / df["close"].iloc[-50] - 1) if len(df) > 50 else 0
    adx_val = _adx(df["high"], df["low"], df["close"]).iloc[-1] if len(df) > 28 else 0
    if atr_pct > 0.03 or vol > 0.04:
        return "high_vol"
    if trend > 0.05 and atr_pct > 0.015 and adx_val > 25:
        return "volatile_trending"
    if trend > 0.03 or adx_val > 20:
        return "trending"
    return "ranging"

def generate_signals(df: pd.DataFrame, asset_class: str = "major") -> List[Dict[str, Any]]:
    """Generate multi-factor signals adapted to asset class."""
    if len(df) < 50:
        return []

    close = df["close"]
    high = df["high"]
    low = df["low"]
    volume = df["volume"]
    funding = df.get("funding_proxy", pd.Series(0, index=df.index))

    # Compute indicators
    rsi = _rsi(close)
    macd_hist = _macd_hist(close)
    bb_pct = _bollinger_pct_b(close)
    stoch = _stochastic(high, low, close)
    atr = _atr(high, low, close)
    adx = _adx(high, low, close)
    cci = _cci(high, low, close)
    obv = _obv(close, volume)
    williams = _williams_r(high, low, close)
    mfi = _mfi(high, low, close, volume)
    aroon = _aroon(high, low)
    fisher = _fisher_transform(close)
    cmf = _cmf(high, low, close, volume)
    donchian = _donchian_pos(high, low, close)
    keltner = _keltner_pos(high, low, close)
    roc = _roc(close)
    ichimoku = _ichimoku_strength(high, low, close)
    vol_profile = _volume_profile_proxy(volume, close)
    psar = _psar_proxy(high, low, close)
    tsi = _tsi(close)
    entropy = _entropy_proxy(close)
    supertrend = _supertrend_proxy(high, low, close)
    hull = _hull_ma_proxy(close)
    tema = _tema_proxy(close)
    vortex = _vortex_proxy(high, low, close)
    cmo = _cmo_proxy(close)
    stoch_rsi = _stoch_rsi(close)
    ultimate = _ultimate_osc(high, low, close)
    vol_delta = _volume_delta_proxy(volume, close)

    # Multi-horizon trend with enhanced confluence (5/10/20/50/100/200)
    trend_5 = close.pct_change(5)
    trend_10 = close.pct_change(10)
    trend_20 = close.pct_change(20)
    trend_50 = close.pct_change(50)
    trend_100 = close.pct_change(100) if len(close) > 100 else pd.Series(0, index=close.index)
    trend_200 = close.pct_change(200) if len(close) > 200 else pd.Series(0, index=close.index)
    trend_confluence = (np.sign(trend_5) + np.sign(trend_10) + np.sign(trend_20) + np.sign(trend_50) + 0.5 * np.sign(trend_100) + 0.3 * np.sign(trend_200)) / 5.3

    regime = _regime(df)

    # Asset-class weights (refined adaptive for v196)
    weights = {
        "major": {"trend": 0.26, "momentum": 0.19, "mean_rev": 0.12, "volume": 0.16, "strength": 0.27},
        "high_vol": {"trend": 0.12, "momentum": 0.38, "mean_rev": 0.07, "volume": 0.23, "strength": 0.20},
        "meme": {"trend": 0.07, "momentum": 0.43, "mean_rev": 0.04, "volume": 0.26, "strength": 0.20},
        "stable": {"trend": 0.08, "momentum": 0.08, "mean_rev": 0.43, "volume": 0.16, "strength": 0.25},
        "defi": {"trend": 0.20, "momentum": 0.25, "mean_rev": 0.13, "volume": 0.21, "strength": 0.21},
        "perp": {"trend": 0.31, "momentum": 0.19, "mean_rev": 0.08, "volume": 0.16, "strength": 0.26},
        "layer1": {"trend": 0.29, "momentum": 0.17, "mean_rev": 0.10, "volume": 0.16, "strength": 0.28},
        "layer2": {"trend": 0.23, "momentum": 0.21, "mean_rev": 0.13, "volume": 0.19, "strength": 0.24},
    }.get(asset_class, {"trend": 0.23, "momentum": 0.21, "mean_rev": 0.13, "volume": 0.19, "strength": 0.24})

    signals = []
    for i in range(50, len(df)):
        # Component scores (normalized roughly to [-1, 1])
        trend_score = np.tanh(0.5 * (trend_5.iloc[i] + trend_10.iloc[i] + 0.5 * trend_20.iloc[i] + 0.3 * trend_50.iloc[i] + 0.2 * trend_100.iloc[i] + 0.1 * trend_200.iloc[i]) * 100 + adx.iloc[i] / 50 + trend_confluence.iloc[i] * 0.7 + psar.iloc[i] * 0.3 + supertrend.iloc[i] * 0.25 + hull.iloc[i] * 0.2 + tema.iloc[i] * 0.15)
        momentum_score = np.tanh((rsi.iloc[i] - 50) / 20 + macd_hist.iloc[i] / close.iloc[i] * 10 + fisher.iloc[i] / 2 + roc.iloc[i] / 10 + tsi.iloc[i] / 50 + cmo.iloc[i] / 50 + (stoch_rsi.iloc[i] - 50) / 30 + (ultimate.iloc[i] - 50) / 40)
        mean_rev_score = np.tanh((50 - rsi.iloc[i]) / 25 + (0.5 - bb_pct.iloc[i]) * 2 + (0.5 - donchian.iloc[i]) * 1.5 + (0.5 - keltner.iloc[i]) * 1.2 - cci.iloc[i] / 100 - hull.iloc[i] * 0.5 - tema.iloc[i] * 0.3)
        volume_score = np.tanh(cmf.iloc[i] * 2 + (obv.iloc[i] - obv.iloc[i-5]) / volume.iloc[i] / 10 + vol_profile.iloc[i] * 5 + vol_delta.iloc[i] * 2)
        strength_score = np.tanh(aroon.iloc[i] / 50 + ichimoku.iloc[i] * 50 + (stoch.iloc[i] - 50) / 30 + adx.iloc[i] / 40 + psar.iloc[i] * 0.2 + supertrend.iloc[i] * 0.2 + hull.iloc[i] * 0.15 + vortex.iloc[i] * 0.3 + tema.iloc[i] * 0.1)

        composite = (
            weights["trend"] * trend_score +
            weights["momentum"] * momentum_score +
            weights["mean_rev"] * mean_rev_score +
            weights["volume"] * volume_score +
            weights["strength"] * strength_score
        )

        # Funding influence for perps
        if asset_class == "perp" and not pd.isna(funding.iloc[i]):
            composite += np.tanh(funding.iloc[i] * 100) * 0.05

        # Adaptive threshold
        threshold = 0.15
        if regime == "high_vol":
            threshold = 0.25
        elif regime == "trending":
            threshold = 0.12
        elif regime == "ranging":
            threshold = 0.20
        if adx.iloc[i] > 30:
            threshold *= 0.9

        # Anomaly dampening including entropy, volume, Hull, TEMA, Vortex, StochRSI, Ultimate divergence
        z_ret = (close.iloc[i] - close.rolling(20).mean().iloc[i]) / close.rolling(20).std().iloc[i] if close.rolling(20).std().iloc[i] > 0 else 0
        z_vol = (volume.iloc[i] - volume.rolling(20).mean().iloc[i]) / volume.rolling(20).std().iloc[i] if volume.rolling(20).std().iloc[i] > 0 else 0
        ent_val = entropy.iloc[i] if not pd.isna(entropy.iloc[i]) else 0
        hull_div = abs(hull.iloc[i]) if not pd.isna(hull.iloc[i]) else 0
        tema_div = abs(tema.iloc[i]) if not pd.isna(tema.iloc[i]) else 0
        vortex_ext = abs(vortex.iloc[i]) if not pd.isna(vortex.iloc[i]) else 0
        stoch_rsi_ext = abs(stoch_rsi.iloc[i] - 50) / 50 if not pd.isna(stoch_rsi.iloc[i]) else 0
        ultimate_ext = abs(ultimate.iloc[i] - 50) / 50 if not pd.isna(ultimate.iloc[i]) else 0
        if abs(z_ret) > 2.5 or abs(z_vol) > 3 or abs(fisher.iloc[i]) > 2 or abs(roc.iloc[i]) > 15 or atr.iloc[i] / close.iloc[i] > 0.05 or ent_val > 0.05 or abs(vol_profile.iloc[i]) > 0.1 or hull_div > 0.08 or tema_div > 0.06 or vortex_ext > 0.5 or stoch_rsi_ext > 0.8 or ultimate_ext > 0.7:
            composite *= 0.5

        signal = "hold"
        reason = f"regime={regime}"
        if composite > threshold:
            signal = "buy"
            reason += ", strong composite"
        elif composite < -threshold:
            signal = "sell"
            reason += ", weak composite"

        signals.append({
            "timestamp": str(df["timestamp"].iloc[i]),
            "signal": signal,
            "score": round(float(composite), 4),
            "regime": regime,
            "asset_class": asset_class,
            "rsi": round(float(rsi.iloc[i]), 2) if not pd.isna(rsi.iloc[i]) else None,
            "bb_pct": round(float(bb_pct.iloc[i]), 3) if not pd.isna(bb_pct.iloc[i]) else None,
            "adx": round(float(adx.iloc[i]), 1) if not pd.isna(adx.iloc[i]) else None,
            "tsi": round(float(tsi.iloc[i]), 1) if not pd.isna(tsi.iloc[i]) else None,
            "psar": round(float(psar.iloc[i]), 3) if not pd.isna(psar.iloc[i]) else None,
            "supertrend": round(float(supertrend.iloc[i]), 3) if not pd.isna(supertrend.iloc[i]) else None,
            "hull": round(float(hull.iloc[i]), 4) if not pd.isna(hull.iloc[i]) else None,
            "tema": round(float(tema.iloc[i]), 4) if not pd.isna(tema.iloc[i]) else None,
            "vortex": round(float(vortex.iloc[i]), 3) if not pd.isna(vortex.iloc[i]) else None,
            "cmo": round(float(cmo.iloc[i]), 1) if not pd.isna(cmo.iloc[i]) else None,
            "stoch_rsi": round(float(stoch_rsi.iloc[i]), 1) if not pd.isna(stoch_rsi.iloc[i]) else None,
            "ultimate": round(float(ultimate.iloc[i]), 1) if not pd.isna(ultimate.iloc[i]) else None,
            "vol_delta": round(float(vol_delta.iloc[i]), 3) if not pd.isna(vol_delta.iloc[i]) else None,
            "reason": reason
        })

    return signals[-5:]  # Return recent signals for demo
