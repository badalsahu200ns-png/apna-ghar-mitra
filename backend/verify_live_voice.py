import json
import urllib.request
import urllib.error

def get_auth_token():
    url = "http://localhost:8001/api/auth/demo-session"
    req = urllib.request.Request(url, data=b"{}", headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req) as resp:
        data = json.loads(resp.read().decode("utf-8"))
        return data["access_token"]

TOKEN = get_auth_token()

def post_msg(msg: str, lang: str = "hi-IN", session_id: str = "live-verify-session"):
    url = "http://localhost:8001/api/assistant/message"
    payload = json.dumps({"message": msg, "language": lang, "session_id": session_id}).encode("utf-8")
    req = urllib.request.Request(url, data=payload, headers={
        "Content-Type": "application/json",
        "Authorization": f"Bearer {TOKEN}"
    })
    with urllib.request.urlopen(req) as resp:
        return json.loads(resp.read().decode("utf-8"))

queries = [
    ("Show me tomorrow's leads.", "en-IN"),
    ("Kal ke leads dikhao.", "hi-IN"),
    ("Kal kin customers se baat karni hai?", "hi-IN"),
    ("Show me today's leads.", "en-IN"),
    ("Show overdue follow-ups.", "en-IN"),
    ("Show tomorrow's site visits.", "en-IN"),
    ("Show Rahul's lead details.", "en-IN"),
    ("शो मी टुमारो'एस लीड", "hi-IN"),
    ("Find properties in Patia under 60 lakh.", "en-IN"),
    ("What is Agreement to Sale?", "en-IN"),
]

print("=== RUNNING LIVE API VOICE VERIFICATION ===")
for q, lang in queries:
    res = post_msg(q, lang)
    intent = res.get("intent")
    status = res.get("status")
    reply = res.get("reply", "")
    lead_count = res.get("data", {}).get("count") if res.get("data") else None
    print(f"\nQuery: '{q}' [{lang}]")
    print(f"-> Intent: {intent} | Status: {status}")
    if lead_count is not None:
        print(f"-> Data Count: {lead_count}")
    print(f"-> Reply snippet: {reply[:120].replace(chr(10), ' ')}...")
    # Verify no generic suggestion commands are present
    assert "Here are direct commands you can run right now" not in reply
    assert "• Check lead status" not in reply

print("\nALL 10 LIVE QUERIES PASSED WITH ZERO GENERIC FALLBACK EMISSIONS!")
