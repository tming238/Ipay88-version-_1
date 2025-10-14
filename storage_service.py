from config import ORDERS_FILE


class StorageService:
    def __init__(self, storage_path=ORDERS_FILE):
        self.storage_path = storage_path

    def store_payment_request(self, refno, data):
        """Store request data for a given refno."""
        orders = self.load_orders()
        orders[refno] = {"request": data}
        self.save_orders(orders)

    def store_payment_response(self, refno, data):
        orders = self.load_orders()
        if refno in orders:
            orders[refno]["response"] = data
        else:
            orders[refno] = {"response": data}
        self.save_orders(orders)

    def store_backend_post(self, refno, data):
        orders = self.load_orders()
        if refno in orders:
            orders[refno]["backend"] = data
        else:
            orders[refno] = {"backend": data}
        self.save_orders(orders)

    def load_orders(self):
        import json, os
        if not os.path.exists(self.storage_path):
            return {}
        with open(self.storage_path, "r") as f:
            return json.load(f)

    def save_orders(self, orders):
        import json
        with open(self.storage_path, "w") as f:
            json.dump(orders, f, indent=2)
