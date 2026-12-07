# 📦 How to Zip & Share This Project With Your Friend

Follow this quick guide when preparing the `.zip` file so your friend can set up and run the bot without issues.

---

## 🚫 What to EXCLUDE When Zipping (Keep it Clean & Secure)

Do **NOT** include the following folders/files in the zip:
1. **`venv/`** *(Virtual environment is several hundred MB and only works on your specific machine; your friend will create their own in 10 seconds).*
2. **`__pycache__/`** *(Auto-generated compiled Python files).*
3. **`token.json`** *(Your personal Google Calendar login token; your friend will generate their own).*
4. **`.env`** *(Your personal secret tokens; your friend will use `.env.example`).*

---

## ✅ What to INCLUDE in the Zip

Ensure the zip contains all the core project files:
- `main.py`
- `meta_service.py`
- `flow_service.py`
- `calendar_service.py`
- `create_3screen_flow.py`
- `setup_calendar_oauth.py`
- `clear_calendar.py`
- `send_flow_message.py`
- `config.py`
- `services.py`
- `conversation_manager.py`
- `twilio_service.py`
- `requirements.txt`
- `.env.example`
- `README.md`
- `credentials.json` *(optional: you can include this if sharing the same Google Cloud test app, or let them download their own)*

---

## ⚡ 5-Minute Quick Setup Checklist for Your Friend

When your friend unzips the folder on their machine, they only need to run these 6 simple steps (full details are in `README.md`):

```bash
# 1. Create and activate virtual environment
python -m venv venv
.\venv\Scripts\activate      # Windows (or: source venv/bin/activate on Mac/Linux)

# 2. Install dependencies
pip install -r requirements.txt

# 3. Create .env from template
copy .env.example .env       # Windows (or: cp .env.example .env on Mac/Linux)

# 4. Authorize Google Calendar
python setup_calendar_oauth.py

# 5. Build and publish WhatsApp Flow to Meta
python create_3screen_flow.py
# (Copy the generated THREE_SCREEN_FLOW_ID into .env as META_FLOW_ID)

# 6. Start the server & ngrok
python main.py
# In another terminal:
ngrok http 8000
```
Then configure the ngrok URL in **Meta Developer Dashboard > WhatsApp > Configuration** (Verify Token: `toniguy_webhook_token`), subscribe to `messages`, and test!
