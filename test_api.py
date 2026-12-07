"""
Test FastAPI endpoints: /health, /test-chat, and /webhook
"""

from fastapi.testclient import TestClient
from main import app

client = TestClient(app)

def test_health():
    res = client.get("/health")
    assert res.status_code == 200
    assert "status" in res.json()

def test_test_chat_endpoint():
    res = client.post("/test-chat", json={"phone": "whatsapp:+919876543210", "message": "Hi"})
    assert res.status_code == 200
    assert "LUXE SALON" in res.json()["reply"]

def test_twilio_webhook_endpoint():
    # Twilio sends form data
    res = client.post(
        "/webhook",
        data={"From": "whatsapp:+919123456789", "Body": "Hi"}
    )
    assert res.status_code == 200
    assert "application/xml" in res.headers["content-type"]
    assert "<Response><Message>" in res.text
    print("API tests passed successfully!")

if __name__ == "__main__":
    test_health()
    test_test_chat_endpoint()
    test_twilio_webhook_endpoint()
