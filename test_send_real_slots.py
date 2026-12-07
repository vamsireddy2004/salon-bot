import requests
import json
from datetime import datetime, date, timedelta
import pytz
from calendar_service import calendar_service

token = "EAAeZAQeKReesBSxNb0nsetZCbEbxJZCQOs2VDZCP2igETKVosaDJWO7ib089NrsDecdBXFInmClATt27sNISwKYsJpAxQ15DVXZASuWM31X3K3ghBLFuqTL3jqMsplUU8uwk09LGQwZBlZADaRmS9VRZBLfK8Swbc3kZAyWmArMJKZBDRlZCSD6WOiZCsHl9MnGejFuZBO3MCGdbHihf8PJc1R3pX6diZABCX3hjIj8Qy3kNFLz7pBzFfwIrEZBQRe9eeeSfYFcimBhVRKh9O35rp7WKojs43hVvwZDZD"
phone_number_id = "1440257122504326"
flow_id = "3262706093919236"
to_phone = "918977997950"

# Fetch real free slots from Google Calendar
tz = pytz.timezone("Asia/Kolkata")
today = datetime.now(tz).date()
tomorrow = today + timedelta(days=1)

today_slots = calendar_service.get_available_slots(today, 30)
tomorrow_slots = calendar_service.get_available_slots(tomorrow, 30)

formatted_slots = []
for s in today_slots:
    formatted_slots.append({
        "id": f"today_{s.strftime('%H:%M')}",
        "title": f"Today - {s.strftime('%I:%M %p')}"
    })

for s in tomorrow_slots[:10]: # Next 10 free slots tomorrow
    formatted_slots.append({
        "id": f"tomorrow_{s.strftime('%H:%M')}",
        "title": f"Tomorrow - {s.strftime('%I:%M %p')}"
    })

if not formatted_slots:
    formatted_slots = [{"id": "tomorrow_11:00", "title": "Tomorrow - 11:00 AM"}]

print(f"Passing {len(formatted_slots)} real open slots into Flow:")
for fs in formatted_slots:
    print(" ", fs["title"])

payload = {
    "messaging_product": "whatsapp",
    "recipient_type": "individual",
    "to": to_phone,
    "type": "interactive",
    "interactive": {
        "type": "flow",
        "header": {
            "type": "text",
            "text": "✂️ Toni&Guy Essensuals"
        },
        "body": {
            "text": "Choose an appointment slot from live available openings:"
        },
        "footer": {
            "text": "Toni&Guy Rajahmundry"
        },
        "action": {
            "name": "flow",
            "parameters": {
                "flow_message_version": "3",
                "flow_token": f"booking_{to_phone}",
                "flow_id": flow_id,
                "flow_cta": "Choose Service",
                "flow_action": "navigate",
                "flow_action_payload": {
                    "screen": "BOOKING_SCREEN",
                    "data": {
                        "available_slots": formatted_slots
                    }
                }
            }
        }
    }
}

url = f"https://graph.facebook.com/v21.0/{phone_number_id}/messages"
headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}
res = requests.post(url, headers=headers, json=payload)
print("Send status:", res.status_code, res.text)
