import requests
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.hazmat.primitives import serialization

token = 'EAAeZAQeKReesBSxNb0nsetZCbEbxJZCQOs2VDZCP2igETKVosaDJWO7ib089NrsDecdBXFInmClATt27sNISwKYsJpAxQ15DVXZASuWM31X3K3ghBLFuqTL3jqMsplUU8uwk09LGQwZBlZADaRmS9VRZBLfK8Swbc3kZAyWmArMJKZBDRlZCSD6WOiZCsHl9MnGejFuZBO3MCGdbHihf8PJc1R3pX6diZABCX3hjIj8Qy3kNFLz7pBzFfwIrEZBQRe9eeeSfYFcimBhVRKh9O35rp7WKojs43hVvwZDZD'
phone_number_id = '1440257122504326'

private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)

priv_pem = private_key.private_bytes(
    encoding=serialization.Encoding.PEM,
    format=serialization.PrivateFormat.PKCS8,
    encryption_algorithm=serialization.NoEncryption()
)
with open("flow_private_key.pem", "wb") as f:
    f.write(priv_pem)

pub_pem = private_key.public_key().public_bytes(
    encoding=serialization.Encoding.PEM,
    format=serialization.PublicFormat.SubjectPublicKeyInfo
).decode('utf-8')

url = f"https://graph.facebook.com/v21.0/{phone_number_id}/whatsapp_business_encryption"
headers = {"Authorization": f"Bearer {token}"}
data = {"business_public_key": pub_pem}

res = requests.post(url, headers=headers, data=data)
print("Upload encryption key status:", res.status_code, res.text)

get_res = requests.get(url, headers=headers)
print("Get encryption key status:", get_res.status_code, get_res.text)
