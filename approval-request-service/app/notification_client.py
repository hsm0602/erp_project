import os
import requests
from typing import Optional

NOTIFICATION_SERVICE_URL = os.getenv(
    "NOTIFICATION_SERVICE_URL", "http://localhost:8004"
)


def send_final_notification(
    requester_id: int,
    request_id: int,
    result: str,        # "approved" or "rejected"
    final_result: str,  # "approved" or "rejected"
    rejected_by: Optional[int] = None,
):
    """
    Notification Service의 POST /notify 호출
    """
    payload = {
        "requestId": request_id,
        "requesterId": requester_id,
        "result": result,
        "finalResult": final_result,
    }
    if rejected_by is not None:
        payload["rejectedBy"] = rejected_by

    url = f"{NOTIFICATION_SERVICE_URL}/notify"
    resp = requests.post(url, json=payload, timeout=3)

    # 실패하더라도 서비스 전체를 죽일지는 설계에 따라 다름.
    # 여기서는 에러를 raise 해서 로그로라도 확인 가능하게 함.
    resp.raise_for_status()
