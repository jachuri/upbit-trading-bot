#!/usr/bin/env python3
"""
백엔드 서버 테스트 스크립트
"""

import sys
import os
from pathlib import Path

# 프로젝트 루트 경로 추가
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

# 환경변수 설정
os.environ['UPBIT_ACCESS_KEY'] = ''
os.environ['UPBIT_SECRET_KEY'] = ''
os.environ['APP_PORT'] = '8080'
os.environ['APP_DEBUG'] = 'true'
os.environ['TRADING_MODE'] = 'paper'

try:
    from fastapi import FastAPI
    from fastapi.middleware.cors import CORSMiddleware
    import uvicorn

    # 간단한 테스트 앱
    app = FastAPI(title="업비트 테스트 서버")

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
        return {"message": "업비트 백엔드 서버 실행 중", "status": "ok", "port": 8080}

    @app.get("/health")
    async def health():
        return {"status": "healthy", "server": "test"}

    @app.websocket("/ws")
    async def websocket_endpoint(websocket):
        await websocket.accept()
        await websocket.send_json({"type": "welcome", "message": "WebSocket 연결 성공"})

        try:
            while True:
                data = await websocket.receive_text()
                await websocket.send_json({"type": "echo", "data": data})
        except Exception as e:
            print(f"WebSocket 오류: {e}")
        finally:
            await websocket.close()

    if __name__ == "__main__":
        print("🚀 테스트 백엔드 서버 시작 중...")
        print(f"📡 서버 주소: http://localhost:8080")
        print(f"🔌 WebSocket: ws://localhost:8080/ws")

        uvicorn.run(app, host="0.0.0.0", port=8080, log_level="info")

except Exception as e:
    print(f"❌ 서버 시작 실패: {e}")
    import traceback
    traceback.print_exc()