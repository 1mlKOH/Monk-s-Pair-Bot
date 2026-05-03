import requests
import time
from collections import deque
from datetime import datetime

# ════════════════════════════════════════════════════════════════
#  USER CONFIGURATION — FILL THESE IN BEFORE RUNNING
# ════════════════════════════════════════════════════════════════

BOT_TOKEN = "YOUR_TELEGRAM_BOT_TOKEN"
# How to get: Message @BotFather on Telegram → /newbot → copy the token
# Example: "7123456789:AAFKuT4iTBjS7GTwUywNhNiqgOrho8JXpwo"

CHAT_ID = 0
# How to get: Message @userinfobot on Telegram → copy the numeric ID
# Example: 7383029478

# ── PAIRS TO MONITOR ────────────────────────────────────────────
# Format: ("SYMBOL_A", "SYMBOL_B", "Display Label")
# Symbol names must match Bybit spot trading pairs exactly
# Add or remove pairs as needed

PAIRS = [
    ("BTCUSDT", "ETHUSDT",  "BTC/ETH"),
    ("HYPEUSDT", "SOLUSDT", "HYPE/SOL"),
]

# ── STRATEGY SETTINGS ───────────────────────────────────────────
THRESHOLD_LOW  = 2.0   # Minimum % divergence to trigger alert
THRESHOLD_HIGH = 3.0   # Maximum % divergence (beyond = too volatile, skip)
CHECK_INTERVAL = 60    # Seconds between each price check
COOLDOWN       = 300   # Seconds before re-alerting same signal on same pair

# ════════════════════════════════════════════════════════════════
#  END OF USER CONFIGURATION
# ════════════════════════════════════════════════════════════════


price_history = {}
last_alert    = {}


def validate_config():
    if BOT_TOKEN == "YOUR_TELEGRAM_BOT_TOKEN" or not BOT_TOKEN:
        print("[ERROR] Please set your BOT_TOKEN in the config section.")
        exit(1)
    if CHAT_ID == 0 or not CHAT_ID:
        print("[ERROR] Please set your CHAT_ID in the config section.")
        exit(1)


def get_ticker_data(symbols):
    result = {}
    for sym in symbols:
        try:
            r = requests.get(
                "https://api.bybit.com/v5/market/tickers",
                params={"category": "spot", "symbol": sym},
                timeout=10
            )
            r.raise_for_status()
            items = r.json().get("result", {}).get("list", [])
            if not items:
                print("[WARN] No data returned for " + sym + " — check symbol name")
                continue
            item       = items[0]
            last_price = float(item["lastPrice"])
            open_price = float(item["prevPrice24h"])
            pct        = ((last_price - open_price) / open_price) * 100 if open_price else 0
            result[sym] = {"price": last_price, "pct_24h": pct}
        except Exception as e:
            print("[FETCH ERROR] " + sym + ": " + str(e))
    return result


def rolling_change(symbol, current_price):
    if symbol not in price_history:
        price_history[symbol] = deque(maxlen=2)
    hist = price_history[symbol]
    if len(hist) == 2:
        old_price = hist[0]
        change = ((current_price - old_price) / old_price) * 100
    else:
        change = None
    hist.append(current_price)
    return change


def send_telegram(message):
    url = "https://api.telegram.org/bot" + BOT_TOKEN + "/sendMessage"
    try:
        r = requests.post(url, json={
            "chat_id":    CHAT_ID,
            "text":       message,
            "parse_mode": "HTML"
        }, timeout=10)
        r.raise_for_status()
    except Exception as e:
        print("[TG ERROR] " + str(e))


