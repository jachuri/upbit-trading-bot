"""
업비트 초단타 자동투자봇 API 라우터
FastAPI 엔드포인트 정의
"""

from fastapi import APIRouter, HTTPException, Depends
from typing import Dict, List, Any, Optional
from pydantic import BaseModel
from datetime import datetime

from config.settings import RISK_STRATEGIES, TARGET_COINS
from backend.utils.logger import setup_logger

# 라우터 인스턴스
trading_router = APIRouter()
monitor_router = APIRouter()

logger = setup_logger()

# 전역 변수 (main.py에서 설정됨)
trading_engine = None
websocket_manager = None


def get_trading_engine():
    """거래 엔진 의존성 주입"""
    global trading_engine
    if not trading_engine:
        raise HTTPException(status_code=503, detail="거래 엔진이 초기화되지 않았습니다")
    return trading_engine


def get_websocket_manager():
    """WebSocket 매니저 의존성 주입"""
    global websocket_manager
    if not websocket_manager:
        raise HTTPException(status_code=503, detail="WebSocket 매니저가 초기화되지 않았습니다")
    return websocket_manager


# === Pydantic 모델 정의 ===

class TradingControlRequest(BaseModel):
    action: str  # start, stop, emergency_stop


class StrategyChangeRequest(BaseModel):
    strategy: str  # LOW_RISK, MEDIUM_RISK, HIGH_RISK


class PositionCloseRequest(BaseModel):
    coin: str
    reason: Optional[str] = "MANUAL"


# === 거래 관련 엔드포인트 ===

@trading_router.post("/control")
async def trading_control(
    request: TradingControlRequest,
    engine = Depends(get_trading_engine),
    ws_manager = Depends(get_websocket_manager)
):
    """
    거래 봇 제어 (시작/정지/긴급정지)
    """
    try:
        if request.action == "start":
            result = await engine.start()
            message = "거래 봇 시작됨" if result else "거래 봇 시작 실패"

        elif request.action == "stop":
            await engine.stop()
            result = True
            message = "거래 봇 정지됨 (기존 포지션 유지)"

        elif request.action == "emergency_stop":
            await engine.emergency_stop()
            result = True
            message = "긴급 정지 완료 (모든 포지션 청산)"

        else:
            raise HTTPException(status_code=400, detail="유효하지 않은 액션")

        # WebSocket으로 상태 업데이트 브로드캐스트
        status_update = {
            "action": request.action,
            "result": result,
            "message": message,
            "timestamp": datetime.now().isoformat(),
            "current_status": engine.get_status()
        }

        await ws_manager.send_trading_update(status_update)

        return {
            "success": result,
            "message": message,
            "timestamp": datetime.now().isoformat()
        }

    except Exception as e:
        logger.error(f"❌ 거래 제어 오류: {str(e)}")
        raise HTTPException(status_code=500, detail=f"거래 제어 오류: {str(e)}")


@trading_router.post("/strategy")
async def change_strategy(
    request: StrategyChangeRequest,
    engine = Depends(get_trading_engine),
    ws_manager = Depends(get_websocket_manager)
):
    """
    거래 전략 변경
    """
    try:
        if request.strategy not in RISK_STRATEGIES:
            available_strategies = list(RISK_STRATEGIES.keys())
            raise HTTPException(
                status_code=400,
                detail=f"유효하지 않은 전략. 사용 가능한 전략: {available_strategies}"
            )

        result = await engine.set_strategy(request.strategy)

        if result:
            message = f"거래 전략이 {RISK_STRATEGIES[request.strategy]['name']}로 변경되었습니다"
        else:
            message = "거래 전략 변경 실패"

        # WebSocket 업데이트
        strategy_update = {
            "old_strategy": engine.current_strategy,
            "new_strategy": request.strategy,
            "result": result,
            "message": message,
            "strategy_details": RISK_STRATEGIES[request.strategy],
            "timestamp": datetime.now().isoformat()
        }

        await ws_manager.send_trading_update(strategy_update)

        return {
            "success": result,
            "message": message,
            "current_strategy": request.strategy,
            "strategy_details": RISK_STRATEGIES[request.strategy],
            "timestamp": datetime.now().isoformat()
        }

    except Exception as e:
        logger.error(f"❌ 전략 변경 오류: {str(e)}")
        raise HTTPException(status_code=500, detail=f"전략 변경 오류: {str(e)}")


