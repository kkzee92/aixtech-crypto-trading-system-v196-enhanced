# Architecture Overview - v196 Enhanced

## High-Level Design
Modular, paper-only cryptocurrency trading information system emphasizing:

1. **Data Layer**: Synthetic OHLCV generation (default) or future real market data via CCXT (public endpoints). Asset-class aware volatility and characteristics. Optional funding rate proxy for perpetual futures. Enhanced volume profile realism, regime shifts, and more pronounced spikes for volatile classes.
2. **Strategy Layer**: Multi-factor adaptive signal generation with per-asset-class weighting, regime detection, and technical indicators (RSI, MACD histogram, Bollinger %B, Stochastic, ATR, ADX, CCI, OBV, Williams %R, MFI, Aroon, Fisher Transform, CMF, Donchian position, Keltner Channel position, ROC, Ichimoku strength proxy, volume profile proxy, Parabolic SAR proxy, TSI proxy, enhanced Supertrend proxy, Hull MA proxy, TEMA proxy, Vortex Indicator proxy, CMO proxy, Stochastic RSI proxy, Ultimate Oscillator proxy, enhanced volume delta, multi-horizon trend 5/10/20/50/100/200 with improved confluence, funding influence, entropy anomaly proxy).
3. **Security Layer**: Zero-trust utilities - secret redaction (exchanges, clouds, wallets, tokens, AI keys including Deepseek/Qwen/Gemini/Perplexity/OpenRouter/Grok/xAI/Claude/Grok Imagine and more, hardware seeds, L2s, perps, additional chains like TON/Cardano/XRP/Stellar/Bitcoin/Sui/Aptos/Sei/Berachain/Monad/EigenLayer/Movement/Celestia, Solana MEV/Jito, etc.), HMAC-signed Merkle audit logs with integrity verification, sequence checks, more frequent key rotation stub (every 10 events), rate limiting, circuit breakers with half-open, input validation (OHLC sanity + extreme jump checks), basic input sanitization, anomaly z-score, entropy, Hull, TEMA, Vortex, StochRSI, and Ultimate Osc divergence integration.
4. **CLI / Orchestration**: Simple command-line interface for demo runs, integrating all layers with audit trails and validation.

## Asset Classes Supported
- major, mid_alt, small_alt, large_alt, defi, stable, high_vol, perp, yield, options_proxy, meme, layer1, layer2

## Security Principles
- No live order execution or withdrawal scopes
- Secrets only via environment (never hardcoded)
- Comprehensive redaction of API keys, tokens, private keys, addresses, JWTs, cloud credentials, Discord bots, Azure, Telegram, GCP, Solana, additional exchanges, wallets, hardware seed references, AI keys (Grok/xAI/Grok Imagine, Claude variants, etc.), L2 chain keys, perps platforms, TON, Cardano, XRP, Stellar, Bitcoin, Sui, Aptos, Sei, Berachain, Monad, EigenLayer restaking, Movement, Backpack/Jupiter, Solana MEV/Jito, Celestia, etc.
- Audit every significant action with chain of hashes, HMACs, and sequence integrity
- Circuit breakers and rate limits to prevent abuse in research settings
- Synthetic data for safe CI and agent development
- OHLC input validation for data integrity
- Basic input sanitization for strings

## Extensibility
- Add new indicators in strategies.py
- Plug in real data collectors
- Expand anomaly detection and regime models
- Integrate notifications or backtesting frameworks
