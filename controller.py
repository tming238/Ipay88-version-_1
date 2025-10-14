from config import MERCHANT_CODE, RESPONSE_URL, BACKEND_URL, IPAY88_ENTRY_URL
import time


class Ipay88Controller:
    def __init__(self, signature_service, storage_service, view):
        self.signer = signature_service
        self.storage = storage_service
        self.view = view


    # ---------------------------------------------------------------
    # CREATE REQUEST    Handles /ipay88/create_request
    # ---------------------------------------------------------------
    def handle_create_request(self, handler, fields):
        val = lambda k, d="": fields.get(k, [d])[0]

        refno = val("RefNo", f"REF{int(time.time())}")
        proddesc = str(val("ProdDesc", ""))
        amount = proddesc.split("|", 1)[1] if "|" in proddesc else ""
        currency = "MYR"

        payload = {
            "MerchantCode": MERCHANT_CODE,
            "PaymentId": val("PaymentId", "16"),
            "RefNo": refno,
            "Amount": amount,
            "Currency": currency,
            "ProdDesc": val("ProdDesc", ""),
            "UserName": val("UserName", ""),
            "UserEmail": val("UserEmail", ""),
            "UserContact": val("UserContact", ""),
            "Remark": val("Remark", ""),
            "Lang": val("Lang", "UTF-8"),
            "SignatureType": "HMACSHA512",
            "Signature": self.signer.make_request_signature(MERCHANT_CODE, refno, amount, currency),
            "ResponseURL": RESPONSE_URL,
            "BackendURL": BACKEND_URL,
        }

        self.storage.store_payment_request(refno, payload)

        handler.send_html(self.view.render_redirect_page(IPAY88_ENTRY_URL, payload))


    # ---------------------------------------------------------------
    # RESPONSE URL    Handles /ipay88/response
    # ---------------------------------------------------------------
    def handle_response(self, handler, fields):
        val = lambda k, d="": fields.get(k, [d])[0]

        orders = self.storage.load_orders()
        amount_match = orders.get(val("RefNo"), {}).get("request", {}).get("Amount") == val("Amount")
        expected_signature = self.signer.make_response_signature(val("MerchantCode"), val("PaymentId"), val("RefNo"), val("Amount"), val("Currency"), val("Status"))
        valid = (val("Signature") == expected_signature)

        result = {
            "RefNo": val("RefNo"),
            "MerchantCode": val("MerchantCode"),
            "PaymentId": val("PaymentId"),
            "RefNo": val("RefNo"),
            "Amount": val("Amount"),
            "Currency": val("Currency"),
            "Status": val("Status"),
            "ErrDesc": val("ErrDesc"),
            "Signature": val("Signature"),
            "AmountMatch": amount_match,
            "SignatureValid": valid,
        }

        self.storage.store_payment_response(val("RefNo"), result)
        
        handler.send_html(self.view.render_response_page(result))


    # ---------------------------------------------------------------
    # BACKEND URL    Handles /ipay88/backend
    # ---------------------------------------------------------------
    def handle_backend(self, handler, fields):
        val = lambda k, d="": fields.get(k, [d])[0]

        expected_signature = self.signer.make_response_signature(val("MerchantCode"), val("PaymentId"), val("RefNo"), val("Amount"), val("Currency"), val("Status"))
        sig_ok = (val("Signature") == expected_signature)

        backend = {
            "MerchantCode": val("MerchantCode"),
            "PaymentId": val("PaymentId"),
            "RefNo": val("RefNo"),
            "Amount": val("Amount"),
            "Currency": val("Currency"),
            "Status": val("Status"),
            "Signature": val("Signature"),
            "SignatureValid": sig_ok
        }

        self.storage.store_backend_post(val("RefNo"), backend)

        handler.send_text("RECEIVEOK" if sig_ok and val("Status") == "1" else "INVALID", 200 if sig_ok else 400)