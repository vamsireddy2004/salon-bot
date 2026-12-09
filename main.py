import os
import time
import asyncio
import logging
import json
from collections import OrderedDict
from contextlib import asynccontextmanager
from typing import Optional, Dict, Any
from fastapi import FastAPI, Form, Request, Response, Query, BackgroundTasks
from fastapi.responses import HTMLResponse, JSONResponse
from pydantic import BaseModel
import uvicorn

from conversation_manager import conversation_manager
from twilio_service import create_twiml_response
from calendar_service import calendar_service
from flow_service import (
    process_flow_response,
    build_flow_interactive_message,
    handle_booking_action,
    DEFAULT_FLOW_ID,
)
from meta_service import send_meta_flow, send_meta_text
from reminder_service import process_upcoming_reminders

# Logging configuration
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s"
)
logger = logging.getLogger("saloon_bot")

async def _reminder_loop():
    """Checks Google Calendar every 5 minutes to send 30-min-before WhatsApp reminders."""
    while True:
        try:
            result = await asyncio.to_thread(process_upcoming_reminders)
            if result.get("due_count", 0) > 0:
                logger.info(f"30-min reminder check: {result}")
        except Exception as e:
            logger.error(f"Error in reminder loop: {e}")
        await asyncio.sleep(300)

@asynccontextmanager
async def lifespan(app: FastAPI):
    task = asyncio.create_task(_reminder_loop())
    try:
        yield
    finally:
        task.cancel()

app = FastAPI(title="Toni&Guy WhatsApp Booking Bot", version="2.0.0", lifespan=lifespan)

VERIFY_TOKEN = os.getenv("META_VERIFY_TOKEN", "toniguy_webhook_token")

# Bounded cache of processed WhatsApp message IDs to prevent duplicate replies on Meta retries
PROCESSED_MESSAGE_IDS: OrderedDict[str, float] = OrderedDict()
MAX_PROCESSED_IDS = 2000
STALE_MESSAGE_AGE_SECONDS = 300  # Ignore Meta retries older than 5 minutes

def _should_skip_message(msg: Dict[str, Any]) -> bool:
    """Returns True if message is a duplicate delivery or a stale Meta webhook retry."""
    msg_id = msg.get("id")
    msg_ts = msg.get("timestamp")

    if msg_ts:
        try:
            age = time.time() - int(msg_ts)
            if age > STALE_MESSAGE_AGE_SECONDS:
                logger.info(f"Skipping stale Meta webhook message {msg_id} (age={int(age)}s)")
                return True
        except (TypeError, ValueError):
            pass

    if msg_id:
        if msg_id in PROCESSED_MESSAGE_IDS:
            logger.info(f"Skipping duplicate Meta webhook message {msg_id}")
            return True
        PROCESSED_MESSAGE_IDS[msg_id] = time.time()
        while len(PROCESSED_MESSAGE_IDS) > MAX_PROCESSED_IDS:
            PROCESSED_MESSAGE_IDS.popitem(last=False)

    return False

class LocalTestRequest(BaseModel):
    phone: str = "whatsapp:+919542932929"
    message: str

@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "mock_calendar_mode": calendar_service.mock_mode
    }

@app.api_route("/check-reminders", methods=["GET", "POST"])
def trigger_reminders():
    """
    Checks Google Calendar for appointments starting in ~30 minutes and sends WhatsApp reminders.
    Can also be pinged every 5 minutes by an external cron (e.g., cron-job.org) on Render free tier.
    """
    return process_upcoming_reminders()

@app.get("/privacy", response_class=HTMLResponse)
def privacy_policy():
    """Serves a simple Privacy Policy page for Meta App Review / Publish requirements."""
    return """
    <!DOCTYPE html>
    <html>
    <head><title>Privacy Policy - Toni&amp;Guy Essensuals</title></head>
    <body style="font-family: Arial, sans-serif; max-width: 720px; margin: 40px auto; line-height: 1.6; color: #222;">
        <h1>Privacy Policy</h1>
        <p><strong>Toni&amp;Guy Essensuals</strong> uses WhatsApp solely to help customers view salon services, select stylists, and schedule appointments.</p>
        <h2>Information We Collect</h2>
        <ul>
            <li>Your name, phone number, selected services, preferred stylist, and appointment date/time.</li>
        </ul>
        <h2>How We Use Information</h2>
        <ul>
            <li>To confirm and manage your salon appointment on our scheduling calendar.</li>
            <li>We do not sell or share your personal information with third parties.</li>
        </ul>
        <h2>Contact</h2>
        <p>To request deletion of your booking data, please message our WhatsApp business number.</p>
    </body>
    </html>
    """

# ==========================================================
# Meta WhatsApp Cloud API Webhook Verification (GET)
# ==========================================================
@app.get("/webhook")
async def verify_meta_webhook(
    hub_mode: Optional[str] = Query(None, alias="hub.mode"),
    hub_challenge: Optional[str] = Query(None, alias="hub.challenge"),
    hub_verify_token: Optional[str] = Query(None, alias="hub.verify_token")
):
    """Handles Meta Cloud API Webhook verification."""
    if hub_mode == "subscribe" and hub_verify_token == VERIFY_TOKEN:
        logger.info("Meta webhook verified successfully!")
        return Response(content=hub_challenge, media_type="text/plain")
    return Response(content="Verification failed", status_code=403)

