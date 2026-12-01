from typing import Literal

from pydantic import BaseModel, Field, ValidationError

Priority = Literal["high", "medium", "low"]
PRIORITIES: tuple[Priority, ...] = ("high", "medium", "low")

class ActionItem(BaseModel):
    task: str
    owner: str | None = Field(description="Who will do it, or null if nobody was named")
    priority: Priority

class MeetingNotes(BaseModel):
    title: str
    date: str | None = Field(description="Date as YYYY-MM-DD, or null if not mentioned")
    attendees: list[str]
    action_items: list[ActionItem]

SAMPLE_JSON = (
    '{"title": "Sprint planning", "date": "2026-12-03", "attendees": ["Emil", "Maria", "Ivan"], '
    + '"action_items": [{"task": "Write the release notes", "owner": "Emil", "priority": "high"}, '
    + '{"task": "Fix the login bug", "owner": "Maria", "priority": "high"}, '
    + '{"task": "Update the README", "owner": null, "priority": "low"}]}'
)

def parse_notes(raw: str) -> MeetingNotes | None:
    try:
        return MeetingNotes.model_validate_json(raw)
    except ValidationError:
        return None

def items_for(notes: MeetingNotes, owner: str) -> list[ActionItem]:
    items : list[ActionItem] = []
    for item in notes.action_items:
        if item.owner and item.owner.lower() == owner.lower():
            items.append(item)
    return items

def unassigned(notes: MeetingNotes) -> list[ActionItem]:
    items : list[ActionItem] = []
    for item in notes.action_items:
        if not item.owner:
            items.append(item)
    return items


def count_by_priority(notes: MeetingNotes) -> dict[str, int]:
    count : dict[str, int] = dict.fromkeys(PRIORITIES, 0)
    for item in notes.action_items:
        count[item.priority] = count.get(item.priority, 0) + 1
    return count


def format_notes(notes: MeetingNotes) -> str:
    title = f"{notes.title} ({notes.date if notes.date else 'no date'})\n"
    attendees = f"Attendees: {', '.join(notes.attendees) if notes.attendees else 'none'}\n"
    action_items = "Action items:\n"
    if notes.action_items:
        for item in notes.action_items:
            action_items += f"  [{item.priority}] {item.task} - {item.owner if item.owner else 'unassigned'}\n"
    else:
        action_items = "Action items: none" 
    return ( title + attendees + action_items ).rstrip("\n")

if __name__ == "__main__":
    print(format_notes(MeetingNotes.model_validate_json(SAMPLE_JSON)))
    print(format_notes(MeetingNotes(title="Retro", date=None, attendees=["Ana"], action_items=[])))
