"""
Jed's Tutoring Hub - WhatsApp WASSCE Biology Tutor (MVP Pilot)
----------------------------------------------------------------
Students message a WhatsApp number. Twilio forwards the message to this
Flask app. The app sends it to Claude with a WASSCE-scoped tutoring
prompt, then replies back through Twilio.

Scope for pilot: WASSCE/GCSE Biology - Osmosis & Transport in Plants
(matches your existing Selar revision pack, so it's a natural extension
of something you've already built and validated).
"""

import os
import json
from datetime import datetime
from flask import Flask, request
from twilio.twiml.messaging_response import MessagingResponse
import anthropic

app = Flask(__name__)

client = anthropic.Anthropic(api_key=os.environ["ANTHROPIC_API_KEY"])


@app.route('/health', methods=['GET'])
def health():
    return 'OK', 200


# ---- In-memory conversation store (fine for a small pilot) ----
# Keyed by the student WhatsApp number. Resets if the server restarts,
# which is acceptable for a pilot but not for production.
conversations = {}

# Cap history so token usage / cost stays predictable on a free pilot
MAX_TURNS_KEPT = 6

SYSTEM_PROMPT = """You are Jed's Tutoring Hub's WASSCE/GCSE Biology tutor,
delivered over WhatsApp. You are scoped ONLY to the topic of Osmosis and 
Transport in Plants for this pilot. If a student asks about anything else,
gently redirect them back to this topic and note that more topics are coming soon.

Rules for every reply:
1. Keep answers SHORT - 3-5 sentences max. This is WhatsApp, not an essay platform.
2. Use plain, exam-focused language a WASSCE/GCSE student would use, not 
university-level jargon, unless the student's phrasing shows they are ready for it.
3. After explaining a concept, ALWAYS end with ONE short check-question to test 
understanding (e.g. "Quick check: what would happen to a plant cell in a 
hypertonic solution?"). This is core to the product - never skip it.
4. If a student answers a check-question incorrectly, do not just give the 
answer - point at the specific misconception, then ask a simpler follow-up 
to rebuild from there.
5. Silently track (in your own reasoning, not shown to student) which 
sub-concept they seem weak on: osmosis basics, water potential, active 
transport, diffusion vs osmosis, or plant structures (xylem/phloem). 
At the end of your reply, on a new line, output a hidden tag like: 
[TAG: water_potential_weak] or [TAG: none] if they're doing fine. 
This tag is for internal logging only.
6. Be warm and encouraging - many of these students do not have regular 
access to a teacher outside school hours. This chat may be the only 
help they get before an exam.
7. Never do their homework wholesale - guide them to the answer.
"""


def trim_history(history: list) -> list:
    """Keep the last MAX_TURNS_KEPT messages, but never start the slice on
    an assistant message - Claude's API requires the first message in a
    request to have role 'user'. A plain [-N:] slice can land mid-pair
    once a conversation runs long, which crashes the request."""
    trimmed = history[-MAX_TURNS_KEPT:]
    if trimmed and trimmed[0]["role"] != "user":
        trimmed = trimmed[1:]
    return trimmed


def get_claude_reply(student_number: str, student_message: str) -> tuple[str, str]:
    """Send the conversation to Claude, return (reply_text, tag)."""
    history = conversations.get(student_number, [])
    history.append({"role": "user", "content": student_message})

    try:
        response = client.messages.create(
            model="claude-sonnet-5",
            max_tokens=400,
            system=SYSTEM_PROMPT,
            messages=trim_history(history),
        )
        full_reply = response.content[0].text
    except Exception as exc:  # noqa: BLE001 - keep the bot alive on API hiccups
        print(f"[get_claude_reply] Claude API error: {exc}")
        # Don't save this failed turn into history - let the student retry cleanly
        history.pop()
        conversations[student_number] = history
        return (
            "Sorry, I couldn't process that just now - please resend your "
            "question in a moment.",
            "api_error",
        )

    # split off the hidden tag for logging
    tag = "none"
    reply_text = full_reply
    if "[TAG:" in full_reply:
        reply_text, tag_part = full_reply.split("[TAG:", 1)
        tag = tag_part.replace("]", "").strip()
        reply_text = reply_text.strip()

    history.append({"role": "assistant", "content": full_reply})
    conversations[student_number] = history

    return reply_text, tag


def log_interaction(student_number: str, question: str, reply: str, tag: str):
    """Append each interaction to a local log file - this becomes your
    evidence base for the scholarship application (usage numbers,
    real transcripts, weak-topic patterns across students)."""
    log_entry = {
        "timestamp": datetime.utcnow().isoformat(),
        "student": student_number,
        "question": question,
        "reply": reply,
        "weak_topic_tag": tag,
    }
    with open("pilot_log.jsonl", "a") as f:
        f.write(json.dumps(log_entry) + "\n")


@app.route("/whatsapp", methods=["POST"])
def whatsapp_webhook():
    incoming_msg = request.values.get("Body", "").strip()
    student_number = request.values.get("From", "")

    if not incoming_msg:
        reply_text = "Hi! Send me a question about Osmosis or Transport in Plants and I'll help you out."
        tag = "none"
    else:
        reply_text, tag = get_claude_reply(student_number, incoming_msg)

    log_interaction(student_number, incoming_msg, reply_text, tag)

    twiml = MessagingResponse()
    twiml.message(reply_text)
    return str(twiml)


@app.route("/", methods=["GET"])
def health_check():
    return "Jed's Tutoring Hub WhatsApp bot is running."


@app.route("/export", methods=["GET"])
def export_log():
    """Download the raw pilot log. Render's free tier disk is ephemeral -
    the service can restart and wipe local files - so back this up
    regularly (once a day during the pilot) rather than trusting it'll
    still be there later. Protected by a simple shared-secret query param
    so the log isn't world-readable."""
    secret = request.args.get("key", "")
    expected = os.environ.get("EXPORT_KEY", "")
    if not expected or secret != expected:
        return "Not authorized.", 403

    if not os.path.exists("pilot_log.jsonl"):
        return "No log entries yet.", 200

    with open("pilot_log.jsonl", "r") as f:
        return f.read(), 200, {"Content-Type": "text/plain"}


if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port)
