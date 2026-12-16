"""Zero-trust security utilities for paper-only system (enhanced v196)."""
import hashlib
import hmac
import json
import re
from datetime import datetime
from typing import Any, Dict, List, Optional
import time
import pandas as pd

class RateLimiter:
    def __init__(self, capacity: int = 50, refill_rate: float = 1.0, burst: int = 20):
        self.capacity = capacity
        self.tokens = capacity
        self.refill_rate = refill_rate
        self.burst = burst
        self.last_refill = time.time()

    def allow(self) -> bool:
        now = time.time()
        self.tokens = min(self.capacity + self.burst, self.tokens + (now - self.last_refill) * self.refill_rate)
        self.last_refill = now
        if self.tokens >= 1:
            self.tokens -= 1
            return True
        return False

class CircuitBreaker:
    def __init__(self, failure_threshold: int = 5, recovery_timeout: float = 30.0):
        self.failure_threshold = failure_threshold
        self.recovery_timeout = recovery_timeout
        self.failures = 0
        self.last_failure = 0.0
        self.state = "closed"
        self.half_open_successes = 0

    def allow(self) -> bool:
        now = time.time()
        if self.state == "open":
            if now - self.last_failure > self.recovery_timeout:
                self.state = "half-open"
                self.half_open_successes = 0
                return True
            return False
        return True

    def record_success(self):
        if self.state == "half-open":
            self.half_open_successes += 1
            if self.half_open_successes >= 2:
                self.failures = 0
                self.state = "closed"
        else:
            self.failures = 0
            self.state = "closed"

    def record_failure(self):
        self.failures += 1
        self.last_failure = time.time()
        if self.failures >= self.failure_threshold:
            self.state = "open"

def validate_ohlc(df: pd.DataFrame) -> bool:
    """Enhanced OHLC sanity checks."""
    if df.empty or not all(col in df.columns for col in ["open", "high", "low", "close", "volume"]):
        return False
    if (df["high"] < df["low"]).any() or (df["high"] < df[["open", "close"]].max(axis=1)).any() or (df["low"] > df[["open", "close"]].min(axis=1)).any():
        return False
    if (df[["open", "high", "low", "close", "volume"]] <= 0).any().any():
        return False
    if (df["close"].pct_change().abs() > 0.5).any():
        return False
    if ((df["high"] - df["low"]) / df["close"] > 0.5).any():
        return False
    return True

def sanitize_input(text: str, max_len: int = 10000) -> str:
    """Basic input sanitization."""
    if not isinstance(text, str):
        return ""
    text = text[:max_len]
    text = re.sub(r'[\x00-\x08\x0B\x0C\x0E-\x1F\x7F]', '', text)
    return text

