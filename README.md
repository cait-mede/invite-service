# Invite Service

## Overview

A microservice that tracks meeting invitations for scheduled book club sessions. When a creator confirms a meeting time, the service records which members have been notified. Late joiners (members who join after the meeting was scheduled) are automatically detected and can be invited separately.

Scoped by `app_id` and `entity_id` so it can be reused across different applications and contexts.

## Data Model

Each **meeting**:
- `app_id` — identifies the calling application (e.g. `"book_club"`)
- `entity_id` — identifies what the meeting belongs to (e.g. a group ID)
- `slot_text` — the confirmed meeting time as a human-readable string
- `created_by` — user ID of the creator
- `invitees` — list of user IDs who have been invited

## Setup

Install dependencies:
```bash
pip install -r requirements.txt
```

Start the server (runs on port 8003):
```bash
python -m uvicorn main:app --port 8003 --reload
```


## API

### POST /meetings — Create a meeting

**Body:**
```json
{
  "app_id": "book_club",
  "entity_id": "42",
  "slot_text": "Friday June 6, 2025 at 7:00 PM",
  "created_by": "user123"
}
```

**Response:**
```json
{ "meeting_id": 1 }
```

**Example:**
```bash
curl -X POST http://localhost:8003/meetings \
  -H "Content-Type: application/json" \
  -d '{
    "app_id": "book_club",
    "entity_id": "42",
    "slot_text": "Friday June 6, 2025 at 7:00 PM",
    "created_by": "user123"
  }'
```

---

### GET /meetings — List meetings for an entity

**Query params:** `app_id`, `entity_id`

**Response:** Array of meetings with invited member lists.
```json
[
  {
    "meeting_id": 1,
    "app_id": "book_club",
    "entity_id": "42",
    "slot_text": "Friday June 6, 2025 at 7:00 PM",
    "created_by": "user123",
    "invitees": ["user123", "user456"]
  }
]
```

**Example:**
```bash
curl "http://localhost:8003/meetings?app_id=book_club&entity_id=42"
```

---

### GET /meetings/{meeting_id} — Get a single meeting

**Response:** Meeting with invited member list.

**Example:**
```bash
curl http://localhost:8003/meetings/1
```

---

### POST /meetings/{meeting_id}/members — Sync member list

Send the current full member list. The service records any members not yet marked as invited and returns only the **newly added** ones. Use the returned list to send invite emails.

Re-calling with the same members is safe — already-invited members are ignored.

**Body:**
```json
{ "members": ["user123", "user456", "user789"] }
```

**Response:**
```json
{ "new_members": ["user789"] }
```

**Example:**
```bash
curl -X POST http://localhost:8003/meetings/1/members \
  -H "Content-Type: application/json" \
  -d '{ "members": ["user123", "user456", "user789"] }'
```

**Late joiner flow:**
1. Creator confirms slot → POST /meetings → POST /meetings/1/members with all current members → send emails to all (new_members = everyone)
2. New member joins club → POST /meetings/1/members with full updated list → send email only to the new member (new_members = ["user789"])
