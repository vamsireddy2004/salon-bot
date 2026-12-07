import requests
import json

token = "EAAeZAQeKReesBSxNb0nsetZCbEbxJZCQOs2VDZCP2igETKVosaDJWO7ib089NrsDecdBXFInmClATt27sNISwKYsJpAxQ15DVXZASuWM31X3K3ghBLFuqTL3jqMsplUU8uwk09LGQwZBlZADaRmS9VRZBLfK8Swbc3kZAyWmArMJKZBDRlZCSD6WOiZCsHl9MnGejFuZBO3MCGdbHihf8PJc1R3pX6diZABCX3hjIj8Qy3kNFLz7pBzFfwIrEZBQRe9eeeSfYFcimBhVRKh9O35rp7WKojs43hVvwZDZD"
flow_id = "3262706093919236"

test_flow = {
    "version": "7.3",
    "screens": [
        {
            "id": "WELCOME_SCREEN",
            "title": "Welcome",
            "data": {},
            "layout": {
                "type": "SingleColumnLayout",
                "children": [
                    {
                        "type": "RadioButtonsGroup",
                        "name": "gender",
                        "label": "Gender",
                        "required": True,
                        "data-source": [
                            {"id": "male", "title": "Male"},
                            {"id": "female", "title": "Female"}
                        ]
                    },
                    {
                        "type": "Footer",
                        "label": "Next",
                        "on-click-action": {
                            "name": "navigate",
                            "next": {
                                "type": "screen",
                                "name": "SERVICE_SCREEN"
                            },
                            "payload": {
                                "show_male": "${form.gender == 'male'}"
                            }
                        }
                    }
                ]
            }
        },
        {
            "id": "SERVICE_SCREEN",
            "title": "Select Services",
            "terminal": True,
            "success": True,
            "data": {
                "show_male": {
                    "type": "boolean",
                    "__example__": True
                }
            },
            "layout": {
                "type": "SingleColumnLayout",
                "children": [
                    {
                        "type": "CheckboxGroup",
                        "name": "male_services",
                        "label": "Male Services",
                        "visible": "${data.show_male}",
                        "data-source": [
                            {"id": "m1", "title": "Haircut"}
                        ]
                    },
                    {
                        "type": "Footer",
                        "label": "Confirm",
                        "on-click-action": {
                            "name": "complete",
                            "payload": {
                                "male_services": "${form.male_services}"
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
files = {"file": ("flow.json", json.dumps(test_flow), "application/json")}
data = {"name": "flow.json", "asset_type": "FLOW_JSON"}
res = requests.post(url, headers=headers, data=data, files=files)
print("Navigate payload boolean test:", res.status_code, res.text)
