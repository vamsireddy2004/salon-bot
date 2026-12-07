import requests
import json

token = "EAAeZAQeKReesBSxNb0nsetZCbEbxJZCQOs2VDZCP2igETKVosaDJWO7ib089NrsDecdBXFInmClATt27sNISwKYsJpAxQ15DVXZASuWM31X3K3ghBLFuqTL3jqMsplUU8uwk09LGQwZBlZADaRmS9VRZBLfK8Swbc3kZAyWmArMJKZBDRlZCSD6WOiZCsHl9MnGejFuZBO3MCGdbHihf8PJc1R3pX6diZABCX3hjIj8Qy3kNFLz7pBzFfwIrEZBQRe9eeeSfYFcimBhVRKh9O35rp7WKojs43hVvwZDZD"
flow_id = "3262706093919236"

test_flow = {
    "version": "7.3",
    "screens": [
        {
            "id": "SLOT_SCREEN",
            "title": "Select Slot",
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
                        {"id": "10:00", "title": "10:00 AM"}
                    ]
                }
            },
            "layout": {
                "type": "SingleColumnLayout",
                "children": [
                    {
                        "type": "Dropdown",
                        "name": "slot",
                        "label": "Available Slot",
                        "required": True,
                        "data-source": "${data.available_slots}"
                    },
                    {
                        "type": "Footer",
                        "label": "Confirm",
                        "on-click-action": {
                            "name": "complete",
                            "payload": {
                                "slot": "${form.slot}"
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
print("Dynamic slot dropdown test:", res.status_code, res.text)
