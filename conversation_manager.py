import logging
import re
from datetime import datetime, date, timedelta
from typing import Dict, Any, Optional, List
import pytz
from dateutil import parser as date_parser

from services import (
    SALON_NAME,
    SALON_TAGLINE,
    SALON_LOCATION,
    SALON_SERVICES,
    get_gender_menu_text,
    get_services_menu_text_for_gender,
    parse_service_selection_for_gender,
    Service
)
from calendar_service import calendar_service
from config import TIMEZONE

logger = logging.getLogger(__name__)

# State constants
STATE_IDLE = "IDLE"
STATE_WAITING_FOR_GENDER = "WAITING_FOR_GENDER"
STATE_WAITING_FOR_SERVICES = "WAITING_FOR_SERVICES"
STATE_WAITING_FOR_DATE = "WAITING_FOR_DATE"
STATE_WAITING_FOR_SLOT = "WAITING_FOR_SLOT"
STATE_WAITING_FOR_NAME = "WAITING_FOR_NAME"

class SessionState:
    def __init__(self):
        self.state: str = STATE_IDLE
        self.selected_gender: Optional[str] = None
        self.selected_services: List[Service] = []
        self.selected_date: Optional[date] = None
        self.available_slots: List[datetime] = []
        self.selected_slot: Optional[datetime] = None
        self.last_active: datetime = datetime.now()

    def reset(self):
        self.state = STATE_IDLE
        self.selected_gender = None
        self.selected_services = []
        self.selected_date = None
        self.available_slots = []
        self.selected_slot = None
        self.last_active = datetime.now()

