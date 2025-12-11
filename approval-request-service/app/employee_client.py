import os
import requests
from fastapi import HTTPException, status

EMPLOYEE_SERVICE_URL = os.getenv("EMPLOYEE_SERVICE_URL", "http://localhost:8001")


def check_employee_exists(employee_id: int):
    """
    Employee Service의 GET /employees/{id} 호출해서 존재 여부 확인
    존재하지 않으면 404 에러 던짐
    """
    url = f"{EMPLOYEE_SERVICE_URL}/employees/{employee_id}"
    resp = requests.get(url, timeout=3)

    if resp.status_code == 404:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Employee {employee_id} does not exist",
        )
    elif resp.status_code >= 400:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Employee Service error (status={resp.status_code})",
        )
