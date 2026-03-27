from dataclasses import dataclass

class Ledger:
    def __init__(self):
        self.chain = []
        self.current_transactions = []

    def add_transaction(self, sender, recipient, amount, qr_code_data=None):
        transaction = {
            'sender': sender,
            'recipient': recipient,
            'amount': amount,
            'qr_code_data': qr_code_data
        }
        self.current_transactions.append(transaction)
        return self.last_block['index'] + 1 if self.chain else 1

    def create_block(self, proof, previous_hash=None):
        block = {
            'index': len(self.chain) + 1,
            'transactions': self.current_transactions,
            'proof': proof,
            'previous_hash': previous_hash or self.hash(self.chain[-1]) if self.chain else "0"
        }
        self.current_transactions = []
        self.chain.append(block)
        return block

    @property
    def last_block(self):
        return self.chain[-1] if self.chain else None

    @staticmethod
    def hash(block):
        import hashlib
        block_string = str(block).encode()
        return hashlib.sha256(block_string).hexdigest()
