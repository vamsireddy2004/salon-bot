"""
Meta WhatsApp Cloud API integration service.
Handles sending:
- 1 Single Flow with 3 Screens (META_FLOW_ID = 1677624554068046):
  Screen 1 (CUSTOMER_DETAILS_SCREEN): Name, Gender (Male / Female / Kids), Date
  Screen 2 (SERVICES_AND_STYLIST_SCREEN):
    - Services filtered by Gender
    - Stylists filtered by Gender (including 3 Exclusive Women Stylists ONLY visible when Gender = Female)
  Screen 3 (TIME_SLOT_SCREEN):
    - Live Available Time Slots from Google Calendar for the selected Stylist -> Confirm!
- Fallback Reschedule Date Flow & Slot Flow (if a selected custom date is 100% full)
"""

import os
import logging
import requests
from datetime import datetime, date, time, timedelta
import pytz
from typing import List, Dict, Any
from dotenv import load_dotenv

from config import TIMEZONE, OPENING_HOUR, CLOSING_HOUR, SLOT_INTERVAL_MINUTES
from calendar_service import calendar_service, STYLISTS

load_dotenv()

logger = logging.getLogger("saloon_bot.meta_service")

MALE_KIDS_STYLISTS = ["aarav", "rohan", "simran"]
FEMALE_EXCLUSIVE_STYLISTS = ["ananya", "priya", "neha"]
ALL_STYLIST_IDS = MALE_KIDS_STYLISTS + FEMALE_EXCLUSIVE_STYLISTS


def _get_creds():
    load_dotenv(override=True)
    return (
        os.getenv("META_PHONE_NUMBER_ID", "1440257122504326"),
        os.getenv("META_ACCESS_TOKEN", "").strip(),
        os.getenv("META_FLOW_ID", "1106027855477616"),
        os.getenv("META_SLOT_FLOW_ID", "1110866181811969"),
        os.getenv("META_DATE_FLOW_ID", "1028963316901549"),
    )


