from pydantic import BaseModel, Field
from typing import List, Optional


class ProcessDecision(BaseModel):
    status: str = Field(..., pattern="^(approved|rejected)$")


class Step(BaseModel):
    step: int
    approverId: int
    status: str  # pending, approved, rejected


class ApprovalItem(BaseModel):
    requestId: int
    requesterId: int
    title: str
    content: str
    steps: List[Step]
