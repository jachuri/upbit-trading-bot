"""
WebSocket 엔드포인트
"""
import asyncio
import json
from typing import Dict, Any
from fastapi import WebSocket, WebSocketDisconnect, Depends
from loguru import logger
import uuid

from .manager import websocket_manager
from ..api.trading import get_trading_engine
from ..services.trading_engine import TradingEngine


async def websocket_endpoint(websocket: WebSocket, trading_engine: TradingEngine = Depends(get_trading_engine)):
    """메인 WebSocket 엔드포인트"""
    client_id = str(uuid.uuid4())

    try:
        await websocket_manager.connect(websocket, client_id)

        # 데이터 스트리밍 태스크 시작
        streaming_task = asyncio.create_task(
            start_data_streaming(client_id, trading_engine)
        )

        # 메시지 수신 루프
        while True:
            try:
                # 클라이언트로부터 메시지 수신
                data = await websocket.receive_text()
                message = json.loads(data)

                # 메시지 처리
                await websocket_manager.handle_client_message(client_id, message)

            except WebSocketDisconnect:
                logger.info(f"WebSocket 클라이언트 연결 해제: {client_id}")
                break

            except json.JSONDecodeError as e:
                logger.warning(f"잘못된 JSON 메시지 ({client_id}): {e}")
                await websocket_manager._send_personal_message(client_id, {
                    "type": "error",
                    "message": "잘못된 JSON 형식입니다"
                })

            except Exception as e:
                logger.error(f"WebSocket 메시지 처리 오류 ({client_id}): {e}")

    except Exception as e:
        logger.error(f"WebSocket 연결 오류: {e}")

    finally:
        # 정리 작업
        if 'streaming_task' in locals():
            streaming_task.cancel()
        await websocket_manager.disconnect(client_id)


async def start_data_streaming(client_id: str, trading_engine: TradingEngine):
    """실시간 데이터 스트리밍"""
    try:
        while client_id in websocket_manager.active_connections:
            # 시장 데이터 스트리밍
            await stream_market_data(client_id, trading_engine)

            # 거래 신호 스트리밍
            await stream_trading_signals(client_id, trading_engine)

            # 포트폴리오 업데이트 스트리밍
            await stream_portfolio_updates(client_id, trading_engine)

            # 주문 상태 스트리밍
            await stream_order_updates(client_id, trading_engine)

            # 시스템 상태 스트리밍
            await stream_system_status(client_id, trading_engine)

            # 1초 간격으로 업데이트
            await asyncio.sleep(1.0)

    except asyncio.CancelledError:
        logger.info(f"데이터 스트리밍 취소됨: {client_id}")
    except Exception as e:
        logger.error(f"데이터 스트리밍 오류 ({client_id}): {e}")


async def stream_market_data(client_id: str, trading_engine: TradingEngine):
    """시장 데이터 스트리밍"""
    try:
        if "market_data" not in websocket_manager.subscriptions.get(client_id, set()):
            return

        if not trading_engine.market_data_cache:
            return

        # 모든 심볼의 시장 데이터
        market_data = {}
        for symbol, data in trading_engine.market_data_cache.items():
            market_data[symbol] = {
                "price": float(data.price),
                "volume": float(data.volume),
                "change_24h": data.change_24h,
                "high_24h": float(data.high_24h),
                "low_24h": float(data.low_24h),
                "timestamp": data.timestamp.isoformat()
            }

        await websocket_manager.broadcast_to_channel("market_data", {
            "type": "market_data",
            "data": market_data
        })

    except Exception as e:
        logger.error(f"시장 데이터 스트리밍 실패: {e}")


async def stream_trading_signals(client_id: str, trading_engine: TradingEngine):
    """거래 신호 스트리밍"""
    try:
        if "trading_signals" not in websocket_manager.subscriptions.get(client_id, set()):
            return

        if not trading_engine.indicators_cache or not trading_engine.market_data_cache:
            return

        signals = {}
        for symbol in trading_engine.indicators_cache:
            if symbol in trading_engine.market_data_cache:
                indicators = trading_engine.indicators_cache[symbol]
                market_data = trading_engine.market_data_cache[symbol]

                signal_data = trading_engine.technical_analysis.generate_trading_signal(
                    indicators, market_data.price
                )

                signals[symbol] = {
                    "recommendation": signal_data["recommendation"],
                    "confidence": signal_data["confidence"],
                    "score": signal_data["score"],
                    "indicators": signal_data["indicators"],
                    "current_price": float(market_data.price)
                }

        if signals:
            await websocket_manager.broadcast_to_channel("trading_signals", {
                "type": "trading_signals",
                "data": signals
            })

    except Exception as e:
        logger.error(f"거래 신호 스트리밍 실패: {e}")


