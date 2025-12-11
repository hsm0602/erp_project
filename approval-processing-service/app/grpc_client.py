import os
import grpc

from . import approval_pb2, approval_pb2_grpc

# Approval Request Service의 gRPC 서버 주소 (ReturnApprovalResult용)
APPROVAL_REQUEST_GRPC_ADDR = os.getenv(
    "APPROVAL_REQUEST_GRPC_ADDR", "localhost:50052"
)


def send_approval_result(request_id: int, step: int, approver_id: int, status: str) -> str:
    """
    Approval Request Service의 ReturnApprovalResult 호출
    status: "approved" or "rejected"
    """
    channel = grpc.insecure_channel(APPROVAL_REQUEST_GRPC_ADDR)
    stub = approval_pb2_grpc.ApprovalStub(channel)

    req = approval_pb2.ApprovalResultRequest(
        requestId=int(request_id),
        step=int(step),
        approverId=int(approver_id),
        status=status,
    )
    resp = stub.ReturnApprovalResult(req)
    return resp.status
