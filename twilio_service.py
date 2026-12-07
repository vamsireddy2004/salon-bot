import logging
from typing import Optional
from twilio.twiml.messaging_response import MessagingResponse
from twilio.rest import Client

from config import TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN, TWILIO_PHONE_NUMBER

logger = logging.getLogger(__name__)

def create_twiml_response(reply_text: str) -> str:
    """Creates a standard TwiML XML response for Twilio WhatsApp webhook."""
    resp = MessagingResponse()
    resp.message(reply_text)
    return str(resp)

def send_whatsapp_message(to_phone: str, message_text: str) -> Optional[str]:
    """
    Sends an outbound WhatsApp message using the Twilio REST Client.
    to_phone should be in format 'whatsapp:+1234567890'.
    """
    if not TWILIO_ACCOUNT_SID or not TWILIO_AUTH_TOKEN:
        logger.warning("Twilio credentials not configured. Skipping REST message send.")
        return None

    try:
        client = Client(TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN)
        # Ensure to_phone has whatsapp: prefix
        if not to_phone.startswith("whatsapp:"):
            to_phone = f"whatsapp:{to_phone}"

        msg = client.messages.create(
            from_=TWILIO_PHONE_NUMBER,
            to=to_phone,
            body=message_text
        )
        logger.info(f"Sent WhatsApp message SID: {msg.sid}")
        return msg.sid
    except Exception as e:
        logger.error(f"Failed to send Twilio message: {e}")
        return None
