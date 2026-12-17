# MeetMind AI
Meeting intelligence for the ShopSphere E-commerce Platform Development project.

## Run (Python 3.9+)
    pip install -r requirements.txt
    python app.py
Open http://127.0.0.1:5000

## AI mode
Without a key the app runs in demo mode (rule-based answers from the same database).
For real AI: copy `.env.example` to `.env`, set `ANTHROPIC_API_KEY`, restart.
In AI mode, project records and uploaded text are sent to the Anthropic API.

## Features
Memory Vault (upload, search, ask), Commitment Intelligence (status, dependencies, deadline history),
Context Gap Detector (overdue, dependency conflicts, missed changes), Smart Meeting Brief.

## Demo flow
1. Dashboard: follow the commitment thread.
2. Memory Vault: upload sample_docs/release_notes.txt (adds 2 commitments).
3. Commitments: move a date, then check Context Insights.
4. Meeting Brief: Release Readiness Sync, Generate summary.

Reset data: stop the app and delete data/meetmind.db.
No login by design; run locally only.
