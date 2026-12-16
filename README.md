# AIxTech Crypto Trading System v196-Enhanced

> Enhanced paper-only automated cryptocurrency trading information system with advanced multi-factor adaptive strategies per asset class, refined indicators (Stochastic RSI proxy, Ultimate Oscillator proxy, enhanced volume delta, improved multi-horizon confluence, adaptive asset-class weighting), advanced anomaly detection, and strengthened zero-trust cyber/data security architecture. Research and educational purposes only. Builds on v195 and prior + modular patterns from zeekiankok92.

**Disclaimer:** No live order execution, no withdrawal permissions, no financial advice. Cryptocurrency trading involves substantial risk of loss. This is a paper-only information and signal system.

## Overview
Further enhancements over v195:

- Added Stochastic RSI proxy for better momentum extremes detection
- Added Ultimate Oscillator proxy for multi-timeframe momentum confirmation
- Enhanced volume delta proxy for stronger volume confirmation
- Refined multi-horizon trend confluence and adaptive weighting per asset class
- Improved anomaly detection incorporating new indicators
- Strengthened zero-trust security: expanded secret redaction (additional AI models, chains, wallets, perps platforms), refined AuditLog key rotation and integrity, enhanced input validation
- Synthetic data mode by default for CI and safe development
- Modular structure for extensibility

## Quick Start
```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
PYTHONPATH=src python -m crypto_trading demo
PYTHONPATH=src python -m crypto_trading demo --asset-class defi
PYTHONPATH=src python -m crypto_trading demo --asset-class perp
PYTHONPATH=src python -m crypto_trading demo --asset-class layer2
PYTHONPATH=src python -m crypto_trading demo --asset-class meme
PYTHONPATH=src python -m crypto_trading demo --asset-class high_vol
```

## Architecture
See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

## Strategies
See [docs/trading-strategies.md](docs/trading-strategies.md).

## Security
See [SECURITY.md](SECURITY.md).

## Licence
MIT