def check_divergence(label, chg_a, chg_b, sym_a, sym_b, price_a, price_b, timeframe):
    divergence = chg_b - chg_a
    now = time.time()
    ts  = datetime.now().strftime("%H:%M:%S")

    if THRESHOLD_LOW <= divergence <= THRESHOLD_HIGH:
        key = (label, "S1", timeframe)
        if now - last_alert.get(key, 0) > COOLDOWN:
            msg = (
                "🟢 <b>STRATEGY 1 — " + label + "</b> "
                "<code>[" + timeframe + "]</code> <code>" + ts + "</code>\n"
                "📈 <code>" + sym_b + "</code> leading <code>" + sym_a + "</code> "
                "by <code>+" + "{:.2f}".format(divergence) + "%</code>\n\n"
                "• " + sym_a + ": <code>" + "{:+.2f}".format(chg_a) + "%</code> "
                "@ <code>" + str(price_a) + "</code>\n"
                "• " + sym_b + ": <code>" + "{:+.2f}".format(chg_b) + "%</code> "
                "@ <code>" + str(price_b) + "</code>\n\n"
                "<b>Action:</b> LONG <code>" + sym_a + "</code> / SHORT <code>" + sym_b + "</code>\n"
                "<i>Close when divergence compresses &amp; net PnL &gt; fees</i>"
            )
            send_telegram(msg)
            last_alert[key] = now

    elif -THRESHOLD_HIGH <= divergence <= -THRESHOLD_LOW:
        key = (label, "S2", timeframe)
        if now - last_alert.get(key, 0) > COOLDOWN:
            msg = (
                "🔴 <b>STRATEGY 2 — " + label + "</b> "
                "<code>[" + timeframe + "]</code> <code>" + ts + "</code>\n"
                "📉 <code>" + sym_b + "</code> lagging <code>" + sym_a + "</code> "
                "by <code>" + "{:.2f}".format(divergence) + "%</code>\n\n"
                "• " + sym_a + ": <code>" + "{:+.2f}".format(chg_a) + "%</code> "
                "@ <code>" + str(price_a) + "</code>\n"
                "• " + sym_b + ": <code>" + "{:+.2f}".format(chg_b) + "%</code> "
                "@ <code>" + str(price_b) + "</code>\n\n"
                "<b>Action:</b> SHORT <code>" + sym_a + "</code> / LONG <code>" + sym_b + "</code>\n"
                "<i>Close when " + sym_b + " regains strength &amp; net PnL &gt; fees</i>"
            )
            send_telegram(msg)
            last_alert[key] = now


def run():
    validate_config()
    all_symbols = list({sym for pair in PAIRS for sym in (pair[0], pair[1])})
    pair_labels = ", ".join(p[2] for p in PAIRS)

    send_telegram(
        "🤖 <b>Monk Pair Bot started</b>\n"
        "Oracle: Bybit\n"
        "Monitoring: " + pair_labels + "\n"
        "Interval: " + str(CHECK_INTERVAL) + "s | Threshold: "
        + str(THRESHOLD_LOW) + "-" + str(THRESHOLD_HIGH) + "%"
    )
    print("[INFO] Bot started. Monitoring: " + pair_labels)

    while True:
        try:
            data = get_ticker_data(all_symbols)
            ts   = datetime.now().strftime("%H:%M:%S")

            for sym_a, sym_b, label in PAIRS:
                if sym_a not in data or sym_b not in data:
                    print("[" + ts + "] Missing data for " + label + ", skipping")
                    continue

                price_a = data[sym_a]["price"]
                price_b = data[sym_b]["price"]
                pct24_a = data[sym_a]["pct_24h"]
                pct24_b = data[sym_b]["pct_24h"]

                check_divergence(label, pct24_a, pct24_b,
                                 sym_a, sym_b, price_a, price_b, "24h")

                roll_a = rolling_change(sym_a, price_a)
                roll_b = rolling_change(sym_b, price_b)

                if roll_a is not None and roll_b is not None:
                    check_divergence(label, roll_a, roll_b,
                                     sym_a, sym_b, price_a, price_b, "60s")

                div_24h = pct24_b - pct24_a
                print("[" + ts + "] " + label
                      + " | 24h div: " + "{:+.2f}".format(div_24h) + "%"
                      + " | " + sym_a + ": " + str(price_a)
                      + " | " + sym_b + ": " + str(price_b))

        except Exception as e:
            print("[ERROR] " + str(e))

        time.sleep(CHECK_INTERVAL)


if __name__ == "__main__":
    run()
