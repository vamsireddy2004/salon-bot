"""
Salon services catalog for Toni&Guy Essensuals Rajahmundry.
Services taken directly from the official Price List PDF: Male, Female, and Kids.
"""

from typing import Dict, List, Optional
from pydantic import BaseModel

SALON_NAME = "Toni&Guy Essensuals Rajahmundry"
SALON_TAGLINE = "Hair • Beauty • Transformation"
SALON_LOCATION = "Prakash Nagar, Rajahmundry"

class Service(BaseModel):
    id: int
    gender: str # "Male", "Female", "Kids"
    name: str
    price_display: str
    price_num: float
    duration_minutes: int
    description: str

SALON_SERVICES: List[Service] = [
    # MALE SERVICES
    Service(
        id=1,
        gender="Male",
        name="Men's Haircut & Styling",
        price_display="₹350 onwards",
        price_num=350.0,
        duration_minutes=35,
        description="Professional haircut and styling (Stylist tier)"
    ),
    Service(
        id=2,
        gender="Male",
        name="Beard Shape-Up",
        price_display="₹250",
        price_num=250.0,
        duration_minutes=20,
        description="Clean, defined beard grooming"
    ),
    Service(
        id=3,
        gender="Male",
        name="Head Oil Massage",
        price_display="₹700 / 30 min",
        price_num=700.0,
        duration_minutes=30,
        description="Men's head oil massage; includes wash & blast dry"
    ),
    Service(
        id=4,
        gender="Male",
        name="Deep Tissue Massage",
        price_display="₹2,000 / 60 min",
        price_num=2000.0,
        duration_minutes=60,
        description="Massage therapy focused on deeper muscle tension"
    ),
    Service(
        id=5,
        gender="Male",
        name="Protein Hair Treatment",
        price_display="₹3,000",
        price_num=3000.0,
        duration_minutes=50,
        description="Professional protein treatment for men's hair"
    ),

    # FEMALE SERVICES
    Service(
        id=101,
        gender="Female",
        name="Women's Cut & Blow Dry",
        price_display="₹600 onwards",
        price_num=600.0,
        duration_minutes=45,
        description="Basic cut and blow-dry; higher tiers cost more"
    ),
    Service(
        id=102,
        gender="Female",
        name="Keratin Treatment",
        price_display="₹4,000 onwards",
        price_num=4000.0,
        duration_minutes=90,
        description="Fringe-level treatment; price varies by length"
    ),
    Service(
        id=103,
        gender="Female",
        name="Gold Facial",
        price_display="₹2,500",
        price_num=250.0,
        duration_minutes=50,
        description="Facial service listed in the skin-care rate card"
    ),
    Service(
        id=104,
        gender="Female",
        name="Swedish Massage",
        price_display="₹2,200 / 60 min",
        price_num=2200.0,
        duration_minutes=60,
        description="Relaxing oil massage therapy"
    ),
    Service(
        id=105,
        gender="Female",
        name="Luxury Manicure + Pedicure",
        price_display="₹2,800",
        price_num=2800.0,
        duration_minutes=60,
        description="Luxury manicure ₹1,300 + luxury pedicure ₹1,500"
    ),

    # KIDS SERVICES
    Service(
        id=201,
        gender="Kids",
        name="Kids Haircut – Male",
        price_display="₹300",
        price_num=300.0,
        duration_minutes=25,
        description="Kids haircut listed under men's haircut services"
    ),
    Service(
        id=202,
        gender="Kids",
        name="Kids Haircut – Female",
        price_display="₹400",
        price_num=400.0,
        duration_minutes=30,
        description="Kids haircut listed under women's cut & blow-dry"
    )
]

def get_gender_menu_text() -> str:
    lines = [
        f"✂️ *{SALON_NAME}*",
        f"_{SALON_TAGLINE}_",
        f"📍 _{SALON_LOCATION}_\n",
        "👋 Welcome! Who is this appointment for?\n",
        "*1.* 👨 *Male Services*",
        "*2.* 👩 *Female Services*",
        "*3.* 🧒 *Kids Services*\n",
        "👉 *Reply with 1, 2, or 3* (or type Male / Female / Kids):"
    ]
    return "\n".join(lines)

def get_services_by_gender(gender: str) -> List[Service]:
    return [s for s in SALON_SERVICES if s.gender.lower() == gender.lower()]

def get_services_menu_text_for_gender(gender: str) -> str:
    services = get_services_by_gender(gender)
    lines = [
        f"✂️ *{SALON_NAME}*",
        f"✨ *{gender.upper()} SERVICES MENU:*\n"
    ]
    for idx, s in enumerate(services, start=1):
        lines.append(f"*{idx}.* *{s.name}* ({s.price_display})")
        lines.append(f"   _{s.description}_\n")

    lines.append(f"👉 *Reply with the number* (e.g. *1* or *1, 2*), or type *menu* to change category:")
    return "\n".join(lines)

def parse_service_selection_for_gender(input_text: str, gender: str) -> List[Service]:
    import re
    cleaned = input_text.strip()
    available = get_services_by_gender(gender)

    # Check for direct service ID or 1-based index
    tokens = re.split(r'[,+\s]+', cleaned)
    selected = []
    seen = set()

    for token in tokens:
        if token.isdigit():
            val = int(token)
            # Check if val is index (1, 2, 3...) in available
            if 1 <= val <= len(available):
                s = available[val - 1]
                if s.id not in seen:
                    selected.append(s)
                    seen.add(s.id)
            else:
                # Check absolute ID
                for s in available:
                    if s.id == val and s.id not in seen:
                        selected.append(s)
                        seen.add(s.id)

    # Match by name keywords
    if not selected:
        for s in available:
            if s.name.lower() in cleaned.lower() or cleaned.lower() in s.name.lower():
                selected.append(s)
                break

    return selected
