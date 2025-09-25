#!/usr/bin/env python3
"""
업비트 자동투자봇 API 테스트 스크립트
"""

import asyncio
import aiohttp
import json
import websockets
import logging

# 로깅 설정
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

BASE_URL = "http://localhost:8000"
WS_URL = "ws://localhost:8000/ws/realtime"
LEGACY_WS_URL = "ws://localhost:8000/ws/legacy"

async def test_rest_endpoints():
    """REST API 엔드포인트 테스트"""
    async with aiohttp.ClientSession() as session:
        endpoints = [
            "/",
            "/api/v1/health",
            "/api/v1/websocket/status"
        ]

        for endpoint in endpoints:
            try:
                url = f"{BASE_URL}{endpoint}"
                logger.info(f"🔍 테스트 중: {url}")

                async with session.get(url) as response:
                    if response.status == 200:
                        data = await response.json()
                        logger.info(f"✅ {endpoint}: {response.status}")
                        logger.info(f"   응답: {json.dumps(data, indent=2, ensure_ascii=False)}")
                    else:
                        text = await response.text()
                        logger.error(f"❌ {endpoint}: {response.status} - {text}")

            except Exception as e:
                logger.error(f"❌ {endpoint} 테스트 실패: {str(e)}")

async def test_websocket_connection():
    """WebSocket 연결 테스트"""
    try:
        logger.info(f"🔗 WebSocket 연결 테스트: {WS_URL}")

        async with websockets.connect(WS_URL) as websocket:
            logger.info("✅ WebSocket 연결 성공")

            # ping 메시지 전송
            ping_message = {
                "type": "ping",
                "timestamp": "2025-09-24T23:00:00Z"
            }

            await websocket.send(json.dumps(ping_message))
            logger.info(f"📤 Ping 전송: {ping_message}")

            # pong 응답 수신
            response = await asyncio.wait_for(websocket.recv(), timeout=5.0)
            data = json.loads(response)

            if data.get("type") == "pong":
                logger.info(f"📥 Pong 수신: {data}")
                logger.info("✅ WebSocket 통신 성공")
            else:
                logger.warning(f"⚠️ 예상하지 못한 응답: {data}")

    except Exception as e:
        logger.error(f"❌ WebSocket 테스트 실패: {str(e)}")

async def test_legacy_websocket():
    """레거시 WebSocket 연결 테스트"""
    try:
        logger.info(f"🔗 레거시 WebSocket 연결 테스트: {LEGACY_WS_URL}")

        async with websockets.connect(LEGACY_WS_URL) as websocket:
            logger.info("✅ 레거시 WebSocket 연결 성공")

            # ping 메시지 전송
            ping_message = {
                "type": "ping",
                "timestamp": "2025-09-24T23:00:00Z"
            }

            await websocket.send(json.dumps(ping_message))
            logger.info(f"📤 Ping 전송: {ping_message}")

            # 응답 수신
            response = await asyncio.wait_for(websocket.recv(), timeout=5.0)
            data = json.loads(response)

            if data.get("type") == "pong":
                logger.info(f"📥 Pong 수신: {data}")
                logger.info("✅ 레거시 WebSocket 통신 성공")
            else:
                logger.warning(f"⚠️ 예상하지 못한 응답: {data}")

    except Exception as e:
        logger.error(f"❌ 레거시 WebSocket 테스트 실패: {str(e)}")

async def main():
    """메인 테스트 함수"""
    logger.info("🚀 업비트 자동투자봇 API 테스트 시작")

    # REST API 테스트
    await test_rest_endpoints()

    print("\n" + "="*50 + "\n")

    # WebSocket 테스트
    await test_websocket_connection()

    print("\n" + "="*50 + "\n")

    # 레거시 WebSocket 테스트
    await test_legacy_websocket()

    logger.info("🏁 모든 테스트 완료")

if __name__ == "__main__":
    asyncio.run(main())