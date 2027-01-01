"""Monsoon Mitra: typed chat that saves confirmed reports."""
import json
import sqlite3

from google import genai

MODEL = "gemini-3.5-flash-lite"
DANGER_WORDS = ["power line", "electric", "wire", "trapped", "injured", "drowning"]

INSTRUCTIONS = """
You are Monsoon Mitra, a phone agent that records local problems.
Collect: problem type, location or landmark, and a short description.
Ask one short question at a time. Never invent details.
Urgency: High = danger to people or blocked emergency access.
Medium = major road damage or disruptive waterlogging. Low = minor drainage.
If anyone is in danger, say to move to safety and call 112.
Repeat the details and ask the caller to confirm.
Only after they say yes, reply with one line starting with REPORT:
followed by JSON with keys type, location, description, urgency.
Do not claim that any authority has been informed.
"""

db = sqlite3.connect("reports.db")
db.execute("""CREATE TABLE IF NOT EXISTS reports (
    id INTEGER PRIMARY KEY, type TEXT, location TEXT, description TEXT,
    urgency TEXT, time TEXT DEFAULT CURRENT_TIMESTAMP)""")


def save(reply):
    """Save the JSON after REPORT: and return the reference number."""
    text = reply.split("REPORT:", 1)[1]
    report, _ = json.JSONDecoder().raw_decode(text[text.index("{"):])
    with db:
        cursor = db.execute(
            "INSERT INTO reports (type, location, description, urgency) VALUES (?, ?, ?, ?)",
            [str(report.get(k, "")) for k in ("type", "location", "description", "urgency")],
        )
    return cursor.lastrowid


client = genai.Client()  # reads the GEMINI_API_KEY environment variable
chat = client.chats.create(model=MODEL, config={"system_instruction": INSTRUCTIONS})

print("Agent: Hello, this is Monsoon Mitra. What problem do you want to report?")
while True:
    text = input("You: ").strip()
    if text.lower() == "quit":
        break
    if not text:
        continue
    if any(word in text.lower() for word in DANGER_WORDS):
        print("Agent: Please move to a safe place and call 112 now.")
    try:
        reply = chat.send_message(text).text or ""
    except Exception as error:
        print("Could not reach the AI. Wait a little and type it again.", error)
        continue
    if "REPORT:" not in reply:
        print("Agent:", reply)
        continue
    try:
        number = save(reply)
    except ValueError:
        print("Agent: I could not save that. Please say 'send the report again'.")
        continue
    print(f"Agent: Your report is saved. Reference number: {number}")
    break

print("\nAll saved reports:")
for row in db.execute("SELECT * FROM reports"):
    print(row)
