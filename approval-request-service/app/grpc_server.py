from concurrent import futures
import grpc

from . import approval_pb2, approval_pb2_grpc
from . import database, crud, grpc_client, notification_client


class ApprovalService(approval_pb2_grpc.ApprovalServicer):
    """
    Approval Request Service 쪽 gRPC 서버
    - ReturnApprovalResult: Processing Service가 승인/반려 결과를 알려줌
    """

    def ReturnApprovalResult(self, request, context):
        """
        3.2.4 gRPC 기반 승인/반려 결과 처리 흐름
        1. requestId 문서 찾아 step 상태 업데이트
        2. rejected면 finalStatus="rejected" + Notification Service 호출
        3. approved면 다음 pending 단계 유무에 따라
           - 있으면 다시 RequestApproval(gRPC) 호출
           - 없으면 finalStatus="approved" + Notification Service 호출
        """
        db = database.get_db()

        try:
            updated_doc, is_final, next_approver_id = crud.apply_approval_result(
                db=db,
                request_id=request.requestId,
                step_number=request.step,
                approver_id=request.approverId,
                status=request.status,  # "approved" or "rejected"
            )
        except Exception as e:
            context.set_code(grpc.StatusCode.INTERNAL)
            context.set_details(str(e))
            return approval_pb2.ApprovalResultResponse(status="error")

        requester_id = int(updated_doc["requesterId"])
        request_id = int(updated_doc["requestId"])

        # 상태에 따른 처리
        if request.status == "rejected":
            # 최종 반려
            try:
                notification_client.send_final_notification(
                    requester_id=requester_id,
                    request_id=request_id,
                    result="rejected",
                    final_result="rejected",
                    rejected_by=int(request.approverId),
                )
            except Exception as e:
                print(f"[WARN] Notification failed (rejected): {e}")
            return approval_pb2.ApprovalResultResponse(status="rejected")

        # status == "approved"
        if is_final:
            # 모든 단계 승인 완료 → 최종 승인
            try:
                notification_client.send_final_notification(
                    requester_id=requester_id,
                    request_id=request_id,
                    result="approved",
                    final_result="approved",
                    rejected_by=None,
                )
            except Exception as e:
                print(f"[WARN] Notification failed (approved): {e}")
            return approval_pb2.ApprovalResultResponse(status="approved_final")

        # 다음 결재자가 남아있는 경우 → 다시 Processing Service로 전달
        try:
            grpc_client.send_request_approval(updated_doc)
        except Exception as e:
            print(f"[ERROR] Failed to call RequestApproval for next step: {e}")
            # 상황에 따라 재시도 로직을 둘 수도 있음
            return approval_pb2.ApprovalResultResponse(status="error")

        return approval_pb2.ApprovalResultResponse(status="approved_next")


def start_grpc_server(port: int = 50052):
    """
    Approval Request Service gRPC 서버 (ReturnApprovalResult 수신용)
    """
    server = grpc.server(futures.ThreadPoolExecutor(max_workers=10))
    approval_pb2_grpc.add_ApprovalServicer_to_server(ApprovalService(), server)
    server.add_insecure_port(f"[::]:{port}")
    server.start()
    print(f"[gRPC] Approval Request Service listening on port {port} (ReturnApprovalResult)")
    server.wait_for_termination()
    return server
