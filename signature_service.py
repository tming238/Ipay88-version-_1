import hashlib
import hmac


class SignatureService:
    def __init__(self, merchant_key: str):
        """Store merchant key for HMAC use"""
        self.merchant_key = merchant_key

    @staticmethod
    def normalize_amount_for_signature(amount_str: str) -> str:
        return amount_str.replace(".", "").replace(",", "")

    def hmac_sha512_hex(self, key: str, message: str) -> str:
        return hmac.new(key.encode("utf-8"), message.encode("utf-8"), hashlib.sha512).hexdigest()


    def make_request_signature(self, merchant_code, refno, amount, currency):
        amount_token = self.normalize_amount_for_signature(amount)
        raw = f"{self.merchant_key}{merchant_code}{refno}{amount_token}{currency}"
        return self.hmac_sha512_hex(self.merchant_key, raw)

    def make_response_signature(self, merchant_code, payment_id, refno, amount, currency, status):
        amount_token = self.normalize_amount_for_signature(amount)
        raw = f"{self.merchant_key}{merchant_code}{payment_id}{refno}{amount_token}{currency}{status}"
        return self.hmac_sha512_hex(self.merchant_key, raw)