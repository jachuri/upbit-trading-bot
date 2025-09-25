"""
WebSocket 연결 관리자
"""
import asyncio
import json
from typing import Dict, List, Set
from datetime import datetime
from fastapi import WebSocket, WebSocketDisconnect
from loguru import logger

from ..core.config import settings


class WebSocketManager:
    """WebSocket 연결 관리 클래스"""

    def __init__(self):
        # 활성 연결 관리
        self.active_connections: Dict[str, WebSocket] = {}
        self.subscriptions: Dict[str, Set[str]] = {}  # client_id -> subscribed_channels
        self.channels: Dict[str, Set[str]] = {}  # channel -> client_ids

        # 브로드캐스트 큐
        self.broadcast_queue: asyncio.Queue = asyncio.Queue()
        self.is_broadcasting = False

    async def connect(self, websocket: WebSocket, client_id: str):
        """클라이언트 연결"""
        try:
            await websocket.accept()
            self.active_connections[client_id] = websocket
            self.subscriptions[client_id] = set()

            logger.info(f"WebSocket 클라이언트 연결: {client_id}")

            # 환영 메시지 전송
            await self._send_personal_message(client_id, {
                "type": "connection",
                "status": "connected",
                "client_id": client_id,
                "timestamp": datetime.now().isoformat(),
                "available_channels": [
                    "market_data",
                    "trading_signals",
                    "portfolio_updates",
                    "order_updates",
                    "system_status"
                ]
            })

        except Exception as e:
            logger.error(f"WebSocket 연결 실패 ({client_id}): {e}")

    async def disconnect(self, client_id: str):
        """클라이언트 연결 해제"""
        try:
            # 모든 채널 구독 해제
            if client_id in self.subscriptions:
                for channel in self.subscriptions[client_id].copy():
                    await self.unsubscribe(client_id, channel)

            # 연결 제거
            if client_id in self.active_connections:
                del self.active_connections[client_id]

            if client_id in self.subscriptions:
                del self.subscriptions[client_id]

            logger.info(f"WebSocket 클라이언트 연결 해제: {client_id}")

        except Exception as e:
            logger.error(f"WebSocket 연결 해제 실패 ({client_id}): {e}")

    async def subscribe(self, client_id: str, channel: str):
        """채널 구독"""
        try:
            if client_id not in self.active_connections:
                return False

            # 구독 정보 업데이트
            self.subscriptions[client_id].add(channel)

            if channel not in self.channels:
                self.channels[channel] = set()
            self.channels[channel].add(client_id)

            # 구독 확인 메시지 전송
            await self._send_personal_message(client_id, {
                "type": "subscription",
                "status": "subscribed",
                "channel": channel,
                "timestamp": datetime.now().isoformat()
            })

            logger.info(f"채널 구독: {client_id} -> {channel}")
            return True

        except Exception as e:
            logger.error(f"채널 구독 실패 ({client_id}, {channel}): {e}")
            return False

    async def unsubscribe(self, client_id: str, channel: str):
        """채널 구독 해제"""
        try:
            # 구독 정보 제거
            if client_id in self.subscriptions:
                self.subscriptions[client_id].discard(channel)

            if channel in self.channels:
                self.channels[channel].discard(client_id)
                # 채널에 구독자가 없으면 채널 제거
                if not self.channels[channel]:
                    del self.channels[channel]

            # 구독 해제 확인 메시지 전송
            await self._send_personal_message(client_id, {
                "type": "subscription",
                "status": "unsubscribed",
                "channel": channel,
                "timestamp": datetime.now().isoformat()
            })

            logger.info(f"채널 구독 해제: {client_id} <- {channel}")
            return True

        except Exception as e:
            logger.error(f"채널 구독 해제 실패 ({client_id}, {channel}): {e}")
            return False

    async def broadcast_to_channel(self, channel: str, message: dict):
        """특정 채널에 메시지 브로드캐스트"""
        try:
            if channel not in self.channels or not self.channels[channel]:
                return

            # 메시지에 채널 정보 추가
            message.update({
                "channel": channel,
                "timestamp": datetime.now().isoformat()
            })

            # 해당 채널 구독자들에게 메시지 전송
            disconnected_clients = []
            for client_id in self.channels[channel].copy():
                try:
                    await self._send_personal_message(client_id, message)
                except:
                    # 연결이 끊어진 클라이언트 표시
                    disconnected_clients.append(client_id)

            # 끊어진 연결 정리
            for client_id in disconnected_clients:
                await self.disconnect(client_id)

        except Exception as e:
            logger.error(f"채널 브로드캐스트 실패 ({channel}): {e}")

    async def broadcast_to_all(self, message: dict):
        """모든 연결된 클라이언트에게 메시지 브로드캐스트"""
        try:
            message.update({
                "timestamp": datetime.now().isoformat()
            })

            disconnected_clients = []
            for client_id in list(self.active_connections.keys()):
                try:
                    await self._send_personal_message(client_id, message)
                except:
                    disconnected_clients.append(client_id)

            # 끊어진 연결 정리
            for client_id in disconnected_clients:
                await self.disconnect(client_id)

        except Exception as e:
            logger.error(f"전체 브로드캐스트 실패: {e}")

    async def _send_personal_message(self, client_id: str, message: dict):
        """개별 클라이언트에게 메시지 전송"""
        try:
            if client_id in self.active_connections:
                websocket = self.active_connections[client_id]
                await websocket.send_text(json.dumps(message, ensure_ascii=False))

        except Exception as e:
            logger.error(f"개별 메시지 전송 실패 ({client_id}): {e}")
            # 연결이 끊어진 경우 정리
            await self.disconnect(client_id)

    async def handle_client_message(self, client_id: str, message: dict):
        """클라이언트로부터 받은 메시지 처리"""
        try:
            message_type = message.get("type")

            if message_type == "subscribe":
                channel = message.get("channel")
                if channel:
                    await self.subscribe(client_id, channel)

            elif message_type == "unsubscribe":
                channel = message.get("channel")
                if channel:
                    await self.unsubscribe(client_id, channel)

            elif message_type == "ping":
                await self._send_personal_message(client_id, {
                    "type": "pong",
                    "timestamp": datetime.now().isoformat()
                })

            elif message_type == "get_status":
                await self._send_status(client_id)

            else:
                await self._send_personal_message(client_id, {
                    "type": "error",
                    "message": f"알 수 없는 메시지 타입: {message_type}"
                })

        except Exception as e:
            logger.error(f"클라이언트 메시지 처리 실패 ({client_id}): {e}")

    async def _send_status(self, client_id: str):
        """클라이언트에게 상태 정보 전송"""
        try:
            status = {
                "type": "status",
                "active_connections": len(self.active_connections),
                "subscriptions": {
                    channel: len(clients) for channel, clients in self.channels.items()
                },
                "client_subscriptions": list(self.subscriptions.get(client_id, set())),
                "server_time": datetime.now().isoformat()
            }

            await self._send_personal_message(client_id, status)

        except Exception as e:
            logger.error(f"상태 정보 전송 실패 ({client_id}): {e}")

    def get_connection_stats(self) -> dict:
        """연결 통계 반환"""
        return {
            "active_connections": len(self.active_connections),
            "total_channels": len(self.channels),
            "channel_stats": {
                channel: len(clients) for channel, clients in self.channels.items()
            },
            "timestamp": datetime.now().isoformat()
        }

    async def start_heartbeat(self):
        """하트비트 시작 (연결 상태 확인)"""
        while True:
            try:
                await asyncio.sleep(settings.WS_HEARTBEAT_INTERVAL)

                # 모든 연결에 ping 전송
                ping_message = {
                    "type": "ping",
                    "timestamp": datetime.now().isoformat()
                }

                await self.broadcast_to_all(ping_message)

            except Exception as e:
                logger.error(f"하트비트 실패: {e}")
                await asyncio.sleep(5)


# 싱글톤 WebSocket 매니저
websocket_manager = WebSocketManager()