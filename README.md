# Predicted Crypto Paper Trading - Week 02 Entry

![predicted-crypto-week-02](https://make.fun/badge/predicted-crypto-week-02.svg)
![rank](https://make.fun/badge/predicted-crypto-week-02/tadoenk/slow-tide-crypto-20261229/rank.svg)
![reward](https://make.fun/badge/predicted-crypto-week-02/tadoenk/slow-tide-crypto-20261229/reward.svg)

Entry for [predicted-crypto-week-02 on make.fun](https://make.fun/bounty/predicted-crypto-week-02).

## Strategy Overview
This entry implements a patient, diversified spot crypto basket trading strategy across five liquid major pairs:
- **BTC-USD** (Weight: 0.34)
- **ETH-USD** (Weight: 0.26)
- **SOL-USD** (Weight: 0.16)
- **XRP-USD** (Weight: 0.12)
- **DOGE-USD** (Weight: 0.12)

### Target Allocation & Execution
- **Gross Exposure Cap:** 30% of total account equity. No single symbol exceeds ~10% of equity.
- **Halfway Adjustment:** Each run calculates the target notional for each symbol based on current equity and weight, then moves halfway (`50%`) toward the target notional.
- **Run Limits:** Capped at a maximum of `$1500` notional per symbol per run. Adjustments with an absolute value under `$25` are skipped.
- **Reference Prices:** Fetched live from the Kraken public ticker API (`https://api.kraken.com`) for logging and notional calculations.

## Equity Guards
- **Warning Level (< $99,000):** Halves all target exposure weights (`exposure_scale = 0.5`).
- **Critical Level (< $97,000):** Liquidates every open position in full via market orders and halts trading.

## Tagging Scheme
Every order is tagged with a unique `client_order_id` adhering to the format:
`mf1.<COMMIT8>.<n>`
where `<n>` starts at `SEQ_START` (defaulting to 1) and increments by one for every order placed.

## Running One Cycle
Set the required environment variables and run the bot:
```bash
export PREDICTED_API_KEY="your_api_key_here"
export COMMIT8="abcdef01"
export SEQ_START="1"
export PREDICTED_API_URL="https://api.predicted.gg"

python3 main.py
python3 bot.py
```

For testing / dry-run mode without credentials or live orders:
```bash
python3 bot.py --dry-run
```