def build_stylist_slots_payload(target_date: date = None) -> Dict[str, List[Dict[str, str]]]:
    """
    Queries Google Calendar live for all 6 stylists:
      - Male/Kids Stylists: Aarav Sharma, Rohan Verma, Simran Kaur
      - Exclusive Women Stylists: Ananya Kapoor, Priya Malhotra, Neha Khanna
    Filters out booked slots from Google Calendar so Screen 3 only displays open time slots.
    """
    tz = pytz.timezone(TIMEZONE)
    today = datetime.now(tz).date()
    dates_to_check = [target_date] if target_date else [today, today + timedelta(days=1)]

    # Fetch all events once per date from the single Google Calendar, then classify per stylist in memory
    busy_by_stylist: Dict[str, List] = {sid: [] for sid in ALL_STYLIST_IDS}
    for d in dates_to_check:
        # Fetch once if possible, or per stylist in mock mode
        if not calendar_service.mock_mode and calendar_service.service:
            try:
                day_start = tz.localize(datetime.combine(d, time(0, 0, 0)))
                day_end = tz.localize(datetime.combine(d, time(23, 59, 59)))
                events_result = calendar_service.service.events().list(
                    calendarId="primary",
                    timeMin=day_start.isoformat(),
                    timeMax=day_end.isoformat(),
                    singleEvents=True,
                    orderBy="startTime"
                ).execute()
                for item in events_result.get("items", []):
                    if item.get("status") == "cancelled":
                        continue
                    s_raw = item.get("start", {}).get("dateTime")
                    e_raw = item.get("end", {}).get("dateTime")
                    if not s_raw or not e_raw:
                        continue
                    s_dt = datetime.fromisoformat(s_raw.replace("Z", "+00:00")).astimezone(tz)
                    e_dt = datetime.fromisoformat(e_raw.replace("Z", "+00:00")).astimezone(tz)
                    summary_text = (item.get("summary") or "").lower()
                    desc_text = (item.get("description") or "").lower()
                    event_color = str(item.get("colorId") or "")
                    for sid in ALL_STYLIST_IDS:
                        s_info = STYLISTS[sid]
                        s_name = s_info["name"].lower()
                        s_first = s_name.split()[0]
                        if (
                            s_name in summary_text
                            or s_name in desc_text
                            or f"stylist: {s_first}" in desc_text
                            or event_color == s_info["color_id"]
                        ):
                            busy_by_stylist[sid].append((s_dt, e_dt))
            except Exception as e:
                logger.error(f"Error fetching calendar events for {d}: {e}")
        else:
            for sid in ALL_STYLIST_IDS:
                busy_by_stylist[sid].extend(calendar_service.get_busy_intervals(d, stylist_id=sid))

    ref_date = target_date or today
    opening_dt = tz.localize(datetime.combine(ref_date, time(OPENING_HOUR, 0, 0)))
    closing_dt = tz.localize(datetime.combine(ref_date, time(CLOSING_HOUR, 0, 0)))
    step_delta = timedelta(minutes=SLOT_INTERVAL_MINUTES)
    duration_delta = timedelta(minutes=30)

    slots_by_key: Dict[str, List[Dict[str, str]]] = {
        "slots_any": [],
        "slots_aarav": [],
        "slots_rohan": [],
        "slots_simran": [],
        "slots_any_female": [],
        "slots_ananya": [],
        "slots_priya": [],
        "slots_neha": [],
    }

    current_slot = opening_dt
    while current_slot + duration_delta <= closing_dt:
        slot_end = current_slot + duration_delta
        slot_id = current_slot.strftime("%H:%M")
        time_label = current_slot.strftime("%I:%M %p")

        slot_start_mins = current_slot.hour * 60 + current_slot.minute
        slot_end_mins = slot_end.hour * 60 + slot_end.minute

        any_male_free = False
        for sid in MALE_KIDS_STYLISTS:
            stylist_name = STYLISTS[sid]["name"]
            is_busy = any(
                slot_start_mins < (b_end.hour * 60 + b_end.minute)
                and slot_end_mins > (b_start.hour * 60 + b_start.minute)
                for b_start, b_end in busy_by_stylist[sid]
            )
            if not is_busy:
                any_male_free = True
                slots_by_key[f"slots_{sid}"].append({
                    "id": slot_id,
                    "title": f"{time_label} ({stylist_name})"
                })

        if any_male_free:
            slots_by_key["slots_any"].append({
                "id": slot_id,
                "title": f"{time_label} (Available)"
            })

        any_female_free = False
        for sid in FEMALE_EXCLUSIVE_STYLISTS:
            stylist_name = STYLISTS[sid]["name"]
            is_busy = any(
                slot_start_mins < (b_end.hour * 60 + b_end.minute)
                and slot_end_mins > (b_start.hour * 60 + b_start.minute)
                for b_start, b_end in busy_by_stylist[sid]
            )
            if not is_busy:
                any_female_free = True
                slots_by_key[f"slots_{sid}"].append({
                    "id": slot_id,
                    "title": f"{time_label} ({stylist_name})"
                })

        if any_female_free:
            slots_by_key["slots_any_female"].append({
                "id": slot_id,
                "title": f"{time_label} (Women's Stylist Available)"
            })

        current_slot += step_delta

    # Fallback item if a stylist has 0 open slots so Flow schema stays valid
    for key in slots_by_key.keys():
        if not slots_by_key[key]:
            slots_by_key[key] = [{
                "id": "FULL",
                "title": "⚠️ Fully Booked - Submit to Select Another Date"
            }]

    return slots_by_key


