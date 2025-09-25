#!/usr/bin/env python3

from fastapi import FastAPI, WebSocket
from fastapi.middleware.cors import CORSMiddleware
import uvicorn
import json
from datetime import datetime

app = FastAPI()

# CORS 설정
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
async def root():
    return {"message": "간단한 백엔드 서버", "status": "ok", "port": 8080}

@app.get("/health")
async def health():
    return {"status": "healthy"}

@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    print("WebSocket 연결 요청 수신")
    await websocket.accept()
    print("WebSocket 연결 수락됨")

    # 환영 메시지
    welcome = {
        "type": "welcome",
        "message": "WebSocket 연결 성공!",
        "timestamp": datetime.now().isoformat()
    }
    await websocket.send_text(json.dumps(welcome))
    print("환영 메시지 전송완료")

    try:
        while True:
            # 클라이언트 메시지 수신
            data = await websocket.receive_text()
            print(f"수신된 메시지: {data}")

            try:
                message = json.loads(data)
                msg_type = message.get('type', 'unknown')

                # Echo 응답
                response = {
                    "type": f"{msg_type}_response",
                    "original": message,
                    "timestamp": datetime.now().isoformat(),
                    "echo": f"서버가 {msg_type} 메시지를 받았습니다."
                }

                await websocket.send_text(json.dumps(response))
                print(f"응답 전송 완료: {msg_type}")

            except json.JSONDecodeError:
                error_response = {
                    "type": "error",
                    "message": "JSON 파싱 오류",
                    "timestamp": datetime.now().isoformat()
                }
                await websocket.send_text(json.dumps(error_response))

    except Exception as e:
        print(f"WebSocket 오류: {e}")
    finally:
        print("WebSocket 연결 종료")

if __name__ == "__main__":
    print("🚀 간단한 백엔드 서버 시작...")
    print("📡 서버: http://localhost:8080")
    print("🔌 WebSocket: ws://localhost:8080/ws")

    uvicorn.run(app, host="127.0.0.1", port=8080, log_level="info")