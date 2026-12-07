"""
Script to send the Toni&Guy WhatsApp Flow message (Step 1: Customer Name -> Gender -> Stylist -> Date -> Gender-Specific Services)
directly to a customer via Meta Cloud API.
"""

import sys
import io
from meta_service import send_meta_flow

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

if __name__ == "__main__":
    phone = sys.argv[1] if len(sys.argv) > 1 else "918977997950"
    print(f"🚀 Sending Toni&Guy Step 1 WhatsApp Flow to +{phone}...")
    ok = send_meta_flow(phone)
    if ok:
        print("🎉 SUCCESS! WhatsApp Flow message sent successfully!")
    else:
        print("❌ Failed to send WhatsApp Flow message.")