def redact_secrets(text: str) -> str:
    patterns = [
        r'(sk-[a-zA-Z0-9_-]{20,})',
        r'(xai-[a-zA-Z0-9_-]{20,})',
        r'(api[_-]?key[=:]\s*["\']?)([a-zA-Z0-9_-]{10,})',
        r'(secret[=:]\s*["\']?)([a-zA-Z0-9_-]{8,})',
        r'(private[_-]?key[=:]\s*["\']?)([a-zA-Z0-9_-]{20,})',
        r'(0x[a-fA-F0-9]{40,})',
        r'(mnemonic|seed phrase|recovery phrase)[=:]\s*[\w\s]{20,}',
        r'(token[=:]\s*["\']?)([a-zA-Z0-9_-]{15,})',
        r'(password[=:]\s*["\']?)([^"\'\s]{6,})',
        r'(bearer\s+)([a-zA-Z0-9_.-]{20,})',
        r'(eyJ[a-zA-Z0-9_-]+\.[a-zA-Z0-9_-]+\.[a-zA-Z0-9_-]+)',
        r'([a-fA-F0-9]{64,})',
        r'(ssh-rsa\s+[A-Za-z0-9+/=]+)',
        r'(AKIA[0-9A-Z]{16})',
        r'(aws_secret_access_key[=:]\s*["\']?)([a-zA-Z0-9/+=]{40,})',
        r'(-----BEGIN\s+(RSA|EC|OPENSSH)\s+PRIVATE\s+KEY-----)',
        r'(ghp_[a-zA-Z0-9]{36})',
        r'(AIza[0-9A-Za-z\-_]{35})',
        r'(sk_live_[a-zA-Z0-9]{24,})',
        r'(AC[a-z0-9]{32})',
        r'(discord[._-]?bot[._-]?token[=:]\s*["\']?)([a-zA-Z0-9._-]{20,})',
        r'(azure[_-]?key[=:]\s*["\']?)([a-zA-Z0-9_-]{20,})',
        r'(slack[_-]?token[=:]\s*["\']?)([a-zA-Z0-9-]{20,})',
        r'(telegram[_-]?bot[_-]?token[=:]\s*["\']?)([0-9]{8,}:[a-zA-Z0-9_-]{30,})',
        r'(AIzaSy[0-9A-Za-z\-_]{33})',
        r'(binance[_-]?api[_-]?key[=:]\s*["\']?)([a-zA-Z0-9]{20,})',
        r'(solana[_-]?key|private[_-]?key)[=:]\s*["\']?([1-9A-HJ-NP-Za-km-z]{32,})',
        r'(okx|bybit|kucoin|gate|bitget|kraken|huobi|coinbase|gemini|bitfinex|bitstamp|mexc|lbank|phemex|deribit|bitmex|hyperliquid)[_-]?api[=:]\s*["\']?([a-zA-Z0-9_-]{16,})',
        r'(wallet[_-]?seed|phrase|mnemonic)[=:]\s*[\w\s]{12,}',
        r'(ethereum[_-]?private)[=:]\s*["\']?([a-fA-F0-9]{64})',
        r'(metamask|ledger|trezor|coldcard|bitbox)[_-]?(seed|phrase|key|recovery)[=:]\s*[\w\s]{10,}',
        r'(session[_-]?token[=:]\s*["\']?)([a-zA-Z0-9_-]{20,})',
        r'(phantom|solflare|trustwallet|keplr|rabby)[_-]?(seed|phrase|key)[=:]\s*[\w\s]{10,}',
        r'(bitget|mexc|lbank|phemex)[_-]?api[_-]?key[=:]\s*["\']?([a-zA-Z0-9_-]{16,})',
        r'(cosmos[_-]?seed|polkadot[_-]?seed|substrate[_-]?mnemonic|near[_-]?seed)[=:]\s*[\w\s]{12,}',
        r'(near[_-]?key|aptos[_-]?key|sui[_-]?key|sei[_-]?key)[=:]\s*["\']?([a-zA-Z0-9]{32,})',
        r'(ledger|trezor|coldcard|bitbox02)[_-]?(seed|phrase|recovery)[=:]\s*[\w\s]{10,}',
        r'(binance|coinbase|kraken|okx)[_-]?secret[=:]\s*["\']?([a-zA-Z0-9_-]{20,})',
        r'(hw_wallet[_-]?mnemonic)[=:]\s*[\w\s]{12,}',
        r'(api[_-]?secret[=:]\s*["\']?)([a-zA-Z0-9_-]{16,})',
        r'(sk-ant-[a-zA-Z0-9_-]{20,})',
        r'(anthropic[_-]?api[_-]?key[=:]\s*["\']?)([a-zA-Z0-9_-]{20,})',
        r'(openai[_-]?api[_-]?key[=:]\s*["\']?)([a-zA-Z0-9_-]{20,})',
        r'(grok[_-]?api[_-]?key[=:]\s*["\']?)([a-zA-Z0-9_-]{20,})',
        r'(claude[_-]?api[_-]?key[=:]\s*["\']?)([a-zA-Z0-9_-]{20,})',
        r'(exodus|atomic|trust|metamask)[_-]?(seed|phrase|key|mnemonic)[=:]\s*[\w\s]{10,}',
        r'(binance[_-]?secret|coinbase[_-]?secret|kraken[_-]?secret)[=:]\s*["\']?([a-zA-Z0-9_-]{16,})',
        r'(hyperliquid[_-]?api[_-]?key[=:]\s*["\']?)([a-zA-Z0-9_-]{16,})',
        r'(dydx[_-]?api[=:]\s*["\']?)([a-zA-Z0-9_-]{16,})',
        r'(vertex[_-]?api[_-]?key[=:]\s*["\']?)([a-zA-Z0-9_-]{16,})',
        r'(gmx[_-]?api[=:]\s*["\']?)([a-zA-Z0-9_-]{16,})',
        r'(synthetix[_-]?api[=:]\s*["\']?)([a-zA-Z0-9_-]{16,})',
        r'(avalanche[_-]?key|avax[_-]?private)[=:]\s*["\']?([a-zA-Z0-9]{32,})',
        r'(polygon[_-]?key|matic[_-]?private)[=:]\s*["\']?([a-zA-Z0-9]{32,})',
        r'(arbitrum[_-]?key|optimism[_-]?key)[=:]\s*["\']?([a-zA-Z0-9]{32,})',
        r'(base[_-]?key|scroll[_-]?key|zksync[_-]?key)[=:]\s*["\']?([a-zA-Z0-9]{32,})',
        r'(gemini[_-]?api[_-]?secret[=:]\s*["\']?)([a-zA-Z0-9_-]{16,})',
        r'(bitstamp[_-]?api[_-]?secret[=:]\s*["\']?)([a-zA-Z0-9_-]{16,})',
        r'(linea[_-]?key|mantle[_-]?key|blast[_-]?key)[=:]\s*["\']?([a-zA-Z0-9]{32,})',
        r'(hyperliquid[_-]?secret|dydx[_-]?secret|gmx[_-]?secret)[=:]\s*["\']?([a-zA-Z0-9_-]{16,})',
        r'(phantom[_-]?seed|solflare[_-]?mnemonic)[=:]\s*[\w\s]{12,}',
        r'(sk-proj-[a-zA-Z0-9_-]{20,})',
        r'(xai[_-]?api[_-]?key[=:]\s*["\']?)([a-zA-Z0-9_-]{20,})',
        r'(ton[_-]?seed|toncoin[_-]?mnemonic)[=:]\s*[\w\s]{12,}',
        r'(cardano[_-]?seed|ada[_-]?mnemonic)[=:]\s*[\w\s]{12,}',
        r'(ripple[_-]?secret|xrp[_-]?key)[=:]\s*["\']?([a-zA-Z0-9]{20,})',
        r'(stellar[_-]?secret|xlm[_-]?key)[=:]\s*["\']?([a-zA-Z0-9]{20,})',
        r'(sui[_-]?mnemonic|aptos[_-]?seed)[=:]\s*[\w\s]{12,}',
        r'(berachain|berachain[_-]?key)[=:]\s*["\']?([a-zA-Z0-9]{32,})',
        r'(bitcoin[_-]?private|btc[_-]?key|wif)[=:]\s*["\']?([5KL][1-9A-HJ-NP-Za-km-z]{50,})',
        r'(bitbox|coldcard|trezor|ledger)[_-]?(seed|phrase|mnemonic|recovery)[=:]\s*[\w\s]{12,}',
        r'(sk-or-[a-zA-Z0-9_-]{20,})',
        r'(openrouter[_-]?api[_-]?key[=:]\s*["\']?)([a-zA-Z0-9_-]{20,})',
        r'(together[_-]?api[_-]?key[=:]\s*["\']?)([a-zA-Z0-9_-]{20,})',
        r'(fireworks[_-]?api[_-]?key[=:]\s*["\']?)([a-zA-Z0-9_-]{20,})',
        r'(groq[_-]?api[_-]?key[=:]\s*["\']?)([a-zA-Z0-9_-]{20,})',
        r'(mistral[_-]?api[_-]?key[=:]\s*["\']?)([a-zA-Z0-9_-]{20,})',
        r'(cohere[_-]?api[_-]?key[=:]\s*["\']?)([a-zA-Z0-9_-]{20,})',
        r'(bitcoin[_-]?address|btc[_-]?addr)[=:]\s*["\']?([13][a-km-zA-HJ-NP-Z1-9]{25,34}|bc1[a-z0-9]{39,59})',
        r'(electrum|wasabi|sparrow)[_-]?(seed|phrase|key)[=:]\s*[\w\s]{12,}',
        r'(deepseek[_-]?api[_-]?key[=:]\s*["\']?)([a-zA-Z0-9_-]{20,})',
        r'(qwen[_-]?api[_-]?key[=:]\s*["\']?)([a-zA-Z0-9_-]{20,})',
        r'(gemini[_-]?api[_-]?key[=:]\s*["\']?)([a-zA-Z0-9_-]{20,})',
        r'(perplexity[_-]?api[_-]?key[=:]\s*["\']?)([a-zA-Z0-9_-]{20,})',
        r'(sui[_-]?private|aptos[_-]?private)[=:]\s*["\']?([a-zA-Z0-9]{32,})',
        r'(sei[_-]?seed|inj[_-]?mnemonic)[=:]\s*[\w\s]{12,}',
        r'(hyperliquid[_-]?private|dydx[_-]?private)[=:]\s*["\']?([a-zA-Z0-9_-]{20,})',
        # Additional for v193
        r'(grok[_-]?xai[_-]?key[=:]\s*["\']?)([a-zA-Z0-9_-]{20,})',
        r'(claude[_-]?opus[_-]?key|claude[_-]?sonnet[_-]?key)[=:]\s*["\']?([a-zA-Z0-9_-]{20,})',
        r'(scroll[_-]?key|zksync[_-]?era[_-]?key|mode[_-]?key)[=:]\s*["\']?([a-zA-Z0-9]{32,})',
        r'(celestia[_-]?seed|dymension[_-]?mnemonic)[=:]\s*[\w\s]{12,}',
        # Additional for v194
        r'(grok[_-]?api[_-]?key|xai[_-]?grok[_-]?key)[=:]\s*["\']?([a-zA-Z0-9_-]{20,})',
        r'(anthropic[_-]?claude[_-]?key|claude[_-]?haiku[_-]?key)[=:]\s*["\']?([a-zA-Z0-9_-]{20,})',
        r'(monad[_-]?key|blast[_-]?l2[_-]?key)[=:]\s*["\']?([a-zA-Z0-9]{32,})',
        r'(eigenlayer[_-]?seed|restaking[_-]?mnemonic)[=:]\s*[\w\s]{12,}',
        r'(backpack[_-]?key|jupiter[_-]?api)[=:]\s*["\']?([a-zA-Z0-9_-]{16,})',
        # Additional for v195
        r'(grok[_-]?imagine[_-]?key|xai[_-]?imagine)[=:]\s*["\']?([a-zA-Z0-9_-]{20,})',
        r'(claude[_-]?3[_-]?5[_-]?key|claude[_-]?3[_-]?opus)[=:]\s*["\']?([a-zA-Z0-9_-]{20,})',
        r'(movement[_-]?key|aptos[_-]?move[_-]?key)[=:]\s*["\']?([a-zA-Z0-9]{32,})',
        r'(eigenlayer[_-]?restaking|restake[_-]?mnemonic)[=:]\s*[\w\s]{12,}',
        r'(jito[_-]?key|solana[_-]?mev[_-]?api)[=:]\s*["\']?([a-zA-Z0-9_-]{16,})',
        r'(solana[_-]?private[_-]?key|sol[_-]?secret)[=:]\s*["\']?([1-9A-HJ-NP-Za-km-z]{32,})',
        # Additional for v196
        r'(grok[_-]?4[_-]?key|xai[_-]?grok[_-]?4)[=:]\s*["\']?([a-zA-Z0-9_-]{20,})',
        r'(claude[_-]?4[_-]?key|claude[_-]?opus[_-]?4)[=:]\s*["\']?([a-zA-Z0-9_-]{20,})',
        r'(celestia[_-]?key|dymension[_-]?key|modular[_-]?da[_-]?key)[=:]\s*["\']?([a-zA-Z0-9]{32,})',
        r'(hyperliquid[_-]?api[_-]?secret|vertex[_-]?secret)[=:]\s*["\']?([a-zA-Z0-9_-]{16,})',
        r'(backpack[_-]?seed|jupiter[_-]?mnemonic)[=:]\s*[\w\s]{12,}',
        r'(eigenlayer[_-]?operator[_-]?key|restaking[_-]?operator)[=:]\s*["\']?([a-zA-Z0-9_-]{16,})',
    ]
    result = text
    for pat in patterns:
        result = re.sub(pat, r'\1***REDACTED***', result, flags=re.IGNORECASE)
    return result

