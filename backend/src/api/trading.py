"""
거래 관련 API 라우터
"""
from fastapi import APIRouter, HTTPException, Depends, BackgroundTasks
from typing import Dict, List, Optional
from datetime import datetime
from loguru import logger

from ..models.trading import (
    OrderRequest, OrderResponse, Portfolio, MarketData,
    TechnicalIndicators, TradingStats, RiskLevel
)
from ..services.trading_engine import TradingEngine
from ..core.config import settings

# 싱글톤 거래 엔진 인스턴스
trading_engine = TradingEngine()

router = APIRouter(prefix="/trading", tags=["trading"])


async def get_trading_engine() -> TradingEngine:
    """거래 엔진 의존성 주입"""
    return trading_engine


@router.post("/start", summary="자동 거래 시작")
async def start_trading(
    background_tasks: BackgroundTasks,
    engine: TradingEngine = Depends(get_trading_engine)
):
    """자동 거래 시작"""
    try:
        if engine.is_running:
            raise HTTPException(status_code=400, detail="거래가 이미 실행 중입니다")

        # 거래 엔진 초기화
        if not await engine.initialize():
            raise HTTPException(status_code=500, detail="거래 엔진 초기화 실패")

        # 백그라운드에서 거래 시작
        background_tasks.add_task(engine.start_trading)

        logger.info("자동 거래 시작 요청")
        return {"status": "success", "message": "자동 거래가 시작되었습니다"}

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"거래 시작 실패: {e}")
        raise HTTPException(status_code=500, detail=f"거래 시작 실패: {str(e)}")


@router.post("/stop", summary="자동 거래 중지")
async def stop_trading(engine: TradingEngine = Depends(get_trading_engine)):
    """자동 거래 중지"""
    try:
        await engine.stop_trading()
        logger.info("자동 거래 중지 요청")
        return {"status": "success", "message": "자동 거래가 중지되었습니다"}

    except Exception as e:
        logger.error(f"거래 중지 실패: {e}")
        raise HTTPException(status_code=500, detail=f"거래 중지 실패: {str(e)}")


@router.get("/status", summary="거래 상태 조회")
async def get_trading_status(engine: TradingEngine = Depends(get_trading_engine)):
    """현재 거래 상태 조회"""
    try:
        performance_metrics = await engine.get_performance_metrics()
        exchange_status = await engine.exchange.health_check()

        return {
            "trading_engine": performance_metrics,
            "exchange": exchange_status,
            "timestamp": datetime.now().isoformat()
        }

    except Exception as e:
        logger.error(f"거래 상태 조회 실패: {e}")
        raise HTTPException(status_code=500, detail=f"거래 상태 조회 실패: {str(e)}")


@router.post("/order", response_model=OrderResponse, summary="수동 주문 실행")
async def place_order(
    order_request: OrderRequest,
    engine: TradingEngine = Depends(get_trading_engine)
):
    """수동 주문 실행"""
    try:
        if not engine.is_running:
            raise HTTPException(status_code=400, detail="거래 엔진이 실행되지 않았습니다")

        order_response = await engine.execute_order(order_request)

        if order_response.status.value == "failed":
            raise HTTPException(status_code=400, detail="주문 실행 실패")

        return order_response

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"수동 주문 실행 실패: {e}")
        raise HTTPException(status_code=500, detail=f"주문 실행 실패: {str(e)}")


@router.get("/portfolio", response_model=Portfolio, summary="포트폴리오 조회")
async def get_portfolio(engine: TradingEngine = Depends(get_trading_engine)):
    """현재 포트폴리오 조회"""
    try:
        if not engine.portfolio:
            raise HTTPException(status_code=400, detail="포트폴리오 데이터가 없습니다")

        return engine.portfolio

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"포트폴리오 조회 실패: {e}")
        raise HTTPException(status_code=500, detail=f"포트폴리오 조회 실패: {str(e)}")


@router.get("/market-data", summary="시장 데이터 조회")
async def get_market_data(
    symbol: Optional[str] = None,
    engine: TradingEngine = Depends(get_trading_engine)
) -> Dict:
    """시장 데이터 조회"""
    try:
        if symbol:
            if symbol not in engine.market_data_cache:
                raise HTTPException(status_code=404, detail=f"심볼 {symbol}의 데이터가 없습니다")
            return {symbol: engine.market_data_cache[symbol]}
        else:
            return engine.market_data_cache

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"시장 데이터 조회 실패: {e}")
        raise HTTPException(status_code=500, detail=f"시장 데이터 조회 실패: {str(e)}")


