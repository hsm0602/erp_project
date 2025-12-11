from concurrent import futures
import grpc
from typing import Optional

from . import approval_pb2, approval_pb2_grpc
from . import store


class ApprovalService(approval_pb2_grpc.ApprovalServicer):
    """
    Approval Processing Service에 올라가는 gRPC 서버
    - RequestApproval: Approval Request Service에서 결재 정보를 넘겨줌
    """

    def RequestApproval(self, request, context):
        """
        3.3.2 gRPC 서버 처리 흐름
        1. steps 배열에서 상태가 첫 번째 "pending"에 해당하는 approverId를 찾음
        2. 해당 approverId 인메모리 대기 리스트에 저장
        3. {"status": "received"} 반환
        """
        # Python dict로 변환
        steps = []
        for s in request.steps:
            steps.append(
                {
                    "step": int(s.step),
                    "approverId": int(s.approverId),
                    "status": s.status,
                }
            )

        # 1. 첫 번째 pending 단계 찾기
        pending_step: Optional[dict] = None
        for s in steps:
            if s["status"] == "pending":
                pending_step = s
                break

        if pending_step is None:
            context.set_code(grpc.StatusCode.INVALID_ARGUMENT)
            context.set_details("No pending step found")
            return approval_pb2.ApprovalResponse(status="error")

        approver_id = pending_step["approverId"]

        # 2. 인메모리 대기열에 저장
        approval_doc = {
            "requestId": int(request.requestId),
            "requesterId": int(request.requesterId),
            "title": request.title,
            "content": request.content,
            "steps": steps,
        }
        store.add_pending_approval(approver_id, approval_doc)

        # 3. 응답
        return approval_pb2.ApprovalResponse(status="received")

    # ReturnApprovalResult는 이쪽에서 안 쓰기 때문에 구현 안 해도 됨.
    # 필요하다면 NotImplemented 에러를 던질 수도 있음.


def start_grpc_server(port: int = 50051):
    server = grpc.server(futures.ThreadPoolExecutor(max_workers=10))
    approval_pb2_grpc.add_ApprovalServicer_to_server(ApprovalService(), server)
    server.add_insecure_port(f"[::]:{port}")
    server.start()
    print(f"[gRPC] Approval Processing Service listening on port {port}")
    server.wait_for_termination()
    return server
