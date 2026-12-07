import io, sys, requests

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

url = "http://localhost:8000/test-flow"
payload = {
    "customer_name": "Conflict Test User",
    "member_count": "2",
    "day_option": "custom",
    "custom_date": "2026-11-06",
    "preferred_time": "10:00",  # Busy slot!
    "services_male": ["m1", "m2"]
}

res = requests.post(url, json=payload)
print("Conflict Test Result:")
print(res.json().get("confirmation"))
