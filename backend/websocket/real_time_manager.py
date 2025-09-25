"""
실시간 WebSocket 데이터 전송 매니저
FastAPI WebSocket PubSub를 사용한 최신 구현
"""

import asyncio
import json
import logging
from typing import Dict, List, Any, Optional
from datetime import datetime
from contextlib import asynccontextmanager

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.routing import APIRouter

# Context7에서 확인한 최신 패턴 적용
try:
    from fastapi_websocket_pubsub import PubSubEndpoint
    PUBSUB_AVAILABLE = True
except ImportError:
    PUBSUB_AVAILABLE = False
    import warnings
    warnings.warn("fastapi_websocket_pubsub not installed. Using fallback WebSocket manager.")

from config.settings import TARGET_COINS

logger = logging.getLogger(__name__)


class RealTimeDataManager:
    """
    실시간 데이터 전송을 위한 WebSocket PubSub 매니저
    Context7 조회 결과를 바탕으로 최신 FastAPI WebSocket PubSub 패턴 적용
    """

    def __init__(self):
        self.logger = logging.getLogger(__name__)

        # PubSub 엔드포인트 초기화 (최신 패턴)
        if PUBSUB_AVAILABLE:
            self.pubsub_endpoint = PubSubEndpoint()
            self.logger.info("🔄 FastAPI WebSocket PubSub 엔드포인트 초기화 완료")
        else:
            # 폴백: 간단한 연결 관리자
            self.active_connections: Dict[str, List[WebSocket]] = {}
            self.logger.warning("⚠️ PubSub 미설치 - 폴백 WebSocket 매니저 사용")

        # 토픽 정의
        self.TOPICS = {
            'market_data': 'market_data',
            'trading_signals': 'trading_signals',
            'position_updates': 'position_updates',
            'system_status': 'system_status',
            'error_alerts': 'error_alerts'
        }

    def register_routes(self, app: FastAPI):
        """FastAPI 앱에 WebSocket 라우트 등록"""
        if PUBSUB_AVAILABLE:
            # 최신 PubSub 패턴 라우트 등록
            self.pubsub_endpoint.register_route(app, "/ws/realtime")
            self.logger.info("📡 PubSub WebSocket 라우트 등록: /ws/realtime")
        else:
            # 폴백 라우트 등록
            @app.websocket("/ws/realtime")
            async def websocket_endpoint(websocket: WebSocket):
                await self._handle_websocket_fallback(websocket)

        # HTTP 트리거 엔드포인트 (테스트용)
        @app.get("/api/trigger-update")
        async def trigger_test_update():
            """테스트용 실시간 업데이트 트리거"""
            await self.broadcast_system_status({
                'message': 'Manual trigger test',
                'timestamp': datetime.now().isoformat(),
                'status': 'healthy'
            })
            return {"status": "triggered"}

    async def broadcast_market_data(self, market_data: Dict[str, Any]):
        """시장 데이터 실시간 브로드캐스트"""
        try:
            # 데이터 구조화
            formatted_data = {
                'type': 'market_data',
                'timestamp': datetime.now().isoformat(),
                'data': market_data
            }

            if PUBSUB_AVAILABLE:
                # 최신 PubSub 패턴으로 브로드캐스트
                self.pubsub_endpoint.publish(
                    [self.TOPICS['market_data']],
                    data=formatted_data
                )
            else:
                # 폴백: 직접 연결 관리
                await self._broadcast_fallback('market_data', formatted_data)

            self.logger.debug(f"📊 시장 데이터 브로드캐스트: {len(market_data)} 코인")

        except Exception as e:
            self.logger.error(f"❌ 시장 데이터 브로드캐스트 오류: {str(e)}")

    async def broadcast_trading_signal(self, signal_data: Dict[str, Any]):
        """거래 신호 실시간 브로드캐스트"""
        try:
            formatted_data = {
                'type': 'trading_signal',
                'timestamp': datetime.now().isoformat(),
                'data': signal_data
            }

            if PUBSUB_AVAILABLE:
                self.pubsub_endpoint.publish(
                    [self.TOPICS['trading_signals']],
                    data=formatted_data
                )
            else:
                await self._broadcast_fallback('trading_signals', formatted_data)

            self.logger.info(f"📈 거래 신호 브로드캐스트: {signal_data.get('coin', 'Unknown')} - {signal_data.get('signal', 'None')}")

        except Exception as e:
            self.logger.error(f"❌ 거래 신호 브로드캐스트 오류: {str(e)}")

    async def broadcast_position_update(self, position_data: Dict[str, Any]):
        """포지션 업데이트 실시간 브로드캐스트"""
        try:
            formatted_data = {
                'type': 'position_update',
                'timestamp': datetime.now().isoformat(),
                'data': position_data
            }

            if PUBSUB_AVAILABLE:
                self.pubsub_endpoint.publish(
                    [self.TOPICS['position_updates']],
                    data=formatted_data
                )
            else:
                await self._broadcast_fallback('position_updates', formatted_data)

            self.logger.info(f"💼 포지션 업데이트 브로드캐스트: {position_data.get('coin', 'Unknown')}")

        except Exception as e:
            self.logger.error(f"❌ 포지션 업데이트 브로드캐스트 오류: {str(e)}")

    async def broadcast_system_status(self, status_data: Dict[str, Any]):
        """시스템 상태 실시간 브로드캐스트"""
        try:
            formatted_data = {
                'type': 'system_status',
                'timestamp': datetime.now().isoformat(),
                'data': status_data
            }

            if PUBSUB_AVAILABLE:
                self.pubsub_endpoint.publish(
                    [self.TOPICS['system_status']],
                    data=formatted_data
                )
            else:
                await self._broadcast_fallback('system_status', formatted_data)

            self.logger.debug(f"⚡ 시스템 상태 브로드캐스트: {status_data.get('status', 'Unknown')}")

        except Exception as e:
            self.logger.error(f"❌ 시스템 상태 브로드캐스트 오류: {str(e)}")

    async def broadcast_error_alert(self, error_data: Dict[str, Any]):
        """에러 알림 실시간 브로드캐스트"""
        try:
            formatted_data = {
                'type': 'error_alert',
                'timestamp': datetime.now().isoformat(),
                'data': error_data
            }

            if PUBSUB_AVAILABLE:
                self.pubsub_endpoint.publish(
                    [self.TOPICS['error_alerts']],
                    data=formatted_data
                )
            else:
                await self._broadcast_fallback('error_alerts', formatted_data)

            self.logger.warning(f"🚨 에러 알림 브로드캐스트: {error_data.get('message', 'Unknown Error')}")

        except Exception as e:
            self.logger.error(f"❌ 에러 알림 브로드캐스트 오류: {str(e)}")

    # === 폴백 구현 (PubSub 없을 때) ===

    async def _handle_websocket_fallback(self, websocket: WebSocket):
        """폴백 WebSocket 핸들러"""
        await websocket.accept()
        client_id = id(websocket)

        # 모든 토픽에 클라이언트 추가
        for topic in self.TOPICS.values():
            if topic not in self.active_connections:
                self.active_connections[topic] = []
            self.active_connections[topic].append(websocket)

        self.logger.info(f"🔗 WebSocket 클라이언트 연결: {client_id}")

        try:
            # 연결 유지 (heartbeat)
            while True:
                try:
                    # 클라이언트로부터 메시지 수신 (heartbeat 또는 구독 요청)
                    message = await asyncio.wait_for(websocket.receive_text(), timeout=30.0)
                    await self._handle_client_message(websocket, message)
                except asyncio.TimeoutError:
                    # Heartbeat 전송
                    await websocket.send_json({
                        'type': 'heartbeat',
                        'timestamp': datetime.now().isoformat()
                    })

        except WebSocketDisconnect:
            self.logger.info(f"🔌 WebSocket 클라이언트 연결 해제: {client_id}")
        except Exception as e:
            self.logger.error(f"❌ WebSocket 연결 오류: {str(e)}")
        finally:
            # 모든 토픽에서 클라이언트 제거
            for topic in self.TOPICS.values():
                if topic in self.active_connections:
                    try:
                        self.active_connections[topic].remove(websocket)
                    except ValueError:
                        pass

    async def _handle_client_message(self, websocket: WebSocket, message: str):
        """클라이언트 메시지 처리"""
        try:
            data = json.loads(message)
            msg_type = data.get('type', '')

            if msg_type == 'ping':
                await websocket.send_json({'type': 'pong', 'timestamp': datetime.now().isoformat()})
            elif msg_type == 'subscribe':
                # 구독 요청 처리 (향후 확장 가능)
                topics = data.get('topics', [])
                await websocket.send_json({
                    'type': 'subscription_confirmed',
                    'topics': topics,
                    'timestamp': datetime.now().isoformat()
                })

        except json.JSONDecodeError:
            self.logger.warning(f"⚠️ 잘못된 JSON 메시지: {message}")
        except Exception as e:
            self.logger.error(f"❌ 클라이언트 메시지 처리 오류: {str(e)}")

    async def _broadcast_fallback(self, topic: str, data: Dict[str, Any]):
        """폴백 브로드캐스트 구현"""
        if topic not in self.active_connections:
            return

        disconnected = []
        for websocket in self.active_connections[topic]:
            try:
                await websocket.send_json(data)
            except Exception:
                disconnected.append(websocket)

        # 연결 해제된 클라이언트 제거
        for ws in disconnected:
            try:
                self.active_connections[topic].remove(ws)
            except ValueError:
                pass

    def get_connection_stats(self) -> Dict[str, int]:
        """연결 통계 반환"""
        if PUBSUB_AVAILABLE:
            # PubSub에서는 정확한 연결 수를 알기 어려움
            return {
                'mode': 'pubsub',
                'topics': len(self.TOPICS),
                'status': 'active'
            }
        else:
            return {
                'mode': 'fallback',
                'total_connections': sum(len(connections) for connections in self.active_connections.values()),
                'topics': {topic: len(connections) for topic, connections in self.active_connections.items()}
            }


# 글로벌 실시간 데이터 매니저 인스턴스
real_time_manager = RealTimeDataManager()