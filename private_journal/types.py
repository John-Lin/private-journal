from typing import TypedDict


class JournalEntry(TypedDict):
    content: str
    timestamp: str
    file_path: str


class ProcessThoughtsRequest(TypedDict, total=False):
    feelings: str
    project_notes: str
    user_context: str
    technical_insights: str
    world_knowledge: str
