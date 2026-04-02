"""WebSocket voice session handler (placeholder for Phase 2)."""

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

router = APIRouter(tags=["voice"])


@router.websocket("/ws/voice/{member_id}")
async def voice_session(websocket: WebSocket, member_id: str):
    """WebSocket endpoint for real-time voice interaction.

    This is a placeholder for Phase 2 implementation.
    Full voice pipeline with STT/TTS will be added later.
    """
    await websocket.accept()
    try:
        await websocket.send_json({
            "type": "info",
            "message": "Voice session connected. Full voice pipeline coming in Phase 2.",
        })
        while True:
            data = await websocket.receive_json()
            msg_type = data.get("type", "")

            if msg_type == "audio_chunk":
                await websocket.send_json({
                    "type": "error",
                    "message": "Voice processing not yet implemented. Use the /api/ask endpoint for text-based interaction.",
                })
            elif msg_type == "mode_switch":
                await websocket.send_json({
                    "type": "mode_changed",
                    "mode": data.get("mode", "ask"),
                })
            elif msg_type == "command":
                await websocket.send_json({
                    "type": "info",
                    "message": f"Command received: {data.get('command')}",
                })

    except WebSocketDisconnect:
        pass
