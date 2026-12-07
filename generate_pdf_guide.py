"""
Generates a professional PDF setup guide for the Toni&Guy WhatsApp Cloud API & Flow Booking Bot.
"""

import sys
import io
from pathlib import Path
from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.lib.units import inch
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, KeepTogether, HRFlowable
)
from reportlab.pdfgen import canvas

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

class NumberedCanvas(canvas.Canvas):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._saved_page_states = []

    def showPage(self):
        self._saved_page_states.append(dict(self.__dict__))
        self._startPage()

    def save(self):
        num_pages = len(self._saved_page_states)
        for state in self._saved_page_states:
            self.__dict__.update(state)
            self.draw_page_decorations(num_pages)
            super().showPage()
        super().save()

    def draw_page_decorations(self, page_count):
        self.saveState()
        self.setFont("Helvetica", 9)
        self.setFillColor(colors.HexColor("#666666"))
        
        # Header (pages > 1)
        if self._pageNumber > 1:
            self.drawString(54, letter[1] - 36, "Toni&Guy Essensuals — WhatsApp Cloud API & Flow Setup Guide")
            self.setStrokeColor(colors.HexColor("#D1D5DB"))
            self.setLineWidth(0.5)
            self.line(54, letter[1] - 42, letter[0] - 54, letter[1] - 42)

        # Footer
        page_text = f"Page {self._pageNumber} of {page_count}"
        self.drawRightString(letter[0] - 54, 32, page_text)
        self.drawString(54, 32, "Confidential — For Internal & Partner Setup")
        self.setStrokeColor(colors.HexColor("#D1D5DB"))
        self.setLineWidth(0.5)
        self.line(54, 46, letter[0] - 54, 46)
        
        self.restoreState()


