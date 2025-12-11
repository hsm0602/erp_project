import os
import grpc

from . import approval_pb2, approval_pb2_grpc

APPROVAL_PROCESSING_GRPC_ADDR = os.getenv(
    "APPROVAL_PROCESSING_GRPC_ADDR", "localhost:50051"
)


def send_request_approval(approval_doc: dict):
    """
    Approval Processing Service의 RequestApproval 호출
    approval_doc: MongoDB에 저장된 결재 문서(dict)
    """
    channel = grpc.insecure_channel(APPROVAL_PROCESSING_GRPC_ADDR)
    stub = approval_pb2_grpc.ApprovalStub(channel)

    steps_msg = []
    for step in approval_doc["steps"]:
        steps_msg.append(
            approval_pb2.Step(
                step=int(step["step"]),
                approverId=int(step["approverId"]),
                status=step["status"],
            )
        )

    request = approval_pb2.ApprovalRequest(
        requestId=int(approval_doc["requestId"]),
        requesterId=int(approval_doc["requesterId"]),
        title=approval_doc["title"],
        content=approval_doc["content"],
        steps=steps_msg,
    )

    response = stub.RequestApproval(request)
    # response.status == "received" 이런 식으로 올 것으로 기대
    return response.status
