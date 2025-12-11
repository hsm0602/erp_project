from fastapi import FastAPI, WebSocket, WebSocketDisconnect, Query
from fastapi import APIRouter
from typing import Dict, List
from pydantic import BaseModel

app = FastAPI(
    title="Notification Service",
    description="결재 결과 실시간 알림 (WebSocket)",
    version="1.0.0",
)

router = APIRouter()

# employeeId (str) -> [WebSocket, ...]
connections: Dict[str, List[WebSocket]] = {}


async def register_connection(employee_id: str, websocket: WebSocket):
    if employee_id not in connections:
        connections[employee_id] = []
    connections[employee_id].append(websocket)


async def unregister_connection(employee_id: str, websocket: WebSocket):
    if employee_id in connections:
        if websocket in connections[employee_id]:
            connections[employee_id].remove(websocket)
        if not connections[employee_id]:
            del connections[employee_id]


class NotifyBody(BaseModel):
    requestId: int
    requesterId: int
    result: str         # "approved" or "rejected"
    finalResult: str    # "approved" or "rejected"
    rejectedBy: int | None = None


@router.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket, id: str = Query(...)):
    """
    클라이언트는 ws://[IP]:8080/ws?id={employeeId} 형태로 접속
    """
    await websocket.accept()
    await register_connection(id, websocket)
    print(f"[WS] Connected: employeeId={id}")

    try:
        while True:
            # 클라이언트에서 오는 메시지는 굳이 처리 안 해도 됨
            _ = await websocket.receive_text()
    except WebSocketDisconnect:
        print(f"[WS] Disconnected: employeeId={id}")
        await unregister_connection(id, websocket)


@router.post("/notify")
async def notify(body: NotifyBody):
    """
    Approval Request Service가 호출하는 REST 엔드포인트
    - requesterId에 해당하는 WebSocket 세션들에게 JSON 메시지 전송
    """
    employee_id = str(body.requesterId)
    payload = body.model_dump()

    if employee_id not in connections or not connections[employee_id]:
        # 접속자가 없을 수도 있으므로 단순히 OK만 반환
        print(f"[WS] No active websocket for employeeId={employee_id}")
        return {"status": "no_client"}

    dead_sockets = []
    for ws in connections[employee_id]:
        try:
            await ws.send_json(payload)
        except Exception as e:
            print(f"[WS] send_json error: {e}")
            dead_sockets.append(ws)

    # 끊어진 연결 정리
    for ws in dead_sockets:
        await unregister_connection(employee_id, ws)

    return {"status": "ok", "delivered": len(connections.get(employee_id, []))}


app.include_router(router)
