from typing import List, Optional

from fastapi import FastAPI, Depends, HTTPException, status
from sqlalchemy.orm import Session

from .database import Base, engine, get_db
from . import models, schemas, crud


app = FastAPI(
    title="Employee Service",
    description="Employee CRUD (REST + MySQL)",
    version="1.0.0",
)


@app.post("/employees", status_code=status.HTTP_201_CREATED)
def create_employee(
    employee_in: schemas.EmployeeCreate,
    db: Session = Depends(get_db),
):
    """
    직원 생성
    Request: {"name": "Kim", "department": "HR", "position": "Manager"}
    Response: {"id": 10}
    """
    employee_id = crud.create_employee(db, employee_in)
    return {"id": employee_id}


@app.get("/employees", response_model=List[schemas.EmployeeOut])
def read_employees(
    department: Optional[str] = None,
    position: Optional[str] = None,
    db: Session = Depends(get_db),
):
    """
    직원 목록 조회
    예: GET /employees?department=HR&position=Manager
    """
    employees = crud.get_employees(db, department=department, position=position)
    return employees


@app.get("/employees/{employee_id}", response_model=schemas.EmployeeOut)
def read_employee(
    employee_id: int,
    db: Session = Depends(get_db),
):
    """
    직원 상세 조회
    GET /employees/{id}
    """
    employee = crud.get_employee(db, employee_id)
    return employee


@app.put("/employees/{employee_id}", response_model=schemas.EmployeeOut)
def update_employee(
    employee_id: int,
    employee_update: schemas.EmployeeUpdate,
    db: Session = Depends(get_db),
):
    """
    직원 수정
    - department, position만 수정 가능
    - 다른 필드가 들어오면 422 (Pydantic extra="forbid")
    - 둘 다 비어 있으면 400
    """
    updated_employee = crud.update_employee(db, employee_id, employee_update)
    return updated_employee


@app.delete("/employees/{employee_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_employee(
    employee_id: int,
    db: Session = Depends(get_db),
):
    """
    직원 삭제
    DELETE /employees/{id}
    """
    crud.delete_employee(db, employee_id)
    # 204 No Content → 바디 없음
    return
