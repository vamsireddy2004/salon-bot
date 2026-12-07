import os
import json
import requests
from datetime import datetime
import pytz
from dotenv import load_dotenv

load_dotenv()

token = os.getenv("META_ACCESS_TOKEN")
waba_id = "1119006574048526"
today_str = datetime.now(pytz.timezone("Asia/Kolkata")).strftime("%Y-%m-%d")

headers = {"Authorization": f"Bearer {token}"}

def create_and_publish_flow(name: str, flow_json: dict, existing_flow_id: str = None) -> str:
    if existing_flow_id:
        flow_id = existing_flow_id
    else:
        res = requests.post(
            f"https://graph.facebook.com/v21.0/{waba_id}/flows",
            headers=headers,
            json={"name": name, "categories": ["APPOINTMENT_BOOKING"]}
        )
        data = res.json()
        print(f"Created flow '{name}':", data)
        flow_id = data["id"]

    # Upload JSON asset
    files = {"file": ("flow.json", json.dumps(flow_json, indent=2), "application/json")}
    up_res = requests.post(
        f"https://graph.facebook.com/v21.0/{flow_id}/assets",
        headers=headers,
        data={"name": "flow.json", "asset_type": "FLOW_JSON"},
        files=files
    )
    print(f"Upload '{name}' ({flow_id}):", up_res.status_code, up_res.text)

    # Publish flow
    pub_res = requests.post(
        f"https://graph.facebook.com/v21.0/{flow_id}/publish",
        headers=headers
    )
    print(f"Publish '{name}' ({flow_id}):", pub_res.status_code, pub_res.text)
    return flow_id

