"""
30-Minute Appointment Reminder Service.
Scans Google Calendar for upcoming appointments starting in ~30 minutes,
sends a WhatsApp reminder to the customer, and tags the calendar event so
reminders are never sent twice.
"""

import os
import re
import logging
import requests
from datetime import datetime
from typing import Dict, Any, List
import pytz

from config import TIMEZONE
from calendar_service import calendar_service
from meta_service import send_meta_text, _get_creds
from services import SALON_NAME, SALON_LOCATION

logger = logging.getLogger("saloon_bot.reminder_service")


def _extract_field(description: str, field_name: str, default: str = "") -> str:
    match = re.search(rf"^{re.escape(field_name)}:\s*(.+)$", description, re.MULTILINE | re.IGNORECASE)
    return match.group(1).strip() if match else default


def _send_reminder_template(to_phone: str, customer_name: str, stylist_name: str, time_str: str) -> bool:
    """
    Optional fallback for appointments booked >24 hours in advance:
    uses an approved WhatsApp UTILITY template if REMINDER_TEMPLATE_NAME is configured.
    """
    template_name = os.getenv("REMINDER_TEMPLATE_NAME", "").strip()
    if not template_name:
        return False

    phone_number_id, access_token, _, _, _ = _get_creds()
    cleaned_phone = "".join(filter(str.isdigit, to_phone))
    url = f"https://graph.facebook.com/v21.0/{phone_number_id}/messages"
    headers = {
        "Authorization": f"Bearer {access_token}",
        "Content-Type": "application/json"
    }
    payload = {
        "messaging_product": "whatsapp",
        "to": cleaned_phone,
        "type": "template",
        "template": {
            "name": template_name,
            "language": {"code": os.getenv("REMINDER_TEMPLATE_LANG", "en")},
            "components": [
                {
                    "type": "body",
                    "parameters": [
                        {"type": "text", "text": customer_name},
                        {"type": "text", "text": stylist_name},
                        {"type": "text", "text": time_str},
                    ],
                }
            ],
        },
    }
    try:
        res = requests.post(url, headers=headers, json=payload, timeout=10)
        logger.info(f"Send reminder template '{template_name}' to {cleaned_phone}: {res.status_code} - {res.text}")
        return res.status_code in [200, 201]
    except Exception as e:
        logger.error(f"Error sending reminder template to {cleaned_phone}: {e}")
        return False


def process_upcoming_reminders(min_minutes_ahead: int = 15, max_minutes_ahead: int = 35) -> Dict[str, Any]:
    """
    Finds appointments starting in 15-35 minutes (targeting ~30 minutes before start),
    sends the WhatsApp reminder, and marks the event as reminded.
    """
    due_events = calendar_service.get_upcoming_events_for_reminders(
        min_minutes_ahead=min_minutes_ahead,
        max_minutes_ahead=max_minutes_ahead,
    )

    tz = pytz.timezone(TIMEZONE)
    now = datetime.now(tz)
    sent_list: List[Dict[str, str]] = []
    failed_list: List[Dict[str, str]] = []

    for ev in due_events:
        desc = ev.get("description", "")
        phone = _extract_field(desc, "Phone")
        if not phone:
            continue

        customer_name = _extract_field(desc, "Customer", "Valued Guest")
        stylist_raw = _extract_field(desc, "Stylist", "your stylist")
        stylist_name = re.sub(r"\s*\(.*?\)\s*$", "", stylist_raw).strip() or "your stylist"
        services_text = _extract_field(desc, "Services", "Salon Service")

        start_dt: datetime = ev["start"]
        mins_left = max(1, int(round((start_dt - now).total_seconds() / 60)))
        time_str = start_dt.strftime("%I:%M %p")

        reminder_msg = (
            f"⏰ *Appointment Reminder — {SALON_NAME}*\n\n"
            f"Hi *{customer_name}*,\n"
            f"Your appointment starts in *~{mins_left} minutes* at *{time_str}*!\n\n"
            f"💇 *Stylist:* {stylist_name}\n"
            f"✂️ *Services:* {services_text}\n"
            f"📍 *Location:* {SALON_LOCATION}\n\n"
            f"We look forward to seeing you soon!"
        )

        ok = send_meta_text(phone, reminder_msg)
        if not ok:
            ok = _send_reminder_template(phone, customer_name, stylist_name, time_str)

        if ok:
            calendar_service.mark_reminder_sent(ev["id"], desc)
            sent_list.append({"event_id": ev["id"], "phone": phone, "start": time_str})
        else:
            failed_list.append({"event_id": ev["id"], "phone": phone, "start": time_str})

    return {
        "checked_at": now.isoformat(),
        "due_count": len(due_events),
        "sent_count": len(sent_list),
        "failed_count": len(failed_list),
        "sent": sent_list,
        "failed": failed_list,
    }
