from fastapi import WebSocket

class ConnectionManager:
    def __init__(self):
        self.connections: dict[WebSocket, tuple[int, str]] = {}

    async def connect(self, socket: WebSocket, user_id: int, role: str):
        await socket.accept()
        self.connections[socket] = (user_id, role)

    def disconnect(self, socket: WebSocket):
        self.connections.pop(socket, None)

    async def broadcast(self, payload: dict):
        stale = []
        for socket, (user_id, role) in self.connections.copy().items():
            task = payload.get("task") or {}
            if role == "hr" and task.get("assignee_id") != user_id:
                continue
            try:
                await socket.send_json(payload)
            except Exception:
                stale.append(socket)
        for socket in stale:
            self.disconnect(socket)

manager = ConnectionManager()
