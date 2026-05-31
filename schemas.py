from pydantic import BaseModel
from typing import List


class MeetingCreate(BaseModel):
    app_id: str
    entity_id: str
    slot_text: str
    created_by: str
    group_name: str = ''
    book: str = ''


class Member(BaseModel):
    user_id: str
    email: str
    name: str = ''


class SyncMembers(BaseModel):
    members: List[Member]
