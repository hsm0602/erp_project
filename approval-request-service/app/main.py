# app/main.py
from typing import List

from fastapi import FastAPI, Depends
from fastapi import HTTPException, status

from .database import get_db
from . import schemas, crud, employee_client, grpc_client
from threading import Thread
from . import grpc_server

app = FastAPI(
    title="Approval Request Service",
    description="결재 요청 생성 및 단계 관리 (REST + MongoDB + gRPC Client)",
    version="1.0.0",
)

# gRPC 서버 백그라운드 실행 플래그
grpc_thread_started = False

def start_grpc_if_needed():
    global grpc_thread_started
    if not grpc_thread_started:
        grpc_thread_started = True
        t = Thread(target=grpc_server.start_grpc_server, args=(50052,), daemon=True)
        t.start()

@app.on_event("startup")
def on_startup():
    start_grpc_if_needed()


# 의존성 주입용
def get_mongo_db():
    db = get_db()
    try:
        yield db
    finally:
        # pymongo는 보통 앱 전체에서 하나의 클라이언트를 재사용하므로 close 안 해도 됨
        pass


@app.post("/approvals", status_code=status.HTTP_201_CREATED)
def create_approval(
    approval_in: schemas.ApprovalCreate,
    db = Depends(get_mongo_db),
):
    """
    POST /approvals
    흐름:
      1. Employee Service REST 호출로 requesterId, approverId 존재 여부 검증
      2. steps가 1부터 오름차순인지 검증
      3. 각 step에 status="pending" 추가하여 MongoDB INSERT
      4. gRPC RequestApproval 호출
      5. {"requestId": 1} 반환
    """
    # 1. Employee 존재 여부 검증
    employee_client.check_employee_exists(approval_in.requesterId)
    for step in approval_in.steps:
        employee_client.check_employee_exists(step.approverId)

    # 2~3. MongoDB에 저장
    request_id = crud.create_approval(db, approval_in)

    # 새로 저장된 문서를 읽어서 gRPC로 전달
    approval_doc = crud.get_approval_by_request_id(db, request_id)

    # 4. gRPC RequestApproval 호출
    try:
        status_text = grpc_client.send_request_approval(approval_doc)
    except Exception as e:
        # gRPC 실패 시 롤백할지 유지할지는 과제 설계에 따라 다를 수 있음.
        # 여기서는 단순히 에러를 반환.
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"gRPC RequestApproval failed: {e}",
        )

    # 5. requestId만 반환 (PDF 명세)
    return {"requestId": request_id, "grpcStatus": status_text}


@app.get("/approvals", response_model=List[schemas.ApprovalOut])
def list_approvals(
    db = Depends(get_mongo_db),
):
    """
    GET /approvals
    - 모든 결재 요청 목록 조회
    """
    docs = crud.get_approvals(db)
    # Pydantic 변환
    return [schemas.ApprovalOut(**d) for d in docs]


@app.get("/approvals/{request_id}", response_model=schemas.ApprovalOut)
def get_approval(
    request_id: int,
    db = Depends(get_mongo_db),
):
    """
    GET /approvals/{requestId}
    - 특정 결재 요청 상세 조회
    """
    doc = crud.get_approval_by_request_id(db, request_id)
    return schemas.ApprovalOut(**doc)
