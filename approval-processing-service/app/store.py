from typing import Dict, List, Any
from threading import Lock

# key: approverId(str), value: list[dict] (결재 건 정보)
_pending_map: Dict[str, List[dict]] = {}
_lock = Lock()


def add_pending_approval(approver_id: int, approval_doc: dict):
    """
    approverId별 인메모리 대기 리스트에 추가.
    approval_doc 예:
    {
      "requestId": 1,
      "requesterId": 1,
      "title": "...",
      "content": "...",
      "steps": [...]
    }
    """
    key = str(approver_id)
    with _lock:
        if key not in _pending_map:
            _pending_map[key] = []
        _pending_map[key].append(approval_doc)


def get_pending_list(approver_id: int) -> list[dict]:
    key = str(approver_id)
    with _lock:
        return list(_pending_map.get(key, []))


def pop_pending_item(approver_id: int, request_id: int) -> dict | None:
    """
    approverId의 대기 목록에서 해당 requestId를 찾아 제거 후 반환.
    없으면 None.
    """
    key = str(approver_id)
    with _lock:
        items = _pending_map.get(key, [])
        for idx, item in enumerate(items):
            if int(item.get("requestId")) == int(request_id):
                return items.pop(idx)
    return None
