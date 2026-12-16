# Trading Strategies - v196 Enhanced

## Overview
Multi-factor adaptive strategies tailored per asset class. Combines trend, momentum, volatility, volume, and regime information into a scored signal (buy/sell/hold).

## Key Indicators (implemented)
- RSI (relative strength)
- MACD histogram
- Bollinger %B
- Stochastic oscillator
- ATR (Average True Range)
- ADX (Average Directional Index)
- CCI (Commodity Channel Index)
- OBV (On-Balance Volume)
- Williams %R
- MFI (Money Flow Index)
- Aroon oscillator
- Volume profile proxies
- Fisher Transform
- CMF (Chaikin Money Flow)
- Donchian Channel position
- ROC (Rate of Change)
- Ichimoku strength proxy (simplified)
- Keltner Channel position
- Parabolic SAR proxy
- TSI (True Strength Index) proxy
- Enhanced Supertrend proxy (refined direction bias)
- Hull Moving Average (HMA) proxy
- TEMA (Triple EMA) proxy
- Vortex Indicator proxy
- Chande Momentum Oscillator (CMO) proxy
- Stochastic RSI proxy (new in v196 for refined momentum extremes)
- Ultimate Oscillator proxy (new in v196 for multi-timeframe confirmation)
- Enhanced volume delta proxy (new in v196)
- Multi-horizon trend (5/10/20/50/100/200-bar) with improved confluence
- Regime classification (trending / volatile_trending / high_vol / ranging)
- Anomaly z-score (returns, volume, range) + entropy proxy + Hull/TEMA/Vortex/StochRSI/Ultimate divergence
- Funding rate influence (for perp)

## Regime Classification
- Based on ATR relative to price and recent return volatility + trend strength + ADX
- Influences adaptive thresholds and scoring weights

## Asset-Class Specific Weighting
Weights tuned per class (slightly refined from v195):
- Higher momentum for high_vol / meme
- Higher mean-reversion for stable / yield
- Higher trend for major / perp / layer1
- Volume confirmation across classes
- ADX, multi-horizon, Aroon, Ichimoku, Keltner, PSAR, Supertrend, Hull, TEMA, Vortex for trend strength
- Fisher, ROC, TSI, CMO, StochRSI, Ultimate Osc for momentum extremes
- Donchian, CMF, volume profile, volume delta for additional mean-reversion and volume confirmation
- Funding influence dampens or boosts for perps
- Entropy, z-score, Hull, TEMA, Vortex, StochRSI, and Ultimate divergence for anomaly dampening

## Scoring & Signals
- Composite score with tanh-normalized contributions including all indicators
- Adaptive threshold based on regime, asset class, ADX
- Anomaly dampening: extreme values, high ATR, high z-score (returns/volume), extreme Fisher/ROC, high entropy, high Hull/TEMA/Vortex/StochRSI/Ultimate divergence
- Outputs structured signal dict with component values and reason

## Risk Notes
All signals are informational only. Always validate with backtesting, paper trading, and risk management. No execution logic included.
