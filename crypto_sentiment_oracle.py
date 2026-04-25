# { "Depends": "py-genlayer:15qfivjvy80800rh998pcxmd2m8va1wq2qzqhz850n8ggcr4i9q0" }
from genlayer import *
import json

class CryptoSentimentOracle(gl.Contract):
    # ── Flat storage fields — Studio schema parser requires simple types ──────
    coin_id: str
    price_usd: str
    change_24h: str
    sentiment: str      # "BULLISH" | "BEARISH" | "NEUTRAL"
    confidence: str     # "HIGH" | "MEDIUM" | "LOW"
    reasoning: str
    last_updated: str
    total_analyses: u256

    def __init__(self) -> None:
        self.coin_id = ""
        self.price_usd = ""
        self.change_24h = ""
        self.sentiment = "NEUTRAL"
        self.confidence = "LOW"
        self.reasoning = "No analysis run yet."
        self.last_updated = ""
        self.total_analyses = 0

    # ─────────────────────────────────────────────────────────────────────────
    # READ METHODS  (free, no consensus needed)
    # ─────────────────────────────────────────────────────────────────────────

    @gl.public.view
    def get_latest_report(self) -> str:
        """Returns the latest sentiment report as a JSON string."""
        report = {
            "coin_id": self.coin_id,
            "price_usd": self.price_usd,
            "change_24h": self.change_24h,
            "sentiment": self.sentiment,
            "confidence": self.confidence,
            "reasoning": self.reasoning,
            "last_updated": self.last_updated,
            "total_analyses": str(self.total_analyses),
        }
        return json.dumps(report)

    @gl.public.view
    def get_sentiment(self) -> str:
        """Returns just the current sentiment verdict: BULLISH / BEARISH / NEUTRAL."""
        return self.sentiment

    @gl.public.view
    def get_total_analyses(self) -> u256:
        """Returns how many times analyze() has been called."""
        return self.total_analyses

    # ─────────────────────────────────────────────────────────────────────────
    # WRITE METHOD  (goes through validator consensus)
    # ─────────────────────────────────────────────────────────────────────────

    @gl.public.write
    def analyze(self, coin_id: str, timestamp: str) -> None:
        """
        Fetch live market data for `coin_id`, run LLM sentiment analysis,
        and store the result on-chain.

        Parameters:
          coin_id   -- CoinGecko coin ID e.g. "bitcoin", "ethereum", "solana"
          timestamp -- ISO string from caller e.g. "2026-04-25T10:00Z"
                       (GenVM has no clock so caller supplies this)
        """
        coin_id = coin_id.lower().strip()

        # ── 1. Fetch live price data from CoinGecko (no API key required) ────
        price_url = (
            "https://api.coingecko.com/api/v3/simple/price"
            "?ids=" + coin_id
            + "&vs_currencies=usd"
            + "&include_24hr_change=true"
            + "&include_market_cap=true"
        )
        price_raw = gl.nondet.web.get_as_text(price_url)

        # ── 2. Fetch hot crypto headlines from CryptoPanic (public feed) ─────
        news_url = (
            "https://cryptopanic.com/api/v1/posts/"
            "?auth_token=public"
            "&currencies=" + coin_id[:3].upper()
            + "&filter=hot&public=true"
        )
        news_raw = gl.nondet.web.get_as_text(news_url)

        # ── 3. Build the analysis prompt ──────────────────────────────────────
        prompt = (
            "You are a professional crypto market analyst.\n\n"
            "Analyze the following live data for " + coin_id.upper() + " and respond with ONLY a JSON object.\n\n"
            "== PRICE DATA (CoinGecko) ==\n"
            + price_raw[:1500]
            + "\n\n== NEWS HEADLINES (CryptoPanic) ==\n"
            + news_raw[:2000]
            + '\n\nReturn ONLY this JSON, no markdown, no explanation outside it:\n'
            '{\n'
            '  "price_usd": "<current USD price as a string>",\n'
            '  "change_24h": "<24h percent change, e.g. \'+3.2%\' or \'-1.8%\'>",\n'
            '  "sentiment": "<exactly one of: BULLISH, BEARISH, NEUTRAL>",\n'
            '  "confidence": "<exactly one of: HIGH, MEDIUM, LOW>",\n'
            '  "reasoning": "<2-3 sentences grounded in the data above>"\n'
            '}\n\n'
            "Rules:\n"
            "- Base verdict ONLY on the data provided, not on prior knowledge.\n"
            "- If price data is missing or malformed, use NEUTRAL and LOW confidence.\n"
        )

        # ── 4. Leader executes the LLM call ───────────────────────────────────
        def leader_fn():
            return gl.nondet.exec_prompt(prompt, response_format="json")

        # ── 5. Validators check equivalence (direction must match) ─────────────
        # Different validators may see slightly different price data fetched at
        # different moments, but the directional verdict should be consistent.
        def validator_fn(leaders_res) -> bool:
            if not isinstance(leaders_res, gl.vm.Return):
                return False
            try:
                my_result = leader_fn()
                return my_result["sentiment"] == leaders_res.calldata["sentiment"]
            except Exception:
                return False

        result = gl.vm.run_nondet_unsafe(leader_fn, validator_fn)

        # ── 6. Persist results on-chain ───────────────────────────────────────
        self.coin_id = coin_id
        self.price_usd = str(result.get("price_usd", "N/A"))
        self.change_24h = str(result.get("change_24h", "N/A"))
        self.sentiment = str(result.get("sentiment", "NEUTRAL"))
        self.confidence = str(result.get("confidence", "LOW"))
        self.reasoning = str(result.get("reasoning", ""))
        self.last_updated = timestamp
        self.total_analyses = self.total_analyses + 1
