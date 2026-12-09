"""
Handler for the Single 3-Screen WhatsApp Flow (META_FLOW_ID = 1677624554068046):
- Screen 1 (CUSTOMER_DETAILS_SCREEN):
  Customer Name, Gender (Male / Female / Kids), Date (Today / Tomorrow / Custom)
- Screen 2 (SERVICES_AND_STYLIST_SCREEN):
  Services filtered strictly by selected Gender + Stylists filtered by Gender:
    * Male / Kids: No Preference, Aarav Sharma, Rohan Verma, Simran Kaur
    * Female ONLY: 3 Exclusive Women Stylists (Ananya Kapoor, Priya Malhotra, Neha Khanna) + No Preference
- Screen 3 (TIME_SLOT_SCREEN):
  Live Available Time Slots from Google Calendar for the selected Stylist -> Confirm Appointment!
"""

import re
import json
import logging
from typing import Dict, Any, Optional, List
from datetime import datetime, date, timedelta, time
import pytz

from services import (
    SALON_NAME,
    SALON_TAGLINE,
    SALON_LOCATION
)
from calendar_service import calendar_service, STYLISTS
from meta_service import (
    build_stylist_slots_payload,
    send_meta_slot_flow,
    send_meta_reschedule_flow,
    send_meta_text,
    send_meta_buttons,
    MALE_KIDS_STYLISTS,
    FEMALE_EXCLUSIVE_STYLISTS
)
from config import TIMEZONE, OPENING_HOUR, CLOSING_HOUR, SLOT_INTERVAL_MINUTES

logger = logging.getLogger(__name__)

DEFAULT_FLOW_ID = "1106027855477616"

# In-memory store for fallback reschedule sessions keyed by cleaned phone digits
PENDING_BOOKINGS: Dict[str, Dict[str, Any]] = {}

SERVICES_CATALOG = {
    "m1": {"name": "Men's Haircut & Styling", "price": 350.0, "duration": 30, "category": "Male"},
    "m2": {"name": "Beard Shape-Up", "price": 250.0, "duration": 20, "category": "Male"},
    "m3": {"name": "Head Oil Massage", "price": 700.0, "duration": 30, "category": "Male"},
    "m4": {"name": "Deep Tissue Massage", "price": 2000.0, "duration": 60, "category": "Male"},
    "m5": {"name": "Protein Hair Treatment", "price": 3000.0, "duration": 60, "category": "Male"},

    "f1": {"name": "Women's Cut & Blow Dry", "price": 600.0, "duration": 45, "category": "Female"},
    "f2": {"name": "Keratin Treatment", "price": 4000.0, "duration": 90, "category": "Female"},
    "f3": {"name": "Gold Facial", "price": 2500.0, "duration": 60, "category": "Female"},
    "f4": {"name": "Swedish Massage", "price": 2200.0, "duration": 60, "category": "Female"},
    "f5": {"name": "Luxury Manicure + Pedicure", "price": 2800.0, "duration": 60, "category": "Female"},

    "k1": {"name": "Kids Haircut – Boy", "price": 300.0, "duration": 25, "category": "Kids"},
    "k2": {"name": "Kids Haircut – Girl", "price": 400.0, "duration": 30, "category": "Kids"}
}


def _resolve_target_date(day_option: str, custom_date_str: str) -> date:
    tz = pytz.timezone(TIMEZONE)
    today = datetime.now(tz).date()

    day_opt = (day_option or "today").lower()
    custom_str = (custom_date_str or "").strip()

    if custom_str and not custom_str.startswith("${") and ("custom" in day_opt or len(custom_str) >= 8):
        try:
            if custom_str.isdigit():
                dt = datetime.fromtimestamp(int(custom_str) / 1000.0, tz=tz)
                return dt.date()
            return datetime.strptime(custom_str[:10], "%Y-%m-%d").date()
        except Exception:
            pass

    if "tom" in day_opt:
        return today + timedelta(days=1)
    elif "day_after" in day_opt:
        return today + timedelta(days=2)
    return today


