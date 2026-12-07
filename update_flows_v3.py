import os
import json
import requests
from datetime import datetime
import pytz
from dotenv import load_dotenv

load_dotenv(override=True)

token = os.getenv("META_ACCESS_TOKEN")
waba_id = "1119006574048526"
today_str = datetime.now(pytz.timezone("Asia/Kolkata")).strftime("%Y-%m-%d")

headers = {"Authorization": f"Bearer {token}"}

def create_and_publish_flow(name: str, flow_json: dict) -> str:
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
    if up_res.json().get("validation_errors"):
        raise RuntimeError(f"Validation errors in {name}: {up_res.text}")

    # Publish flow
    pub_res = requests.post(
        f"https://graph.facebook.com/v21.0/{flow_id}/publish",
        headers=headers
    )
    print(f"Publish '{name}' ({flow_id}):", pub_res.status_code, pub_res.text)
    return flow_id

# ==============================================================================
# FLOW 1 (3 Screens):
# Screen 1: Customer Name & Gender
# Screen 2: Stylist Selection (including No Preference) & Date Selection
# Screen 3: Gender-Specific Services Only (using Switch)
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
            "text": "📍 Prakash Nagar, Rajahmundry\n\nWelcome! Please enter your name and category:"
          },
          {
            "type": "TextInput",
            "name": "customer_name",
            "label": "Your Full Name",
            "required": True,
            "input-type": "text"
          },
          {
            "type": "RadioButtonsGroup",
            "name": "gender",
            "label": "Select Category",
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
            "type": "Footer",
            "label": "Next: Stylist & Date ➔",
            "on-click-action": {
              "name": "navigate",
              "next": {
                "type": "screen",
                "name": "STYLIST_AND_DATE_SCREEN"
              },
              "payload": {
                "customer_name": "${form.customer_name}",
                "gender": "${form.gender}"
              }
            }
          }
        ]
      }
    },
    {
      "id": "STYLIST_AND_DATE_SCREEN",
      "title": "Select Stylist & Date",
      "data": {
        "customer_name": { "type": "string", "__example__": "Vamsi" },
        "gender": { "type": "string", "__example__": "male" }
      },
      "layout": {
        "type": "SingleColumnLayout",
        "children": [
          {
            "type": "TextHeading",
            "text": "Choose Stylist & Date"
          },
          {
            "type": "RadioButtonsGroup",
            "name": "stylist",
            "label": "Select Your Stylist",
            "required": True,
            "data-source": [
              {
                "id": "any",
                "title": "✨ No Preference",
                "description": "Assign any available expert stylist"
              },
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
            "label": "Preferred Appointment Date",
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
                "customer_name": "${data.customer_name}",
                "gender": "${data.gender}",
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
        "stylist": { "type": "string", "__example__": "any" },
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
# FLOW 2 (2 Screens):
# Screen 1: Select Period (Morning / Afternoon / Evening)
# Screen 2: Select Available Time Slot for that Period (using Switch)
# ==============================================================================
slot_item_schema = {
    "type": "array",
    "items": {
        "type": "object",
        "properties": {
            "id": { "type": "string" },
            "title": { "type": "string" }
        }
    },
    "__example__": [
        { "id": "10:00", "title": "10:00 AM" }
    ]
}

flow_2_slots = {
  "version": "7.3",
  "screens": [
    {
      "id": "PERIOD_SELECTION_SCREEN",
      "title": "Select Time of Day",
      "data": {
        "booking_summary": {
          "type": "string",
          "__example__": "Stylist: Aarav Sharma\nDate: Saturday, 07 Nov 2026"
        },
        "periods": {
          "type": "array",
          "items": {
            "type": "object",
            "properties": {
              "id": { "type": "string" },
              "title": { "type": "string" },
              "description": { "type": "string" }
            }
          },
          "__example__": [
            { "id": "morning", "title": "🌅 Morning", "description": "9:00 AM - 12:00 PM" },
            { "id": "afternoon", "title": "☀️ Afternoon", "description": "12:00 PM - 4:00 PM" },
            { "id": "evening", "title": "🌆 Evening", "description": "4:00 PM - 8:00 PM" }
          ]
        },
        "morning_slots": slot_item_schema,
        "afternoon_slots": slot_item_schema,
        "evening_slots": slot_item_schema
      },
      "layout": {
        "type": "SingleColumnLayout",
        "children": [
          {
            "type": "TextHeading",
            "text": "⏰ Choose Time of Day"
          },
          {
            "type": "TextBody",
            "text": "${data.booking_summary}"
          },
          {
            "type": "RadioButtonsGroup",
            "name": "time_period",
            "label": "Select Preferred Session",
            "required": True,
            "data-source": "${data.periods}"
          },
          {
            "type": "Footer",
            "label": "Next: Pick Time Slot ➔",
            "on-click-action": {
              "name": "navigate",
              "next": {
                "type": "screen",
                "name": "SLOT_SELECTION_SCREEN"
              },
              "payload": {
                "booking_summary": "${data.booking_summary}",
                "time_period": "${form.time_period}",
                "morning_slots": "${data.morning_slots}",
                "afternoon_slots": "${data.afternoon_slots}",
                "evening_slots": "${data.evening_slots}"
              }
            }
          }
        ]
      }
    },
    {
      "id": "SLOT_SELECTION_SCREEN",
      "title": "Select Time Slot",
      "terminal": True,
      "success": True,
      "data": {
        "booking_summary": { "type": "string", "__example__": "Stylist: Aarav Sharma" },
        "time_period": { "type": "string", "__example__": "morning" },
        "morning_slots": slot_item_schema,
        "afternoon_slots": slot_item_schema,
        "evening_slots": slot_item_schema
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
            "type": "Switch",
            "value": "${data.time_period}",
            "cases": {
              "morning": [
                {
                  "type": "Dropdown",
                  "name": "slot_morning",
                  "label": "🌅 Morning Available Slots",
                  "required": True,
                  "data-source": "${data.morning_slots}"
                }
              ],
              "afternoon": [
                {
                  "type": "Dropdown",
                  "name": "slot_afternoon",
                  "label": "☀️ Afternoon Available Slots",
                  "required": True,
                  "data-source": "${data.afternoon_slots}"
                }
              ],
              "evening": [
                {
                  "type": "Dropdown",
                  "name": "slot_evening",
                  "label": "🌆 Evening Available Slots",
                  "required": True,
                  "data-source": "${data.evening_slots}"
                }
              ]
            }
          },
          {
            "type": "Footer",
            "label": "Confirm Appointment ✅",
            "on-click-action": {
              "name": "complete",
              "payload": {
                "flow_step": "step_2_confirm_slot",
                "time_period": "${data.time_period}",
                "slot_morning": "${form.slot_morning}",
                "slot_afternoon": "${form.slot_afternoon}",
                "slot_evening": "${form.slot_evening}"
              }
            }
          }
        ]
      }
    }
  ]
}

if __name__ == "__main__":
    f1_id = create_and_publish_flow("toni_guy_v3_step1_services", flow_1_services)
    f2_id = create_and_publish_flow("toni_guy_v3_step2_slots", flow_2_slots)
    print("\n=== UPDATED FLOWS PUBLISHED ===")
    print(f"META_FLOW_ID={f1_id}")
    print(f"META_SLOT_FLOW_ID={f2_id}")
