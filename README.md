# GenLayer Crypto Sentiment Oracle

This repository contains an Intelligent Contract for the GenLayer Bradbury Testnet that performs real-time sentiment analysis on cryptocurrencies.

## 🚀 Features
- **Real-time Price Data:** Fetches live data from CoinGecko.
- **News Aggregation:** Scrapes recent headlines from CryptoPanic.
- **AI Sentiment Analysis:** Uses GenVM's non-deterministic AI capabilities to provide a Bullish/Bearish/Neutral verdict with reasoning.
- **On-Chain Persistence:** Saves the latest analysis report directly on the GenLayer blockchain.

## 📄 Contract Details
- **Contract Name:** `CryptoSentimentOracle`
- **Runner ID:** `py-genlayer:15qfivjvy80800rh998pcxmd2m8va1wq2qzqhz850n8ggcr4i9q0` (Pinned for Bradbury Testnet)

## 🛠️ Usage
To deploy the contract to GenLayer Bradbury:
```bash
npx genlayer deploy --contract crypto_sentiment_oracle.py
```

To call the analysis method:
```bash
npx genlayer call <CONTRACT_ADDRESS> analyze --args "bitcoin" "2026-04-26T00:00:00Z"
```

## 📜 License
MIT
