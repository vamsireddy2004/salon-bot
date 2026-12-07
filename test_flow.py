"""
Test Flow payload completion and Google Calendar booking.
"""

import sys
import io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

from flow_service import process_flow_response

def test_flow_response():
    test_payload = {
        "gender": "male",
        "service_male": "1", # Men's Haircut & Styling
        "service_female": None,
        "service_kids": None,
        "date": "tomorrow",
        "name": "Vamsidhar Reddy"
    }

    print("Processing sample WhatsApp Flow completion payload...")
    result = process_flow_response("whatsapp:+919542932929", test_payload)
    print(result)
    assert "APPOINTMENT CONFIRMED" in result
    assert "Men's Haircut & Styling" in result
    assert "Vamsidhar Reddy" in result
    print("✅ Flow test passed successfully!")

if __name__ == "__main__":
    test_flow_response()
