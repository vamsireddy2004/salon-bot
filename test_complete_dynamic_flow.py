import requests
import json

token = "EAAeZAQeKReesBSxNb0nsetZCbEbxJZCQOs2VDZCP2igETKVosaDJWO7ib089NrsDecdBXFInmClATt27sNISwKYsJpAxQ15DVXZASuWM31X3K3ghBLFuqTL3jqMsplUU8uwk09LGQwZBlZADaRmS9VRZBLfK8Swbc3kZAyWmArMJKZBDRlZCSD6WOiZCsHl9MnGejFuZBO3MCGdbHihf8PJc1R3pX6diZABCX3hjIj8Qy3kNFLz7pBzFfwIrEZBQRe9eeeSfYFcimBhVRKh9O35rp7WKojs43hVvwZDZD"
flow_id = "3262706093919236"

flow_json = {
  "version": "7.3",
  "screens": [
    {
      "id": "BOOKING_DETAILS_SCREEN",
      "title": "Toni&Guy Rajahmundry",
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
            {"id": "today_17:30", "title": "Today - 05:30 PM"},
            {"id": "tomorrow_10:00", "title": "Tomorrow - 10:00 AM"}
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
            "type": "TextSubheading",
            "text": "Hair • Beauty • Transformation"
          },
          {
            "type": "TextBody",
            "text": "📍 Prakash Nagar, Rajahmundry\n\nChoose an open time slot & details:"
          },
          {
            "type": "RadioButtonsGroup",
            "name": "member_count",
            "label": "How many members are visiting?",
            "required": True,
            "data-source": [
              { "id": "1", "title": "👤 1 Person (Solo Visit)", "description": "Appointment for 1 guest" },
              { "id": "2", "title": "👥 2 Persons (Couple / Friends)", "description": "Appointment for 2 guests" },
              { "id": "3+", "title": "👨‍👩‍👧 3+ Persons (Family / Group)", "description": "Group or family appointment" }
            ]
          },
          {
            "type": "Dropdown",
            "name": "selected_slot",
            "label": "⏰ Live Open Time Slots (Only Free Slots)",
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
            "label": "Next: Choose Services ➔",
            "on-click-action": {
              "name": "navigate",
              "next": {
                "type": "screen",
                "name": "SERVICES_SELECTION_SCREEN"
              },
              "payload": {
                "member_count": "${form.member_count}",
                "selected_slot": "${form.selected_slot}",
                "customer_name": "${form.customer_name}"
              }
            }
          }
        ]
      }
    },
    {
      "id": "SERVICES_SELECTION_SCREEN",
      "title": "Select Services",
      "terminal": True,
      "success": True,
      "data": {
        "member_count": { "type": "string", "__example__": "1" },
        "selected_slot": { "type": "string", "__example__": "tomorrow_10:00" },
        "customer_name": { "type": "string", "__example__": "Vamsi" }
      },
      "layout": {
        "type": "SingleColumnLayout",
        "children": [
          {
            "type": "TextHeading",
            "text": "Choose Services"
          },
          {
            "type": "TextCaption",
            "text": "Select one or more services below:"
          },
          {
            "type": "CheckboxGroup",
            "name": "services_male",
            "label": "👨 Male Services",
            "required": False,
            "data-source": [
              { "id": "m1", "title": "Men's Haircut & Styling (₹350 onwards)", "description": "Professional styling" },
              { "id": "m2", "title": "Beard Shape-Up (₹250)", "description": "Clean, defined beard grooming" },
              { "id": "m3", "title": "Head Oil Massage (₹700 / 30m)", "description": "Includes wash & blast dry" },
              { "id": "m4", "title": "Deep Tissue Massage (₹2,000 / 60m)", "description": "Deeper muscle tension" },
              { "id": "m5", "title": "Protein Hair Treatment (₹3,000)", "description": "Professional protein treatment" }
            ]
          },
          {
            "type": "CheckboxGroup",
            "name": "services_female",
            "label": "👩 Female Services",
            "required": False,
            "data-source": [
              { "id": "f1", "title": "Women's Cut & Blow Dry (₹600 onwards)", "description": "Basic cut and blow-dry" },
              { "id": "f2", "title": "Keratin Treatment (₹4,000 onwards)", "description": "Smoothing treatment" },
              { "id": "f3", "title": "Gold Facial (₹2,500)", "description": "Skin-care glow facial" },
              { "id": "f4", "title": "Swedish Massage (₹2,200 / 60m)", "description": "Relaxing body oil therapy" },
              { "id": "f5", "title": "Luxury Manicure + Pedicure (₹2,800)", "description": "Full hand & foot pampering" }
            ]
          },
          {
            "type": "CheckboxGroup",
            "name": "services_kids",
            "label": "🧒 Kids Services",
            "required": False,
            "data-source": [
              { "id": "k1", "title": "Kids Haircut – Boy (₹300)", "description": "Boys styling cut" },
              { "id": "k2", "title": "Kids Haircut – Girl (₹400)", "description": "Girls cut & blow-dry" }
            ]
          },
          {
            "type": "Footer",
            "label": "Confirm Appointment",
            "on-click-action": {
              "name": "complete",
              "payload": {
                "member_count": "${data.member_count}",
                "selected_slot": "${data.selected_slot}",
                "customer_name": "${data.customer_name}",
                "services_male": "${form.services_male}",
                "services_female": "${form.services_female}",
                "services_kids": "${form.services_kids}"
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
print("Validate Flow with Live Open Slots:", res.status_code, res.text)
