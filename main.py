import os
import smtplib
from email.mime.text import MIMEText
from fastapi import FastAPI, HTTPException
from schemas import MeetingCreate, SyncMembers
from db import init, get_db
from dotenv import load_dotenv

load_dotenv()

app = FastAPI()
init()

MAIL_USERNAME = os.environ.get('MAIL_USERNAME')
MAIL_PASSWORD = os.environ.get('MAIL_PASSWORD')


def send_email(to, subject, body):
    if not MAIL_USERNAME or not MAIL_PASSWORD:
        print(f"\n[EMAIL] To: {to}\nSubject: {subject}\n{body}\n")
        return
    try:
        msg = MIMEText(body)
        msg['Subject'] = subject
        msg['From'] = MAIL_USERNAME
        msg['To'] = to
        with smtplib.SMTP('smtp.gmail.com', 587) as server:
            server.starttls()
            server.login(MAIL_USERNAME, MAIL_PASSWORD)
            server.send_message(msg)
    except Exception as e:
        print(f"[EMAIL ERROR] {e}")


def _build_meeting(row, db):
    meeting_id, app_id, entity_id, slot_text, created_by, group_name, book, cancelled = row
    invitees = [
        {'user_id': r[0], 'email': r[1], 'name': r[2]}
        for r in db.execute(
            "SELECT user_id, email, name FROM invitees WHERE meeting_id=?", (meeting_id,)
        ).fetchall()
    ]
    return {
        "meeting_id": meeting_id,
        "app_id": app_id,
        "entity_id": entity_id,
        "slot_text": slot_text,
        "created_by": created_by,
        "group_name": group_name,
        "book": book,
        "cancelled": bool(cancelled),
        "invitees": invitees,
    }


@app.post("/meetings", status_code=201)
def create_meeting(meeting: MeetingCreate):
    with get_db() as db:
        cur = db.execute(
            "INSERT INTO meetings (app_id, entity_id, slot_text, created_by, group_name, book) VALUES (?, ?, ?, ?, ?, ?)",
            (meeting.app_id, meeting.entity_id, meeting.slot_text, meeting.created_by, meeting.group_name, meeting.book)
        )
        db.commit()
    return {"meeting_id": cur.lastrowid}


@app.get("/meetings")
def list_meetings(app_id: str, entity_id: str):
    with get_db() as db:
        rows = db.execute(
            "SELECT id, app_id, entity_id, slot_text, created_by, group_name, book, cancelled FROM meetings WHERE app_id=? AND entity_id=? AND cancelled=0",
            (app_id, entity_id)
        ).fetchall()
        return [_build_meeting(row, db) for row in rows]


@app.get("/meetings/{meeting_id}")
def get_meeting(meeting_id: int):
    with get_db() as db:
        row = db.execute(
            "SELECT id, app_id, entity_id, slot_text, created_by, group_name, book, cancelled FROM meetings WHERE id=?",
            (meeting_id,)
        ).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Meeting not found")
        return _build_meeting(row, db)


@app.post("/meetings/{meeting_id}/members")
def sync_members(meeting_id: int, body: SyncMembers):
    with get_db() as db:
        meeting_row = db.execute(
            "SELECT slot_text, group_name, book FROM meetings WHERE id=? AND cancelled=0", (meeting_id,)
        ).fetchone()
        if not meeting_row:
            raise HTTPException(status_code=404, detail="Meeting not found")
        slot_text, group_name, book = meeting_row

        existing = {r[0] for r in db.execute(
            "SELECT user_id FROM invitees WHERE meeting_id=?", (meeting_id,)
        ).fetchall()}

        new_members = [m for m in body.members if m.user_id not in existing]
        for m in new_members:
            db.execute(
                "INSERT OR IGNORE INTO invitees (meeting_id, user_id, email, name) VALUES (?, ?, ?, ?)",
                (meeting_id, m.user_id, m.email, m.name)
            )
        db.commit()

    for m in new_members:
        book_line = f"\nWe'll be discussing: {book}\n" if book else ""
        send_email(
            to=m.email,
            subject=f"Meeting scheduled for {group_name}!",
            body=(
                f"Hi {m.name},\n\n"
                f"A meeting has been scheduled for your book club \"{group_name}\".\n\n"
                f"Time: {slot_text}\n"
                f"{book_line}\n"
                f"- Book Club App"
            )
        )

    return {"new_members": [m.user_id for m in new_members]}


@app.post("/meetings/{meeting_id}/cancel")
def cancel_meeting(meeting_id: int):
    with get_db() as db:
        row = db.execute(
            "SELECT slot_text, group_name, book FROM meetings WHERE id=? AND cancelled=0", (meeting_id,)
        ).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Meeting not found")
        slot_text, group_name, book = row

        invitees = db.execute(
            "SELECT email, name FROM invitees WHERE meeting_id=?", (meeting_id,)
        ).fetchall()

        db.execute("UPDATE meetings SET cancelled=1 WHERE id=?", (meeting_id,))
        db.commit()

    book_line = f"\nThis meeting was for discussing: {book}\n" if book else ""
    for email, name in invitees:
        send_email(
            to=email,
            subject=f"Meeting cancelled — {group_name}",
            body=(
                f"Hi {name},\n\n"
                f"The upcoming meeting for \"{group_name}\" has been cancelled.\n\n"
                f"Original time: {slot_text}\n"
                f"{book_line}\n"
                f"- Book Club App"
            )
        )

    return {"status": "cancelled", "notified": len(invitees)}
