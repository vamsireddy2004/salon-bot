"""
Utility script to clear all salon / test events from the connected Google Calendar.
"""

import sys
import io
from datetime import datetime, timedelta
import pytz
from calendar_service import calendar_service
from config import GOOGLE_CALENDAR_ID, TIMEZONE

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

def clear_salon_events():
    if calendar_service.mock_mode or not calendar_service.service:
        calendar_service.mock_events.clear()
        print("✅ Cleared all mock events.")
        return

    tz = pytz.timezone(TIMEZONE)
    # Check from 7 days ago to 60 days ahead
    time_min = (datetime.now(tz) - timedelta(days=7)).isoformat()
    time_max = (datetime.now(tz) + timedelta(days=60)).isoformat()

    events_result = calendar_service.service.events().list(
        calendarId=GOOGLE_CALENDAR_ID,
        timeMin=time_min,
        timeMax=time_max,
        singleEvents=True,
        maxResults=250
    ).execute()

    items = events_result.get("items", [])
    deleted_count = 0

    for item in items:
        event_id = item.get("id")
        summary = item.get("summary", "Untitled")
        try:
            calendar_service.service.events().delete(
                calendarId=GOOGLE_CALENDAR_ID,
                eventId=event_id
            ).execute()
            deleted_count += 1
            print(f"🗑️ Deleted: {summary}")
        except Exception as e:
            print(f"⚠️ Could not delete {summary}: {e}")

    print(f"\n✨ Done! Cleared {deleted_count} event(s) from Google Calendar.")

if __name__ == "__main__":
    clear_salon_events()