class ConversationManager:
    def __init__(self):
        self.sessions: Dict[str, SessionState] = {}
        self.tz = pytz.timezone(TIMEZONE)

    def get_session(self, phone: str) -> SessionState:
        if phone not in self.sessions:
            self.sessions[phone] = SessionState()
        session = self.sessions[phone]
        session.last_active = datetime.now()
        return session

    def parse_user_date(self, text: str) -> Optional[date]:
        cleaned = text.strip().lower()
        today = datetime.now(self.tz).date()

        if cleaned in ["1", "today", "tod"]:
            return today
        elif cleaned in ["2", "tomorrow", "tom", "tmrw"]:
            return today + timedelta(days=1)
        elif cleaned in ["3", "day after tomorrow", "day after"]:
            return today + timedelta(days=2)

        try:
            parsed = date_parser.parse(cleaned, fuzzy=True)
            candidate = parsed.date()
            if candidate < today:
                candidate = candidate.replace(year=today.year + 1)
            return candidate
        except Exception:
            return None

    def process_message(self, user_phone: str, message_body: str) -> Dict[str, Any]:
        raw_msg = message_body.strip()
        msg = raw_msg.lower()
        session = self.get_session(user_phone)

        # Global commands
        if msg in ["cancel", "reset", "stop", "restart", "start over"]:
            session.reset()
            return {
                "reply": (
                    f"🔄 *Booking cancelled / reset.*\n\n"
                    f"Send *Hi* anytime to start a new booking with *{SALON_NAME}*! ✨"
                )
            }

        if msg in ["menu", "gender", "categories"]:
            session.reset()
            session.state = STATE_WAITING_FOR_GENDER
            return {"reply": get_gender_menu_text()}

        # State 1: IDLE or Initial Greeting
        if session.state == STATE_IDLE:
            session.state = STATE_WAITING_FOR_GENDER
            return {"reply": get_gender_menu_text()}

        # State 2: WAITING_FOR_GENDER
        if session.state == STATE_WAITING_FOR_GENDER:
            if msg in ["hi", "hello", "hey"]:
                return {"reply": get_gender_menu_text()}

            # Parse Gender
            if msg in ["1", "male", "men", "boy", "man", "gents"]:
                session.selected_gender = "Male"
            elif msg in ["2", "female", "women", "girl", "woman", "ladies"]:
                session.selected_gender = "Female"
            elif msg in ["3", "kid", "kids", "child", "children"]:
                session.selected_gender = "Kids"
            else:
                return {
                    "reply": (
                        "⚠️ *Please select who the appointment is for:*\n\n"
                        f"{get_gender_menu_text()}"
                    )
                }

            session.state = STATE_WAITING_FOR_SERVICES
            return {"reply": get_services_menu_text_for_gender(session.selected_gender)}

        # State 3: WAITING_FOR_SERVICES
        if session.state == STATE_WAITING_FOR_SERVICES:
            if msg in ["hi", "hello"]:
                return {"reply": get_services_menu_text_for_gender(session.selected_gender)}

            services = parse_service_selection_for_gender(raw_msg, session.selected_gender)
            if not services:
                return {
                    "reply": (
                        "⚠️ *Please reply with a valid service number:*\n\n"
                        f"{get_services_menu_text_for_gender(session.selected_gender)}"
                    )
                }

            session.selected_services = services
            session.state = STATE_WAITING_FOR_DATE

            total_price = sum(s.price_num for s in services)
            total_duration = sum(s.duration_minutes for s in services)
            services_str = ", ".join([s.name for s in services])

            today = datetime.now(self.tz).date()
            tom = today + timedelta(days=1)
            day_after = today + timedelta(days=2)

            lines = [
                f"✅ *Selected ({session.selected_gender}):* {services_str}",
                f"⏱ *Duration:* {total_duration} mins | 💵 *Price:* ₹{total_price:.0f}\n",
                "📅 *SELECT YOUR VISIT DATE:*",
                f"*1.* Today ({today.strftime('%a, %d %b')})",
                f"*2.* Tomorrow ({tom.strftime('%a, %d %b')})",
                f"*3.* {day_after.strftime('%A (%d %b)')}\n",
                "👉 *Reply with 1, 2, 3* or type a date like *YYYY-MM-DD*:"
            ]
            return {"reply": "\n".join(lines)}

        # State 4: WAITING_FOR_DATE
        if session.state == STATE_WAITING_FOR_DATE:
            target_date = self.parse_user_date(raw_msg)
            today = datetime.now(self.tz).date()

            if not target_date or target_date < today:
                lines = [
                    "⚠️ *Invalid or past date.* Please choose an option:",
                    f"*1.* Today",
                    f"*2.* Tomorrow",
                    "👉 Reply with *1* or *2*:"
                ]
                return {"reply": "\n".join(lines)}

            if target_date > today + timedelta(days=30):
                return {"reply": "⚠️ We accept bookings up to 30 days in advance. Please pick an earlier date."}

            session.selected_date = target_date
            total_duration = sum(s.duration_minutes for s in session.selected_services)

            # Query real Google Calendar
            available_slots = calendar_service.get_available_slots(target_date, total_duration)

            if not available_slots:
                return {
                    "reply": (
                        f"😔 *No open slots on {target_date.strftime('%A, %b %d')}*.\n"
                        f"We are fully booked. Please reply with another date (e.g. *Tomorrow*) or *cancel*."
                    )
                }

            session.available_slots = available_slots
            session.state = STATE_WAITING_FOR_SLOT

            formatted_date = target_date.strftime("%A, %d %B %Y")
            lines = [f"🗓 *Available Slots for {formatted_date}:*\n"]

            for idx, slot in enumerate(available_slots[:10], start=1):
                lines.append(f"*{idx}.* 🕒 {slot.strftime('%I:%M %p')}")

            lines.append("\n👉 *Reply with the slot number* (e.g. *1* or *2*):")
            return {"reply": "\n".join(lines)}

        # State 5: WAITING_FOR_SLOT
        if session.state == STATE_WAITING_FOR_SLOT:
            chosen_slot: Optional[datetime] = None

            if raw_msg.isdigit():
                idx = int(raw_msg)
                if 1 <= idx <= len(session.available_slots):
                    chosen_slot = session.available_slots[idx - 1]
            else:
                for idx, slot in enumerate(session.available_slots, start=1):
                    time_fmt = slot.strftime("%I:%M %p").lower()
                    if time_fmt in msg or f"{idx}." in msg or slot.strftime("%H:%M") in msg:
                        chosen_slot = slot
                        break

            if not chosen_slot:
                lines = ["⚠️ *Please reply with a valid slot number:*"]
                for idx, s in enumerate(session.available_slots[:10], start=1):
                    lines.append(f"*{idx}.* 🕒 {s.strftime('%I:%M %p')}")
                lines.append("\n👉 Reply with *1*, *2*, etc.")
                return {"reply": "\n".join(lines)}

            session.selected_slot = chosen_slot
            session.state = STATE_WAITING_FOR_NAME

            time_str = chosen_slot.strftime("%I:%M %p")
            date_str = chosen_slot.strftime("%A, %d %b %Y")

            return {
                "reply": (
                    f"Selected: 🕒 *{time_str}* on *{date_str}*\n\n"
                    f"👤 *Please reply with your Full Name* to confirm your appointment at "
                    f"*{SALON_NAME}*."
                )
            }

        # State 6: WAITING_FOR_NAME
        if session.state == STATE_WAITING_FOR_NAME:
            customer_name = raw_msg.strip()
            if len(customer_name) < 2:
                return {"reply": "⚠️ Please enter a valid name (at least 2 characters)."}

            services = session.selected_services
            slot = session.selected_slot
            total_duration = sum(s.duration_minutes for s in services)
            total_price = sum(s.price_num for s in services)
            service_names = [s.name for s in services]
            end_slot = slot + timedelta(minutes=total_duration)

            # Insert into real Google Calendar
            event = calendar_service.book_appointment(
                customer_name=customer_name,
                customer_phone=user_phone,
                service_names=service_names,
                start_time=slot,
                duration_minutes=total_duration
            )

            booked_gender = session.selected_gender or "General"
            session.reset()

            services_bullet = "\n".join([f"   • {s}" for s in service_names])
            date_str = slot.strftime("%A, %d %B %Y")
            time_range = f"{slot.strftime('%I:%M %p')} - {end_slot.strftime('%I:%M %p')}"

            return {
                "reply": (
                    f"🎉 *APPOINTMENT CONFIRMED!* 🎉\n\n"
                    f"✂️ *{SALON_NAME}*\n"
                    f"_{SALON_TAGLINE}_\n"
                    f"📍 *Location:* {SALON_LOCATION}\n\n"
                    f"👤 *Customer:* {customer_name}\n"
                    f"🚻 *Category:* {booked_gender}\n"
                    f"✂️ *Services:*\n{services_bullet}\n"
                    f"📅 *Date:* {date_str}\n"
                    f"⏰ *Time:* {time_range}\n"
                    f"💰 *Total Amount:* ₹{total_price:.0f}\n\n"
                    f"Google Calendar event has been scheduled. 🗓️\n"
                    f"We look forward to styling you!\n\n"
                    f"_(Send *Hi* anytime to book another appointment)_"
                )
            }

        session.reset()
        return {"reply": get_gender_menu_text()}

# Singleton instance
conversation_manager = ConversationManager()
