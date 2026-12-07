"""
Interactive script to authenticate with Google Calendar via OAuth 2.0 Desktop credentials.
"""

import sys
import io

# Ensure UTF-8 output on Windows consoles
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

from pathlib import Path
from google_auth_oauthlib.flow import InstalledAppFlow
from google.oauth2.credentials import Credentials
from google.auth.transport.requests import Request
from googleapiclient.discovery import build

SCOPES = ['https://www.googleapis.com/auth/calendar']
BASE_DIR = Path(__file__).resolve().parent
CREDENTIALS_FILE = BASE_DIR / "credentials.json"
TOKEN_FILE = BASE_DIR / "token.json"

def authenticate_google_calendar():
    if not CREDENTIALS_FILE.exists():
        print(f"❌ Error: credentials.json not found in {BASE_DIR}")
        return

    creds = None
    if TOKEN_FILE.exists():
        creds = Credentials.from_authorized_user_file(str(TOKEN_FILE), SCOPES)

    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            print("Refreshing expired token...")
            creds.refresh(Request())
        else:
            print("Starting Google Calendar authorization flow...")
            flow = InstalledAppFlow.from_client_secrets_file(
                str(CREDENTIALS_FILE),
                scopes=SCOPES
            )
            creds = flow.run_local_server(port=8080, prompt="consent")

        with open(TOKEN_FILE, 'w', encoding='utf-8') as token:
            token.write(creds.to_json())
        print("✅ token.json successfully created!")

    service = build('calendar', 'v3', credentials=creds)
    events_result = service.events().list(calendarId='primary', maxResults=3).execute()
    print("🎉 Successfully connected to your Google Calendar!")
    print(f"Calendar events found: {len(events_result.get('items', []))}")

if __name__ == "__main__":
    authenticate_google_calendar()