@trading_router.post("/position/close")
async def close_position(
    request: PositionCloseRequest,
    engine = Depends(get_trading_engine),
    ws_manager = Depends(get_websocket_manager)
):
    """
    개별 포지션 청산
    """
    try:
        if request.coin not in TARGET_COINS['ALL']:
            raise HTTPException(
                status_code=400,
                detail=f"유효하지 않은 코인. 지원 코인: {TARGET_COINS['ALL']}"
            )

        # 포지션 존재 확인
        if not engine.active_positions.get(request.coin):
            raise HTTPException(
                status_code=404,
                detail=f"{request.coin}에 활성 포지션이 없습니다"
            )

        await engine._close_position(request.coin, request.reason or "MANUAL")

        # WebSocket 업데이트
        close_update = {
            "coin": request.coin,
            "reason": request.reason,
            "timestamp": datetime.now().isoformat(),
            "remaining_positions": {
                coin: pos for coin, pos in engine.active_positions.items()
                if pos is not None
            }
        }

        await ws_manager.send_trading_update(close_update)

        return {
            "success": True,
            "message": f"{request.coin} 포지션이 청산되었습니다",
            "timestamp": datetime.now().isoformat()
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ 포지션 청산 오류: {str(e)}")
        raise HTTPException(status_code=500, detail=f"포지션 청산 오류: {str(e)}")


@trading_router.post("/position/close-all")
async def close_all_positions(
    engine = Depends(get_trading_engine),
    ws_manager = Depends(get_websocket_manager)
):
    """
    모든 포지션 청산
    """
    try:
        closed_positions = []

        for coin in TARGET_COINS['ALL']:
            if engine.active_positions.get(coin):
                await engine._close_position(coin, "MANUAL_ALL")
                closed_positions.append(coin)

        # WebSocket 업데이트
        close_all_update = {
            "closed_positions": closed_positions,
            "timestamp": datetime.now().isoformat(),
            "message": f"{len(closed_positions)}개 포지션이 청산되었습니다"
        }

        await ws_manager.send_trading_update(close_all_update)

        return {
            "success": True,
            "message": f"{len(closed_positions)}개 포지션이 청산되었습니다",
            "closed_positions": closed_positions,
            "timestamp": datetime.now().isoformat()
        }

    except Exception as e:
        logger.error(f"❌ 전체 포지션 청산 오류: {str(e)}")
        raise HTTPException(status_code=500, detail=f"전체 포지션 청산 오류: {str(e)}")


@trading_router.get("/status")
async def get_trading_status(engine = Depends(get_trading_engine)):
    """
    현재 거래 상태 조회
    """
    try:
        status = engine.get_status()

        # 추가 상세 정보
        detailed_status = {
            **status,
            "active_positions_detail": {
                coin: pos for coin, pos in engine.active_positions.items()
                if pos is not None
            },
            "recent_trades": engine.order_history[-10:] if engine.order_history else [],
            "available_strategies": list(RISK_STRATEGIES.keys()),
            "current_strategy_details": RISK_STRATEGIES[status['current_strategy']],
            "timestamp": datetime.now().isoformat()
        }

        return detailed_status

    except Exception as e:
        logger.error(f"❌ 거래 상태 조회 오류: {str(e)}")
        raise HTTPException(status_code=500, detail=f"거래 상태 조회 오류: {str(e)}")


@trading_router.get("/history")
async def get_trading_history(
    limit: int = 50,
    coin: Optional[str] = None,
    engine = Depends(get_trading_engine)
):
    """
    거래 기록 조회
    """
    try:
        history = engine.order_history

        # 코인 필터링
        if coin:
            if coin not in TARGET_COINS['ALL']:
                raise HTTPException(
                    status_code=400,
                    detail=f"유효하지 않은 코인. 지원 코인: {TARGET_COINS['ALL']}"
                )
            history = [trade for trade in history if trade.get('coin') == coin]

        # 최신 순으로 정렬하고 제한
        history = sorted(history, key=lambda x: x.get('close_time', datetime.min), reverse=True)
        limited_history = history[:limit]

        # 통계 계산
        total_trades = len(history)
        profitable_trades = len([t for t in history if t.get('pnl', 0) > 0])
        win_rate = (profitable_trades / total_trades * 100) if total_trades > 0 else 0
        total_pnl = sum(t.get('pnl', 0) for t in history)

        return {
            "trades": limited_history,
            "statistics": {
                "total_trades": total_trades,
                "profitable_trades": profitable_trades,
                "win_rate": round(win_rate, 2),
                "total_pnl": round(total_pnl, 2)
            },
            "timestamp": datetime.now().isoformat()
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ 거래 기록 조회 오류: {str(e)}")
        raise HTTPException(status_code=500, detail=f"거래 기록 조회 오류: {str(e)}")


# === 모니터링 관련 엔드포인트 ===

@monitor_router.get("/market-data")
async def get_market_data(
    coin: Optional[str] = None,
    ws_manager = Depends(get_websocket_manager)
):
    """
    실시간 시장 데이터 조회
    """
    try:
        live_data = ws_manager.get_live_data(coin)
        orderbook_data = ws_manager.get_orderbook_data(coin)

        return {
            "live_data": live_data,
            "orderbook_data": orderbook_data,
            "client_count": ws_manager.get_client_count(),
            "connection_status": ws_manager.is_connected(),
            "timestamp": datetime.now().isoformat()
        }

    except Exception as e:
        logger.error(f"❌ 시장 데이터 조회 오류: {str(e)}")
        raise HTTPException(status_code=500, detail=f"시장 데이터 조회 오류: {str(e)}")


@monitor_router.get("/system-status")
async def get_system_status(
    engine = Depends(get_trading_engine),
    ws_manager = Depends(get_websocket_manager)
):
    """
    시스템 상태 모니터링
    """
    try:
        import psutil

        # 시스템 리소스 정보
        system_info = {
            "cpu_percent": psutil.cpu_percent(interval=1),
            "memory_info": {
                "total": psutil.virtual_memory().total,
                "used": psutil.virtual_memory().used,
                "percent": psutil.virtual_memory().percent
            },
            "disk_info": {
                "total": psutil.disk_usage('.').total,
                "used": psutil.disk_usage('.').used,
                "percent": (psutil.disk_usage('.').used / psutil.disk_usage('.').total) * 100
            }
        }

        # 애플리케이션 상태
        app_status = {
            "trading_engine": {
                "is_running": engine.is_running,
                "current_strategy": engine.current_strategy,
                "active_positions": sum(1 for pos in engine.active_positions.values() if pos is not None),
                "consecutive_losses": engine.consecutive_losses
            },
            "websocket_manager": {
                "is_connected": ws_manager.is_connected(),
                "client_count": ws_manager.get_client_count()
            }
        }

        return {
            "system": system_info,
            "application": app_status,
            "timestamp": datetime.now().isoformat()
        }

    except Exception as e:
        logger.error(f"❌ 시스템 상태 조회 오류: {str(e)}")
        raise HTTPException(status_code=500, detail=f"시스템 상태 조회 오류: {str(e)}")


@monitor_router.get("/performance")
async def get_performance_metrics(engine = Depends(get_trading_engine)):
    """
    성과 지표 조회
    """
    try:
        # 오늘 거래 필터링
        today = datetime.now().date()
        today_trades = [
            trade for trade in engine.order_history
            if trade.get('close_time', datetime.min).date() == today
        ]

        # 일일 통계
        daily_stats = {
            "trades_count": len(today_trades),
            "profitable_trades": len([t for t in today_trades if t.get('pnl', 0) > 0]),
            "daily_pnl": sum(t.get('pnl', 0) for t in today_trades),
            "win_rate": 0,
            "average_hold_time": 0
        }

        if daily_stats["trades_count"] > 0:
            daily_stats["win_rate"] = (daily_stats["profitable_trades"] / daily_stats["trades_count"]) * 100

            # 평균 보유 시간 계산 (분 단위)
            hold_times = []
            for trade in today_trades:
                if trade.get('entry_time') and trade.get('close_time'):
                    hold_time = (trade['close_time'] - trade['entry_time']).total_seconds() / 60
                    hold_times.append(hold_time)

            if hold_times:
                daily_stats["average_hold_time"] = sum(hold_times) / len(hold_times)

        # 코인별 성과
        coin_performance = {}
        for coin in TARGET_COINS['ALL']:
            coin_trades = [t for t in today_trades if t.get('coin') == coin]
            coin_pnl = sum(t.get('pnl', 0) for t in coin_trades)
            coin_performance[coin] = {
                "trades": len(coin_trades),
                "pnl": coin_pnl,
                "win_rate": (len([t for t in coin_trades if t.get('pnl', 0) > 0]) / len(coin_trades) * 100) if coin_trades else 0
            }

        return {
            "daily_stats": daily_stats,
            "coin_performance": coin_performance,
            "current_balance": engine.current_balance,
            "timestamp": datetime.now().isoformat()
        }

    except Exception as e:
        logger.error(f"❌ 성과 지표 조회 오류: {str(e)}")
        raise HTTPException(status_code=500, detail=f"성과 지표 조회 오류: {str(e)}")


@monitor_router.get("/config")
async def get_configuration():
    """
    현재 설정 정보 조회
    """
    try:
        return {
            "risk_strategies": RISK_STRATEGIES,
            "target_coins": TARGET_COINS,
            "trading_mode": "PAPER" if True else "LIVE",  # settings.TRADING_MODE
            "min_order_amount": 10000,  # settings.MIN_ORDER_AMOUNT
            "timestamp": datetime.now().isoformat()
        }

    except Exception as e:
        logger.error(f"❌ 설정 조회 오류: {str(e)}")
        raise HTTPException(status_code=500, detail=f"설정 조회 오류: {str(e)}")


# 전역 변수 설정 함수들 (main.py에서 호출)
def set_trading_engine(engine):
    """거래 엔진 인스턴스 설정"""
    global trading_engine
    trading_engine = engine


def set_websocket_manager(manager):
    """WebSocket 매니저 인스턴스 설정"""
    global websocket_manager
    websocket_manager = manager