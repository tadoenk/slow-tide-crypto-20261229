#!/usr/bin/env python3
import os
import sys
import json
import urllib.request
import urllib.error

SYMBOLS = ["BTC-USD", "ETH-USD", "SOL-USD", "XRP-USD", "DOGE-USD"]
WEIGHTS = [0.34, 0.26, 0.16, 0.12, 0.12]

def fetch_kraken_prices():
    prices = {}
    pairs = "XXBTZUSD,XETHZUSD,SOLUSD,XRPUSD,DOGEUSD"
    url = f"https://api.kraken.com/0/public/Ticker?pair={pairs}"
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=10) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            result = data.get("result", {})
            # Map Kraken keys back to our symbols
            mapping = {
                "XXBTZUSD": "BTC-USD",
                "XBTUSD": "BTC-USD",
                "XETHZUSD": "ETH-USD",
                "ETHUSD": "ETH-USD",
                "SOLUSD": "SOL-USD",
                "XRPUSD": "XRP-USD",
                "DOGEUSD": "DOGE-USD"
            }
            for k, v in result.items():
                sym = mapping.get(k)
                if not sym:
                    # check substring
                    for s in SYMBOLS:
                        clean_s = s.replace("-", "")
                        if clean_s in k or k in clean_s:
                            sym = s
                            break
                if sym and "c" in v and len(v["c"]) > 0:
                    prices[sym] = float(v["c"][0])
    except Exception as e:
        print(f"Warning: failed to fetch Kraken prices: {e}", file=sys.stderr)
    
    # Fallback default prices if any symbol missing (for dry-run or network issues)
    defaults = {"BTC-USD": 95000.0, "ETH-USD": 3500.0, "SOL-USD": 200.0, "XRP-USD": 2.0, "DOGE-USD": 0.35}
    for s in SYMBOLS:
        if s not in prices:
            prices[s] = defaults[s]
    return prices

def api_request(method, endpoint, api_url, api_key, data=None):
    url = f"{api_url.rstrip('/')}{endpoint}"
    headers = {
        "Content-Type": "application/json",
        "User-Agent": "makefun-bot/1.0"
    }
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"
    
    body = json.dumps(data).encode("utf-8") if data is not None else None
    req = urllib.request.Request(url, data=body, headers=headers, method=method)
    with urllib.request.urlopen(req, timeout=15) as resp:
        return json.loads(resp.read().decode("utf-8"))

