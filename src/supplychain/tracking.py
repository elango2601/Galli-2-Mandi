class Tracker:
    def __init__(self):
        self.produce_db = {}

    def register_produce(self, produce_id, farmer_name, crop_name, registration_date,
                         crop_date, quantity, price, qr_code_data, status):
        self.produce_db[produce_id] = {
            "farmer_name": farmer_name,
            "crop_name": crop_name,
            "registration_date": registration_date,
            "crop_date": crop_date,
            "quantity": quantity,
            "price": price,
            "qr_code_data": qr_code_data,
            "status": status,
            "history": []
        }

    def get_produce_history(self, produce_id):
        return self.produce_db.get(produce_id, {}).get("history", [])

    def update_status(self, produce_id, status):
        if produce_id in self.produce_db:
            self.produce_db[produce_id]["status"] = status
            self.produce_db[produce_id]["history"].append(status)