def _is_slot_free_for_stylist(target_date: date, start_dt: datetime, duration_minutes: int, stylist_id: str) -> bool:
    """
    Checks Google Calendar busy intervals on target_date to verify whether `stylist_id`
    is free from `start_dt` to `start_dt + duration_minutes`.
    """
    end_dt = start_dt + timedelta(minutes=duration_minutes)
    if stylist_id == "any_female":
        for sid in FEMALE_EXCLUSIVE_STYLISTS:
            busy = calendar_service.get_busy_intervals(target_date, stylist_id=sid)
            if not any(start_dt < b_end and end_dt > b_start for b_start, b_end in busy):
                return True
        return False

    if stylist_id == "any" or stylist_id not in STYLISTS:
        for sid in MALE_KIDS_STYLISTS:
            busy = calendar_service.get_busy_intervals(target_date, stylist_id=sid)
            if not any(start_dt < b_end and end_dt > b_start for b_start, b_end in busy):
                return True
        return False

    busy = calendar_service.get_busy_intervals(target_date, stylist_id=stylist_id)
    return not any(start_dt < b_end and end_dt > b_start for b_start, b_end in busy)


def _get_open_slots_on_date(target_date: date, booking_duration: int, stylist_id: str) -> List[datetime]:
    """
    Returns all unbooked slot start datetimes on target_date for stylist_id.
    """
    tz = pytz.timezone(TIMEZONE)
    opening_dt = tz.localize(datetime.combine(target_date, time(OPENING_HOUR, 0, 0)))
    closing_dt = tz.localize(datetime.combine(target_date, time(CLOSING_HOUR, 0, 0)))
    step_delta = timedelta(minutes=SLOT_INTERVAL_MINUTES)
    duration_delta = timedelta(minutes=booking_duration)

    open_slots = []
    curr = opening_dt
    while curr + duration_delta <= closing_dt:
        if _is_slot_free_for_stylist(target_date, curr, booking_duration, stylist_id):
            open_slots.append(curr)
        curr += step_delta
    return open_slots


def _assign_available_stylist(target_date: date, chosen_slot: datetime, booking_duration: int, requested_stylist: str, gender: str = "male") -> str:
    """
    If requested_stylist is a specific stylist, returns that stylist.
    If requested_stylist == 'any_female', picks the first available exclusive Woman stylist at chosen_slot.
    If requested_stylist == 'any', picks the first available Male/Kids stylist at chosen_slot.
    """
    if requested_stylist in STYLISTS:
        return requested_stylist

    if requested_stylist == "any_female" or gender == "female":
        for sid in FEMALE_EXCLUSIVE_STYLISTS:
            if _is_slot_free_for_stylist(target_date, chosen_slot, booking_duration, sid):
                return sid
        return "ananya"

    for sid in MALE_KIDS_STYLISTS:
        if _is_slot_free_for_stylist(target_date, chosen_slot, booking_duration, sid):
            return sid
    return "aarav"


