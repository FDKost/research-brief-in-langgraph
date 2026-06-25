from typing import TypedDict, List, Optional

class BriefState(TypedDict):
    topic: str
    outline: Optional[List[str]]
    step_index: int
    notes: List[str]
    final_brief: Optional[str]
