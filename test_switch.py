import os, json, requests
from dotenv import load_dotenv
load_dotenv()

token = os.getenv('META_ACCESS_TOKEN')
# Let's create a temporary draft flow on WABA to test Switch component so we don't break published flow
waba_id = "1119006574048526"

create_res = requests.post(
    f"https://graph.facebook.com/v21.0/{waba_id}/flows",
    headers={"Authorization": f"Bearer {token}"},
    json={"name": "test_switch_flow_v2", "categories": ["APPOINTMENT_BOOKING"]}
)
print("Create draft flow:", create_res.json())
draft_flow_id = create_res.json().get("id")

test_switch = {
  "version": "7.3",
  "screens": [
    {
      "id": "SCREEN_ONE",
      "title": "Test Switch",
      "data": {},
      "layout": {
        "type": "SingleColumnLayout",
        "children": [
          {
            "type": "RadioButtonsGroup",
            "name": "gender",
            "label": "Select Gender",
            "required": True,
            "data-source": [
              {"id": "male", "title": "Male"},
              {"id": "female", "title": "Female"},
              {"id": "kids", "title": "Kids"}
            ]
          },
          {
            "type": "Footer",
            "label": "Next",
            "on-click-action": {
              "name": "navigate",
              "next": {"type": "screen", "name": "SCREEN_TWO"},
              "payload": {"gender": "${form.gender}"}
            }
          }
        ]
      }
    },
    {
      "id": "SCREEN_TWO",
      "title": "Services",
      "terminal": True,
      "success": True,
      "data": {
        "gender": {"type": "string", "__example__": "male"}
      },
      "layout": {
        "type": "SingleColumnLayout",
        "children": [
          {
            "type": "Switch",
            "value": "${data.gender}",
            "cases": {
              "male": [
                {
                  "type": "CheckboxGroup",
                  "name": "male_srv",
                  "label": "Male Services Only",
                  "required": True,
                  "data-source": [{"id": "m1", "title": "Haircut"}]
                }
              ],
              "female": [
                {
                  "type": "CheckboxGroup",
                  "name": "female_srv",
                  "label": "Female Services Only",
                  "required": True,
                  "data-source": [{"id": "f1", "title": "Cut & Blow Dry"}]
                }
              ],
              "kids": [
                {
                  "type": "CheckboxGroup",
                  "name": "kids_srv",
                  "label": "Kids Services Only",
                  "required": True,
                  "data-source": [{"id": "k1", "title": "Kids Haircut"}]
                }
              ]
            }
          },
          {
            "type": "Footer",
            "label": "Submit",
            "on-click-action": {
              "name": "complete",
              "payload": {
                "gender": "${data.gender}",
                "male_srv": "${form.male_srv}",
                "female_srv": "${form.female_srv}",
                "kids_srv": "${form.kids_srv}"
              }
            }
          }
        ]
      }
    }
  ]
}

url = f"https://graph.facebook.com/v21.0/{draft_flow_id}/assets"
files = {"file": ("flow.json", json.dumps(test_switch), "application/json")}
res = requests.post(url, headers={"Authorization": f"Bearer {token}"}, data={"name": "flow.json", "asset_type": "FLOW_JSON"}, files=files)
print("Switch validation:", res.status_code, res.text)
