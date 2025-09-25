from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List
from datetime import datetime
import uvicorn

app = FastAPI(title="Real-Time Chat API")

# CORS configuration for frontend access
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5500"],  # Restrict to frontend origin
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# In-memory message storage (replace with database for production)
messages = []

# Pydantic model for message validation
class Message(BaseModel):
    username: str
    content: str

# Store WebSocket clients
connected_clients = set()

@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await websocket.accept()
    connected_clients.add(websocket)
    try:
        # Send existing messages to new client
        await websocket.send_json({"messages": messages})
        while True:
            data = await websocket.receive_json()
            try:
                # Validate incoming message
                msg = Message(**data)
                if not msg.username.strip() or not msg.content.strip():
                    await websocket.send_json({"error": "Username and message cannot be empty"})
                    continue
                
                # Add timestamp and store message
                message_data = {
                    "username": msg.username,
                    "content": msg.content,
                    "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                }
                messages.append(message_data)
                
                # Broadcast to all clients
                for client in connected_clients:
                    await client.send_json({"messages": [message_data]})
            except ValueError as e:
                await websocket.send_json({"error": "Invalid message format"})
    except WebSocketDisconnect:
        connected_clients.remove(websocket)
    finally:
        if websocket in connected_clients:
            connected_clients.remove(websocket)

@app.get("/messages", response_model=List[Message])
async def get_messages():
    return messages

@app.post("/messages")
async def send_message(msg: Message):
    if not msg.username.strip() or not msg.content.strip():
        raise HTTPException(status_code=400, detail="Username and message cannot be empty")
    message_data = {
        "username": msg.username,
        "content": msg.content,
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    }
    messages.append(message_data)
    # Broadcast to WebSocket clients
    for client in connected_clients:
        await client.send_json({"messages": [message_data]})
    return {"status": "success"}

if __name__ == "__main__":
    uvicorn.run("backend:app", host="127.0.0.1", port=8000, reload=True)
