"""
Automated tests for Gender-first WhatsApp Salon Bot flow.
"""

import sys
import io

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

from conversation_manager import conversation_manager

def test_gender_booking_flow():
    phone = "whatsapp:+919876543210"

    print("--- Step 1: Customer sends 'Hi' ---")
    res1 = conversation_manager.process_message(phone, "Hi")
    reply1 = res1["reply"]
    print(reply1, "\n")
    assert "Male Services" in reply1
    assert "Female Services" in reply1
    assert "Kids Services" in reply1

    print("--- Step 2: Customer selects '1' (Male Services) ---")
    res2 = conversation_manager.process_message(phone, "1")
    reply2 = res2["reply"]
    print(reply2, "\n")
    assert "MALE SERVICES MENU" in reply2
    assert "Men's Haircut & Styling" in reply2
    assert "Beard Shape-Up" in reply2

    print("--- Step 3: Customer selects '1' (Men's Haircut & Styling) ---")
    res3 = conversation_manager.process_message(phone, "1")
    reply3 = res3["reply"]
    print(reply3, "\n")
    assert "Men's Haircut & Styling" in reply3
    assert "SELECT YOUR VISIT DATE" in reply3

    print("--- Step 4: Customer selects '2' (Tomorrow) ---")
    res4 = conversation_manager.process_message(phone, "2")
    reply4 = res4["reply"]
    print(reply4, "\n")
    assert "Available Slots" in reply4

    print("--- Step 5: Customer picks slot '1' ---")
    res5 = conversation_manager.process_message(phone, "1")
    reply5 = res5["reply"]
    print(reply5, "\n")
    assert "Full Name" in reply5

    print("--- Step 6: Customer enters Name 'Vamsi Krishna' ---")
    res6 = conversation_manager.process_message(phone, "Vamsi Krishna")
    reply6 = res6["reply"]
    print(reply6, "\n")
    assert "APPOINTMENT CONFIRMED" in reply6
    assert "Men's Haircut & Styling" in reply6
    assert "Male" in reply6

    print("✅ All Gender-first booking tests passed successfully!")

if __name__ == "__main__":
    test_gender_booking_flow()
