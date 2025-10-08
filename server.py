import http.server
import socketserver
import urllib.parse
import hashlib
import hmac
import html
import json
import time
import os

PORT = 8000

# Replace with your real credentials provided by iPay88
MERCHANT_CODE = "M46063"
MERCHANT_KEY = "j8gRzx6s5S"
RESPONSE_URL = "https://api.test.payitforward.io/ipay88/response"
BACKEND_URL = "https://api.test.payitforward.io/ipay88/backend"

# iPay88 endpoint (for Malaysia)
IPAY88_ENTRY_URL = "https://payment.ipay88.com.my/epayment/entry.asp"
IPAY88_ENQUIRY_URL = "https://payment.ipay88.com.my/epayment/enquiry.asp"

# Storage file
ORDERS_FILE = "orders.json"

# =========================
# JSON storage helpers
# =========================
def load_orders():
    if os.path.exists(ORDERS_FILE):
        with open(ORDERS_FILE, "r") as f:
            try:
                return json.load(f)
            except json.JSONDecodeError:
                return {}
    return {}

def save_orders(orders):
    with open(ORDERS_FILE, "w") as f:
        json.dump(orders, f, indent=2)

def store_payment_request(refno, data: dict):
    orders = load_orders()
    orders[refno] = {
        "request": data,
        "response": None,
        "backend": None,
        "created_at": int(time.time())
    }
    save_orders(orders)

def store_payment_response(refno, data: dict):
    orders = load_orders()
    if refno not in orders:
        orders[refno] = {}
    orders[refno]["response"] = {**data, "received_at": int(time.time())}
    save_orders(orders)

def store_backend_post(refno, data: dict):
    orders = load_orders()
    if refno not in orders:
        orders[refno] = {}
    orders[refno]["backend"] = {**data, "received_at": int(time.time())}
    save_orders(orders)

# =========================
# Signature helpers (HMAC-SHA512)
# =========================

def normalize_amount_for_signature(amount_str: str) -> str:
    return amount_str.replace(".", "").replace(",", "")

def hmac_sha512_hex(key: str, message: str) -> str:
    return hmac.new(key.encode("utf-8"), message.encode("utf-8"), hashlib.sha512).hexdigest()

def make_request_signature(merchant_key, merchant_code, refno, amount, currency):
    amount_token = normalize_amount_for_signature(amount)
    raw = f"{merchant_key}{merchant_code}{refno}{amount_token}{currency}"
    # HMAC-SHA512 uses merchant_key as the secret
    return hmac_sha512_hex(merchant_key, raw)

def make_response_signature(merchant_key, merchant_code, payment_id, refno, amount, currency, status):
    amount_token = normalize_amount_for_signature(amount)
    raw = f"{merchant_key}{merchant_code}{payment_id}{refno}{amount_token}{currency}{status}"
    return hmac_sha512_hex(merchant_key, raw)

