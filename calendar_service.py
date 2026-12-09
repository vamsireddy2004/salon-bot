import os
import json
import logging
from datetime import datetime, date, time, timedelta
from typing import List, Dict, Optional, Tuple
import pytz

from config import (
    GOOGLE_SERVICE_ACCOUNT_FILE,
    GOOGLE_CALENDAR_ID,
    TIMEZONE,
    OPENING_HOUR,
    CLOSING_HOUR,
    SLOT_INTERVAL_MINUTES,
    BASE_DIR
)

logger = logging.getLogger(__name__)

# Scopes needed for Google Calendar
SCOPES = ['https://www.googleapis.com/auth/calendar']

# Stylist Directory & Google Calendar Event Color IDs
# Google Calendar Event colorId reference:
# "9" = Blueberry (Blue), "10" = Basil (Green), "11" = Tomato (Red)
# "3" = Grape (Purple), "4" = Flamingo (Pink), "6" = Tangerine (Orange)
STYLISTS = {
    # Male & Kids Stylists
    "aarav": {
        "id": "aarav",
        "name": "Aarav Sharma",
        "role": "Senior Hair & Styling Director",
        "color_id": "9",       # Blue
        "color_name": "Blue",
        "exclusive_gender": None
    },
    "rohan": {
        "id": "rohan",
        "name": "Rohan Verma",
        "role": "Master Grooming & Treatment Expert",
        "color_id": "10",      # Green
        "color_name": "Green",
        "exclusive_gender": None
    },
    "simran": {
        "id": "simran",
        "name": "Simran Kaur",
        "role": "Creative Hair & Styling Specialist",
        "color_id": "11",      # Red
        "color_name": "Red",
        "exclusive_gender": None
    },
    # 3 Exclusive Women's Stylists (Only visible when Gender = Female)
    "ananya": {
        "id": "ananya",
        "name": "Ananya Kapoor",
        "role": "Senior Women's Hair & Keratin Director",
        "color_id": "3",       # Purple
        "color_name": "Purple",
        "exclusive_gender": "female"
    },
    "priya": {
        "id": "priya",
        "name": "Priya Malhotra",
        "role": "Bridal, Facial & Skin Transformation Expert",
        "color_id": "4",       # Pink
        "color_name": "Pink",
        "exclusive_gender": "female"
    },
    "neha": {
        "id": "neha",
        "name": "Neha Khanna",
        "role": "Creative Beauty, Spa & Styling Specialist",
        "color_id": "6",       # Orange
        "color_name": "Orange",
        "exclusive_gender": "female"
    }
}

