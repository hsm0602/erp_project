# app/crud.py
from typing import List, Optional
from datetime import datetime

from fastapi import HTTPException, status

from . import schemas
from .database import get_next_request_id


COLLECTION_NAME = "approvals"


def validate_steps_order(steps: list[schemas.StepIn]):
    """
    steps가 1부터 시작해서 오름차순(1,2,3,...)인지 검사
    """
    if not steps:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="steps must not be empty",
        )

    for idx, step in enumerate(steps, start=1):
        if step.step != idx:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="steps.step must start from 1 and increase sequentially",
            )


def create_approval(db, approval_in: schemas.ApprovalCreate) -> int:
    """
    1. requestId 생성
    2. steps에 status=pending 추가
    3. MongoDB에 INSERT
    """
    validate_steps_order(approval_in.steps)

    request_id = get_next_request_id()
    now = datetime.utcnow()

    steps_docs = []
    for s in approval_in.steps:
        steps_docs.append(
            {
                "step": s.step,
                "approverId": s.approverId,
                "status": "pending",
                "updatedAt": None,
            }
        )

    doc = {
        "requestId": request_id,
        "requesterId": approval_in.requesterId,
        "title": approval_in.title,
        "content": approval_in.content,
        "steps": steps_docs,
        "finalStatus": "in_progress",
        "createdAt": now,
        "updatedAt": now,
    }

    db[COLLECTION_NAME].insert_one(doc)
    return request_id


def get_approvals(db) -> list[dict]:
    cursor = db[COLLECTION_NAME].find({})
    result = []
    for doc in cursor:
        doc.pop("_id", None)
        result.append(doc)
    return result


def get_approval_by_request_id(db, request_id: int) -> dict:
    doc = db[COLLECTION_NAME].find_one({"requestId": request_id})
    if not doc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Approval request not found",
        )
    doc.pop("_id", None)
    return doc

def apply_approval_result(
    db,
    request_id: int,
    step_number: int,
    approver_id: int,
    status: str,  # "approved" or "rejected"
) -> tuple[dict, bool, int | None]:
    """
    ReturnApprovalResult 처리용
    - 해당 step의 status/updatedAt 업데이트
    - finalStatus 변경 여부 판단
    return: (업데이트된 문서 dict, is_final(bool), next_approver_id or None)
    """
    coll = db[COLLECTION_NAME]
    doc = coll.find_one({"requestId": request_id})
    if not doc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Approval request not found",
        )

    now = datetime.utcnow()

    # step 업데이트
    found_step = False
    for s in doc["steps"]:
        if int(s["step"]) == int(step_number) and int(s["approverId"]) == int(approver_id):
            s["status"] = status
            s["updatedAt"] = now
            found_step = True
            break

    if not found_step:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Matching step not found for given step and approverId",
        )

    is_final = False
    next_approver_id: int | None = None

    if status == "rejected":
        # 즉시 최종 반려
        doc["finalStatus"] = "rejected"
        is_final = True
    elif status == "approved":
        # 다음 pending 단계가 있는지 확인
        next_pending = None
        for s in doc["steps"]:
            if s["status"] == "pending":
                next_pending = s
                break

        if next_pending is None:
            # 더 이상 남은 단계 없음 → 최종 승인
            doc["finalStatus"] = "approved"
            is_final = True
        else:
            # 다음 결재자 있음
            next_approver_id = int(next_pending["approverId"])

    doc["updatedAt"] = now

    # MongoDB에 반영
    coll.replace_one({"_id": doc["_id"]}, doc)

    # _id 제거 후 반환
    doc.pop("_id", None)
    return doc, is_final, next_approver_id