import requests
import json

token = "EAAeZAQeKReesBSxNb0nsetZCbEbxJZCQOs2VDZCP2igETKVosaDJWO7ib089NrsDecdBXFInmClATt27sNISwKYsJpAxQ15DVXZASuWM31X3K3ghBLFuqTL3jqMsplUU8uwk09LGQwZBlZADaRmS9VRZBLfK8Swbc3kZAyWmArMJKZBDRlZCSD6WOiZCsHl9MnGejFuZBO3MCGdbHihf8PJc1R3pX6diZABCX3hjIj8Qy3kNFLz7pBzFfwIrEZBQRe9eeeSfYFcimBhVRKh9O35rp7WKojs43hVvwZDZD"
flow_id = "3262706093919236"

# Let's test a flow JSON with CheckboxGroup and see if it validates
test_flow = {
    "version": "7.3",
    "screens": [
        {
            "id": "SERVICE_SCREEN",
            "title": "Select Services",
            "terminal": True,
            "success": True,
            "data": {},
            "layout": {
                "type": "SingleColumnLayout",
                "children": [
                    {
                        "type": "TextHeading",
                        "text": "✂️ Toni&Guy Essensuals"
                    },
                    {
                        "type": "CheckboxGroup",
                        "name": "services",
                        "label": "Select Services (Multiple)",
                        "required": True,
                        "data-source": [
                            {"id": "m1", "title": "Men's Haircut & Styling (₹350)"},
                            {"id": "m2", "title": "Beard Shape-Up (₹250)"}
                        ]
                    },
                    {
                        "type": "Footer",
                        "label": "Confirm",
                        "on-click-action": {
                            "name": "complete",
                            "payload": {
                                "services": "${form.services}"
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

files = {
    "file": ("flow.json", json.dumps(test_flow), "application/json")
}
data = {
    "name": "flow.json",
    "asset_type": "FLOW_JSON"
}
res = requests.post(url, headers=headers, data=data, files=files)
print("CheckboxGroup test:", res.status_code, res.text)
