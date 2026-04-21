from fastapi import APIRouter, WebSocket, WebSocketDisconnect

router = APIRouter(tags=["ws"])


@router.websocket("/ws/live")
async def ws_live(websocket: WebSocket):
    await websocket.accept()
    try:
        while True:
            await websocket.receive_text()  # TODO Fase 1: emitir TimingState a 1Hz
    except WebSocketDisconnect:
        pass
