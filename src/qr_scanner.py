import cv2
from pyzbar.pyzbar import decode
from streamlit_webrtc import VideoTransformerBase

class QRCodeScanner(VideoTransformerBase):
    def __init__(self):
        self.last_code = None

    def transform(self, frame):
        # Convert frame to OpenCV BGR format
        img = frame.to_ndarray(format="bgr24")
        
        # Decode QR codes in the frame
        decoded_objs = decode(img)
        for obj in decoded_objs:
            self.last_code = obj.data.decode("utf-8")  # Store last scanned QR code
            (x, y, w, h) = obj.rect
            # Draw rectangle around QR code
            cv2.rectangle(img, (x, y), (x + w, y + h), (0, 255, 0), 2)
        
        return img
    
