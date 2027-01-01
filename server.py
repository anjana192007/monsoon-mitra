"""Monsoon Mitra: phone calls through Twilio Conversation Relay."""
import json
import os
import sqlite3

from fastapi import FastAPI, Request, Response, WebSocket, WebSocketDisconnect
from google import genai
from twilio.request_validator import RequestValidator

MODEL = "gemini-3.5-flash-lite"
HOST = os.environ["PUBLIC_HOST"]  # e.g. abc123.ngrok-free.app (no https://)
validator = RequestValidator(os.environ["TWILIO_AUTH_TOKEN"])
DANGER_WORDS = ["power line", "electric", "wire", "trapped", "injured", "drowning"]
GREETING = "Hello, this is Monsoon Mitra. What problem do you want to report?"

INSTRUCTIONS = """
You are Monsoon Mitra, a phone agent that records local problems.
Your words are read aloud, so use short plain sentences with no symbols.
Collect: problem type, location or landmark, and a short description.
Ask one short question at a time. Never invent details.
Urgency: High = danger to people or blocked emergency access.
Medium = major road damage or disruptive waterlogging. Low = minor drainage.
If anyone is in danger, say to move to safety and call 1 1 2.
Repeat the details and ask the caller to confirm.
Only after they say yes, reply with one line starting with REPORT:
followed by JSON with keys type, location, description, urgency.
Do not claim that any authority has been informed.
"""

app = FastAPI()
client = genai.Client()  # reads GEMINI_API_KEY
db = sqlite3.connect("reports.db", check_same_thread=False)
db.execute("""CREATE TABLE IF NOT EXISTS reports (
    id INTEGER PRIMARY KEY, type TEXT, location TEXT, description TEXT,
    urgency TEXT, time TEXT DEFAULT CURRENT_TIMESTAMP)""")


def save(reply):
    text = reply.split("REPORT:", 1)[1]
    report, _ = json.JSONDecoder().raw_decode(text[text.index("{"):])
    with db:
        cursor = db.execute(
            "INSERT INTO reports (type, location, description, urgency) VALUES (?, ?, ?, ?)",
            [str(report.get(k, "")) for k in ("type", "location", "description", "urgency")],
        )
    return cursor.lastrowid


@app.post("/voice")
async def voice(request: Request):
    """Twilio calls this when the phone rings."""
    form = dict(await request.form())
    signature = request.headers.get("x-twilio-signature", "")
    if not validator.validate(f"https://{HOST}/voice", form, signature):
        return Response(status_code=403)
    xml = (f'<Response><Connect><ConversationRelay url="wss://{HOST}/ws" '
           f'language="en-IN" ttsProvider="Google" welcomeGreeting="{GREETING}"/>'
           '</Connect></Response>')
    return Response(xml, media_type="text/xml")


@app.websocket("/ws")
async def conversation(ws: WebSocket):
    signature = ws.headers.get("x-twilio-signature", "")
    if not validator.validate(f"wss://{HOST}/ws", {}, signature):
        await ws.close(code=1008)
        return
    await ws.accept()
    chat = client.aio.chats.create(model=MODEL, config={"system_instruction": INSTRUCTIONS})

    async def say(text):
        await ws.send_json({"type": "text", "token": text, "last": True})

    saved = None
    try:
        while True:
            message = await ws.receive_json()
            if message.get("type") != "prompt":
                continue
            heard = message.get("voicePrompt", "")
            if saved:
                await say(f"Your report number {saved} is saved. You can hang up now.")
                continue
            warning = ""
            if any(word in heard.lower() for word in DANGER_WORDS):
                warning = "Please move to a safe place and call 1 1 2. "
            try:
                reply = (await chat.send_message(heard)).text or ""
                if "REPORT:" in reply:
                    saved = save(reply)
                    reply = f"Your report is saved. Your reference number is {saved}. Goodbye."
            except Exception as error:
                print("Error:", error)
                reply = "Sorry, I had a problem. Please say that again."
            await say(warning + reply)
    except WebSocketDisconnect:
        pass
