from typing import List

from fastapi import FastAPI, Depends, HTTPException, status
from pydantic import BaseModel
from threading import Thread

from . import schemas, store, grpc_server, grpc_client


app = FastAPI(
    title="Approval Processing Service",
    description="결재 대기열 관리 및 승인/반려 처리 (REST + gRPC Server + In-Memory)",
    version="1.0.0",
)


# gRPC 서버 백그라운드에서 실행
grpc_thread_started = False


def start_grpc_if_needed():
    global grpc_thread_started
    if not grpc_thread_started:
        grpc_thread_started = True
        t = Thread(target=grpc_server.start_grpc_server, args=(50051,), daemon=True)
        t.start()


@app.on_event("startup")
def on_startup():
    start_grpc_if_needed()


# ---------- REST API 구현 ----------

@app.get("/process/{approver_id}", response_model=List[schemas.ApprovalItem])
def get_pending_list(approver_id: int):
    """
    GET /process/{approverId}
    - 해당 approverId의 인메모리 대기 리스트 반환
    """
    start_grpc_if_needed()
    items = store.get_pending_list(approver_id)
    return [schemas.ApprovalItem(**item) for item in items]


class DecisionBody(BaseModel):
    status: str  # approved or rejected


@app.post("/process/{approver_id}/{request_id}")
def process_approval(
    approver_id: int,
    request_id: int,
    decision: DecisionBody,
):
    """
    POST /process/{approverId}/{requestId}
    Request: {"status": "approved"} or {"status": "rejected"}

    흐름:
      1. 인메모리 pending 목록에서 해당 결재 건을 찾아 제거
      2. 해당 결재 건의 steps에서 현재 approverId에 해당하는 step 번호 찾기
      3. gRPC로 Approval Request Service의 ReturnApprovalResult() 호출
    """
    start_grpc_if_needed()

    status_value = decision.status
    if status_value not in ("approved", "rejected"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="status must be 'approved' or 'rejected'",
        )

    # 1. 인메모리 목록에서 pop
    item = store.pop_pending_item(approver_id, request_id)
    if item is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Pending approval not found for this approverId and requestId",
        )

    # 2. 현재 approverId에 해당하는 step 번호 찾기
    step_number = None
    for step in item["steps"]:
        if int(step["approverId"]) == int(approver_id):
            # 원래 pending 상태인 것이었을 것
            step_number = int(step["step"])
            break

    if step_number is None:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Step for this approverId not found in stored approval",
        )

    # 3. gRPC로 Approval Request Service에 결과 전달(ReturnApprovalResult 호출)
    try:
        grpc_status = grpc_client.send_approval_result(
            request_id=request_id,
            step=step_number,
            approver_id=approver_id,
            status=status_value,
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Failed to call ReturnApprovalResult via gRPC: {e}",
        )

    return {
        "message": "processed",
        "grpcStatus": grpc_status,
    }