async def stream_portfolio_updates(client_id: str, trading_engine: TradingEngine):
    """포트폴리오 업데이트 스트리밍"""
    try:
        if "portfolio_updates" not in websocket_manager.subscriptions.get(client_id, set()):
            return

        if not trading_engine.portfolio:
            return

        portfolio_data = {
            "total_krw": float(trading_engine.portfolio.total_krw),
            "available_krw": float(trading_engine.portfolio.available_krw),
            "positions": {
                k: float(v) for k, v in trading_engine.portfolio.positions.items()
            },
            "total_value": float(trading_engine.portfolio.total_value),
            "daily_pnl": float(trading_engine.portfolio.daily_pnl),
            "daily_pnl_pct": trading_engine.portfolio.daily_pnl_pct,
            "risk_level": trading_engine.portfolio.risk_level.value
        }

        await websocket_manager.broadcast_to_channel("portfolio_updates", {
            "type": "portfolio_updates",
            "data": portfolio_data
        })

    except Exception as e:
        logger.error(f"포트폴리오 업데이트 스트리밍 실패: {e}")


async def stream_order_updates(client_id: str, trading_engine: TradingEngine):
    """주문 상태 업데이트 스트리밍"""
    try:
        if "order_updates" not in websocket_manager.subscriptions.get(client_id, set()):
            return

        if not trading_engine.active_orders:
            return

        orders_data = []
        for order_id, order in trading_engine.active_orders.items():
            orders_data.append({
                "order_id": order.order_id,
                "symbol": order.symbol,
                "side": order.side.value,
                "amount": float(order.amount),
                "price": float(order.price) if order.price else None,
                "status": order.status.value,
                "filled_amount": float(order.filled_amount),
                "fee": float(order.fee),
                "timestamp": order.timestamp.isoformat()
            })

        await websocket_manager.broadcast_to_channel("order_updates", {
            "type": "order_updates",
            "data": {
                "orders": orders_data,
                "count": len(orders_data)
            }
        })

    except Exception as e:
        logger.error(f"주문 업데이트 스트리밍 실패: {e}")


async def stream_system_status(client_id: str, trading_engine: TradingEngine):
    """시스템 상태 스트리밍"""
    try:
        if "system_status" not in websocket_manager.subscriptions.get(client_id, set()):
            return

        # 거래 엔진 상태
        performance_metrics = await trading_engine.get_performance_metrics()

        # 거래소 상태
        exchange_status = await trading_engine.exchange.health_check()

        # 리스크 메트릭
        risk_metrics = {}
        if trading_engine.portfolio:
            risk_metrics = trading_engine.risk_management.get_risk_metrics(
                trading_engine.portfolio, trading_engine.portfolio.risk_level
            )

        # WebSocket 연결 통계
        ws_stats = websocket_manager.get_connection_stats()

        system_status = {
            "trading_engine": performance_metrics,
            "exchange": exchange_status,
            "risk_metrics": risk_metrics,
            "websocket": ws_stats
        }

        await websocket_manager.broadcast_to_channel("system_status", {
            "type": "system_status",
            "data": system_status
        })

    except Exception as e:
        logger.error(f"시스템 상태 스트리밍 실패: {e}")


# 특별한 이벤트 브로드캐스트 함수들

async def broadcast_trade_executed(order_data: Dict[str, Any]):
    """거래 실행 이벤트 브로드캐스트"""
    try:
        await websocket_manager.broadcast_to_all({
            "type": "trade_executed",
            "data": order_data
        })
    except Exception as e:
        logger.error(f"거래 실행 이벤트 브로드캐스트 실패: {e}")


async def broadcast_alert(alert_type: str, message: str, severity: str = "info"):
    """경고/알림 메시지 브로드캐스트"""
    try:
        await websocket_manager.broadcast_to_all({
            "type": "alert",
            "data": {
                "alert_type": alert_type,
                "message": message,
                "severity": severity  # info, warning, error
            }
        })
    except Exception as e:
        logger.error(f"알림 브로드캐스트 실패: {e}")


async def broadcast_system_shutdown():
    """시스템 종료 알림 브로드캐스트"""
    try:
        await websocket_manager.broadcast_to_all({
            "type": "system_shutdown",
            "message": "시스템이 종료됩니다"
        })
    except Exception as e:
        logger.error(f"시스템 종료 알림 실패: {e}")