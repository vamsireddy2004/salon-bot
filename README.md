# ✂️ Toni&Guy Essensuals WhatsApp Appointment Booking Bot 💈

A complete, production-ready WhatsApp Appointment Booking system built for **Toni&Guy Essensuals Rajahmundry** (`Hair • Beauty • Transformation • Prakash Nagar, Rajahmundry`).

This bot combines **FastAPI**, **Meta WhatsApp Cloud API**, **Native WhatsApp Flows (v7.3)**, and **Google Calendar API** with multi-stylist color coding and real-time slot conflict prevention.

---

## 🌟 Architecture & Features

```mermaid
flowchart LR
    A["Customer on WhatsApp"] -->|"Sends 'Hi' or 'Book'"| B["Meta WhatsApp Cloud API"]
    B -->|Webhook POST /webhook| C["FastAPI Server (main.py)"]
    C -->|"Sends 3-Screen Native Flow"| A
    A -->|"Fills Name, Gender, Date, Stylist & Slot"| B
    B -->|"Delivers Flow Payload (nfm_reply)"| C
    C -->|"Checks Busy Slots & Inserts Event"| D["Google Calendar API"]
    C -->|"Sends Confirmation Card"| A
```

### 📱 1-Flow 3-Screen Interactive Experience
- **Screen 1 (`CUSTOMER_DETAILS_SCREEN`)**:
  - Full Name input
  - Category / Gender selection (`👨 Male`, `👩 Female`, `🧒 Kids`)
  - Appointment Date selection (`Today`, `Tomorrow`, or `Other Date`)
  - **Dynamic Date Picker**: Only appears when `Other Date` is chosen, strictly mandatory, and restricted to years **2026** and **2027**.
- **Screen 2 (`SERVICES_AND_STYLIST_SCREEN`)**:
  - **Services filtered strictly by Gender**: Male services appear for Male, Female services for Female, and Kids services for Kids.
  - **Stylists filtered by Gender**:
    - **Male & Kids Stylists**: Aarav Sharma, Rohan Verma, Simran Kaur, or "No Preference".
    - **Female Exclusive Stylists**: 3 dedicated women stylists (Ananya Kapoor, Priya Malhotra, Neha Khanna) appear exclusively when Female is selected.
- **Screen 3 (`TIME_SLOT_SCREEN`)**:
  - Directly queries Google Calendar in real time and displays **only the open, unbooked time slots** for the chosen stylist.
  - Tapping **Confirm Appointment ✅** books the event into Google Calendar with that stylist's specific color and sends the customer an instant WhatsApp confirmation card.

### 🎨 Stylist Directory & Google Calendar Event Colors
All stylists share a single Google Calendar (`primary`), distinguished automatically by event color:

| Stylist | Role | Exclusive Gender | Calendar Color | Google Color ID |
| :--- | :--- | :--- | :--- | :--- |
| **Aarav Sharma** | Senior Hair & Styling Director | Male / Kids / General | 🔵 Bold Blue | `"9"` (Blueberry) |
| **Rohan Verma** | Master Grooming & Treatment Expert | Male / Kids / General | 🟢 Basil Green | `"10"` (Basil) |
| **Simran Kaur** | Creative Hair & Styling Specialist | Male / Kids / General | 🔴 Tomato Red | `"11"` (Tomato) |
| **Ananya Kapoor** | Senior Women's Hair & Keratin Director | 👩 Female Only | 🟣 Grape Purple | `"3"` (Grape) |
| **Priya Malhotra** | Bridal, Facial & Skin Transformation Expert | 👩 Female Only | 🌸 Flamingo Pink | `"4"` (Flamingo) |
| **Neha Khanna** | Creative Beauty, Spa & Styling Specialist | 👩 Female Only | 🟠 Tangerine Orange | `"6"` (Tangerine) |

---

## 📋 Prerequisites

