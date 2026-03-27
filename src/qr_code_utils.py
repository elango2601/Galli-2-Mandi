# qr_code_utils.py
import qrcode
import os

def generate_qr(data, output_file):
    """Generate a QR code image and save it to output_file."""
    # Ensure folder exists
    folder = os.path.dirname(output_file)
    if not os.path.exists(folder):
        os.makedirs(folder)

    # Create QR code
    qr = qrcode.QRCode(
        version=1,
        box_size=10,
        border=4
    )
    qr.add_data(data)
    qr.make(fit=True)

    img = qr.make_image(fill_color="black", back_color="white")
    img.save(output_file)
