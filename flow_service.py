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
        send_meta_reschedule_flow(
            to_phone=cleaned_phone,
            stylist_name=stylist_name,
            date_display=date_display
        )
        return f"No slots available for {stylist_name} on {date_display}. Sent date change flow."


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

    calendar_service.book_appointment(
        customer_name=session["customer_name"],
        customer_phone=user_phone,
        service_names=service_names,
        start_time=chosen_slot,
        duration_minutes=booking_duration,
        stylist_id=assigned_stylist_id
    )

    date_str = chosen_slot.strftime("%A, %d %B %Y")
    time_range = f"{chosen_slot.strftime('%I:%M %p')} - {end_slot.strftime('%I:%M %p')}"
    services_bullet_list = "\n".join([f"  • {s['name']} (₹{s['price']:.0f})" for s in session["selected_services"]])

    confirmation_text = (
        f"🎉 *APPOINTMENT CONFIRMED!* 🎉\n\n"
        f"✂️ *{SALON_NAME}*\n"
        f"_{SALON_TAGLINE}_\n"
        f"📍 *Location:* {SALON_LOCATION}\n\n"
        f"👤 *Customer Name:* {session['customer_name']}\n"
        f"🚻 *Category:* {session['gender'].capitalize()}\n"
        f"💇 *Stylist:* {stylist_name} _({color_name} Calendar Event)_\n"
        f"✂️ *Selected Services ({len(session['selected_services'])}):*\n{services_bullet_list}\n\n"
        f"📅 *Date:* {date_str}\n"
        f"⏰ *Confirmed Time Slot:* {time_range}\n"
        f"💰 *Total Estimated Bill:* ₹{session['total_price']:.0f}\n\n"
        f"🗓️ Added to *{stylist_name}'s* schedule on Google Calendar!\n"
        f"We look forward to styling you at Toni&Guy!\n\n"
        f"_(Send *Hi* anytime to book another appointment)_"
    )

    PENDING_BOOKINGS.pop(cleaned_phone, None)

    if send_whatsapp_messages:
        send_meta_text(cleaned_phone, confirmation_text)

    return confirmation_text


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