class GoogleCalendarService:
    def __init__(self):
        self.tz = pytz.timezone(TIMEZONE)
        self.service = None
        self.mock_mode = False
        self.mock_events = [] # For demo mode testing without Google setup
        self._init_client()

    def _init_client(self):
        """Attempts to initialize the Google Calendar client."""
        sa_path = BASE_DIR / GOOGLE_SERVICE_ACCOUNT_FILE
        oauth_token_path = BASE_DIR / "token.json"
        credentials_path = BASE_DIR / "credentials.json"

        try:
            # 1. Cloud Env Var: Service Account JSON
            sa_json_env = os.getenv("GOOGLE_SERVICE_ACCOUNT_JSON", "").strip()
            if sa_json_env:
                from google.oauth2 import service_account
                from googleapiclient.discovery import build
                creds = service_account.Credentials.from_service_account_info(
                    json.loads(sa_json_env), scopes=SCOPES
                )
                self.service = build('calendar', 'v3', credentials=creds)
                logger.info("Connected to Google Calendar via GOOGLE_SERVICE_ACCOUNT_JSON env var")
                return

            # 2. Cloud Env Var: OAuth2 Token JSON
            token_json_env = os.getenv("GOOGLE_TOKEN_JSON", "").strip()
            if token_json_env:
                from google.oauth2.credentials import Credentials
                from googleapiclient.discovery import build
                creds = Credentials.from_authorized_user_info(json.loads(token_json_env), SCOPES)
                if not creds.valid and creds.expired and creds.refresh_token:
                    from google.auth.transport.requests import Request
                    creds.refresh(Request())
                self.service = build('calendar', 'v3', credentials=creds)
                logger.info("Connected to Google Calendar via GOOGLE_TOKEN_JSON env var")
                return

            if sa_path.exists():
                from google.oauth2 import service_account
                from googleapiclient.discovery import build
                creds = service_account.Credentials.from_service_account_file(
                    str(sa_path), scopes=SCOPES
                )
                self.service = build('calendar', 'v3', credentials=creds)
                logger.info(f"Connected to Google Calendar via Service Account ({sa_path.name})")
                return

            if credentials_path.exists():
                from google.oauth2.credentials import Credentials
                from google_auth_oauthlib.flow import InstalledAppFlow
                from googleapiclient.discovery import build

                creds = None
                if oauth_token_path.exists():
                    creds = Credentials.from_authorized_user_file(str(oauth_token_path), SCOPES)
                if not creds or not creds.valid:
                    if creds and creds.expired and creds.refresh_token:
                        from google.auth.transport.requests import Request
                        logger.info("Refreshing expired Google Calendar OAuth token...")
                        creds.refresh(Request())
                        with open(oauth_token_path, 'w', encoding='utf-8') as token_file:
                            token_file.write(creds.to_json())
                    else:
                        flow = InstalledAppFlow.from_client_secrets_file(str(credentials_path), SCOPES)
                        creds = flow.run_local_server(port=0)
                        with open(oauth_token_path, 'w', encoding='utf-8') as token_file:
                            token_file.write(creds.to_json())
                self.service = build('calendar', 'v3', credentials=creds)
                logger.info("Connected to Google Calendar via OAuth2 credentials")
                return

            # No credentials found - fallback to Mock mode
            self.mock_mode = True
            logger.warning(
                "Google Calendar credentials not found (looked for %s or %s). "
                "Running in MOCK / SIMULATION mode. Real slots and bookings will be simulated.",
                GOOGLE_SERVICE_ACCOUNT_FILE, credentials_path.name
            )
        except Exception as e:
            self.mock_mode = True
            logger.error(f"Error initializing Google Calendar client: {e}. Falling back to MOCK mode.")

    def parse_event_interval_and_stylists(self, item: Dict) -> Optional[Tuple[datetime, datetime, List[str]]]:
        """
        Parses a Google Calendar event (either timed `dateTime` or All-Day `date`)
        and returns `(start_dt, end_dt, matching_stylist_ids)`.
        Supports leave/holiday events such as 'Simran Leave', 'Aarav Off', or 'Salon Closed'.
        """
        if item.get("status") == "cancelled":
            return None

        start_obj = item.get("start", {})
        end_obj = item.get("end", {})

        if start_obj.get("dateTime") and end_obj.get("dateTime"):
            s = datetime.fromisoformat(start_obj["dateTime"].replace("Z", "+00:00")).astimezone(self.tz)
            e = datetime.fromisoformat(end_obj["dateTime"].replace("Z", "+00:00")).astimezone(self.tz)
        elif start_obj.get("date") and end_obj.get("date"):
            # All-day Google Calendar event (end.date is exclusive in Google Calendar API)
            s_date = date.fromisoformat(start_obj["date"])
            e_date = date.fromisoformat(end_obj["date"]) - timedelta(days=1)
            if e_date < s_date:
                e_date = s_date
            s = self.tz.localize(datetime.combine(s_date, time(0, 0, 0)))
            e = self.tz.localize(datetime.combine(e_date, time(23, 59, 59)))
        else:
            return None

        summary_text = (item.get("summary") or "").lower()
        desc_text = (item.get("description") or "").lower()
        event_color = str(item.get("colorId") or "")

        if any(k in summary_text or k in desc_text for k in ["salon closed", "all stylists", "holiday"]):
            return (s, e, list(STYLISTS.keys()))

        matched_ids: List[str] = []
        for sid, s_info in STYLISTS.items():
            s_name = s_info["name"].lower()
            s_first = s_name.split()[0]
            if (
                s_name in summary_text
                or s_name in desc_text
                or s_first in summary_text
                or f"stylist: {s_first}" in desc_text
                or event_color == s_info["color_id"]
            ):
                matched_ids.append(sid)

        return (s, e, matched_ids)

    def get_busy_intervals(self, target_date: date, stylist_id: Optional[str] = None) -> List[Tuple[datetime, datetime]]:
        """
        Fetch busy time intervals for the specified date.
        If stylist_id is provided, filters events on the single calendar for that specific stylist
        (matching stylist name, first name, stylist colorId, or salon-wide closure).
        """
        stylist_info = STYLISTS.get(stylist_id.lower()) if stylist_id else None

        if self.mock_mode or not self.service:
            busy = []
            for ev in self.mock_events:
                s, e = ev['start'], ev['end']
                if s.date() <= target_date <= e.date():
                    if stylist_info:
                        if ev.get("stylist_id") in (stylist_info["id"], "ALL"):
                            busy.append((s, e))
                    else:
                        busy.append((s, e))
            return busy

        try:
            day_start = self.tz.localize(datetime.combine(target_date, time(0, 0, 0)))
            day_end = self.tz.localize(datetime.combine(target_date, time(23, 59, 59)))

            events_result = self.service.events().list(
                calendarId=GOOGLE_CALENDAR_ID,
                timeMin=day_start.isoformat(),
                timeMax=day_end.isoformat(),
                singleEvents=True,
                orderBy='startTime'
            ).execute()

            items = events_result.get('items', [])
            parsed_busy = []

            for item in items:
                parsed = self.parse_event_interval_and_stylists(item)
                if not parsed:
                    continue
                s, e, matched_ids = parsed
                if stylist_info and stylist_info["id"] not in matched_ids:
                    continue
                parsed_busy.append((s, e))

            return parsed_busy
        except Exception as e:
            logger.error(f"Failed to fetch busy intervals from Google Calendar: {e}")
            return []

    def get_available_slots(
        self,
        target_date: date,
        duration_minutes: int,
        stylist_id: Optional[str] = None
    ) -> List[datetime]:
        """
        Calculates all available start times for a service with duration_minutes on target_date
        for the specified stylist.
        """
        now = datetime.now(self.tz)
        opening_dt = self.tz.localize(datetime.combine(target_date, time(OPENING_HOUR, 0, 0)))
        closing_dt = self.tz.localize(datetime.combine(target_date, time(CLOSING_HOUR, 0, 0)))

        busy_intervals = self.get_busy_intervals(target_date, stylist_id=stylist_id)
        duration_delta = timedelta(minutes=duration_minutes)
        step_delta = timedelta(minutes=SLOT_INTERVAL_MINUTES)

        available_slots: List[datetime] = []
        current_slot = opening_dt

        while current_slot + duration_delta <= closing_dt:
            slot_end = current_slot + duration_delta

            # If target date is today, slot must be at least 15 minutes in the future
            if target_date == now.date() and current_slot <= now + timedelta(minutes=15):
                current_slot += step_delta
                continue

            # Check overlap with any busy intervals for this stylist
            is_busy = False
            for busy_start, busy_end in busy_intervals:
                if current_slot < busy_end and slot_end > busy_start:
                    is_busy = True
                    break

            if not is_busy:
                available_slots.append(current_slot)

            current_slot += step_delta

        return available_slots

    def book_appointment(
        self,
        customer_name: str,
        customer_phone: str,
        service_names: List[str],
        start_time: datetime,
        duration_minutes: int,
        stylist_id: Optional[str] = None
    ) -> Dict:
        """
        Creates an appointment in Google Calendar (or mock store).
        Uses colorId to visually distinguish the 3 stylists on a single calendar!
        """
        end_time = start_time + timedelta(minutes=duration_minutes)
        services_summary = ", ".join(service_names)

        stylist_info = STYLISTS.get(stylist_id.lower()) if stylist_id else None
        stylist_name = stylist_info["name"] if stylist_info else "Any Available Stylist"
        color_id = stylist_info["color_id"] if stylist_info else "9"
        color_name = stylist_info["color_name"] if stylist_info else "Blue"

        summary = f"✂️ [{stylist_name}] {customer_name} - {services_summary}"
        description = (
            f"Toni&Guy Essensuals Rajahmundry\n"
            f"Location: Prakash Nagar, Rajahmundry\n"
            f"Customer: {customer_name}\n"
            f"Phone: {customer_phone}\n"
            f"Stylist: {stylist_name} ({color_name} Calendar Color)\n"
            f"Services: {services_summary}\n"
            f"Duration: {duration_minutes} mins\n"
            f"Booked via WhatsApp Flow"
        )

        if self.mock_mode or not self.service:
            event = {
                "id": f"mock-{len(self.mock_events) + 1}",
                "summary": summary,
                "description": description,
                "start": start_time,
                "end": end_time,
                "stylist_id": stylist_info["id"] if stylist_info else None,
                "colorId": color_id,
                "htmlLink": "https://calendar.google.com/calendar (Mock Mode)",
                "mock": True
            }
            self.mock_events.append(event)
            logger.info(f"Booked mock appointment: {summary} from {start_time} to {end_time}")
            return event

        event_body = {
            'summary': summary,
            'description': description,
            'colorId': color_id,
            'start': {
                'dateTime': start_time.isoformat(),
                'timeZone': TIMEZONE,
            },
            'end': {
                'dateTime': end_time.isoformat(),
                'timeZone': TIMEZONE,
            },
            'reminders': {
                'useDefault': False,
                'overrides': [
                    {'method': 'popup', 'minutes': 30},
                    {'method': 'email', 'minutes': 60},
                ],
            },
        }

        created_event = self.service.events().insert(
            calendarId=GOOGLE_CALENDAR_ID,
            body=event_body
        ).execute()

        logger.info(f"Created Google Calendar event ID: {created_event.get('id')} (Stylist: {stylist_name}, colorId: {color_id})")
        return created_event

    def get_upcoming_events_for_reminders(
        self,
        min_minutes_ahead: int = 15,
        max_minutes_ahead: int = 35,
        reminder_tag: str = "[REMINDER_30M_SENT]"
    ) -> List[Dict]:
        """
        Returns upcoming salon appointments starting between `min_minutes_ahead`
        and `max_minutes_ahead` from now that have not yet been tagged with `reminder_tag`.
        """
        now = datetime.now(self.tz)
        window_start = now + timedelta(minutes=min_minutes_ahead)
        window_end = now + timedelta(minutes=max_minutes_ahead)
        due_events: List[Dict] = []

        if self.mock_mode or not self.service:
            for ev in self.mock_events:
                desc = ev.get("description") or ""
                if reminder_tag in desc:
                    continue
                start_dt = ev.get("start")
                if start_dt and window_start <= start_dt <= window_end:
                    due_events.append({
                        "id": ev["id"],
                        "summary": ev.get("summary", ""),
                        "description": desc,
                        "start": start_dt,
                        "mock": True,
                    })
            return due_events

        try:
            events_result = self.service.events().list(
                calendarId=GOOGLE_CALENDAR_ID,
                timeMin=window_start.isoformat(),
                timeMax=window_end.isoformat(),
                singleEvents=True,
                orderBy="startTime"
            ).execute()

            for item in events_result.get("items", []):
                if item.get("status") == "cancelled":
                    continue
                desc = item.get("description") or ""
                if reminder_tag in desc or "Phone:" not in desc:
                    continue
                start_raw = item.get("start", {}).get("dateTime")
                if not start_raw:
                    continue
                start_dt = datetime.fromisoformat(start_raw.replace("Z", "+00:00")).astimezone(self.tz)
                if window_start <= start_dt <= window_end:
                    due_events.append({
                        "id": item["id"],
                        "summary": item.get("summary", ""),
                        "description": desc,
                        "start": start_dt,
                        "mock": False,
                    })
            return due_events
        except Exception as e:
            logger.error(f"Failed to query upcoming reminder events: {e}")
            return []

    def mark_reminder_sent(
        self,
        event_id: str,
        existing_description: str,
        reminder_tag: str = "[REMINDER_30M_SENT]"
    ) -> bool:
        """Marks an event's description so duplicate reminders are never sent."""
        if reminder_tag in existing_description:
            return True
        new_description = f"{existing_description.rstrip()}\n{reminder_tag}"

        if self.mock_mode or not self.service:
            for ev in self.mock_events:
                if ev.get("id") == event_id:
                    ev["description"] = new_description
                    return True
            return False

        try:
            self.service.events().patch(
                calendarId=GOOGLE_CALENDAR_ID,
                eventId=event_id,
                body={"description": new_description}
            ).execute()
            return True
        except Exception as e:
            logger.error(f"Failed to mark reminder sent on event {event_id}: {e}")
            return False

    def get_upcoming_appointments_by_phone(self, customer_phone: str, limit: int = 5) -> List[Dict]:
        """
        Finds upcoming appointments for a customer by matching the last 10 digits
        of their phone number in the Google Calendar event description.
        """
        digits = "".join(filter(str.isdigit, customer_phone))
        phone_tail = digits[-10:] if len(digits) >= 10 else digits
        if not phone_tail:
            return []

        now = datetime.now(self.tz)
        results: List[Dict] = []

        if self.mock_mode or not self.service:
            for ev in sorted(self.mock_events, key=lambda x: x["start"]):
                desc = ev.get("description") or ""
                ev_digits = "".join(filter(str.isdigit, desc))
                if phone_tail in ev_digits and ev["start"] >= now - timedelta(minutes=15):
                    results.append({
                        "id": ev["id"],
                        "summary": ev.get("summary", ""),
                        "description": desc,
                        "start": ev["start"],
                        "end": ev["end"],
                        "stylist_id": ev.get("stylist_id") or "aarav",
                    })
                    if len(results) >= limit:
                        break
            return results

        try:
            events_result = self.service.events().list(
                calendarId=GOOGLE_CALENDAR_ID,
                timeMin=(now - timedelta(minutes=15)).isoformat(),
                maxResults=50,
                singleEvents=True,
                orderBy="startTime"
            ).execute()

            for item in events_result.get("items", []):
                if item.get("status") == "cancelled":
                    continue
                desc = item.get("description") or ""
                desc_digits = "".join(filter(str.isdigit, desc))
                if phone_tail not in desc_digits:
                    continue

                s_raw = item.get("start", {}).get("dateTime")
                e_raw = item.get("end", {}).get("dateTime")
                if not s_raw or not e_raw:
                    continue

                s_dt = datetime.fromisoformat(s_raw.replace("Z", "+00:00")).astimezone(self.tz)
                e_dt = datetime.fromisoformat(e_raw.replace("Z", "+00:00")).astimezone(self.tz)

                # Detect stylist_id from summary/colorId
                summary_lower = (item.get("summary") or "").lower()
                color_id = str(item.get("colorId") or "")
                matched_stylist = "aarav"
                for sid, sinfo in STYLISTS.items():
                    if sinfo["name"].lower() in summary_lower or color_id == sinfo["color_id"]:
                        matched_stylist = sid
                        break

                results.append({
                    "id": item["id"],
                    "summary": item.get("summary", ""),
                    "description": desc,
                    "start": s_dt,
                    "end": e_dt,
                    "stylist_id": matched_stylist,
                })
                if len(results) >= limit:
                    break
            return results
        except Exception as e:
            logger.error(f"Failed to fetch upcoming appointments for {customer_phone}: {e}")
            return []

    def reschedule_appointment(
        self,
        event_id: str,
        new_start_time: datetime,
        duration_minutes: int,
        stylist_id: Optional[str] = None
    ) -> Optional[Dict]:
        """Moves an existing appointment to a new start/end time and clears old reminder tags."""
        new_end_time = new_start_time + timedelta(minutes=duration_minutes)

        if self.mock_mode or not self.service:
            for ev in self.mock_events:
                if ev.get("id") == event_id:
                    ev["start"] = new_start_time
                    ev["end"] = new_end_time
                    ev["description"] = (ev.get("description") or "").replace("\n[REMINDER_30M_SENT]", "")
                    if stylist_id and stylist_id in STYLISTS:
                        ev["stylist_id"] = stylist_id
                        ev["colorId"] = STYLISTS[stylist_id]["color_id"]
                    return ev
            return None

        try:
            existing = self.service.events().get(calendarId=GOOGLE_CALENDAR_ID, eventId=event_id).execute()
            desc = (existing.get("description") or "").replace("\n[REMINDER_30M_SENT]", "")
            patch_body: Dict = {
                "description": desc,
                "start": {"dateTime": new_start_time.isoformat(), "timeZone": TIMEZONE},
                "end": {"dateTime": new_end_time.isoformat(), "timeZone": TIMEZONE},
            }
            if stylist_id and stylist_id in STYLISTS:
                patch_body["colorId"] = STYLISTS[stylist_id]["color_id"]

            updated = self.service.events().patch(
                calendarId=GOOGLE_CALENDAR_ID,
                eventId=event_id,
                body=patch_body
            ).execute()
            logger.info(f"Rescheduled Google Calendar event {event_id} to {new_start_time}")
            return updated
        except Exception as e:
            logger.error(f"Failed to reschedule event {event_id}: {e}")
            return None

    def cancel_appointment(self, event_id: str) -> bool:
        """Deletes an appointment from Google Calendar, freeing the slot."""
        if self.mock_mode or not self.service:
            before = len(self.mock_events)
            self.mock_events = [ev for ev in self.mock_events if ev.get("id") != event_id]
            return len(self.mock_events) < before

        try:
            self.service.events().delete(calendarId=GOOGLE_CALENDAR_ID, eventId=event_id).execute()
            logger.info(f"Cancelled Google Calendar event {event_id}")
            return True
        except Exception as e:
            logger.error(f"Failed to cancel event {event_id}: {e}")
            return False

# Singleton instance
calendar_service = GoogleCalendarService()
