import requests
import time
import json

# ---------------- CONFIG ----------------

BOT_TOKEN = "8794960425:AAEVRPOhc8FCuiEe4hFpct6Gcx3fn4bJaBA"
CHAT_ID = "7678212227"

CHAINS = ["solana", "ethereum", "bsc"]

MIN_LIQUIDITY = 500
MAX_LIQUIDITY = 3000000
MIN_VOLUME = 500
MAX_AGE_MINUTES = 180

SCAN_DELAY = 15

SEEN_FILE = "seen_tokens.json"

HEADERS = {
    "User-Agent": "Mozilla/5.0"
}

# ----------------------------------------


# -------- LOAD SEEN TOKENS --------

def load_seen():
    try:
        with open(SEEN_FILE, "r") as f:
            return set(json.load(f))
    except:
        return set()


def save_seen(seen):
    with open(SEEN_FILE, "w") as f:
        json.dump(list(seen), f)


seen = load_seen()


# -------- TELEGRAM --------

def send(msg):

    url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"

    data = {
        "chat_id": CHAT_ID,
        "text": msg,
        "disable_web_page_preview": True
    }

    try:
        requests.post(url, data=data, timeout=10)
    except:
        pass


# -------- HONEYPOT CHECK --------

def honeypot(address):

    try:
        url = f"https://api.honeypot.is/v2/IsHoneypot?address={address}"
        r = requests.get(url, timeout=10)
        data = r.json()

        if data["honeypotResult"]["isHoneypot"]:
            return "❌ Honeypot"

        return "✅ Safe"

    except:
        return "Unknown"


# -------- BUY SELL PRESSURE --------

def pressure(pair):

    tx = pair.get("txns", {}).get("h1", {})

    buys = tx.get("buys", 0)
    sells = tx.get("sells", 0)

    if buys > sells * 2:
        return "🔥 Strong Buying"

    if sells > buys * 2:
        return "🔻 Strong Selling"

    return "⚖️ Neutral"


# -------- AGE CHECK --------

def age_minutes(created):

    now = int(time.time() * 1000)
    age = (now - created) / 60000

    return age


# -------- SOCIAL SCANNER --------

def get_socials(pair):

    socials = "None"
    website = "None"

    try:
        info = pair.get("info", {})

        social_list = info.get("socials", [])
        web_list = info.get("websites", [])

        if social_list:
            socials = ", ".join([s.get("url", "") for s in social_list])

        if web_list:
            website = ", ".join([w.get("url", "") for w in web_list])

    except:
        pass

    return socials, website


# -------- TOKEN SCORE --------

def score_token(liquidity, volume, buys, sells):

    score = 0

    if liquidity > 5000:
        score += 2

    if volume > 20000:
        score += 2

    if buys > sells:
        score += 2

    if buys > sells * 2:
        score += 3

    return score


# -------- MAIN SCAN --------

def scan_chain(chain):

    global seen

    url = f"https://api.dexscreener.com/latest/dex/pairs/{chain}"

    try:

        r = requests.get(url, headers=HEADERS, timeout=15)
        data = r.json()

    except Exception as e:

        print("API error:", e)
        return


    pairs = data.get("pairs", [])

    print(f"[{chain.upper()}] scanning {len(pairs)} pairs")


    for pair in pairs:

        address = pair.get("pairAddress")

        if not address:
            continue

        if address in seen:
            continue


        liquidity = pair.get("liquidity", {}).get("usd", 0)

        if liquidity < MIN_LIQUIDITY:
            continue

        if liquidity > MAX_LIQUIDITY:
            continue


        volume = pair.get("volume", {}).get("h24", 0)

        if volume < MIN_VOLUME:
            continue


        created = pair.get("pairCreatedAt")

        if not created:
            continue


        age = age_minutes(created)

        if age > MAX_AGE_MINUTES:
            continue


        token = pair.get("baseToken", {})

        name = token.get("name", "Unknown")
        symbol = token.get("symbol", "UNK")

        token_address = token.get("address")

        chain_id = pair.get("chainId")

        price = pair.get("priceUsd", "N/A")

        pres = pressure(pair)

        safety = honeypot(token_address)


        socials, website = get_socials(pair)


        tx = pair.get("txns", {}).get("h1", {})

        buys = tx.get("buys", 0)
        sells = tx.get("sells", 0)


        score = score_token(liquidity, volume, buys, sells)


        seen.add(address)
        save_seen(seen)


        msg = f"""
🚀 NEW DEX TOKEN

{name} ({symbol})

Chain: {chain_id}

Price: ${price}

Liquidity: ${liquidity:,.0f}

24h Volume: ${volume:,.0f}

Age: {int(age)} minutes

Market Pressure: {pres}

Safety: {safety}

⭐ Score: {score}/10

🌐 Website:
{website}

📢 Socials:
{socials}

https://dexscreener.com/{chain_id}/{address}
"""

        print("Alert:", name)

        send(msg)


# -------- MAIN LOOP --------

print("🚀 Dexscreener Sniper Started")

send("🚀 Dex Sniper Online")

while True:

    for chain in CHAINS:
        scan_chain(chain)

    time.sleep(SCAN_DELAY)