def build_flow_interactive_message(to_phone: str, flow_id: str = DEFAULT_FLOW_ID) -> Dict[str, Any]:
    cleaned_phone = "".join(filter(str.isdigit, to_phone))
    slots_data = build_stylist_slots_payload()
    return {
        "messaging_product": "whatsapp",
        "recipient_type": "individual",
        "to": cleaned_phone,
        "type": "interactive",
        "interactive": {
            "type": "flow",
            "header": {
                "type": "text",
                "text": f"✂️ {SALON_NAME}"
            },
            "body": {
                "text": (
                    f"Welcome to *{SALON_NAME}*!\n"
                    f"_{SALON_TAGLINE}_\n"
                    f"📍 _{SALON_LOCATION}_\n\n"
                    f"Tap below to select your details, services, stylist, and available time slot:"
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


def _dispatch_slots_or_reschedule(cleaned_phone: str, session: Dict[str, Any]) -> str:
    """
    Fallback helper when a customer's selected slot/date is already full.
    """
    target_date: date = session["target_date"]
    booking_duration: int = session["booking_duration"]
    stylist_id: str = session["stylist_id"]

    if stylist_id == "any_female":
        stylist_name = "Any Women's Stylist"
    elif stylist_id == "any":
        stylist_name = "Any Available Stylist"
    else:
        stylist_info = STYLISTS.get(stylist_id, STYLISTS["aarav"])
        stylist_name = stylist_info["name"]

    date_display = target_date.strftime("%A, %d %b %Y")
    services_display = ", ".join([s["name"] for s in session["selected_services"]])

    open_datetimes = _get_open_slots_on_date(
        target_date=target_date,
        booking_duration=booking_duration,
        stylist_id=stylist_id
    )

    if open_datetimes:
        formatted_slots = [
            {
                "id": slot_dt.strftime("%H:%M"),
                "title": f"{slot_dt.strftime('%I:%M %p')} ({stylist_name})"
            }
            for slot_dt in open_datetimes
        ]
        send_meta_slot_flow(
            to_phone=cleaned_phone,
            stylist_name=stylist_name,
            date_display=date_display,
            services_display=services_display,
            available_slots=formatted_slots
        )
        return f"Sent {len(formatted_slots)} available slots for {stylist_name} on {date_display}."
    else:
        gender = session.get("gender", "male")
        candidate_pool = FEMALE_EXCLUSIVE_STYLISTS if gender == "female" else MALE_KIDS_STYLISTS
        alt_names = [
            STYLISTS[sid]["name"]
            for sid in candidate_pool
            if sid != stylist_id and _get_open_slots_on_date(target_date, booking_duration, sid)
        ]

        if alt_names:
            alt_line = " • ".join(alt_names)
            header_text = "✨ Stylist Availability Update"
            body_text = (
                f"*{SALON_NAME}*\n\n"
                f"We're sorry — *{stylist_name}* is unavailable on *{date_display}*.\n\n"
                f"💇 *Available Stylists on This Date:*\n"
                f"• {alt_line}\n\n"
                f"Tap below to switch your stylist or pick another date:"
            )
            notice_text = (
                f"{stylist_name} is unavailable on {date_display}.\n\n"
                f"Available on {date_display}: {alt_line}.\n"
                f"Select another stylist or choose a new date below:"
            )
            cta_label = "Choose Date/Stylist"
        else:
            header_text = "✨ Schedule Availability Update"
            body_text = (
                f"*{SALON_NAME}*\n\n"
                f"All of our stylists are fully booked on *{date_display}*.\n\n"
                f"Tap below to select another preferred date and view open time slots:"
            )
            notice_text = (
                f"All stylists are booked on {date_display}.\n\n"
                f"Please choose another date below to view available slots:"
            )
            cta_label = "Select Another Date"

        send_meta_reschedule_flow(
            to_phone=cleaned_phone,
            stylist_name=stylist_name,
            date_display=date_display,
            header_text=header_text,
            body_text=body_text,
            notice_text=notice_text,
            cta_label=cta_label,
        )
        return f"No slots available for {stylist_name} on {date_display}. Sent availability update flow."


def _book_and_send_confirmation(
    user_phone: str,
    cleaned_phone: str,
    session: Dict[str, Any],
    chosen_slot: datetime,
    send_whatsapp_messages: bool
) -> str:
    target_date: date = session["target_date"]
    booking_duration: int = session["booking_duration"]
    requested_stylist: str = session["stylist_id"]
    gender: str = session["gender"]

    assigned_stylist_id = _assign_available_stylist(
        target_date=target_date,
        chosen_slot=chosen_slot,
        booking_duration=booking_duration,
        requested_stylist=requested_stylist,
        gender=gender
    )
    stylist_info = STYLISTS.get(assigned_stylist_id, STYLISTS["aarav"])
    stylist_name = stylist_info["name"]
    color_name = stylist_info["color_name"]

    end_slot = chosen_slot + timedelta(minutes=booking_duration)
    service_names = [s["name"] for s in session["selected_services"]]
    reschedule_event_id = session.get("reschedule_event_id")

    if reschedule_event_id:
        updated = calendar_service.reschedule_appointment(
            event_id=reschedule_event_id,
            new_start_time=chosen_slot,
            duration_minutes=booking_duration,
            stylist_id=assigned_stylist_id
        )
        event_id = (updated or {}).get("id") or reschedule_event_id
        header_banner = "🔄 *APPOINTMENT RESCHEDULED!* 🔄"
    else:
        created = calendar_service.book_appointment(
            customer_name=session["customer_name"],
            customer_phone=user_phone,
            service_names=service_names,
            start_time=chosen_slot,
            duration_minutes=booking_duration,
            stylist_id=assigned_stylist_id
        )
        event_id = (created or {}).get("id", "")
        header_banner = "🎉 *APPOINTMENT CONFIRMED!* 🎉"

    date_str = chosen_slot.strftime("%A, %d %B %Y")
    time_range = f"{chosen_slot.strftime('%I:%M %p')} - {end_slot.strftime('%I:%M %p')}"
    services_bullet_list = "\n".join([f"  • {s['name']} (₹{s['price']:.0f})" for s in session["selected_services"]])

    confirmation_text = (
        f"{header_banner}\n\n"
        f"✂️ *{SALON_NAME}*\n"
        f"📍 *Location:* {SALON_LOCATION}\n\n"
        f"👤 *Customer:* {session['customer_name']}\n"
        f"💇 *Stylist:* {stylist_name} _({color_name})_\n"
        f"✂️ *Services ({len(session['selected_services'])}):*\n{services_bullet_list}\n\n"
        f"📅 *Date:* {date_str}\n"
        f"⏰ *Time:* {time_range}\n"
        f"💰 *Est. Bill:* ₹{session['total_price']:.0f}\n\n"
        f"🗓️ Updated on *{stylist_name}'s* Google Calendar!\n"
        f"_(Need changes? Tap below or send *Hi* to book again)_"
    )

    PENDING_BOOKINGS.pop(cleaned_phone, None)

    if send_whatsapp_messages:
        buttons = [
            {"id": f"ACTION_RESCHEDULE:{event_id}" if event_id else "ACTION_RESCHEDULE", "title": "📅 Reschedule"},
            {"id": f"ACTION_CANCEL:{event_id}" if event_id else "ACTION_CANCEL", "title": "❌ Cancel"},
        ]
        sent = send_meta_buttons(cleaned_phone, confirmation_text, buttons)
        if not sent:
            send_meta_text(cleaned_phone, confirmation_text)

    return confirmation_text


def _session_from_calendar_event(ev: Dict[str, Any]) -> Dict[str, Any]:
    """Reconstructs a booking session dict from a Google Calendar event."""
    desc = ev.get("description") or ""

    def _field(name: str, default: str = "") -> str:
        m = re.search(rf"^{re.escape(name)}:\s*(.+)$", desc, re.MULTILINE | re.IGNORECASE)
        return m.group(1).strip() if m else default

    customer_name = _field("Customer", "Valued Guest")
    services_raw = _field("Services", "Salon Service")
    dur_raw = _field("Duration", "30")
    dur_digits = "".join(filter(str.isdigit, dur_raw))
    duration = min(max(int(dur_digits) if dur_digits else 30, 30), 120)

    matched_services = []
    for s_name in [x.strip() for x in services_raw.split(",") if x.strip()]:
        found = next((v for v in SERVICES_CATALOG.values() if v["name"].lower() == s_name.lower()), None)
        if found:
            matched_services.append(found)
    if not matched_services:
        matched_services = [{"name": services_raw, "price": 0.0, "duration": duration, "category": "Salon"}]

    total_price = sum(s["price"] for s in matched_services)
    return {
        "customer_name": customer_name,
        "gender": matched_services[0].get("category", "male").lower(),
        "stylist_id": ev.get("stylist_id") or "aarav",
        "target_date": ev["start"].date(),
        "selected_services": matched_services,
        "total_price": total_price,
        "booking_duration": duration,
        "reschedule_event_id": ev["id"],
    }


def _find_target_event(user_phone: str, target_event_id: str = "") -> Optional[Dict[str, Any]]:
    upcoming = calendar_service.get_upcoming_appointments_by_phone(user_phone)
    if not upcoming:
        return None
    if target_event_id:
        for ev in upcoming:
            if ev.get("id") == target_event_id:
                return ev
    return upcoming[0]


def handle_booking_action(user_phone: str, action: str, send_whatsapp_messages: bool = True) -> str:
    """
    Handles Reschedule and Cancel actions triggered via WhatsApp interactive buttons
    or text commands ('reschedule', 'cancel').
    """
    cleaned_phone = "".join(filter(str.isdigit, user_phone))
    act = (action or "").strip()

    if act == "KEEP_APPOINTMENT":
        msg = "👍 Your appointment remains confirmed! We look forward to seeing you at Toni&Guy."
        if send_whatsapp_messages:
            send_meta_text(cleaned_phone, msg)
        return msg

    if act.startswith("CONFIRM_CANCEL:"):
        event_id = act.split(":", 1)[1].strip()
        ok = calendar_service.cancel_appointment(event_id)
        if ok:
            PENDING_BOOKINGS.pop(cleaned_phone, None)
            msg = (
                "❌ *Appointment Cancelled*\n\n"
                "Your appointment has been removed from Google Calendar and the time slot is now released.\n\n"
                "_(Send *Hi* anytime to book a new appointment!)_"
            )
        else:
            msg = "⚠️ We couldn't find that active appointment (it may already be cancelled). Send *Hi* to book a new one."
        if send_whatsapp_messages:
            send_meta_text(cleaned_phone, msg)
        return msg

    if act.startswith("ACTION_CANCEL") or act.lower() == "cancel":
        target_id = act.split(":", 1)[1].strip() if ":" in act else ""
        ev = _find_target_event(user_phone, target_id)
        if not ev:
            msg = "ℹ️ We couldn't find any upcoming appointment for your number. Send *Hi* to book a new appointment!"
            if send_whatsapp_messages:
                send_meta_text(cleaned_phone, msg)
            return msg

        start_dt: datetime = ev["start"]
        stylist_name = STYLISTS.get(ev.get("stylist_id", "aarav"), STYLISTS["aarav"])["name"]
        confirm_prompt = (
            f"❓ *Cancel Your Appointment?*\n\n"
            f"📅 *Date:* {start_dt.strftime('%A, %d %b %Y')}\n"
            f"⏰ *Time:* {start_dt.strftime('%I:%M %p')}\n"
            f"💇 *Stylist:* {stylist_name}\n\n"
            f"Are you sure you want to cancel this booking?"
        )
        if send_whatsapp_messages:
            send_meta_buttons(
                cleaned_phone,
                confirm_prompt,
                [
                    {"id": f"CONFIRM_CANCEL:{ev['id']}", "title": "✅ Yes, Cancel It"},
                    {"id": "KEEP_APPOINTMENT", "title": "↩️ Keep It"},
                ],
                header_text="Confirm Cancellation",
            )
        return confirm_prompt

    if act.startswith("ACTION_RESCHEDULE") or act.lower() == "reschedule":
        target_id = act.split(":", 1)[1].strip() if ":" in act else ""
        ev = _find_target_event(user_phone, target_id)
        if not ev:
            msg = "ℹ️ We couldn't find any upcoming appointment to reschedule. Send *Hi* to book a new appointment!"
            if send_whatsapp_messages:
                send_meta_text(cleaned_phone, msg)
            return msg

        session = _session_from_calendar_event(ev)
        PENDING_BOOKINGS[cleaned_phone] = session

        start_dt: datetime = ev["start"]
        stylist_name = STYLISTS.get(session["stylist_id"], STYLISTS["aarav"])["name"]
        date_display = start_dt.strftime("%A, %d %b %Y at %I:%M %p")

        if send_whatsapp_messages:
            send_meta_reschedule_flow(
                to_phone=cleaned_phone,
                stylist_name=stylist_name,
                date_display=date_display,
                header_text="📅 Reschedule Appointment",
                body_text=(
                    f"Let's reschedule your appointment currently booked for *{date_display}* with *{stylist_name}*.\n\n"
                    f"Tap below to pick your new date (and stylist if you'd like to change):"
                ),
                notice_text=(
                    f"Current booking: {date_display} with {stylist_name}.\n\n"
                    f"Choose your new preferred date and stylist below:"
                ),
                cta_label="Pick New Date",
            )
        return f"Sent reschedule flow for event {ev['id']}"

    return "Unknown action"


def _clean_flow_val(val: Any) -> str:
    if isinstance(val, str):
        s = val.strip()
        if s and not s.startswith("${"):
            return s
    return ""


def process_flow_response(user_phone: str, flow_payload: Dict[str, Any], send_whatsapp_messages: bool = True) -> str:
    """
    Processes completion payloads from the Single 3-Screen Flow (and fallback flows).
    """
    cleaned_phone = "".join(filter(str.isdigit, user_phone))
    flow_step = flow_payload.get("flow_step", "")

    # ==========================================================================
    # SINGLE 3-SCREEN FLOW COMPLETION:
    # Screen 1 (Name, Gender, Date) -> Screen 2 (Services & Stylist) -> Screen 3 (Time Slot)
    # ==========================================================================
    if flow_step in ["three_screen_complete", "all_in_one_complete"] or "gender" in flow_payload:
        customer_name = (_clean_flow_val(flow_payload.get("customer_name")) or "Valued Guest")
        gender = (_clean_flow_val(flow_payload.get("gender")) or "male").lower()
        day_option = _clean_flow_val(flow_payload.get("day_option")) or "today"
        custom_date_str = _clean_flow_val(flow_payload.get("custom_date"))

        # Resolve Stylist from gender-specific field on Screen 2
        stylist_id = _clean_flow_val(flow_payload.get(f"stylist_{gender}")).lower()
        if not stylist_id:
            for k in ["stylist_female", "stylist_male", "stylist_kids", "stylist"]:
                cand = _clean_flow_val(flow_payload.get(k)).lower()
                if cand:
                    stylist_id = cand
                    break
        if not stylist_id:
            stylist_id = "any_female" if gender == "female" else "any"

        target_date = _resolve_target_date(day_option, custom_date_str)

        # Extract services for the selected gender
        gender_key = f"services_{gender}"
        raw_services = flow_payload.get(gender_key) or []
        if isinstance(raw_services, str):
            s_val = _clean_flow_val(raw_services)
            raw_services = [s_val] if s_val else []

        if not raw_services:
            for k in ["services_male", "services_female", "services_kids"]:
                val = flow_payload.get(k)
                if isinstance(val, list) and val:
                    raw_services.extend([x for x in val if isinstance(x, str) and not x.startswith("${")])
                elif isinstance(val, str):
                    s_val = _clean_flow_val(val)
                    if s_val:
                        raw_services.append(s_val)

        selected_services = []
        total_price = 0.0
        total_duration = 0

        for sid in raw_services:
            if sid in SERVICES_CATALOG:
                item = SERVICES_CATALOG[sid]
                selected_services.append(item)
                total_price += item["price"]
                total_duration += item["duration"]

        if not selected_services:
            default_id = "m1" if gender == "male" else ("f1" if gender == "female" else "k1")
            selected_services = [SERVICES_CATALOG[default_id]]
            total_price = selected_services[0]["price"]
            total_duration = selected_services[0]["duration"]

        booking_duration = min(max(total_duration, 30), 120)

        session = {
            "customer_name": customer_name,
            "gender": gender,
            "stylist_id": stylist_id,
            "target_date": target_date,
            "selected_services": selected_services,
            "total_price": total_price,
            "booking_duration": booking_duration
        }
        PENDING_BOOKINGS[cleaned_phone] = session

        # Extract selected slot from Screen 3
        selected_time_str = ""
        slot_candidates = [
            f"slot_{gender}_{stylist_id}",
            f"slot_female_any" if stylist_id == "any_female" else "",
            f"slot_{stylist_id}",
            "slot_male_any", "slot_male_aarav", "slot_male_rohan", "slot_male_simran",
            "slot_female_any", "slot_female_ananya", "slot_female_priya", "slot_female_neha",
            "slot_kids_any", "slot_kids_aarav", "slot_kids_rohan", "slot_kids_simran",
            "slot_any", "slot_aarav", "slot_rohan", "slot_simran",
            "selected_time", "selected_slot"
        ]
        for key in slot_candidates:
            if not key:
                continue
            cand = _clean_flow_val(flow_payload.get(key))
            if cand:
                selected_time_str = cand
                break

        if not selected_time_str or selected_time_str == "FULL":
            if send_whatsapp_messages:
                return _dispatch_slots_or_reschedule(cleaned_phone, session)
            return f"No slot selected or stylist full on {target_date}"

        if "_" in selected_time_str:
            selected_time_str = selected_time_str.split("_")[-1]

        try:
            hour, minute = map(int, selected_time_str.split(":"))
        except Exception:
            hour, minute = 10, 0

        tz = pytz.timezone(TIMEZONE)
        chosen_slot = tz.localize(datetime.combine(target_date, time(hour, minute)))

        # Verify slot is free for this stylist on target_date
        if _is_slot_free_for_stylist(target_date, chosen_slot, booking_duration, stylist_id):
            return _book_and_send_confirmation(
                user_phone=user_phone,
                cleaned_phone=cleaned_phone,
                session=session,
                chosen_slot=chosen_slot,
                send_whatsapp_messages=send_whatsapp_messages
            )
        else:
            if send_whatsapp_messages:
                return _dispatch_slots_or_reschedule(cleaned_phone, session)
            return f"Slot {selected_time_str} was busy on {target_date}; prompted fallback."

    # ==========================================================================
    # FALLBACK STEP 3: Customer selected a new Date (when previous date was full)
    # ==========================================================================
    if flow_step == "step_3_change_date":
        session = PENDING_BOOKINGS.get(cleaned_phone)
        if not session:
            existing_ev = _find_target_event(user_phone)
            if existing_ev:
                session = _session_from_calendar_event(existing_ev)
            else:
                session = {
                    "customer_name": "Valued Guest",
                    "gender": "male",
                    "stylist_id": "any",
                    "target_date": datetime.now(pytz.timezone(TIMEZONE)).date() + timedelta(days=1),
                    "selected_services": [SERVICES_CATALOG["m1"]],
                    "total_price": 350.0,
                    "booking_duration": 30
                }
            PENDING_BOOKINGS[cleaned_phone] = session

        day_option = _clean_flow_val(flow_payload.get("day_option")) or "tomorrow"
        custom_date_str = _clean_flow_val(flow_payload.get("custom_date"))
        new_stylist = (_clean_flow_val(flow_payload.get("stylist")) or session["stylist_id"]).lower()

        session["target_date"] = _resolve_target_date(day_option, custom_date_str)
        session["stylist_id"] = new_stylist

        if send_whatsapp_messages:
            return _dispatch_slots_or_reschedule(cleaned_phone, session)
        return f"Step 3 date updated to {session['target_date']} for stylist {new_stylist}"

    # ==========================================================================
    # FALLBACK STEP 2: Customer selected a slot from the fallback Slot Flow
    # ==========================================================================
    session = PENDING_BOOKINGS.get(cleaned_phone)
    if not session:
        tz = pytz.timezone(TIMEZONE)
        session = {
            "customer_name": (_clean_flow_val(flow_payload.get("customer_name")) or "Valued Guest"),
            "gender": "male",
            "stylist_id": "any",
            "target_date": datetime.now(tz).date() + timedelta(days=1),
            "selected_services": [SERVICES_CATALOG["m1"]],
            "total_price": 350.0,
            "booking_duration": 30
        }

    selected_time_str = (_clean_flow_val(flow_payload.get("selected_time")) or _clean_flow_val(flow_payload.get("selected_slot")) or "10:00")
    if "_" in selected_time_str:
        selected_time_str = selected_time_str.split("_")[-1]

    try:
        hour, minute = map(int, selected_time_str.split(":"))
    except Exception:
        hour, minute = 10, 0

    tz = pytz.timezone(TIMEZONE)
    target_date: date = session["target_date"]
    chosen_slot = tz.localize(datetime.combine(target_date, time(hour, minute)))

    return _book_and_send_confirmation(
        user_phone=user_phone,
        cleaned_phone=cleaned_phone,
        session=session,
        chosen_slot=chosen_slot,
        send_whatsapp_messages=send_whatsapp_messages
    )
