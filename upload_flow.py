import requests
import json
import os

token = "EAAeZAQeKReesBSxNb0nsetZCbEbxJZCQOs2VDZCP2igETKVosaDJWO7ib089NrsDecdBXFInmClATt27sNISwKYsJpAxQ15DVXZASuWM31X3K3ghBLFuqTL3jqMsplUU8uwk09LGQwZBlZADaRmS9VRZBLfK8Swbc3kZAyWmArMJKZBDRlZCSD6WOiZCsHl9MnGejFuZBO3MCGdbHihf8PJc1R3pX6diZABCX3hjIj8Qy3kNFLz7pBzFfwIrEZBQRe9eeeSfYFcimBhVRKh9O35rp7WKojs43hVvwZDZD"
flow_id = "3262706093919236"

url = f"https://graph.facebook.com/v21.0/{flow_id}/assets"

headers = {
    "Authorization": f"Bearer {token}"
}

with open("toni_and_guy_flow.json", "rb") as f:
    files = {
        "file": ("flow.json", f, "application/json")
    }
    data = {
        "name": "flow.json",
        "asset_type": "FLOW_JSON"
    }
    response = requests.post(url, headers=headers, data=data, files=files)
    print("Upload asset response:", response.status_code, response.text)

# Now check flow status
status_url = f"https://graph.facebook.com/v21.0/{flow_id}"
res = requests.get(status_url, headers=headers, params={"fields": "id,name,status,validation_errors"})
print("Flow details:", res.json())
