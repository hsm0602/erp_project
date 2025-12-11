from typing import List, Optional
from sqlalchemy.orm import Session
from fastapi import HTTPException, status

from . import models, schemas


def create_employee(db: Session, employee_in: schemas.EmployeeCreate) -> int:
    employee = models.Employee(
        name=employee_in.name,
        department=employee_in.department,
        position=employee_in.position,
    )
    db.add(employee)
    db.commit()
    db.refresh(employee)
    return employee.id


def get_employee(db: Session, employee_id: int) -> models.Employee:
    employee = db.query(models.Employee).filter(models.Employee.id == employee_id).first()
    if not employee:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Employee not found",
        )
    return employee


def get_employees(
    db: Session,
    department: Optional[str] = None,
    position: Optional[str] = None,
) -> List[models.Employee]:
    query = db.query(models.Employee)

    if department:
        query = query.filter(models.Employee.department == department)
    if position:
        query = query.filter(models.Employee.position == position)

    return query.all()


def update_employee(
    db: Session,
    employee_id: int,
    employee_update: schemas.EmployeeUpdate,
) -> models.Employee:
    employee = get_employee(db, employee_id)

    # department, position만 수정 가능 (이미 스키마에서 extra forbid)
    updated = False
    if employee_update.department is not None:
        employee.department = employee_update.department
        updated = True
    if employee_update.position is not None:
        employee.position = employee_update.position
        updated = True

    if not updated:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="At least one of 'department' or 'position' must be provided",
        )

    db.add(employee)
    db.commit()
    db.refresh(employee)
    return employee


def delete_employee(db: Session, employee_id: int) -> None:
    employee = get_employee(db, employee_id)
    db.delete(employee)
    db.commit()
