import requests
import json
from datetime import datetime
import pytz

token = "EAAeZAQeKReesBSxNb0nsetZCbEbxJZCQOs2VDZCP2igETKVosaDJWO7ib089NrsDecdBXFInmClATt27sNISwKYsJpAxQ15DVXZASuWM31X3K3ghBLFuqTL3jqMsplUU8uwk09LGQwZBlZADaRmS9VRZBLfK8Swbc3kZAyWmArMJKZBDRlZCSD6WOiZCsHl9MnGejFuZBO3MCGdbHihf8PJc1R3pX6diZABCX3hjIj8Qy3kNFLz7pBzFfwIrEZBQRe9eeeSfYFcimBhVRKh9O35rp7WKojs43hVvwZDZD"
flow_id = "3262706093919236"

today_str = datetime.now(pytz.timezone("Asia/Kolkata")).strftime("%Y-%m-%d")

flow_json = {
  "version": "7.3",
  "screens": [
    {
      "id": "BOOKING_DETAILS_SCREEN",
      "title": "Toni&Guy Rajahmundry",
      "data": {},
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
            "text": "📍 Prakash Nagar, Rajahmundry\n\nPlease select your appointment details:"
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
            "type": "RadioButtonsGroup",
            "name": "day_option",
            "label": "Visit Day Option",
            "required": True,
            "data-source": [
              { "id": "today", "title": "Today" },
              { "id": "tomorrow", "title": "Tomorrow" },
              { "id": "custom", "title": "Pick Custom Date from Calendar below" }
            ]
          },
          {
            "type": "DatePicker",
            "name": "custom_date",
            "label": "📅 Pick Date (Today or Any Future Date)",
            "min-date": today_str,
            "required": False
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
            "label": "Next: Select Services & Time ➔",
            "on-click-action": {
              "name": "navigate",
              "next": {
                "type": "screen",
                "name": "SERVICES_AND_TIME_SCREEN"
              },
              "payload": {
                "member_count": "${form.member_count}",
                "day_option": "${form.day_option}",
                "custom_date": "${form.custom_date}",
                "customer_name": "${form.customer_name}"
              }
            }
          }
        ]
      }
    },
    {
      "id": "SERVICES_AND_TIME_SCREEN",
      "title": "Select Services & Time",
      "terminal": True,
      "success": True,
      "data": {
        "member_count": { "type": "string", "__example__": "1" },
        "day_option": { "type": "string", "__example__": "today" },
        "custom_date": { "type": "string", "__example__": today_str },
        "customer_name": { "type": "string", "__example__": "Vamsi" }
      },
      "layout": {
        "type": "SingleColumnLayout",
        "children": [
          {
            "type": "TextHeading",
            "text": "Services & Preferred Slot"
          },
          {
            "type": "Dropdown",
            "name": "preferred_time",
            "label": "⏰ Preferred Time Slot",
            "required": True,
            "data-source": [
              { "id": "10:00", "title": "10:00 AM" },
              { "id": "10:30", "title": "10:30 AM" },
              { "id": "11:00", "title": "11:00 AM" },
              { "id": "11:30", "title": "11:30 AM" },
              { "id": "12:00", "title": "12:00 PM" },
              { "id": "12:30", "title": "12:30 PM" },
              { "id": "13:00", "title": "01:00 PM" },
              { "id": "13:30", "title": "01:30 PM" },
              { "id": "14:00", "title": "02:00 PM" },
              { "id": "14:30", "title": "02:30 PM" },
              { "id": "15:00", "title": "03:00 PM" },
              { "id": "15:30", "title": "03:30 PM" },
              { "id": "16:00", "title": "04:00 PM" },
              { "id": "16:30", "title": "04:30 PM" },
              { "id": "17:00", "title": "05:00 PM" },
              { "id": "17:30", "title": "05:30 PM" },
              { "id": "18:00", "title": "06:00 PM" },
              { "id": "18:30", "title": "06:30 PM" },
              { "id": "19:00", "title": "07:00 PM" }
            ]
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
                "day_option": "${data.day_option}",
                "custom_date": "${data.custom_date}",
                "customer_name": "${data.customer_name}",
                "preferred_time": "${form.preferred_time}",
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
print("Validate Flow with DatePicker & Slot:", res.status_code, res.text)