# ==============================================================================
# FLOW 1: Name -> Gender -> Stylist (3 North Indian Names) -> Date -> Gender-Specific Services
# ==============================================================================
flow_1_services = {
  "version": "7.3",
  "screens": [
    {
      "id": "CUSTOMER_DETAILS_SCREEN",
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
            "text": "📍 Prakash Nagar, Rajahmundry\n\nWelcome! Please enter your details below:"
          },
          {
            "type": "TextInput",
            "name": "customer_name",
            "label": "1. Your Full Name",
            "required": True,
            "input-type": "text"
          },
          {
            "type": "RadioButtonsGroup",
            "name": "gender",
            "label": "2. Select Gender / Category",
            "required": True,
            "data-source": [
              {
                "id": "male",
                "title": "👨 Male",
                "description": "Men's Haircut, Beard, Massage & Treatments"
              },
              {
                "id": "female",
                "title": "👩 Female",
                "description": "Women's Haircut, Keratin, Facial & Spa"
              },
              {
                "id": "kids",
                "title": "🧒 Kids",
                "description": "Boys & Girls Haircut & Styling"
              }
            ]
          },
          {
            "type": "RadioButtonsGroup",
            "name": "stylist",
            "label": "3. Select Your Stylist",
            "required": True,
            "data-source": [
              {
                "id": "aarav",
                "title": "💇‍♂️ Aarav Sharma",
                "description": "Senior Hair & Styling Director"
              },
              {
                "id": "rohan",
                "title": "🧔 Rohan Verma",
                "description": "Master Grooming & Treatment Expert"
              },
              {
                "id": "simran",
                "title": "💇‍♀️ Simran Kaur",
                "description": "Creative Beauty & Hair Specialist"
              }
            ]
          },
          {
            "type": "RadioButtonsGroup",
            "name": "day_option",
            "label": "4. Preferred Appointment Date",
            "required": True,
            "data-source": [
              { "id": "today", "title": "Today" },
              { "id": "tomorrow", "title": "Tomorrow" },
              { "id": "custom", "title": "Select Custom Date from Calendar below" }
            ]
          },
          {
            "type": "DatePicker",
            "name": "custom_date",
            "label": "📅 Calendar Date (If Custom Selected)",
            "min-date": today_str,
            "required": False
          },
          {
            "type": "Footer",
            "label": "Next: Select Services ➔",
            "on-click-action": {
              "name": "navigate",
              "next": {
                "type": "screen",
                "name": "GENDER_SERVICES_SCREEN"
              },
              "payload": {
                "customer_name": "${form.customer_name}",
                "gender": "${form.gender}",
                "stylist": "${form.stylist}",
                "day_option": "${form.day_option}",
                "custom_date": "${form.custom_date}"
              }
            }
          }
        ]
      }
    },
    {
      "id": "GENDER_SERVICES_SCREEN",
      "title": "Select Services",
      "terminal": True,
      "success": True,
      "data": {
        "customer_name": { "type": "string", "__example__": "Vamsi" },
        "gender": { "type": "string", "__example__": "male" },
        "stylist": { "type": "string", "__example__": "aarav" },
        "day_option": { "type": "string", "__example__": "today" },
        "custom_date": { "type": "string", "__example__": today_str }
      },
      "layout": {
        "type": "SingleColumnLayout",
        "children": [
          {
            "type": "TextHeading",
            "text": "Select Your Services"
          },
          {
            "type": "TextCaption",
            "text": "You can select one or multiple services below:"
          },
          {
            "type": "Switch",
            "value": "${data.gender}",
            "cases": {
              "male": [
                {
                  "type": "CheckboxGroup",
                  "name": "services_male",
                  "label": "👨 Male Services (Select one or more)",
                  "required": True,
                  "data-source": [
                    { "id": "m1", "title": "Men's Haircut & Styling (₹350 onwards)", "description": "Professional styling" },
                    { "id": "m2", "title": "Beard Shape-Up (₹250)", "description": "Clean, defined beard grooming" },
                    { "id": "m3", "title": "Head Oil Massage (₹700 / 30m)", "description": "Includes wash & blast dry" },
                    { "id": "m4", "title": "Deep Tissue Massage (₹2,000 / 60m)", "description": "Deeper muscle tension relief" },
                    { "id": "m5", "title": "Protein Hair Treatment (₹3,000)", "description": "Professional protein treatment" }
                  ]
                }
              ],
              "female": [
                {
                  "type": "CheckboxGroup",
                  "name": "services_female",
                  "label": "👩 Female Services (Select one or more)",
                  "required": True,
                  "data-source": [
                    { "id": "f1", "title": "Women's Cut & Blow Dry (₹600 onwards)", "description": "Basic cut and blow-dry" },
                    { "id": "f2", "title": "Keratin Treatment (₹4,000 onwards)", "description": "Smoothing hair treatment" },
                    { "id": "f3", "title": "Gold Facial (₹2,500)", "description": "Skin-care glow facial" },
                    { "id": "f4", "title": "Swedish Massage (₹2,200 / 60m)", "description": "Relaxing body oil therapy" },
                    { "id": "f5", "title": "Luxury Manicure + Pedicure (₹2,800)", "description": "Full hand & foot pampering" }
                  ]
                }
              ],
              "kids": [
                {
                  "type": "CheckboxGroup",
                  "name": "services_kids",
                  "label": "🧒 Kids Services (Select one or more)",
                  "required": True,
                  "data-source": [
                    { "id": "k1", "title": "Kids Haircut – Boy (₹300)", "description": "Boys styling cut" },
                    { "id": "k2", "title": "Kids Haircut – Girl (₹400)", "description": "Girls cut & blow-dry" }
                  ]
                }
              ]
            }
          },
          {
            "type": "Footer",
            "label": "View Available Time Slots ➔",
            "on-click-action": {
              "name": "complete",
              "payload": {
                "flow_step": "step_1_services",
                "customer_name": "${data.customer_name}",
                "gender": "${data.gender}",
                "stylist": "${data.stylist}",
                "day_option": "${data.day_option}",
                "custom_date": "${data.custom_date}",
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

# ==============================================================================
# FLOW 2: Select Time Slot from Stylist's Available Slots on That Date
# ==============================================================================
flow_2_slots = {
  "version": "7.3",
  "screens": [
    {
      "id": "SLOT_SELECTION_SCREEN",
      "title": "Select Time Slot",
      "terminal": True,
      "success": True,
      "data": {
        "booking_summary": {
          "type": "string",
          "__example__": "Stylist: Aarav Sharma\nDate: Saturday, 07 Nov 2026"
        },
        "available_slots": {
          "type": "array",
          "items": {
            "type": "object",
            "properties": {
              "id": { "type": "string" },
              "title": { "type": "string" }
            }
          },
          "__example__": [
            { "id": "10:00", "title": "10:00 AM" },
            { "id": "10:30", "title": "10:30 AM" }
          ]
        }
      },
      "layout": {
        "type": "SingleColumnLayout",
        "children": [
          {
            "type": "TextHeading",
            "text": "⏰ Select Available Slot"
          },
          {
            "type": "TextBody",
            "text": "${data.booking_summary}"
          },
          {
            "type": "Dropdown",
            "name": "selected_time",
            "label": "Available Time Slots",
            "required": True,
            "data-source": "${data.available_slots}"
          },
          {
            "type": "Footer",
            "label": "Confirm Appointment ✅",
            "on-click-action": {
              "name": "complete",
              "payload": {
                "flow_step": "step_2_confirm_slot",
                "selected_time": "${form.selected_time}"
              }
            }
          }
        ]
      }
    }
  ]
}

# ==============================================================================
# FLOW 3: Date Change Flow (When No Slots Available on Selected Date)
# ==============================================================================
flow_3_change_date = {
  "version": "7.3",
  "screens": [
    {
      "id": "CHANGE_DATE_SCREEN",
      "title": "Select New Date",
      "terminal": True,
      "success": True,
      "data": {
        "notice_text": {
          "type": "string",
          "__example__": "No slots available on the selected date. Please choose another date or stylist:"
        }
      },
      "layout": {
        "type": "SingleColumnLayout",
        "children": [
          {
            "type": "TextHeading",
            "text": "📅 Choose Another Date"
          },
          {
            "type": "TextBody",
            "text": "${data.notice_text}"
          },
          {
            "type": "RadioButtonsGroup",
            "name": "day_option",
            "label": "Select New Date Option",
            "required": True,
            "data-source": [
              { "id": "tomorrow", "title": "Tomorrow" },
              { "id": "custom", "title": "Pick Custom Date from Calendar below" }
            ]
          },
          {
            "type": "DatePicker",
            "name": "custom_date",
            "label": "📅 Pick Date from Calendar",
            "min-date": today_str,
            "required": False
          },
          {
            "type": "RadioButtonsGroup",
            "name": "stylist",
            "label": "Select Stylist",
            "required": True,
            "data-source": [
              { "id": "aarav", "title": "💇‍♂️ Aarav Sharma (Senior Director)" },
              { "id": "rohan", "title": "🧔 Rohan Verma (Master Specialist)" },
              { "id": "simran", "title": "💇‍♀️ Simran Kaur (Creative Stylist)" }
            ]
          },
          {
            "type": "Footer",
            "label": "Check Available Slots ➔",
            "on-click-action": {
              "name": "complete",
              "payload": {
                "flow_step": "step_3_change_date",
                "day_option": "${form.day_option}",
                "custom_date": "${form.custom_date}",
                "stylist": "${form.stylist}"
              }
            }
          }
        ]
      }
    }
  ]
}

if __name__ == "__main__":
    f1_id = create_and_publish_flow("toni_guy_step1_services", flow_1_services, existing_flow_id="1145978217883018")
    f2_id = create_and_publish_flow("toni_guy_step2_slots", flow_2_slots)
    f3_id = create_and_publish_flow("toni_guy_step3_reschedule", flow_3_change_date)
    print("\n=== ALL FLOWS PUBLISHED ===")
    print(f"META_FLOW_ID={f1_id}")
    print(f"META_SLOT_FLOW_ID={f2_id}")
    print(f"META_DATE_FLOW_ID={f3_id}")