# ==========================================================
# Inbound Webhook (Twilio Form OR Meta Cloud API JSON)
# ==========================================================
@app.post("/webhook")
async def handle_inbound_webhook(request: Request, background_tasks: BackgroundTasks):
    content_type = request.headers.get("content-type", "")

    # 1. Handle Meta WhatsApp Cloud API (JSON format)
    if "application/json" in content_type:
        try:
            body = await request.json()
            logger.info(f"Incoming Meta Cloud API JSON: {json.dumps(body)[:200]}")

            entries = body.get("entry", [])
            for entry in entries:
                for change in entry.get("changes", []):
                    value = change.get("value", {})
                    messages = value.get("messages", [])

                    for msg in messages:
                        if _should_skip_message(msg):
                            continue

                        sender = msg.get("from")
                        user_phone = f"whatsapp:+{sender}"

                        # Check if message is an interactive reply (Flow nfm_reply OR button_reply)
                        if msg.get("type") == "interactive":
                            interactive = msg.get("interactive", {})
                            itype = interactive.get("type")
                            if itype == "nfm_reply":
                                nfm_reply = interactive.get("nfm_reply", {})
                                response_json_str = nfm_reply.get("response_json", "{}")
                                flow_data = json.loads(response_json_str)
                                logger.info(f"Queuing Flow response from {user_phone}: {flow_data}")

                                background_tasks.add_task(process_flow_response, user_phone, flow_data, True)
                                return JSONResponse(content={"status": "flow_accepted"})

                            if itype == "button_reply":
                                button_id = interactive.get("button_reply", {}).get("id", "")
                                logger.info(f"Queuing button action '{button_id}' from {user_phone}")
                                background_tasks.add_task(handle_booking_action, user_phone, button_id, True)
                                return JSONResponse(content={"status": "action_queued"})

                        # Text message: check for reschedule/cancel commands or launch booking Flow
                        if msg.get("type") == "text":
                            text_body = (msg.get("text", {}).get("body") or "").strip().lower()
                            if text_body in ["reschedule", "reschedule appointment"]:
                                logger.info(f"Queuing text reschedule for {sender}...")
                                background_tasks.add_task(handle_booking_action, user_phone, "reschedule", True)
                                return JSONResponse(content={"status": "reschedule_queued"})
                            if text_body in ["cancel", "cancel appointment"]:
                                logger.info(f"Queuing text cancel for {sender}...")
                                background_tasks.add_task(handle_booking_action, user_phone, "cancel", True)
                                return JSONResponse(content={"status": "cancel_queued"})

                            logger.info(f"Queuing WhatsApp Flow for {sender}...")
                            background_tasks.add_task(send_meta_flow, sender)
                            return JSONResponse(content={"status": "flow_queued"})

            return JSONResponse(content={"status": "ok"})
        except Exception as e:
            logger.error(f"Error handling Meta JSON webhook: {e}")
            return JSONResponse(content={"error": str(e)}, status_code=500)

    # 2. Handle Twilio Form Data
    try:
        form = await request.form()
        From = form.get("From", "")
        Body = form.get("Body", "")

        logger.info(f"Incoming Twilio message from {From}: '{Body}'")

        # Also trigger the official WhatsApp Flow via Meta Cloud API to the sender's phone!
        cleaned_number = From.replace("whatsapp:+", "").replace("whatsapp:", "")
        send_meta_flow(cleaned_number)

        res = conversation_manager.process_message(user_phone=From, message_body=Body)
        reply_text = res["reply"] if isinstance(res, dict) else res

        twiml_xml = create_twiml_response(reply_text)
        return Response(content=twiml_xml, media_type="application/xml")
    except Exception as e:
        logger.error(f"Error handling Twilio webhook: {e}")
        return Response(content="<Response></Response>", media_type="application/xml")

# ==========================================================
# Testing Endpoints
# ==========================================================
@app.post("/test-chat")
async def test_chat_api(req: LocalTestRequest):
    result = conversation_manager.process_message(req.phone, req.message)
    reply_text = result["reply"] if isinstance(result, dict) else result
    return {
        "user_phone": req.phone,
        "input_message": req.message,
        "reply": reply_text
    }

@app.post("/test-flow")
async def test_flow_api(flow_data: Dict[str, Any], phone: str = "whatsapp:+919542932929"):
    """
    Simulates what happens when a customer completes the WhatsApp Flow and taps 'Confirm Appointment'.
    """
    confirmation = process_flow_response(phone, flow_data)
    return {
        "status": "success",
        "confirmation": confirmation
    }

@app.get("/flow-payload")
def get_flow_payload(phone: str = "919542932929", flow_id: str = DEFAULT_FLOW_ID):
    """Returns the WhatsApp interactive message payload to launch the Flow."""
    return build_flow_interactive_message(phone, flow_id)

if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=False)
