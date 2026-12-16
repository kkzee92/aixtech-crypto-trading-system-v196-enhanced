# Security Policy

## Supported Versions

This is a research/educational paper-only system. No production support.

## Reporting a Vulnerability

Please open an issue or contact the repository owner. Do not report security issues publicly if sensitive.

## Security Features

- Zero-trust principles
- Comprehensive secret redaction (exchanges, wallets, AI keys including Grok/xAI/Grok Imagine/Claude/Deepseek/Qwen/OpenRouter and more, L2s, chains, hardware seeds, additional platforms, Solana MEV/Jito, perps)
- HMAC-signed audit logs with Merkle integrity, sequence checks, and frequent key rotation stubs (every 10 events)
- Rate limiting and circuit breakers with half-open recovery
- Input validation (OHLC sanity + extreme jump/range checks) and sanitization
- No live trading or withdrawal capabilities