def main():
    dry_run = "--dry-run" in sys.argv
    
    api_url = os.environ.get("PREDICTED_API_URL", "https://api.predicted.gg")
    api_key = os.environ.get("PREDICTED_API_KEY", "")
    commit8 = os.environ.get("COMMIT8", "00000000")
    try:
        seq_start = int(os.environ.get("SEQ_START", "1"))
    except ValueError:
        seq_start = 1
        
    if not dry_run and not api_key:
        print("Error: PREDICTED_API_KEY environment variable is required when not in dry-run mode.", file=sys.stderr)
        sys.exit(1)
        
    # Fetch account equity and cash
    equity = 100000.0
    cash = 100000.0
    positions = {} # symbol -> qty
    
    if dry_run:
        print("Dry run mode: using default equity 100000.0, cash 100000.0, no positions.")
    else:
        try:
            acc = api_request("GET", "/v1/account", api_url, api_key)
            equity = float(acc.get("equity", acc.get("total_equity", 100000.0)))
            cash = float(acc.get("cash", acc.get("available_cash", 100000.0)))
        except Exception as e:
            print(f"Error fetching account info: {e}", file=sys.stderr)
            sys.exit(1)
            
        try:
            pos_data = api_request("GET", "/v1/positions", api_url, api_key)
            pos_list = pos_data if isinstance(pos_data, list) else (pos_data.get("positions") or pos_data.get("items", []))
            for p in pos_list:
                sym = p.get("symbol")
                qty = float(p.get("qty", p.get("quantity", 0.0)))
                if sym:
                    positions[sym] = qty
        except Exception as e:
            print(f"Warning: failed to fetch positions: {e}", file=sys.stderr)

    prices = fetch_kraken_prices()
    
    print(f"Account Equity: {equity:.2f}, Cash: {cash:.2f}")
    
    # Equity guard checks
    if equity < 97000.0:
        print("Equity Guard CRITICAL (< 97000): Selling all open positions in full and stopping.")
        orders_placed = 0
        seq = seq_start
        for sym, qty in positions.items():
            if abs(qty) > 1e-8:
                side = "sell" if qty > 0 else "buy"
                qty_str = f"{abs(qty):.6f}"
                client_id = f"mf1.{commit8}.{seq}"
                order_payload = {
                    "asset_class": "crypto",
                    "symbol": sym,
                    "time_in_force": "gtc",
                    "type": "market",
                    "side": side,
                    "qty": qty_str,
                    "client_order_id": client_id
                }
                print(f"Decision: liquidate {sym} qty {qty_str} due to equity < 97000")
                if not dry_run:
                    try:
                        res = api_request("POST", "/v1/orders", api_url, api_key, order_payload)
                        print(f"Order Result: success client_id={client_id} resp={res}")
                    except Exception as e:
                        print(f"Order Result: failed client_id={client_id} err={e}")
                else:
                    print(f"Order Result [DRY RUN]: would submit {order_payload}")
                orders_placed += 1
                seq += 1
        print(f"Final: equity={equity:.2f} cash={cash:.2f} orders_placed={orders_placed} next_seq={seq}")
        sys.exit(0)
        
    exposure_scale = 1.0
    if equity < 99000.0:
        print("Equity Guard WARNING (< 99000): Halving target exposures.")
        exposure_scale = 0.5
        
    gross_cap = equity * 0.30 * exposure_scale
    
    orders_placed = 0
    seq = seq_start
    
    for i, sym in enumerate(SYMBOLS):
        weight = WEIGHTS[i]
        target_notional = gross_cap * weight
        price = prices.get(sym, 1.0)
        if sym in positions:
            current_qty = float(positions[sym])
        else:
            current_qty = 0.0
            print(f"Position Guard: symbol {sym} not found in open positions; defaulting qty to 0.0")
        current_notional = current_qty * price
        
        diff = target_notional - current_notional
        adjustment = diff * 0.5  # move halfway toward target
        
        # Clamp adjustment to the per-run tranche cap (default $1500)
        tranche_cap = float(os.environ.get("MAX_TRANCHE_USD", "1500"))
        if adjustment > tranche_cap:
            adjustment = tranche_cap
        elif adjustment < -tranche_cap:
            adjustment = -tranche_cap
            
        print(f"Decision: {sym} price={price:.2f} cur_qty={current_qty} cur_notional={current_notional:.2f} target_notional={target_notional:.2f} adj_notional={adjustment:.2f}")
        
        if abs(adjustment) < 25.0:
            print(f"Skipping {sym}: adjustment absolute notional {abs(adjustment):.2f} < 25.0 threshold")
            continue
            
        if adjustment > 0:
            side = "buy"
            notional_str = f"{adjustment:.2f}"
            order_payload = {
                "asset_class": "crypto",
                "symbol": sym,
                "time_in_force": "gtc",
                "type": "market",
                "side": "buy",
                "notional": notional_str,
                "client_order_id": f"mf1.{commit8}.{seq}"
            }
        else:
            side = "sell"
            sell_qty = abs(adjustment) / price
            qty_str = f"{sell_qty:.6f}"
            order_payload = {
                "asset_class": "crypto",
                "symbol": sym,
                "time_in_force": "gtc",
                "type": "market",
                "side": "sell",
                "qty": qty_str,
                "client_order_id": f"mf1.{commit8}.{seq}"
            }
            
        client_id = order_payload["client_order_id"]
        print(f"Placing order: {order_payload}")
        if not dry_run:
            try:
                res = api_request("POST", "/v1/orders", api_url, api_key, order_payload)
                print(f"Order Result: success client_id={client_id} resp={res}")
            except Exception as e:
                print(f"Order Result: failed client_id={client_id} err={e}")
        else:
            print(f"Order Result [DRY RUN]: simulated success for {client_id}")
            
        orders_placed += 1
        seq += 1
        
    print(f"Final: equity={equity:.2f} cash={cash:.2f} orders_placed={orders_placed} next_seq={seq}")

if __name__ == "__main__":
    main()
