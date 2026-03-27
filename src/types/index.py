from supplychain.tracking import Tracker
from blockchain.ledger import Ledger

# Initialize tracker and ledger
tracker = Tracker()
ledger = Ledger()

# Example produce registration with QR code data
produce_id = "P001"
farmer_name = "John Doe"
crop_name = "Wheat"
registration_date = "2025-09-26"
crop_date = "2025-09-20"
quantity = 100
price = 1500.0
qr_code_data = "QR123456789"
status = "Available"

# Register produce in tracker
tracker.register_produce(
    produce_id, farmer_name, crop_name, registration_date, crop_date, quantity, price, qr_code_data, status
)

# Add transaction to ledger with QR code data
ledger.add_transaction(
    sender=farmer_name,
    recipient="SupplyChain",
    amount=price,
    qr_code_data=qr_code_data
)

# Print produce history and transactions for verification
print("Produce History:", tracker.get_produce_history(produce_id))
print("Transactions:", ledger.get_transactions())