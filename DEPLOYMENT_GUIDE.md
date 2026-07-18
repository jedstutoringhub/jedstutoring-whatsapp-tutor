# Jed's Tutoring Hub — WhatsApp WASSCE Biology Tutor
## Pilot Deployment Guide

This gets a real, working WhatsApp tutor live for a small pilot group of
students within a day or two — no coding beyond copy/paste required.

---

## What you're building

Students message a WhatsApp number → your app sends their question to
Claude (scoped to Osmosis & Transport in Plants) → Claude replies with a
short, exam-focused answer + a check question → everything gets logged
to `pilot_log.jsonl`, which becomes your evidence for the scholarship
application (real usage, real transcripts, real weak-topic patterns).

---

## Step 1 — Get an Anthropic API key (5 min)

1. Go to console.anthropic.com and sign up (separate from your claude.ai account)
2. Go to "API Keys" → Create Key
3. New accounts get some free credits — enough for a small pilot
4. Copy the key somewhere safe, you'll need it in Step 3

---

## Step 2 — Set up Twilio WhatsApp Sandbox (10 min, free)

This is the fast route — skips the multi-week Meta Business API approval,
perfect for a pilot.

1. Go to twilio.com, sign up for a free account
2. In the Console, go to **Messaging → Try it out → Send a WhatsApp message**
3. Twilio gives you a sandbox number (usually `+1 415 523 8886`) and a
   join code like `join happy-tiger`
4. To test, have your pilot students send that join phrase from their own
   WhatsApp to that number — this connects them to your sandbox
5. Note your **Account SID** and **Auth Token** from the Twilio dashboard
   (you won't need these directly in the code below, but keep them handy)

**Important limitation:** Twilio's free sandbox requires each student to
send the join code once before they can use the bot, and sandbox sessions
expire after 72 hours of inactivity per student. Fine for a pilot, not
for a public launch — that's what the full WhatsApp Business API is for later.

---

## Step 3 — Deploy the app on Render (free tier, ~15 min)

1. Create a free account at render.com
2. Push this project folder to a new GitHub repo (or use Render's
   "deploy from local" option if available)
3. In Render: **New → Web Service** → connect your repo
4. Set:
   - **Build command:** `pip install -r requirements.txt`
   - **Start command:** `gunicorn app:app`
5. Under **Environment**, add:
   - `ANTHROPIC_API_KEY` = (the key from Step 1)
   - `EXPORT_KEY` = any password you make up (e.g. `jed-pilot-2026-xkq`) —
     this protects your `/export` endpoint so only you can pull the log
6. Deploy — Render gives you a live URL like
   `https://jeds-tutor.onrender.com`

**⚠️ Important — back up your pilot data regularly.** Render's free tier
uses an ephemeral disk: if the service restarts (it auto-sleeps after ~15
minutes of inactivity and can lose local files on wake, or on any redeploy),
`pilot_log.jsonl` can be wiped. Your evidence for the scholarship
application depends on this file surviving the whole pilot, so:

- Once a day during the pilot, visit:
  `https://jeds-tutor.onrender.com/export?key=YOUR_EXPORT_KEY`
- Copy the output and save it locally (append to a file on your own machine,
  or paste into a Google Doc/Sheet)
- Treat this as non-optional — losing the log mid-pilot means losing your
  strongest scholarship evidence

---

## Step 4 — Connect Twilio to your deployed app (2 min)

1. Back in Twilio Console → **Messaging → Try it out → WhatsApp Sandbox Settings**
2. Set "WHEN A MESSAGE COMES IN" to:
   `https://jeds-tutor.onrender.com/whatsapp`
3. Save

That's it — the whole pipeline is live.

---

## Step 5 — Test it yourself first

Send the join code to the Twilio sandbox number from your own WhatsApp,
then ask: *"What is osmosis?"* You should get a short, exam-style answer
plus a check question within a few seconds.

---

## Step 6 — Run the pilot (1-2 weeks)

- Share the sandbox number + join code with 10-20 real students from your
  existing tutoring base
- Let them use it naturally for a week or two
- Check `pilot_log.jsonl` on Render's shell (or download it) to see
  real usage: how many questions, which topics tripped students up most,
  how many follow-up check-questions they got right

This log is your evidence for the Brandtech scholarship application —
real numbers, real transcripts, a real deployed solution addressing a
real education-access gap.

---

## Honest limitations of this MVP (worth naming in your application)

- Single topic scope (Osmosis & Transport in Plants) — intentional for
  a fast, credible pilot rather than an unfinished sprawl
- In-memory conversation history — resets if the server restarts;
  fine for a pilot, would need a proper database for scale
- Twilio sandbox, not full WhatsApp Business API — a deliberate choice
  to move fast; full API is the obvious next step if this validates well
- No cost/usage caps yet — worth adding before opening beyond your pilot group

None of these are weaknesses to hide — naming them shows you understand
what "MVP" actually means, which reads as more credible than pretending
it's finished.
