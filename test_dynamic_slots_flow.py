import requests
import json

token = "EAAeZAQeKReesBSxNb0nsetZCbEbxJZCQOs2VDZCP2igETKVosaDJWO7ib089NrsDecdBXFInmClATt27sNISwKYsJpAxQ15DVXZASuWM31X3K3ghBLFuqTL3jqMsplUU8uwk09LGQwZBlZADaRmS9VRZBLfK8Swbc3kZAyWmArMJKZBDRlZCSD6WOiZCsHl9MnGejFuZBO3MCGdbHihf8PJc1R3pX6diZABCX3hjIj8Qy3kNFLz7pBzFfwIrEZBQRe9eeeSfYFcimBhVRKh9O35rp7WKojs43hVvwZDZD"
flow_id = "3262706093919236"

# Let's test a Flow where data has available_slots
flow_json = {
  "version": "7.3",
  "screens": [
    {
      "id": "BOOKING_SCREEN",
      "title": "Toni&Guy Rajahmundry",
      "terminal": True,
      "success": True,
      "data": {
        "available_slots": {
          "type": "array",
          "items": {
            "type": "object",
            "properties": {
              "id": {"type": "string"},
              "title": {"type": "string"}
            }
          },
          "__example__": [
            {"id": "17:30", "title": "05:30 PM"}
          ]
        }
      },
      "layout": {
        "type": "SingleColumnLayout",
        "children": [
          {
            "type": "TextHeading",
            "text": "✂️ Toni&Guy Essensuals"
          },
          {
            "type": "TextBody",
            "text": "📍 Prakash Nagar, Rajahmundry\n\nLive Real-Time Google Calendar Slots:"
          },
          {
            "type": "Dropdown",
            "name": "selected_slot",
            "label": "⏰ Available Open Slots",
            "required": True,
            "data-source": "${data.available_slots}"
          },
          {
            "type": "TextInput",
            "name": "customer_name",
            "label": "Your Full Name",
            "required": True,
            "input-type": "text"
          },
          {
            "type": "Footer",
            "label": "Confirm Appointment",
            "on-click-action": {
              "name": "complete",
              "payload": {
                "selected_slot": "${form.selected_slot}",
                "customer_name": "${form.customer_name}"
              }
            }
          }
        ]
      }
    }
  ]
}

url = f"https://graph.facebook.com/v21.0/{flow_id}/assets"
headers = {"Authorization": f"Bearer {token}"}
files = {"file": ("flow.json", json.dumps(flow_json, indent=2), "application/json")}
data = {"name": "flow.json", "asset_type": "FLOW_JSON"}
res = requests.post(url, headers=headers, data=data, files=files)
print("Validate Flow with dynamic slots:", res.status_code, res.text)