class AuditLog:
    def __init__(self, hmac_key: Optional[bytes] = None):
        self.entries: List[Dict[str, Any]] = []
        self.hmac_key = hmac_key or b"demo-research-key-v196-enhanced"
        self.sequence = 0
        self.rotation_counter = 0

    def log(self, event: Dict[str, Any]) -> str:
        self.sequence += 1
        entry = {
            "seq": self.sequence,
            "ts": datetime.utcnow().isoformat() + "Z",
            "event": event,
            "prev_hash": self._last_hash() or "genesis",
            "key_version": self.rotation_counter
        }
        payload = json.dumps(entry, sort_keys=True, default=str).encode()
        entry["hash"] = hashlib.sha256(payload).hexdigest()
        entry["hmac"] = hmac.new(self.hmac_key, payload, hashlib.sha256).hexdigest()
        self.entries.append(entry)
        if self.sequence % 10 == 0:  # more frequent rotation stub for v196
            self.rotation_counter += 1
            self.hmac_key = hashlib.sha256(self.hmac_key + str(self.rotation_counter).encode()).digest()
        return entry["hash"]

    def _last_hash(self) -> Optional[str]:
        return self.entries[-1]["hash"] if self.entries else None

    def merkle_root(self) -> str:
        if not self.entries:
            return "empty"
        hashes = [e["hash"] for e in self.entries]
        while len(hashes) > 1:
            if len(hashes) % 2 == 1:
                hashes.append(hashes[-1])
            hashes = [hashlib.sha256((hashes[i] + hashes[i+1]).encode()).hexdigest()
                      for i in range(0, len(hashes), 2)]
        return hashes[0]

    def verify_integrity(self) -> bool:
        if not self.entries:
            return True
        for i, e in enumerate(self.entries):
            payload = json.dumps({k: e[k] for k in e if k not in ("hash", "hmac")}, sort_keys=True, default=str).encode()
            expected_hash = hashlib.sha256(payload).hexdigest()
            expected_hmac = hmac.new(self.hmac_key, payload, hashlib.sha256).hexdigest()
            if e.get("hash") != expected_hash or e.get("hmac") != expected_hmac:
                return False
            if i > 0 and e.get("prev_hash") != self.entries[i-1]["hash"]:
                return False
            if e.get("seq") != i + 1:
                return False
        return True

    def export(self) -> str:
        return json.dumps([{"seq": e["seq"], "ts": e["ts"], "hash": e["hash"]} for e in self.entries], indent=2)