def send_meta_flow(to_phone: str) -> bool:
    """
    Sends the Single 3-Screen Flow:
    Screen 1: Name, Gender, Date
    Screen 2: Services & Stylist (including 3 Exclusive Women Stylists when Gender = Female)
    Screen 3: Available Time Slots from Google Calendar
    """
    phone_number_id, access_token, flow_id, _, _ = _get_creds()
    cleaned_phone = "".join(filter(str.isdigit, to_phone))
    url = f"https://graph.facebook.com/v21.0/{phone_number_id}/messages"
    headers = {
        "Authorization": f"Bearer {access_token}",
        "Content-Type": "application/json"
    }

    slots_data = build_stylist_slots_payload()

    payload = {
        "messaging_product": "whatsapp",
        "recipient_type": "individual",
        "to": cleaned_phone,
        "type": "interactive",
        "interactive": {
            "type": "flow",
            "header": {
                "type": "text",
                "text": "✂️ Toni&Guy Essensuals"
            },
            "body": {
                "text": (
                    "Welcome to *Toni&Guy Essensuals Rajahmundry*!\n"
                    "Hair • Beauty • Transformation\n"
                    "📍 Prakash Nagar, Rajahmundry\n\n"
                    "Tap below to select your details, services, stylist, and available time slot:"
                )
            },
            "footer": {
                "text": "Toni&Guy Rajahmundry"
            },
            "action": {
                "name": "flow",
                "parameters": {
                    "flow_message_version": "3",
                    "flow_token": f"3screen_{cleaned_phone}",
                    "flow_id": flow_id,
                    "flow_cta": "Choose Service",
                    "flow_action": "navigate",
                    "flow_action_payload": {
                        "screen": "CUSTOMER_DETAILS_SCREEN",
                        "data": slots_data
                    }
                }
            }
        }
    }

    try:
        res = requests.post(url, headers=headers, json=payload, timeout=10)
        logger.info(f"Send 3-Screen Flow to {cleaned_phone}: {res.status_code} - {res.text}")
        return res.status_code in [200, 201]
    except Exception as e:
        logger.error(f"Error sending 3-Screen Flow to {cleaned_phone}: {e}")
        return False


def send_meta_slot_flow(
    to_phone: str,
    stylist_name: str,
    date_display: str,
    services_display: str,
    available_slots: List[Dict[str, str]]
) -> bool:
    """
    Fallback Slot Flow: Triggered only if customer picked a busy slot or rescheduled to a new date.
    """
    phone_number_id, access_token, _, slot_flow_id, _ = _get_creds()
    cleaned_phone = "".join(filter(str.isdigit, to_phone))
    url = f"https://graph.facebook.com/v21.0/{phone_number_id}/messages"
    headers = {
        "Authorization": f"Bearer {access_token}",
        "Content-Type": "application/json"
    }

    booking_summary = (
        f"💇 Stylist: {stylist_name}\n"
        f"📅 Date: {date_display}\n"
        f"✂️ Services: {services_display}"
    )

    payload = {
        "messaging_product": "whatsapp",
        "recipient_type": "individual",
        "to": cleaned_phone,
        "type": "interactive",
        "interactive": {
            "type": "flow",
            "header": {
                "type": "text",
                "text": f"⏰ {stylist_name}'s Slots"
            },
            "body": {
                "text": (
                    f"*{stylist_name}* has *{len(available_slots)} open time slots* "
                    f"on *{date_display}*.\n\n"
                    f"Tap below to select your time slot and confirm your appointment:"
                )
            },
            "footer": {
                "text": "Toni&Guy Rajahmundry"
            },
            "action": {
                "name": "flow",
                "parameters": {
                    "flow_message_version": "3",
                    "flow_token": f"step2_{cleaned_phone}",
                    "flow_id": slot_flow_id,
                    "flow_cta": "Select Time Slot",
                    "flow_action": "navigate",
                    "flow_action_payload": {
                        "screen": "SLOT_SELECTION_SCREEN",
                        "data": {
                            "booking_summary": booking_summary,
                            "available_slots": available_slots[:50]
                        }
                    }
                }
            }
        }
    }

    try:
        res = requests.post(url, headers=headers, json=payload, timeout=10)
        logger.info(f"Send Slot Flow to {cleaned_phone}: {res.status_code} - {res.text}")
        return res.status_code in [200, 201]
    except Exception as e:
        logger.error(f"Error sending Slot Flow to {cleaned_phone}: {e}")
        return False