@router.get("/indicators", summary="기술적 지표 조회")
async def get_technical_indicators(
    symbol: Optional[str] = None,
    engine: TradingEngine = Depends(get_trading_engine)
) -> Dict:
    """기술적 지표 조회"""
    try:
        if symbol:
            if symbol not in engine.indicators_cache:
                raise HTTPException(status_code=404, detail=f"심볼 {symbol}의 지표가 없습니다")
            return {symbol: engine.indicators_cache[symbol]}
        else:
            return engine.indicators_cache

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"기술적 지표 조회 실패: {e}")
        raise HTTPException(status_code=500, detail=f"기술적 지표 조회 실패: {str(e)}")


@router.get("/active-orders", summary="활성 주문 조회")
async def get_active_orders(engine: TradingEngine = Depends(get_trading_engine)):
    """활성 주문 목록 조회"""
    try:
        return {
            "orders": list(engine.active_orders.values()),
            "count": len(engine.active_orders)
        }

    except Exception as e:
        logger.error(f"활성 주문 조회 실패: {e}")
        raise HTTPException(status_code=500, detail=f"활성 주문 조회 실패: {str(e)}")


@router.get("/risk-metrics", summary="리스크 메트릭 조회")
async def get_risk_metrics(engine: TradingEngine = Depends(get_trading_engine)):
    """현재 리스크 메트릭 조회"""
    try:
        if not engine.portfolio:
            raise HTTPException(status_code=400, detail="포트폴리오 데이터가 없습니다")

        risk_metrics = engine.risk_management.get_risk_metrics(
            engine.portfolio, engine.portfolio.risk_level
        )

        return risk_metrics

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"리스크 메트릭 조회 실패: {e}")
        raise HTTPException(status_code=500, detail=f"리스크 메트릭 조회 실패: {str(e)}")


@router.post("/risk-level", summary="리스크 레벨 변경")
async def update_risk_level(
    risk_level: RiskLevel,
    engine: TradingEngine = Depends(get_trading_engine)
):
    """리스크 레벨 변경"""
    try:
        if not engine.portfolio:
            raise HTTPException(status_code=400, detail="포트폴리오 데이터가 없습니다")

        engine.portfolio.risk_level = risk_level
        logger.info(f"리스크 레벨 변경: {risk_level.value}")

        return {
            "status": "success",
            "message": f"리스크 레벨이 {risk_level.value}로 변경되었습니다",
            "new_risk_level": risk_level.value
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"리스크 레벨 변경 실패: {e}")
        raise HTTPException(status_code=500, detail=f"리스크 레벨 변경 실패: {str(e)}")


@router.get("/signals/{symbol}", summary="거래 신호 조회")
async def get_trading_signal(
    symbol: str,
    engine: TradingEngine = Depends(get_trading_engine)
):
    """특정 심볼의 현재 거래 신호 조회"""
    try:
        if symbol not in engine.indicators_cache or symbol not in engine.market_data_cache:
            raise HTTPException(status_code=404, detail=f"심볼 {symbol}의 데이터가 없습니다")

        indicators = engine.indicators_cache[symbol]
        market_data = engine.market_data_cache[symbol]

        signal_data = engine.technical_analysis.generate_trading_signal(
            indicators, market_data.price
        )

        return {
            "symbol": symbol,
            "current_price": float(market_data.price),
            "signal": signal_data,
            "timestamp": datetime.now().isoformat()
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"거래 신호 조회 실패 ({symbol}): {e}")
        raise HTTPException(status_code=500, detail=f"거래 신호 조회 실패: {str(e)}")


@router.get("/balance", summary="잔고 조회")
async def get_balance(engine: TradingEngine = Depends(get_trading_engine)):
    """현재 잔고 조회"""
    try:
        balance = await engine.exchange.get_balance()
        return {
            "balance": {k: float(v) for k, v in balance.items()},
            "timestamp": datetime.now().isoformat()
        }

    except Exception as e:
        logger.error(f"잔고 조회 실패: {e}")
        raise HTTPException(status_code=500, detail=f"잔고 조회 실패: {str(e)}")


# 거래 엔진 초기화 이벤트
@router.on_event("startup")
async def startup_event():
    """서버 시작시 거래 엔진 초기화"""
    try:
        logger.info("거래 API 라우터 초기화 중...")
        # 거래 엔진은 start_trading 호출시에만 초기화
        logger.info("거래 API 라우터 초기화 완료")
    except Exception as e:
        logger.error(f"거래 API 라우터 초기화 실패: {e}")


@router.on_event("shutdown")
async def shutdown_event():
    """서버 종료시 거래 엔진 정리"""
    try:
        logger.info("거래 엔진 종료 중...")
        await trading_engine.close()
        logger.info("거래 엔진 종료 완료")
    except Exception as e:
        logger.error(f"거래 엔진 종료 실패: {e}")