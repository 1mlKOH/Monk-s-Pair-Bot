# 🤖 Monk Pair Trading Alert Bot

A Telegram alert bot based on the **Monk's Pair Trading Strategy** for crypto — originally shared by [@onchainmonk](https://x.com/onchainmonk) on X.

---

## 📖 The Strategy

The strategy exploits short-term divergence between two correlated crypto pairs (e.g. BTC/ETH). When one asset temporarily outpaces or lags the other by 2–3%, mean reversion tends to bring them back in line — and that's the trade.

**Strategy 1 — Long A / Short B**
Triggered when the market pumps and Asset B rises 2–3% more than Asset A in % terms.
Close both positions when the divergence compresses and the overall position (including fees) turns profitable.

**Strategy 2 — Short A / Long B**
Triggered when the market dumps and Asset B falls 2–3% more than Asset A in % terms.
Close both positions when Asset B regains its relative strength and overall PnL turns positive.

**Key rules (per the original strategy):**
- Always open both legs at market price, one after another, in equal sizes
- Close only when the combined PnL of all legs is positive including fees
- If price moves against you and PnL goes negative, wait — average down if possible
- In high volatility, you can reduce the size of the profitable leg so the position turns green faster when things cool
- Best used on zero or low-fee exchanges — avoid high-fee DEXs
- Works for both scalping (small sizes, quick exits) and longer holds

---

## ⚙️ How the Bot Works

- Fetches live prices from **Bybit** every 60 seconds (no API key needed)
- Calculates divergence between each pair on **two timeframes simultaneously**:
  - `24h` — percentage change over the last 24 hours
  - `60s` — rolling price change from the previous 60-second tick
- Fires a Telegram alert when divergence hits the 2–3% threshold on either timeframe
- Includes a 5-minute cooldown per signal to avoid spam
- Supports multiple pairs — BTC/ETH and HYPE/SOL out of the box, easily extendable

---

## 📱 How to Run on Termux (Android)

### Step 1 — Install Termux
Download Termux from **F-Droid** (not Play Store — the Play Store version is outdated):
https://f-droid.org/packages/com.termux/

### Step 2 — Install Python
Open Termux and run:
```bash
pkg update && pkg upgrade
pkg install python
pip install requests
```

### Step 3 — Create your Telegram Bot
1. Open Telegram → search **@BotFather**
2. Send `/newbot` and follow the prompts
3. Copy the **Bot Token** it gives you (looks like `7123456789:AAFxxx...`)
4. Message **@userinfobot** on Telegram to get your **Chat ID** (a numeric ID)
5. Open your new bot and press **Start**

### Step 4 — Download and configure the bot
```bash
cd ~
pkg install git
git clone https://github.com/YOURUSERNAME/monk-pair-bot.git
cd monk-pair-bot
nano monk_bot.py
```

In the config section at the top of the file, fill in:
```python
BOT_TOKEN = "your_bot_token_here"
CHAT_ID   = your_chat_id_here
```

Save with **Ctrl+X → Y → Enter**

### Step 5 — Run the bot
```bash
python monk_bot.py
```

You should receive a startup message on Telegram within seconds.

### Step 6 — Keep it running in the background
Go to Android **Settings → Battery → find Termux → set to Unrestricted**.
This prevents Android from killing Termux when the screen turns off.

---

## 🖥️ Running on PC / Linux / Mac

```bash
git clone https://github.com/YOURUSERNAME/monk-pair-bot.git
cd monk-pair-bot
pip install requests
python monk_bot.py
```

---

## ➕ Adding More Pairs

Open `monk_bot.py` and add a line to the `PAIRS` list:

```python
PAIRS = [
    ("BTCUSDT",  "ETHUSDT",  "BTC/ETH"),
    ("HYPEUSDT", "SOLUSDT",  "HYPE/SOL"),
    ("BNBUSDT",  "SOLUSDT",  "BNB/SOL"),   # add any pair like this
]
```

Symbol names must match Bybit spot trading pairs exactly. You can verify them at [bybit.com](https://www.bybit.com).

---

## ⚙️ Adjusting Thresholds

In the config section:

```python
THRESHOLD_LOW  = 2.0   # minimum divergence % to trigger
THRESHOLD_HIGH = 3.0   # maximum divergence % (above this = too volatile)
CHECK_INTERVAL = 60    # seconds between checks
COOLDOWN       = 300   # seconds before re-alerting same signal
```

For more frequent signals (scalping), try lowering `THRESHOLD_LOW` to `0.5` or `1.0`.

---

## ⚠️ Disclaimer

This bot is an alert tool only — it does not place trades automatically. All trading decisions are yours. Crypto trading carries significant risk. This is not financial advice.

---

## 🙏 Credits

Strategy by [@onchainmonk](https://x.com/onchainmonk) — follow him on X for more trading ideas.