# =========================
# HTTP Handler
# =========================
class Handler(http.server.SimpleHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/":
            self.path = "/index.html"
        return http.server.SimpleHTTPRequestHandler.do_GET(self)

    def do_POST(self):
        length = int(self.headers.get("Content-Length", 0))
        post_data = self.rfile.read(length).decode("utf-8")
        fields = urllib.parse.parse_qs(post_data)

        def val(k, default=""):
            return fields.get(k, [default])[0]

        # ---------------------
        # CREATE REQUEST
        # ---------------------
        if self.path == "/ipay88/create_request" or self.path == "/create_request":
            payment_id = val("PaymentId", "16")
            refno = val("RefNo", f"REF{int(time.time())}")
            amount = val("Amount", "1.00")
            currency = val("Currency", "MYR")
            proddesc = val("ProdDesc", "")
            username = val("UserName", "")
            useremail = val("UserEmail", "")
            usercontact = val("UserContact", "")
            remark = val("Remark", "")
            lang = val("Lang", "UTF-8")
            signature_type = "HMACSHA512"
            signature = make_request_signature(MERCHANT_KEY, MERCHANT_CODE, refno, amount, currency)


            store_payment_request(refno, {
                "PaymentId": payment_id,
                "RefNo": refno,
                "Amount": amount,
                "Currency": currency,
                "ProdDesc": proddesc,
                "UserName": username,
                "UserEmail": useremail,
                "UserContact": usercontact,
                "Remark": remark,
                "Lang": lang,
                "SignatureType": signature_type,
                "Signature": signature,
                "ResponseURL": RESPONSE_URL,
                "BackendURL": BACKEND_URL,
            })

            html_response = f"""<!doctype html>
            <html>
            <head><meta charset="utf-8"><title>Redirecting to iPay88...</title></head>
            <body>
            <p>Redirecting to iPay88 payment page — if not redirected, click Proceed.</p>
            <form id="ipay_form" method="post" action="{html.escape(IPAY88_ENTRY_URL)}">
                <input type="hidden" name="MerchantCode" value="{html.escape(MERCHANT_CODE)}"/>
                <input type="hidden" name="PaymentId" value="{html.escape(payment_id)}"/>
                <input type="hidden" name="RefNo" value="{html.escape(refno)}"/>
                <input type="hidden" name="Amount" value="{html.escape(amount)}"/>
                <input type="hidden" name="Currency" value="{html.escape(currency)}"/>
                <input type="hidden" name="ProdDesc" value="{html.escape(proddesc)}"/>
                <input type="hidden" name="UserName" value="{html.escape(username)}"/>
                <input type="hidden" name="UserEmail" value="{html.escape(useremail)}"/>
                <input type="hidden" name="UserContact" value="{html.escape(usercontact)}"/>
                <input type="hidden" name="Remark" value="{html.escape(remark)}"/>
                <input type="hidden" name="Lang" value="{html.escape(lang)}"/>
                <input type="hidden" name="SignatureType" value="{html.escape(signature_type)}"/>
                <input type="hidden" name="Signature" value="{html.escape(signature)}"/>
                <input type="hidden" name="ResponseURL" value="{html.escape(RESPONSE_URL)}"/>
                <input type="hidden" name="BackendURL" value="{html.escape(BACKEND_URL)}"/>
                <noscript><input type="submit" value="Proceed with Payment"/></noscript>
            </form>
            <script>document.getElementById('ipay_form').submit();</script>
            </body>
            </html>
            """
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write(html_response.encode("utf-8"))
            return

        # ---------------------
        # RESPONSE URL
        # ---------------------
        elif self.path == "/ipay88/response":
            merchantcode = val("MerchantCode")
            paymentid = val("PaymentId")
            refno = val("RefNo")
            amount = val("Amount")
            currency = val("Currency")
            status = val("Status")
            errdesc = val("ErrDesc")
            signature = val("Signature")
            transid = val("TransId")

            expected_signature = make_response_signature(MERCHANT_KEY, merchantcode, paymentid, refno, amount, currency, status)
            ok = (signature == expected_signature)

            store_payment_response(refno, {
                "MerchantCode": merchantcode,
                "PaymentId": paymentid,
                "RefNo": refno,
                "Amount": amount,
                "Currency": currency,
                "Status": status,
                "ErrDesc": errdesc,
                "Signature": signature,
                "TransId": transid,
                "SignatureValid": ok,
            })

            orders = load_orders()
            stored = orders.get(refno, {})
            amount_ok = stored.get("request", {}).get("Amount") == amount

            result = {
                "signature_match": ok,
                "amount_match": bool(amount_ok),
                "refno": refno,
                "paymentid": paymentid,
                "status": status,
                "errdesc": errdesc,
            }
            html_response = f"""<!doctype html>
            <html>
            <head><meta charset="utf-8"><title>Payment Response</title></head>
            <body>
            <h2>iPay88 Payment Response Received</h2>
            <p>RefNo: {html.escape(refno)}</p>
            <p>PaymentId: {html.escape(paymentid)}</p>
            <p>Amount: {html.escape(amount)} {html.escape(currency)}</p>
            <p>Status: {html.escape(status)} ({'Success' if status=='1' else 'Fail'})</p>
            <p>Signature valid: {"YES" if ok else "NO"}</p>
            <p>Amount matches order: {"YES" if amount_ok else "NO or order not found"}</p>
            <p>ErrDesc: {html.escape(errdesc)}</p>
            <pre>{html.escape(json.dumps(result, indent=2))}</pre>
            </body>
            </html>
            """
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write(html_response.encode("utf-8"))
            return

        # ---------------------
        # BACKEND URL
        # ---------------------
        elif self.path == "/ipay88/backend":
            merchantcode = val("MerchantCode")
            paymentid = val("PaymentId")
            refno = val("RefNo")
            amount = val("Amount")
            currency = val("Currency")
            status = val("Status")
            signature = val("Signature")

            expected_signature = make_response_signature(MERCHANT_KEY, merchantcode, paymentid, refno, amount, currency, status)
            sig_ok = (signature == expected_signature)

            store_backend_post(refno, {
                "MerchantCode": merchantcode,
                "PaymentId": paymentid,
                "RefNo": refno,
                "Amount": amount,
                "Currency": currency,
                "Status": status,
                "Signature": signature,
                "SignatureValid": sig_ok,
            })

            if sig_ok and status == "1":
                response_text = "RECEIVEOK"
                self.send_response(200)
                self.send_header("Content-Type", "text/plain")
                self.end_headers()
                self.wfile.write(response_text.encode("utf-8"))
            else:
                response_text = "INVALID"
                self.send_response(400)
                self.send_header("Content-Type", "text/plain")
                self.end_headers()
                self.wfile.write(response_text.encode("utf-8"))
            return

        else:
            self.send_response(404)
            self.end_headers()
            self.wfile.write(b"Not Found")
            return

# =========================
# Server start
# =========================
if __name__ == "__main__":
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))
    os.chdir(BASE_DIR)

    Handler.extensions_map.update({
        ".js": "application/javascript",
        ".css": "text/css",
    })
    with socketserver.TCPServer(("", PORT), Handler) as httpd:
        print(f"Serving at http://localhost:{PORT}/")
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print("Shutting down...")
            httpd.server_close()