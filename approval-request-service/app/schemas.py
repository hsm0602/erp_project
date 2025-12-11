from typing import List, Optional
from datetime import datetime
from pydantic import BaseModel, Field, ConfigDict


# ---------- 입력용 스키마 ----------

class StepIn(BaseModel):
    step: int = Field(..., ge=1)
    approverId: int = Field(..., ge=1)


class ApprovalCreate(BaseModel):
    requesterId: int = Field(..., ge=1)
    title: str = Field(..., min_length=1)
    content: str = Field(..., min_length=1)
    steps: List[StepIn]


# ---------- DB 저장/조회용 스키마 ----------

class Step(BaseModel):
    step: int
    approverId: int
    status: str
    updatedAt: Optional[datetime] = None


class Approval(BaseModel):
    requestId: int
    requesterId: int
    title: str
    content: str
    steps: List[Step]
    finalStatus: str
    createdAt: datetime
    updatedAt: Optional[datetime] = None


# ---------- 응답용 스키마 ----------

class ApprovalOut(BaseModel):
    requestId: int
    requesterId: int
    title: str
    content: str
    steps: List[Step]
    finalStatus: str
    createdAt: datetime
    updatedAt: Optional[datetime] = None

    class Config:
        from_attributes = False  # Mongo dict를 그대로 쓰므로 False
