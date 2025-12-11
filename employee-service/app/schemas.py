from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, Field, ConfigDict


class EmployeeBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    department: str = Field(..., min_length=1, max_length=100)
    position: str = Field(..., min_length=1, max_length=100)


class EmployeeCreate(EmployeeBase):
    """POST /employees 요청 바디용"""
    pass


class EmployeeUpdate(BaseModel):
    """
    PUT /employees/{id} 요청 바디용
    - department, position만 수정 가능
    - 다른 필드 들어오면 에러(extra="forbid")
    """
    model_config = ConfigDict(extra="forbid")

    department: Optional[str] = Field(None, min_length=1, max_length=100)
    position: Optional[str] = Field(None, min_length=1, max_length=100)


class EmployeeOut(BaseModel):
    """응답용"""
    id: int
    name: str
    department: str
    position: str
    created_at: datetime

    class Config:
        from_attributes = True   # ORM 객체 -> Pydantic 변환 허용
