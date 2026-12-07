import os
import json
import requests
from datetime import datetime
import pytz
from dotenv import load_dotenv

load_dotenv(override=True)

token = os.getenv("META_ACCESS_TOKEN")
waba_id = os.getenv("META_WABA_ID", "1119006574048526")
today_str = datetime.now(pytz.timezone("Asia/Kolkata")).strftime("%Y-%m-%d")
max_date_str = "2027-12-31"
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
# 1 SINGLE FLOW WITH 3 SCREENS:
# Screen 1 (CUSTOMER_DETAILS_SCREEN):
#   - Customer Name, Gender (Male / Female / Kids)
#   - Date: Today, Tomorrow, or Other Date
#   - Conditional DatePicker (ONLY shown & REQUIRED when "Other Date" is selected,
#     restricted strictly to 2026 & 2027 via min-date and max-date="2027-12-31")
# Screen 2 (SERVICES_AND_STYLIST_SCREEN):
#   - Services according to Gender
#   - Stylist Selection:
#       * Male / Kids: No Preference, Aarav Sharma, Rohan Verma, Simran Kaur
#       * Female ONLY: 3 Exclusive Women Stylists (Ananya Kapoor, Priya Malhotra, Neha Khanna) + No Preference
# Screen 3 (TIME_SLOT_SCREEN):
#   - Available Time Slots from Google Calendar for the selected Stylist -> Confirm!
# ==============================================================================
three_screen_flow = {
  "version": "7.3",
  "screens": [
    {
      "id": "CUSTOMER_DETAILS_SCREEN",
      "title": "Toni&Guy Rajahmundry",
      "data": {
        "slots_any": slot_schema,
        "slots_aarav": slot_schema,
        "slots_rohan": slot_schema,
        "slots_simran": slot_schema,
        "slots_any_female": slot_schema,
        "slots_ananya": slot_schema,
        "slots_priya": slot_schema,
        "slots_neha": slot_schema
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
            "text": "📍 Prakash Nagar, Rajahmundry\n\nStep 1 of 3: Enter your name, gender & preferred date:"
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
                "description": "Women's Haircut, Keratin, Facial & Spa (Exclusive Women Stylists)"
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
            "name": "day_option",
            "label": "Preferred Appointment Date",
            "required": True,
            "data-source": [
              { "id": "today", "title": "Today" },
              { "id": "tomorrow", "title": "Tomorrow" },
              { "id": "custom", "title": "Other Date" }
            ]
          },
          {
            "type": "Switch",
            "value": "${form.day_option}",
            "cases": {
              "custom": [
                {
                  "type": "DatePicker",
                  "name": "custom_date",
                  "label": "📅 Other Date",
                  "min-date": today_str,
                  "max-date": max_date_str,
                  "required": True
                }
              ]
            }
          },
          {
            "type": "Footer",
            "label": "Next: Services & Stylist ➔",
            "on-click-action": {
              "name": "navigate",
              "next": {
                "type": "screen",
                "name": "SERVICES_AND_STYLIST_SCREEN"
              },
              "payload": {
                "customer_name": "${form.customer_name}",
                "gender": "${form.gender}",
                "day_option": "${form.day_option}",
                "custom_date": "${form.custom_date}",
                "slots_any": "${data.slots_any}",
                "slots_aarav": "${data.slots_aarav}",
                "slots_rohan": "${data.slots_rohan}",
                "slots_simran": "${data.slots_simran}",
                "slots_any_female": "${data.slots_any_female}",
                "slots_ananya": "${data.slots_ananya}",
                "slots_priya": "${data.slots_priya}",
                "slots_neha": "${data.slots_neha}"
              }
            }
          }
        ]
      }
    },
    {
      "id": "SERVICES_AND_STYLIST_SCREEN",
      "title": "Services & Stylist",
      "data": {
        "customer_name": { "type": "string", "__example__": "Vamsi" },
        "gender": { "type": "string", "__example__": "female" },
        "day_option": { "type": "string", "__example__": "today" },
        "custom_date": { "type": "string", "__example__": today_str },
        "slots_any": slot_schema,
        "slots_aarav": slot_schema,
        "slots_rohan": slot_schema,
        "slots_simran": slot_schema,
        "slots_any_female": slot_schema,
        "slots_ananya": slot_schema,
        "slots_priya": slot_schema,
        "slots_neha": slot_schema
      },
      "layout": {
        "type": "SingleColumnLayout",
        "children": [
          {
            "type": "TextHeading",
            "text": "Select Services & Stylist"
          },
          {
            "type": "TextCaption",
            "text": "Step 2 of 3: Choose your services and preferred stylist:"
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
                },
                {
                  "type": "RadioButtonsGroup",
                  "name": "stylist_male",
                  "label": "💇‍♂️ Select Your Stylist",
                  "required": True,
                  "data-source": [
                    { "id": "any", "title": "✨ No Preference", "description": "Assign any available expert stylist" },
                    { "id": "aarav", "title": "💇‍♂️ Aarav Sharma", "description": "Senior Hair & Styling Director" },
                    { "id": "rohan", "title": "🧔 Rohan Verma", "description": "Master Grooming & Treatment Expert" },
                    { "id": "simran", "title": "💇‍♀️ Simran Kaur", "description": "Creative Hair & Styling Specialist" }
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
                },
                {
                  "type": "RadioButtonsGroup",
                  "name": "stylist_female",
                  "label": "👩‍🎨 Select Women's Exclusive Stylist",
                  "required": True,
                  "data-source": [
                    { "id": "any_female", "title": "✨ No Preference (Women Stylist)", "description": "Assign any available women's specialist" },
                    { "id": "ananya", "title": "💇‍♀️ Ananya Kapoor", "description": "Senior Women's Hair & Keratin Director" },
                    { "id": "priya", "title": "💇‍♀️ Priya Malhotra", "description": "Bridal, Facial & Skin Transformation Expert" },
                    { "id": "neha", "title": "💇‍♀️ Neha Khanna", "description": "Creative Beauty, Spa & Styling Specialist" }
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
                },
                {
                  "type": "RadioButtonsGroup",
                  "name": "stylist_kids",
                  "label": "💇 Select Your Stylist",
                  "required": True,
                  "data-source": [
                    { "id": "any", "title": "✨ No Preference", "description": "Assign any available expert stylist" },
                    { "id": "aarav", "title": "💇‍♂️ Aarav Sharma", "description": "Senior Hair & Styling Director" },
                    { "id": "rohan", "title": "🧔 Rohan Verma", "description": "Master Grooming & Treatment Expert" },
                    { "id": "simran", "title": "💇‍♀️ Simran Kaur", "description": "Creative Hair & Styling Specialist" }
                  ]
                }
              ]
            }
          },
          {
            "type": "Footer",
            "label": "Next: Select Time Slot ➔",
            "on-click-action": {
              "name": "navigate",
              "next": {
                "type": "screen",
                "name": "TIME_SLOT_SCREEN"
              },
              "payload": {
                "customer_name": "${data.customer_name}",
                "gender": "${data.gender}",
                "day_option": "${data.day_option}",
                "custom_date": "${data.custom_date}",
                "services_male": "${form.services_male}",
                "services_female": "${form.services_female}",
                "services_kids": "${form.services_kids}",
                "stylist_male": "${form.stylist_male}",
                "stylist_female": "${form.stylist_female}",
                "stylist_kids": "${form.stylist_kids}",
                "slots_any": "${data.slots_any}",
                "slots_aarav": "${data.slots_aarav}",
                "slots_rohan": "${data.slots_rohan}",
                "slots_simran": "${data.slots_simran}",
                "slots_any_female": "${data.slots_any_female}",
                "slots_ananya": "${data.slots_ananya}",
                "slots_priya": "${data.slots_priya}",
                "slots_neha": "${data.slots_neha}"
              }
            }
          }
        ]
      }
    },
    {
      "id": "TIME_SLOT_SCREEN",
      "title": "Available Time Slots",
      "terminal": True,
      "success": True,
      "data": {
        "customer_name": { "type": "string", "__example__": "Vamsi" },
        "gender": { "type": "string", "__example__": "female" },
        "day_option": { "type": "string", "__example__": "today" },
        "custom_date": { "type": "string", "__example__": today_str },
        "services_male": { "type": "array", "items": { "type": "string" }, "__example__": ["m1"] },
        "services_female": { "type": "array", "items": { "type": "string" }, "__example__": ["f1"] },
        "services_kids": { "type": "array", "items": { "type": "string" }, "__example__": ["k1"] },
        "stylist_male": { "type": "string", "__example__": "aarav" },
        "stylist_female": { "type": "string", "__example__": "ananya" },
        "stylist_kids": { "type": "string", "__example__": "aarav" },
        "slots_any": slot_schema,
        "slots_aarav": slot_schema,
        "slots_rohan": slot_schema,
        "slots_simran": slot_schema,
        "slots_any_female": slot_schema,
        "slots_ananya": slot_schema,
        "slots_priya": slot_schema,
        "slots_neha": slot_schema
      },
      "layout": {
        "type": "SingleColumnLayout",
        "children": [
          {
            "type": "TextHeading",
            "text": "⏰ Available Time Slots"
          },
          {
            "type": "TextBody",
            "text": "Step 3 of 3: Select an available time slot from your stylist's live Google Calendar schedule:"
          },
          {
            "type": "Switch",
            "value": "${data.stylist_male}",
            "cases": {
              "any": [
                {
                  "type": "RadioButtonsGroup",
                  "name": "slot_male_any",
                  "label": "⏰ Available Slots (Any Stylist)",
                  "required": True,
                  "data-source": "${data.slots_any}"
                }
              ],
              "aarav": [
                {
                  "type": "RadioButtonsGroup",
                  "name": "slot_male_aarav",
                  "label": "⏰ Aarav Sharma's Available Slots",
                  "required": True,
                  "data-source": "${data.slots_aarav}"
                }
              ],
              "rohan": [
                {
                  "type": "RadioButtonsGroup",
                  "name": "slot_male_rohan",
                  "label": "⏰ Rohan Verma's Available Slots",
                  "required": True,
                  "data-source": "${data.slots_rohan}"
                }
              ],
              "simran": [
                {
                  "type": "RadioButtonsGroup",
                  "name": "slot_male_simran",
                  "label": "⏰ Simran Kaur's Available Slots",
                  "required": True,
                  "data-source": "${data.slots_simran}"
                }
              ]
            }
          },
          {
            "type": "Switch",
            "value": "${data.stylist_female}",
            "cases": {
              "any_female": [
                {
                  "type": "RadioButtonsGroup",
                  "name": "slot_female_any",
                  "label": "⏰ Available Slots (Women's Stylist)",
                  "required": True,
                  "data-source": "${data.slots_any_female}"
                }
              ],
              "ananya": [
                {
                  "type": "RadioButtonsGroup",
                  "name": "slot_female_ananya",
                  "label": "⏰ Ananya Kapoor's Available Slots",
                  "required": True,
                  "data-source": "${data.slots_ananya}"
                }
              ],
              "priya": [
                {
                  "type": "RadioButtonsGroup",
                  "name": "slot_female_priya",
                  "label": "⏰ Priya Malhotra's Available Slots",
                  "required": True,
                  "data-source": "${data.slots_priya}"
                }
              ],
              "neha": [
                {
                  "type": "RadioButtonsGroup",
                  "name": "slot_female_neha",
                  "label": "⏰ Neha Khanna's Available Slots",
                  "required": True,
                  "data-source": "${data.slots_neha}"
                }
              ]
            }
          },
          {
            "type": "Switch",
            "value": "${data.stylist_kids}",
            "cases": {
              "any": [
                {
                  "type": "RadioButtonsGroup",
                  "name": "slot_kids_any",
                  "label": "⏰ Available Slots (Any Stylist)",
                  "required": True,
                  "data-source": "${data.slots_any}"
                }
              ],
              "aarav": [
                {
                  "type": "RadioButtonsGroup",
                  "name": "slot_kids_aarav",
                  "label": "⏰ Aarav Sharma's Available Slots",
                  "required": True,
                  "data-source": "${data.slots_aarav}"
                }
              ],
              "rohan": [
                {
                  "type": "RadioButtonsGroup",
                  "name": "slot_kids_rohan",
                  "label": "⏰ Rohan Verma's Available Slots",
                  "required": True,
                  "data-source": "${data.slots_rohan}"
                }
              ],
              "simran": [
                {
                  "type": "RadioButtonsGroup",
                  "name": "slot_kids_simran",
                  "label": "⏰ Simran Kaur's Available Slots",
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
                "flow_step": "three_screen_complete",
                "customer_name": "${data.customer_name}",
                "gender": "${data.gender}",
                "day_option": "${data.day_option}",
                "custom_date": "${data.custom_date}",
                "services_male": "${data.services_male}",
                "services_female": "${data.services_female}",
                "services_kids": "${data.services_kids}",
                "stylist_male": "${data.stylist_male}",
                "stylist_female": "${data.stylist_female}",
                "stylist_kids": "${data.stylist_kids}",
                "slot_male_any": "${form.slot_male_any}",
                "slot_male_aarav": "${form.slot_male_aarav}",
                "slot_male_rohan": "${form.slot_male_rohan}",
                "slot_male_simran": "${form.slot_male_simran}",
                "slot_female_any": "${form.slot_female_any}",
                "slot_female_ananya": "${form.slot_female_ananya}",
                "slot_female_priya": "${form.slot_female_priya}",
                "slot_female_neha": "${form.slot_female_neha}",
                "slot_kids_any": "${form.slot_kids_any}",
                "slot_kids_aarav": "${form.slot_kids_aarav}",
                "slot_kids_rohan": "${form.slot_kids_rohan}",
                "slot_kids_simran": "${form.slot_kids_simran}"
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
        json={"name": "toni_guy_3screen_all_in_one_v6", "categories": ["APPOINTMENT_BOOKING"]}
    )
    data = res.json()
    print("Created flow:", data)
    flow_id = data["id"]

    files = {"file": ("flow.json", json.dumps(three_screen_flow, indent=2), "application/json")}
    up_res = requests.post(
        f"https://graph.facebook.com/v21.0/{flow_id}/assets",
        headers=headers,
        data={"name": "flow.json", "asset_type": "FLOW_JSON"},
        files=files
    )
    print("Upload:", up_res.status_code, up_res.text)

    if up_res.status_code == 200 and not up_res.json().get("validation_errors"):
        pub_res = requests.post(
            f"https://graph.facebook.com/v21.0/{flow_id}/publish",
            headers=headers
        )
        print("Publish:", pub_res.status_code, pub_res.text)
        print(f"THREE_SCREEN_FLOW_ID={flow_id}")
