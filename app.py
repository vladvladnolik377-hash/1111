import base64
import hashlib
import json
import time
import os
from flask import Flask, request, jsonify
from flask_cors import CORS
from rcon.source import Client  # нова бібліотека

app = Flask(__name__)
CORS(app, resources={r"/*": {"origins": "https://survivalserverofficial.netlify.app"}}, supports_credentials=True)

# LiqPay ключі
LIQPAY_PUBLIC = "sandbox_i28524890692"
LIQPAY_PRIVATE = "sandbox_N1zqYl44YbkLIpj73bEujO3kYSpdDiwMooSpyLAZ"

# RCON
RCON_HOST = "Ashbloom.zapto.org"
RCON_PORT = 25575
RCON_PASSWORD = "Vlad20137777bo208goasfjmJkhgJn"

# карта сум → ранг
PRICE_TO_RANK = {
    50: "BADBOY",
    100: "VIP",
    200: "LEGEND",
    500: "OVERLORD"
}

def liqpay_sign(data):
    return base64.b64encode(
        hashlib.sha1((LIQPAY_PRIVATE + data + LIQPAY_PRIVATE).encode()).digest()
    ).decode()

@app.route("/create-payment", methods=["POST", "OPTIONS"])
def create_payment():
    if request.method == "OPTIONS":
        return jsonify({"status": "ok"}), 200

    body = request.json
    amount = body.get("amount")
    description = body.get("description")
    nickname = body.get("nickname")

    if not amount or not description or not nickname:
        return jsonify({"error": "missing fields"}), 400

    payment = {
        "public_key": LIQPAY_PUBLIC,
        "action": "pay",
        "amount": amount,
        "currency": "UAH",
        "description": description,
        "order_id": str(int(time.time())),
        "version": "3",
        "info": nickname,
        "server_url": "https://39d02510-f6c4-4f2d-9568-e66a03ef4149-00-1e7p01cl2q7eu.riker.replit.dev/donate"
    }

    data_str = base64.b64encode(json.dumps(payment).encode()).decode()
    signature = liqpay_sign(data_str)

    return jsonify({"data": data_str, "signature": signature})

@app.route("/donate", methods=["POST", "OPTIONS"])
def donate():
    if request.method == "OPTIONS":
        return jsonify({"status": "ok"}), 200

    data = request.form.get("data")
    signature = request.form.get("signature")

    if not data or not signature:
        return jsonify({"error": "no data"}), 400

    if signature != liqpay_sign(data):
        return jsonify({"error": "bad signature"}), 400

    decoded = json.loads(base64.b64decode(data).decode())
    print("📩 LiqPay callback:", decoded, flush=True)

    if decoded.get("status") == "success":
        nickname = decoded.get("info")
        amount = decoded.get("amount")
        rank = PRICE_TO_RANK.get(int(amount), "BADBOY")

        try:
            with Client(RCON_HOST, RCON_PORT, passwd=RCON_PASSWORD) as client:
                command = f"lp user {nickname} parent set {rank}"
                response = client.run(command)
                print(f"✅ Видано {rank} гравцю {nickname}: {response}", flush=True)
                return jsonify({"status": "success"})
        except Exception as e:
            print("❌ RCON помилка:", e, flush=True)
            return jsonify({"error": "RCON error", "details": str(e)}), 500
    else:
        return jsonify({"status": "not paid"}), 200

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)
