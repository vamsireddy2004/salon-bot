import requests
import json

token = "EAAeZAQeKReesBSxNb0nsetZCbEbxJZCQOs2VDZCP2igETKVosaDJWO7ib089NrsDecdBXFInmClATt27sNISwKYsJpAxQ15DVXZASuWM31X3K3ghBLFuqTL3jqMsplUU8uwk09LGQwZBlZADaRmS9VRZBLfK8Swbc3kZAyWmArMJKZBDRlZCSD6WOiZCsHl9MnGejFuZBO3MCGdbHihf8PJc1R3pX6diZABCX3hjIj8Qy3kNFLz7pBzFfwIrEZBQRe9eeeSfYFcimBhVRKh9O35rp7WKojs43hVvwZDZD"
flow_id = "3262706093919236"

test_flow = {
    "version": "7.3",
    "screens": [
        {
            "id": "DATE_SCREEN",
            "title": "Select Date",
            "terminal": True,
            "success": True,
            "data": {},
            "layout": {
                "type": "SingleColumnLayout",
                "children": [
                    {
                        "type": "DatePicker",
                        "name": "visit_date",
                        "label": "Pick an Appointment Date",
                        "min-date": "2026-11-06",
                        "max-date": "2026-11-30",
                        "required": True
                    },
                    {
                        "type": "Footer",
                        "label": "Submit",
                        "on-click-action": {
                            "name": "complete",
                            "payload": {
                                "visit_date": "${form.visit_date}"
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
print("DatePicker min/max test:", res.status_code, res.text)