Before starting, ensure you have the following installed:
1. **Python 3.10+**: Download from [python.org](https://www.python.org/) *(make sure to check "Add Python to PATH" during installation)*.
2. **ngrok**: Free public tunnel tool. Download from [ngrok.com](https://ngrok.com/).
3. **Meta Developer Account**: Access to [Meta for Developers](https://developers.facebook.com/).
4. **Google Cloud Account**: Access to [Google Cloud Console](https://console.cloud.google.com/) for Google Calendar API.

---

## 🚀 Step-by-Step Setup Guide

### Step 1: Extract the Project & Create Virtual Environment

1. Unzip the project folder to your desired location (e.g., `C:\saloon` or `~/saloon`).
2. Open a terminal (PowerShell or Bash) in that folder:
   ```powershell
   cd saloon
   ```
3. Create and activate a Python virtual environment:
   - **Windows (PowerShell)**:
     ```powershell
     python -m venv venv
     .\venv\Scripts\Activate.ps1
     ```
     *(If PowerShell gives a script execution policy error, run `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass` first).*
   - **macOS / Linux**:
     ```bash
     python3 -m venv venv
     source venv/bin/activate
     ```
4. Install all required dependencies:
   ```bash
   pip install -r requirements.txt
   ```

---

### Step 2: Configure Google Calendar API

The bot checks real-time calendar availability and creates color-coded appointments.

#### Recommended Setup: OAuth 2.0 Desktop Client
1. Open [Google Cloud Console](https://console.cloud.google.com/).
2. Create a new project (e.g., `ToniGuy-Salon-Bot`).
3. Enable the **Google Calendar API**:
   - Go to **APIs & Services > Library**.
   - Search for **Google Calendar API** and click **Enable**.
4. Configure the **OAuth Consent Screen**:
   - Go to **APIs & Services > OAuth consent screen**.
   - Choose **External** and fill in your app name and your email.
   - Under **Test Users**, add your personal Gmail address (the one whose calendar you want to use).
5. Create OAuth Credentials:
   - Go to **APIs & Services > Credentials > Create Credentials > OAuth client ID**.
   - Application type: **Desktop app**. Name: `Salon Bot Desktop Client`.
   - Click **Create**, then click **Download JSON**.
   - Rename the downloaded file to **`credentials.json`** and place it in the project root folder (`saloon/credentials.json`).
6. Run the local OAuth authorization script:
   ```bash
   python setup_calendar_oauth.py
   ```
   - A browser window will open asking you to sign in with your Google account and allow calendar permissions.
   - Once authorized, it creates **`token.json`** automatically in your project folder!

---

### Step 3: Configure Meta WhatsApp Cloud API

1. Go to [Meta for Developers](https://developers.facebook.com/) and click **My Apps > Create App**.
2. Select **Other > Business**, name your app (e.g., `Salon Booking Bot`), and click **Create App**.
3. Under **Add products to your app**, locate **WhatsApp** and click **Set up**.
4. Go to **WhatsApp > API Setup** in the left sidebar:
   - Copy the **Phone number ID** (e.g., `1440257122504326`).
   - Copy the **WhatsApp Business Account ID (WABA ID)** (e.g., `1119006574048526`).
   - Copy the **Temporary Access Token** (or create a permanent System User Token under Business Settings > System Users with `whatsapp_business_messaging` permission).
5. Under **"To" (Recipient Phone Number)**:
   - Click **Manage phone number list** and add your own WhatsApp phone number (with country code, e.g. `919876543210`).
   - Enter the verification code received on WhatsApp.

---

### Step 4: Configure `.env` File

Copy `.env.example` to `.env`:
- **Windows**:
  ```powershell
  copy .env.example .env
  ```
- **macOS / Linux**:
  ```bash
  cp .env.example .env
  ```

Open `.env` in an editor and fill in your credentials:
```env
# Meta WhatsApp Cloud API Configuration
META_PHONE_NUMBER_ID=your_meta_phone_number_id_here
META_WABA_ID=your_meta_waba_id_here
META_ACCESS_TOKEN=your_meta_access_token_here
META_VERIFY_TOKEN=toniguy_webhook_token

# The Flow ID will be generated in Step 5:
META_FLOW_ID=

# Google Calendar Configuration
GOOGLE_CALENDAR_ID=primary
TIMEZONE=Asia/Kolkata

# Salon Operating Hours
OPENING_HOUR=9
CLOSING_HOUR=20
SLOT_INTERVAL_MINUTES=30
```

---

### Step 5: Build and Publish the WhatsApp Flow

You do not need to manually configure screens inside Meta's Flow Builder. The included script builds, validates against Meta's Flow schema, uploads, and publishes the complete 3-screen Flow automatically!

Run:
```bash
python create_3screen_flow.py
```

Expected output:
```text
Created flow: {'id': '1106027855477616', 'success': True, 'validation_errors': []}
Upload: 200 {"success":true,"validation_errors":[]}
Publish: 200 {"success":true}
THREE_SCREEN_FLOW_ID=1106027855477616
```

Copy the generated `THREE_SCREEN_FLOW_ID` into your `.env` file:
```env
META_FLOW_ID=1106027855477616
```

---

### Step 6: Start the Server & Expose Webhook via ngrok

You need two terminal windows:

#### Terminal 1: Run the FastAPI Server
```bash
python main.py
```
*The server will start listening on `http://localhost:8000`.*

#### Terminal 2: Start the ngrok Tunnel
In a new terminal window:
```bash
ngrok http 8000
```
Copy your forwarding URL (e.g. `https://your-domain.ngrok-free.app`).

---

### Step 7: Configure the Meta Webhook

1. In the [Meta Developer Dashboard](https://developers.facebook.com/), go to **WhatsApp > Configuration** in the left menu.
2. Under **Webhook**, click **Edit**:
   - **Callback URL**: Enter `https://your-domain.ngrok-free.app/webhook`
   - **Verify Token**: Enter `toniguy_webhook_token` *(must match `META_VERIFY_TOKEN` in your `.env`)*
   - Click **Verify and save**.
3. Under **Webhook fields**, click **Manage**:
   - Find **`messages`** and click **Subscribe**.

---

## 🧪 Testing the Bot

### Option 1: Live on WhatsApp (Standard Flow)
1. From your verified phone number, send **`Hi`** or **`Book`** to your Meta test WhatsApp number.
2. The bot responds with the Toni&Guy welcome card and the **Choose Service** button.
3. Tap **Choose Service**:
   - **Screen 1**: Enter your name, choose Gender, and pick a Date (`Today`, `Tomorrow`, or `Other Date`).
   - **Screen 2**: Choose services (filtered by Gender) and pick a Stylist (Male stylists for Male/Kids, or exclusive women stylists for Female).
   - **Screen 3**: Select an open time slot from Google Calendar and tap **Confirm Appointment ✅**.
4. You will immediately receive a confirmed booking WhatsApp message, and the color-coded event will appear on your Google Calendar!

### Option 2: Send Direct Flow via CLI
To push the Flow message directly to any verified number without waiting for them to say "Hi":
```bash
python send_flow_message.py 919876543210
```

### Option 3: Built-in Web Simulator
Open your browser and navigate to:
👉 **[http://localhost:8000](http://localhost:8000)**
You can test the conversational state machine directly in your browser.

---

## 📁 Key File Reference

| File | Purpose |
| :--- | :--- |
| `main.py` | FastAPI application, Meta webhook endpoint (`/webhook`), health checks, and in-browser chat UI. |
| `create_3screen_flow.py` | Complete declarative JSON definition and automated publisher for the 3-Screen WhatsApp Flow. |
| `meta_service.py` | Handles sending interactive WhatsApp Flow messages, text notifications, and slot building. |
| `flow_service.py` | Processes the submitted Flow payload (`nfm_reply`), computes bill totals, and triggers calendar booking. |
| `calendar_service.py` | Google Calendar API integration, free/busy interval filtering, and color-coded event creation. |
| `setup_calendar_oauth.py` | One-click OAuth 2.0 authorization helper to generate `token.json`. |
| `clear_calendar.py` | Helper script to clear test appointments from Google Calendar. |
| `send_flow_message.py` | CLI utility to send the booking Flow to any test recipient number. |
| `config.py` | Loads environment variables and salon operational parameters. |
| `.env.example` | Template of required environment variables. |

---

## 🔧 Useful Maintenance Commands

- **Clear all test appointments from calendar**:
  ```bash
  python clear_calendar.py
  ```
- **Check calendar connectivity**:
  ```bash
  python setup_calendar_oauth.py
  ```
- **Send flow to test number**:
  ```bash
  python send_flow_message.py <PHONE_NUMBER_WITH_COUNTRY_CODE>
  ```

---

## ❓ Troubleshooting & FAQs

### 1. `(#131005) Access denied` or `OAuthException`
- **Cause**: Meta's temporary access tokens expire every 24 hours.
- **Solution**: Go to Meta Developer Dashboard > WhatsApp > API Setup, copy the fresh token, paste it into `META_ACCESS_TOKEN` in `.env`, and restart. For production, create a permanent **System User Token** in Meta Business Manager.

### 2. Message sent but not received on phone
- **Cause**: In Meta Developer Sandbox mode, recipient numbers must be added under **API Setup > Manage phone number list**.
- **Solution**: Add the phone number to the verified list, and send "Hi" from that phone to the test number to initiate the 24-hour customer service window.

### 3. Date picker not showing
- In Screen 1, the date picker is conditionally rendered: it only appears when **"Other Date"** is selected.

### 4. Port 8000 already in use
- Kill any existing process running on port 8000:
  - Windows: `Get-Process python | Stop-Process` or `Stop-Process -Id (Get-NetTCPConnection -LocalPort 8000).OwningProcess`
  - Linux/Mac: `lsof -ti :8000 | xargs kill -9`