def send_meta_reschedule_flow(
    to_phone: str,
    stylist_name: str,
    date_display: str,
    header_text: str = "📅 No Slots on Selected Date",
    body_text: str = "",
    notice_text: str = "",
    cta_label: str = "Select Another Date",
) -> bool:
    """
    Sends the Date/Stylist Change Flow (Flow 3), used both when a date is full
    and when a customer clicks Reschedule.
    """
    phone_number_id, access_token, _, _, date_flow_id = _get_creds()
    cleaned_phone = "".join(filter(str.isdigit, to_phone))
    url = f"https://graph.facebook.com/v21.0/{phone_number_id}/messages"
    headers = {
        "Authorization": f"Bearer {access_token}",
        "Content-Type": "application/json"
    }

    if not notice_text:
        notice_text = (
            f"Sorry, {stylist_name} is fully booked on {date_display}.\n\n"
            f"Please select another date or stylist below to view open time slots:"
        )
    if not body_text:
        body_text = (
            f"⚠️ *{stylist_name}* has no available time slots left on *{date_display}*.\n\n"
            f"Tap the button below to select another date and view available slots:"
        )

    payload = {
        "messaging_product": "whatsapp",
        "recipient_type": "individual",
        "to": cleaned_phone,
        "type": "interactive",
        "interactive": {
            "type": "flow",
            "header": {
                "type": "text",
                "text": header_text[:60]
            },
            "body": {
                "text": body_text[:1024]
            },
            "footer": {
                "text": "Toni&Guy Rajahmundry"
            },
            "action": {
                "name": "flow",
                "parameters": {
                    "flow_message_version": "3",
                    "flow_token": f"step3_{cleaned_phone}",
                    "flow_id": date_flow_id,
                    "flow_cta": cta_label[:20],
                    "flow_action": "navigate",
                    "flow_action_payload": {
                        "screen": "CHANGE_DATE_SCREEN",
                        "data": {
                            "notice_text": notice_text
                        }
                    }
                }
            }
        }
    }

    try:
        res = requests.post(url, headers=headers, json=payload, timeout=10)
        logger.info(f"Send Reschedule Flow to {cleaned_phone}: {res.status_code} - {res.text}")
        return res.status_code in [200, 201]
    except Exception as e:
        logger.error(f"Error sending Reschedule Flow to {cleaned_phone}: {e}")
        return False


def send_meta_buttons(
    to_phone: str,
    body_text: str,
    buttons: List[Dict[str, str]],
    header_text: str = "",
    footer_text: str = "Toni&Guy Rajahmundry"
) -> bool:
    """
    Sends an interactive reply-button message (up to 3 buttons, titles max 20 chars).
    """
    phone_number_id, access_token, _, _, _ = _get_creds()
    cleaned_phone = "".join(filter(str.isdigit, to_phone))
    url = f"https://graph.facebook.com/v21.0/{phone_number_id}/messages"
    headers = {
        "Authorization": f"Bearer {access_token}",
        "Content-Type": "application/json"
    }

    interactive_obj: Dict[str, Any] = {
        "type": "button",
        "body": {"text": body_text[:1024]},
        "action": {
            "buttons": [
                {
                    "type": "reply",
                    "reply": {
                        "id": btn["id"],
                        "title": btn["title"][:20]
                    }
                }
                for btn in buttons[:3]
            ]
        }
    }
    if header_text:
        interactive_obj["header"] = {"type": "text", "text": header_text[:60]}
    if footer_text:
        interactive_obj["footer"] = {"text": footer_text[:60]}

    payload = {
        "messaging_product": "whatsapp",
        "recipient_type": "individual",
        "to": cleaned_phone,
        "type": "interactive",
        "interactive": interactive_obj,
    }

    try:
        res = requests.post(url, headers=headers, json=payload, timeout=10)
        logger.info(f"Send Buttons to {cleaned_phone}: {res.status_code} - {res.text}")
        return res.status_code in [200, 201]
    except Exception as e:
        logger.error(f"Error sending Buttons to {cleaned_phone}: {e}")
        return False


def send_meta_text(to_phone: str, text: str) -> bool:
    """
    Sends a standard text message to the recipient phone via Meta Cloud API.
    """
    phone_number_id, access_token, _, _, _ = _get_creds()
    cleaned_phone = "".join(filter(str.isdigit, to_phone))
    url = f"https://graph.facebook.com/v21.0/{phone_number_id}/messages"
    headers = {
        "Authorization": f"Bearer {access_token}",
        "Content-Type": "application/json"
    }

    payload = {
        "messaging_product": "whatsapp",
        "recipient_type": "individual",
        "to": cleaned_phone,
        "type": "text",
        "text": {
            "preview_url": False,
            "body": text
        }
    }

    try:
        res = requests.post(url, headers=headers, json=payload, timeout=10)
        logger.info(f"Send Text to {cleaned_phone} response: {res.status_code} - {res.text}")
        return res.status_code in [200, 201]
    except Exception as e:
        logger.error(f"Error sending Text to {cleaned_phone}: {e}")
        return False
