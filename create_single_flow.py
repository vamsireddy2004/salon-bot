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

slot_schema = {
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

# ==============================================================================
# SINGLE ALL-IN-ONE FLOW (Option 2: 2 Compact Screens):
# Screen 1: Name, Gender, Stylist (including No Preference), Date (Today / Tomorrow / Custom)
# Screen 2: Gender-Specific Services (Switch on gender) + Stylist's Available Time Slots (Switch on stylist) & Confirm!
# ==============================================================================
single_all_in_one_flow = {
  "version": "7.3",
  "screens": [
    {
      "id": "CUSTOMER_DETAILS_SCREEN",
      "title": "Toni&Guy Rajahmundry",
      "data": {
        "slots_any": slot_schema,
        "slots_aarav": slot_schema,
        "slots_rohan": slot_schema,
        "slots_simran": slot_schema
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
            "text": "📍 Prakash Nagar, Rajahmundry\n\nStep 1 of 2: Enter your details, stylist & date:"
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
            "label": "Select Gender / Category",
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
            "label": "Next: Services & Time Slot ➔",
            "on-click-action": {
              "name": "navigate",
              "next": {
                "type": "screen",
                "name": "SERVICES_AND_SLOT_SCREEN"
              },
              "payload": {
                "customer_name": "${form.customer_name}",
                "gender": "${form.gender}",
                "stylist": "${form.stylist}",
                "day_option": "${form.day_option}",
                "custom_date": "${form.custom_date}",
                "slots_any": "${data.slots_any}",
                "slots_aarav": "${data.slots_aarav}",
                "slots_rohan": "${data.slots_rohan}",
                "slots_simran": "${data.slots_simran}"
              }
            }
          }
        ]
      }
    },
    {
      "id": "SERVICES_AND_SLOT_SCREEN",
      "title": "Services & Time Slot",
      "terminal": True,
      "success": True,
      "data": {
        "customer_name": { "type": "string", "__example__": "Vamsi" },
        "gender": { "type": "string", "__example__": "male" },
        "stylist": { "type": "string", "__example__": "aarav" },
        "day_option": { "type": "string", "__example__": "today" },
        "custom_date": { "type": "string", "__example__": today_str },
        "slots_any": slot_schema,
        "slots_aarav": slot_schema,
        "slots_rohan": slot_schema,
        "slots_simran": slot_schema
      },
      "layout": {
        "type": "SingleColumnLayout",
        "children": [
          {
            "type": "TextHeading",
            "text": "Services & Available Slot"
          },
          {
            "type": "TextCaption",
            "text": "Step 2 of 2: Select your services and available time slot:"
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
            "type": "Switch",
            "value": "${data.stylist}",
            "cases": {
              "any": [
                {
                  "type": "Dropdown",
                  "name": "slot_any",
                  "label": "⏰ Available Time Slots (Any Stylist)",
                  "required": True,
                  "data-source": "${data.slots_any}"
                }
              ],
              "aarav": [
                {
                  "type": "Dropdown",
                  "name": "slot_aarav",
                  "label": "⏰ Aarav Sharma's Available Time Slots",
                  "required": True,
                  "data-source": "${data.slots_aarav}"
                }
              ],
              "rohan": [
                {
                  "type": "Dropdown",
                  "name": "slot_rohan",
                  "label": "⏰ Rohan Verma's Available Time Slots",
                  "required": True,
                  "data-source": "${data.slots_rohan}"
                }
              ],
              "simran": [
                {
                  "type": "Dropdown",
                  "name": "slot_simran",
                  "label": "⏰ Simran Kaur's Available Time Slots",
                  "required": True,
                  "data-source": "${data.slots_simran}"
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
                "flow_step": "all_in_one_complete",
                "customer_name": "${data.customer_name}",
                "gender": "${data.gender}",
                "stylist": "${data.stylist}",
                "day_option": "${data.day_option}",
                "custom_date": "${data.custom_date}",
                "services_male": "${form.services_male}",
                "services_female": "${form.services_female}",
                "services_kids": "${form.services_kids}",
                "slot_any": "${form.slot_any}",
                "slot_aarav": "${form.slot_aarav}",
                "slot_rohan": "${form.slot_rohan}",
                "slot_simran": "${form.slot_simran}"
              }
            }
          }
        ]
      }
    }
  ]
}

if __name__ == "__main__":
    res = requests.post(
        f"https://graph.facebook.com/v21.0/{waba_id}/flows",
        headers=headers,
        json={"name": "toni_guy_single_all_in_one_v4", "categories": ["APPOINTMENT_BOOKING"]}
    )
    data = res.json()
    print("Created flow:", data)
    flow_id = data["id"]

    files = {"file": ("flow.json", json.dumps(single_all_in_one_flow, indent=2), "application/json")}
    up_res = requests.post(
        f"https://graph.facebook.com/v21.0/{flow_id}/assets",
        headers=headers,
        data={"name": "flow.json", "asset_type": "FLOW_JSON"},
        files=files
    )
    print("Upload:", up_res.status_code, up_res.text)

    pub_res = requests.post(
        f"https://graph.facebook.com/v21.0/{flow_id}/publish",
        headers=headers
    )
    print("Publish:", pub_res.status_code, pub_res.text)
    print(f"SINGLE_ALL_IN_ONE_FLOW_ID={flow_id}")