def build_pdf(filename="WhatsApp_Setup_Guide.pdf"):
    pdf_path = Path(__file__).resolve().parent / filename
    doc = SimpleDocTemplate(
        str(pdf_path),
        pagesize=letter,
        leftMargin=54,
        rightMargin=54,
        topMargin=54,
        bottomMargin=54
    )

    styles = getSampleStyleSheet()

    # Custom styles
    primary_color = colors.HexColor("#1E3A8A")   # Navy
    accent_color = colors.HexColor("#0D9488")    # Teal
    dark_gray = colors.HexColor("#1F2937")
    light_bg = colors.HexColor("#F3F4F6")
    code_bg = colors.HexColor("#1E293B")

    title_style = ParagraphStyle(
        'DocTitle',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=24,
        leading=28,
        textColor=primary_color,
        alignment=0,
        spaceAfter=4
    )
    subtitle_style = ParagraphStyle(
        'DocSubtitle',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=12,
        leading=16,
        textColor=accent_color,
        spaceAfter=15
    )
    h1_style = ParagraphStyle(
        'Heading1_Custom',
        parent=styles['Heading1'],
        fontName='Helvetica-Bold',
        fontSize=15,
        leading=19,
        textColor=primary_color,
        spaceBefore=14,
        spaceAfter=6,
        keepWithNext=True
    )
    h2_style = ParagraphStyle(
        'Heading2_Custom',
        parent=styles['Heading2'],
        fontName='Helvetica-Bold',
        fontSize=12,
        leading=16,
        textColor=accent_color,
        spaceBefore=10,
        spaceAfter=4,
        keepWithNext=True
    )
    body_style = ParagraphStyle(
        'Body_Custom',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=9.5,
        leading=13.5,
        textColor=dark_gray,
        spaceAfter=6
    )
    bullet_style = ParagraphStyle(
        'Bullet_Custom',
        parent=body_style,
        leftIndent=15,
        bulletIndent=6,
        spaceAfter=3
    )
    code_style = ParagraphStyle(
        'Code_Custom',
        parent=styles['Normal'],
        fontName='Courier',
        fontSize=8.5,
        leading=11.5,
        textColor=colors.white,
        spaceAfter=0
    )
    callout_style = ParagraphStyle(
        'Callout_Text',
        parent=body_style,
        fontSize=9,
        leading=13,
        textColor=colors.HexColor("#1E3A8A")
    )
    table_cell = ParagraphStyle(
        'TableCell',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=8.5,
        leading=11.5,
        textColor=dark_gray
    )
    table_cell_bold = ParagraphStyle(
        'TableCellBold',
        parent=table_cell,
        fontName='Helvetica-Bold',
        textColor=primary_color
    )

    story = []

    # Title block
    story.append(Paragraph("✂️ Toni&Guy Essensuals Rajahmundry", title_style))
    story.append(Paragraph("<b>WhatsApp Cloud API & 3-Screen Native Flow Setup Guide</b>", subtitle_style))
    story.append(HRFlowable(width="100%", thickness=1.5, color=primary_color, spaceAfter=14))

    # Executive Overview
    story.append(Paragraph(
        "This guide walks through configuring and deploying the <b>Toni&Guy WhatsApp Appointment Booking Bot</b>. "
        "The application integrates Meta WhatsApp Cloud API (v21.0), WhatsApp Flows (v7.3), FastAPI, and Google Calendar API "
        "to deliver a seamless 3-screen interactive booking experience with real-time multi-stylist schedule sync.",
        body_style
    ))
    story.append(Spacer(1, 8))

    # SECTION 1
    story.append(Paragraph("1. Meta WhatsApp Cloud API Setup", h1_style))
    story.append(Paragraph(
        "Follow these steps to obtain your WhatsApp Cloud API credentials from Meta for Developers:",
        body_style
    ))
    story.append(Paragraph("<b>Step 1.1 — Create a Meta Developer App:</b>", h2_style))
    story.append(Paragraph("1. Go to <b>https://developers.facebook.com/</b> and log in with your Facebook account.", bullet_style))
    story.append(Paragraph("2. Click <b>My Apps</b> &gt; <b>Create App</b>.", bullet_style))
    story.append(Paragraph("3. Select <b>Other</b> as use case, click Next, and choose <b>Business</b> as the app type.", bullet_style))
    story.append(Paragraph("4. Name your app (e.g. <code>Toni&Guy Booking Bot</code>) and click <b>Create app</b>.", bullet_style))

    story.append(Paragraph("<b>Step 1.2 — Add WhatsApp Product:</b>", h2_style))
    story.append(Paragraph("1. In your App Dashboard, scroll to <b>Add products to your app</b>.", bullet_style))
    story.append(Paragraph("2. Find <b>WhatsApp</b> and click <b>Set up</b>.", bullet_style))
    story.append(Paragraph("3. In the left menu, navigate to <b>WhatsApp &gt; API Setup</b>.", bullet_style))

    story.append(Paragraph("<b>Step 1.3 — Copy Credentials:</b>", h2_style))
    story.append(Paragraph("On the <b>API Setup</b> page, locate and copy the following 3 values:", body_style))

    cred_data = [
        [Paragraph("<b>Parameter</b>", table_cell_bold), Paragraph("<b>Where to Find in Meta Portal</b>", table_cell_bold), Paragraph("<b>.env Variable</b>", table_cell_bold)],
        [Paragraph("<b>Phone Number ID</b>", table_cell), Paragraph("Under <i>Phone number ID</i> (e.g. <code>1440257122504326</code>)", table_cell), Paragraph("<code>META_PHONE_NUMBER_ID</code>", table_cell)],
        [Paragraph("<b>WABA ID</b>", table_cell), Paragraph("Under <i>WhatsApp Business Account ID</i> (e.g. <code>1119006574048526</code>)", table_cell), Paragraph("<code>META_WABA_ID</code>", table_cell)],
        [Paragraph("<b>Access Token</b>", table_cell), Paragraph("Click <i>Generate access token</i> under Step 1", table_cell), Paragraph("<code>META_ACCESS_TOKEN</code>", table_cell)],
        [Paragraph("<b>Webhook Verify Token</b>", table_cell), Paragraph("A secret password you choose (default: <code>toniguy_webhook_token</code>)", table_cell), Paragraph("<code>META_VERIFY_TOKEN</code>", table_cell)],
    ]
    t = Table(cred_data, colWidths=[110, 240, 150])
    t.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), colors.HexColor("#E2E8F0")),
        ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor("#CBD5E1")),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
        ('TOPPADDING', (0,0), (-1,-1), 4),
        ('BOTTOMPADDING', (0,0), (-1,-1), 4),
    ]))
    story.append(t)
    story.append(Spacer(1, 8))

    story.append(Paragraph("<b>Step 1.4 — Add Test Recipient Phone Numbers:</b>", h2_style))
    story.append(Paragraph("1. Still on the <b>API Setup</b> page, locate the <b>To</b> recipient dropdown.", bullet_style))
    story.append(Paragraph("2. Click <b>Manage phone number list</b>.", bullet_style))
    story.append(Paragraph("3. Add your mobile number with country code (e.g. <code>+91 99890 11117</code>).", bullet_style))
    story.append(Paragraph("4. Meta sends a 6-digit verification code on WhatsApp. Enter it to verify.", bullet_style))

    callout_box = [
        [Paragraph("💡 <b>Important (24-Hour Messaging Window):</b> In Meta test sandbox mode, you must send <b>'Hi'</b> from your test phone to the Meta test business number (<code>+1 555-179-5371</code>) once every 24 hours to open the conversation window.", callout_style)]
    ]
    cb = Table(callout_box, colWidths=[500])
    cb.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), colors.HexColor("#EFF6FF")),
        ('BOX', (0,0), (-1,-1), 1, colors.HexColor("#93C5FD")),
        ('TOPPADDING', (0,0), (-1,-1), 6),
        ('BOTTOMPADDING', (0,0), (-1,-1), 6),
        ('LEFTPADDING', (0,0), (-1,-1), 8),
        ('RIGHTPADDING', (0,0), (-1,-1), 8),
    ]))
    story.append(cb)
    story.append(Spacer(1, 10))

    # SECTION 2
    story.append(Paragraph("2. Deploying the 3-Screen Native WhatsApp Flow", h1_style))
    story.append(Paragraph(
        "WhatsApp Flows allow interactive native UI screens directly inside WhatsApp without external websites. "
        "The bot includes an automated publisher (<code>create_3screen_flow.py</code>) that validates and uploads the JSON asset via Graph API.",
        body_style
    ))

    flow_screens = [
        [Paragraph("<b>Screen ID</b>", table_cell_bold), Paragraph("<b>Screen Name</b>", table_cell_bold), Paragraph("<b>Key Features</b>", table_cell_bold)],
        [Paragraph("<code>CUSTOMER_DETAILS_SCREEN</code>", table_cell), Paragraph("Step 1: Details & Date", table_cell), Paragraph("Customer Name, Gender (Male/Female/Kids), Date selection (Today, Tomorrow, or Other Date with calendar restricted to 2026/2027).", table_cell)],
        [Paragraph("<code>SERVICES_AND_STYLIST_SCREEN</code>", table_cell), Paragraph("Step 2: Services & Stylist", table_cell), Paragraph("Services filtered by selected Gender. Male/Kids stylists (Aarav, Rohan, Simran) or 3 Exclusive Women's Stylists (Ananya, Priya, Neha).", table_cell)],
        [Paragraph("<code>TIME_SLOT_SCREEN</code>", table_cell), Paragraph("Step 3: Available Slot", table_cell), Paragraph("Displays live available slots from Google Calendar for the chosen stylist. Clicking Confirm books the event instantly.", table_cell)],
    ]
    t2 = Table(flow_screens, colWidths=[140, 110, 250])
    t2.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), colors.HexColor("#E2E8F0")),
        ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor("#CBD5E1")),
        ('VALIGN', (0,0), (-1,-1), 'TOP'),
        ('TOPPADDING', (0,0), (-1,-1), 4),
        ('BOTTOMPADDING', (0,0), (-1,-1), 4),
    ]))
    story.append(t2)
    story.append(Spacer(1, 8))

    story.append(Paragraph("<b>How to Publish the Flow:</b>", h2_style))
    story.append(Paragraph("Run the publisher script from your terminal:", body_style))

    code_box1 = [
        [Paragraph("<font face='Courier'>python create_3screen_flow.py</font>", code_style)]
    ]
    c1 = Table(code_box1, colWidths=[500])
    c1.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), code_bg),
        ('TOPPADDING', (0,0), (-1,-1), 6),
        ('BOTTOMPADDING', (0,0), (-1,-1), 6),
        ('LEFTPADDING', (0,0), (-1,-1), 8),
        ('RIGHTPADDING', (0,0), (-1,-1), 8),
    ]))
    story.append(c1)
    story.append(Spacer(1, 6))

    story.append(Paragraph(
        "The script will create the Flow, upload <code>flow.json</code>, validate with 0 errors, and publish. "
        "Copy the output <code>THREE_SCREEN_FLOW_ID</code> into your <code>.env</code> file under <code>META_FLOW_ID=...</code>.",
        body_style
    ))
    story.append(Spacer(1, 10))

    # SECTION 3
    story.append(Paragraph("3. Google Calendar & Stylist Color-Coding Setup", h1_style))
    story.append(Paragraph(
        "All appointments are synced to a single Google Calendar. Each stylist is assigned a distinctive color ID so "
        "salon staff can identify schedules at a glance:",
        body_style
    ))

    stylist_table = [
        [Paragraph("<b>Stylist Name</b>", table_cell_bold), Paragraph("<b>Specialty / Category</b>", table_cell_bold), Paragraph("<b>Calendar Color</b>", table_cell_bold), Paragraph("<b>Color ID</b>", table_cell_bold)],
        [Paragraph("Aarav Sharma", table_cell), Paragraph("Senior Hair Director (Male/Kids)", table_cell), Paragraph("🔵 Bold Blue (Blueberry)", table_cell), Paragraph("<code>9</code>", table_cell)],
        [Paragraph("Rohan Verma", table_cell), Paragraph("Master Grooming Expert (Male/Kids)", table_cell), Paragraph("🟢 Basil Green (Basil)", table_cell), Paragraph("<code>10</code>", table_cell)],
        [Paragraph("Simran Kaur", table_cell), Paragraph("Creative Hair Specialist (Male/Kids)", table_cell), Paragraph("🔴 Tomato Red (Tomato)", table_cell), Paragraph("<code>11</code>", table_cell)],
        [Paragraph("Ananya Kapoor", table_cell), Paragraph("Women's Hair & Keratin Director (Women)", table_cell), Paragraph("🟣 Grape Purple (Grape)", table_cell), Paragraph("<code>3</code>", table_cell)],
        [Paragraph("Priya Malhotra", table_cell), Paragraph("Bridal, Facial & Skin Expert (Women)", table_cell), Paragraph("🌸 Flamingo Pink (Flamingo)", table_cell), Paragraph("<code>4</code>", table_cell)],
        [Paragraph("Neha Khanna", table_cell), Paragraph("Beauty, Spa & Styling Specialist (Women)", table_cell), Paragraph("🟠 Tangerine Orange", table_cell), Paragraph("<code>6</code>", table_cell)],
    ]
    t3 = Table(stylist_table, colWidths=[100, 180, 140, 80])
    t3.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), colors.HexColor("#E2E8F0")),
        ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor("#CBD5E1")),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
        ('TOPPADDING', (0,0), (-1,-1), 4),
        ('BOTTOMPADDING', (0,0), (-1,-1), 4),
    ]))
    story.append(t3)
    story.append(Spacer(1, 8))

    story.append(Paragraph("<b>Google Calendar Authentication (One-Time Setup):</b>", h2_style))
    story.append(Paragraph("1. In Google Cloud Console, enable <b>Google Calendar API</b> and create an <b>OAuth Desktop App</b> credential.", bullet_style))
    story.append(Paragraph("2. Download the JSON, rename it to <code>credentials.json</code>, and place it in the project root.", bullet_style))
    story.append(Paragraph("3. Run the authorization script:", bullet_style))

    code_box2 = [
        [Paragraph("<font face='Courier'>python setup_calendar_oauth.py</font>", code_style)]
    ]
    c2 = Table(code_box2, colWidths=[500])
    c2.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), code_bg),
        ('TOPPADDING', (0,0), (-1,-1), 6),
        ('BOTTOMPADDING', (0,0), (-1,-1), 6),
        ('LEFTPADDING', (0,0), (-1,-1), 8),
        ('RIGHTPADDING', (0,0), (-1,-1), 8),
    ]))
    story.append(c2)
    story.append(Spacer(1, 6))
    story.append(Paragraph("4. Sign in with your salon's Google account in the browser. It creates <code>token.json</code> automatically.", body_style))
    story.append(Spacer(1, 10))

    # SECTION 4
    story.append(Paragraph("4. Configuring Webhook & Starting the Application", h1_style))
    story.append(Paragraph(
        "Meta sends incoming WhatsApp messages and Flow completions to your webhook via HTTP POST.",
        body_style
    ))
    story.append(Paragraph("<b>Step 4.1 — Start the Server:</b>", h2_style))
    story.append(Paragraph("In Terminal 1, start the FastAPI server:", body_style))

    code_box3 = [
        [Paragraph("<font face='Courier'>python main.py</font>", code_style)]
    ]
    c3 = Table(code_box3, colWidths=[500])
    c3.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), code_bg),
        ('TOPPADDING', (0,0), (-1,-1), 6),
        ('BOTTOMPADDING', (0,0), (-1,-1), 6),
        ('LEFTPADDING', (0,0), (-1,-1), 8),
        ('RIGHTPADDING', (0,0), (-1,-1), 8),
    ]))
    story.append(c3)
    story.append(Spacer(1, 6))

    story.append(Paragraph("<b>Step 4.2 — Start ngrok Tunnel:</b>", h2_style))
    story.append(Paragraph("In Terminal 2, expose your local port 8000 to the internet:", body_style))

    code_box4 = [
        [Paragraph("<font face='Courier'>ngrok http 8000</font>", code_style)]
    ]
    c4 = Table(code_box4, colWidths=[500])
    c4.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), code_bg),
        ('TOPPADDING', (0,0), (-1,-1), 6),
        ('BOTTOMPADDING', (0,0), (-1,-1), 6),
        ('LEFTPADDING', (0,0), (-1,-1), 8),
        ('RIGHTPADDING', (0,0), (-1,-1), 8),
    ]))
    story.append(c4)
    story.append(Spacer(1, 6))
    story.append(Paragraph("Copy the public HTTPS forwarding URL (e.g. <code>https://hatching-subtext-enticing.ngrok-free.dev</code>).", body_style))

    story.append(Paragraph("<b>Step 4.3 — Configure Webhook in Meta Portal:</b>", h2_style))
    story.append(Paragraph("1. In Meta Developer Dashboard, go to <b>WhatsApp &gt; Configuration</b>.", bullet_style))
    story.append(Paragraph("2. Under <b>Webhook</b>, click <b>Edit</b>:", bullet_style))
    story.append(Paragraph("&nbsp;&nbsp;&nbsp;&nbsp;• <b>Callback URL:</b> <code>https://your-ngrok-url/webhook</code>", bullet_style))
    story.append(Paragraph("&nbsp;&nbsp;&nbsp;&nbsp;• <b>Verify Token:</b> <code>toniguy_webhook_token</code> (matches <code>META_VERIFY_TOKEN</code> in <code>.env</code>)", bullet_style))
    story.append(Paragraph("3. Click <b>Verify and save</b>.", bullet_style))
    story.append(Paragraph("4. Under <b>Webhook fields</b>, click <b>Manage</b>, find <b>messages</b>, and click <b>Subscribe</b>.", bullet_style))
    story.append(Spacer(1, 10))

    # SECTION 5
    story.append(Paragraph("5. Testing & Verification", h1_style))
    story.append(Paragraph("You can verify the full booking flow in three ways:", body_style))
    story.append(Paragraph("<b>1. Live WhatsApp Test:</b> Send <i>'Hi'</i> from your verified phone number to <code>+1 555-179-5371</code>. Tap 'Choose Service', complete the 3 screens, and receive your instant confirmation card.", bullet_style))
    story.append(Paragraph("<b>2. CLI Direct Flow Trigger:</b> Run <code>python send_flow_message.py &lt;PHONE_NUMBER&gt;</code> to dispatch the flow card directly to any recipient.", bullet_style))
    story.append(Paragraph("<b>3. In-Browser Web Simulator:</b> Open <b>http://localhost:8000</b> to test the chat state machine in your browser.", bullet_style))
    story.append(Spacer(1, 10))

    # SECTION 6
    story.append(Paragraph("6. Troubleshooting Quick Reference", h1_style))

    trouble_data = [
        [Paragraph("<b>Symptom / Error</b>", table_cell_bold), Paragraph("<b>Cause</b>", table_cell_bold), Paragraph("<b>Solution</b>", table_cell_bold)],
        [Paragraph("<code>(#131005) Access denied</code>", table_cell), Paragraph("Temporary Meta access token expired (24h limit).", table_cell), Paragraph("Regenerate token on Meta API Setup page and update <code>META_ACCESS_TOKEN</code> in <code>.env</code>.", table_cell)],
        [Paragraph("Message sent but not delivered", table_cell), Paragraph("Number not in verified test list or 24h window closed.", table_cell), Paragraph("Add number to test list in Meta portal and send 'Hi' from phone to test number.", table_cell)],
        [Paragraph("Port 8000 already in use", table_cell), Paragraph("A previous instance of python/uvicorn is still running.", table_cell), Paragraph("Run: <code>Get-Process python | Stop-Process</code> on Windows, then restart <code>main.py</code>.", table_cell)],
    ]
    t4 = Table(trouble_data, colWidths=[120, 160, 220])
    t4.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), colors.HexColor("#E2E8F0")),
        ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor("#CBD5E1")),
        ('VALIGN', (0,0), (-1,-1), 'TOP'),
        ('TOPPADDING', (0,0), (-1,-1), 4),
        ('BOTTOMPADDING', (0,0), (-1,-1), 4),
    ]))
    story.append(t4)
    story.append(Spacer(1, 14))

    story.append(HRFlowable(width="100%", thickness=0.5, color=colors.HexColor("#CBD5E1"), spaceAfter=10))
    story.append(Paragraph("<b>Toni&Guy Essensuals Rajahmundry</b> • Prakash Nagar, Rajahmundry • Automated Booking Bot", body_style))

    doc.build(story, canvasmaker=NumberedCanvas)
    print(f"✅ Generated PDF guide: {pdf_path.name}")
    return str(pdf_path)

if __name__ == "__main__":
    build_pdf()
