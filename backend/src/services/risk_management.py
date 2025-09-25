"""
리스크 관리 서비스
"""
from decimal import Decimal
from typing import Dict, List, Optional, Tuple
from datetime import datetime, timedelta
from loguru import logger

from ..models.trading import RiskLevel, RiskManagement, Portfolio, OrderRequest
from ..core.config import settings, get_risk_config


class RiskManagementService:
    """리스크 관리 서비스 클래스"""

    def __init__(self):
        self.daily_trades: Dict[str, List[Dict]] = {}  # 일일 거래 기록
        self.position_limits: Dict[str, Decimal] = {}  # 포지션 한도
        self.daily_losses: Dict[str, Decimal] = {}  # 일일 손실 추적

    def calculate_position_size(self, portfolio: Portfolio, symbol: str,
                               risk_level: RiskLevel, signal_confidence: float) -> Decimal:
        """포지션 크기 계산"""
        try:
            risk_config = get_risk_config(risk_level.value)
            max_position_pct = risk_config['max_position_size_pct']

            # 기본 포지션 크기 (사용 가능한 자금의 %)
            base_position_size = portfolio.available_krw * Decimal(max_position_pct / 100)

            # 신호 신뢰도에 따른 조정 (0.5 ~ 1.5 배율)
            confidence_multiplier = Decimal(0.5 + signal_confidence)
            adjusted_position_size = base_position_size * confidence_multiplier

            # 최소/최대 한도 적용
            min_order_amount = Decimal("5000")  # 업비트 최소 주문 금액
            max_single_position = portfolio.total_krw * Decimal("0.2")  # 전체 자금의 20%

            position_size = max(min_order_amount, min(adjusted_position_size, max_single_position))

            logger.info(f"포지션 크기 계산 ({symbol}): {position_size}KRW "
                       f"(기본: {base_position_size}, 신뢰도: {signal_confidence})")

            return position_size

        except Exception as e:
            logger.error(f"포지션 크기 계산 실패: {e}")
            return Decimal("5000")  # 최소 주문 금액

    def validate_order(self, order_request: OrderRequest, portfolio: Portfolio,
                      current_positions: Dict[str, Decimal]) -> Tuple[bool, str]:
        """주문 유효성 검증"""
        try:
            risk_config = get_risk_config(order_request.risk_level.value)

            # 1. 자금 부족 검증
            if order_request.amount > portfolio.available_krw:
                return False, "사용 가능한 자금이 부족합니다"

            # 2. 최소 주문 금액 검증
            if order_request.amount < 5000:
                return False, "최소 주문 금액은 5000원입니다"

            # 3. 최대 포지션 크기 검증
            max_position = portfolio.total_krw * Decimal(risk_config['max_position_size_pct'] / 100)
            if order_request.amount > max_position:
                return False, f"최대 포지션 크기({max_position}KRW)를 초과했습니다"

            # 4. 동시 포지션 수 제한 검증
            if len(current_positions) >= risk_config['max_open_positions']:
                return False, f"최대 동시 포지션 수({risk_config['max_open_positions']})를 초과했습니다"

            # 5. 일일 손실 한도 검증
            today = datetime.now().date()
            daily_loss = self.daily_losses.get(str(today), Decimal("0"))
            max_daily_loss = portfolio.total_krw * Decimal(risk_config['max_daily_loss_pct'] / 100)

            if daily_loss >= max_daily_loss:
                return False, f"일일 최대 손실 한도({max_daily_loss}KRW)에 도달했습니다"

            return True, "주문 유효성 검증 통과"

        except Exception as e:
            logger.error(f"주문 유효성 검증 실패: {e}")
            return False, "주문 유효성 검증 중 오류 발생"

    def calculate_stop_loss_price(self, entry_price: Decimal, side: str,
                                 risk_level: RiskLevel) -> Decimal:
        """손절매 가격 계산"""
        try:
            risk_config = get_risk_config(risk_level.value)
            stop_loss_pct = Decimal(risk_config['stop_loss_pct'] / 100)

            if side.lower() == 'buy':
                # 매수 포지션: 진입가보다 낮은 가격에서 손절
                stop_loss_price = entry_price * (Decimal("1") - stop_loss_pct)
            else:
                # 매도 포지션: 진입가보다 높은 가격에서 손절
                stop_loss_price = entry_price * (Decimal("1") + stop_loss_pct)

            return stop_loss_price

        except Exception as e:
            logger.error(f"손절매 가격 계산 실패: {e}")
            return entry_price * Decimal("0.98")  # 기본 2% 손절

    def calculate_take_profit_price(self, entry_price: Decimal, side: str,
                                   risk_level: RiskLevel) -> Decimal:
        """익절매 가격 계산"""
        try:
            risk_config = get_risk_config(risk_level.value)
            take_profit_pct = Decimal(risk_config['take_profit_pct'] / 100)

            if side.lower() == 'buy':
                # 매수 포지션: 진입가보다 높은 가격에서 익절
                take_profit_price = entry_price * (Decimal("1") + take_profit_pct)
            else:
                # 매도 포지션: 진입가보다 낮은 가격에서 익절
                take_profit_price = entry_price * (Decimal("1") - take_profit_pct)

            return take_profit_price

        except Exception as e:
            logger.error(f"익절매 가격 계산 실패: {e}")
            return entry_price * Decimal("1.02")  # 기본 2% 익절

    def should_stop_trading(self, portfolio: Portfolio,
                           risk_level: RiskLevel) -> Tuple[bool, str]:
        """거래 중단 여부 판단"""
        try:
            risk_config = get_risk_config(risk_level.value)

            # 1. 일일 손실 한도 체크
            today = datetime.now().date()
            daily_loss = self.daily_losses.get(str(today), Decimal("0"))
            max_daily_loss = portfolio.total_krw * Decimal(risk_config['max_daily_loss_pct'] / 100)

            if daily_loss >= max_daily_loss:
                return True, f"일일 최대 손실 한도({max_daily_loss}KRW) 도달"

            # 2. 전체 자금 대비 손실 체크 (50% 이상 손실시 중단)
            if portfolio.total_value <= settings.INITIAL_BALANCE * Decimal("0.5"):
                return True, "전체 자금의 50% 이상 손실로 거래 중단"

            # 3. 사용 가능한 자금 부족 체크
            if portfolio.available_krw < 5000:
                return True, "사용 가능한 자금 부족 (최소 5000원 필요)"

            return False, "거래 계속 가능"

        except Exception as e:
            logger.error(f"거래 중단 여부 판단 실패: {e}")
            return True, "위험 관리 오류로 거래 중단"

    def update_daily_loss(self, loss_amount: Decimal):
        """일일 손실 업데이트"""
        try:
            today = datetime.now().date()
            current_loss = self.daily_losses.get(str(today), Decimal("0"))
            self.daily_losses[str(today)] = current_loss + loss_amount

            logger.info(f"일일 손실 업데이트: {self.daily_losses[str(today)]}KRW")

        except Exception as e:
            logger.error(f"일일 손실 업데이트 실패: {e}")

    def get_risk_metrics(self, portfolio: Portfolio, risk_level: RiskLevel) -> Dict:
        """리스크 메트릭 조회"""
        try:
            risk_config = get_risk_config(risk_level.value)
            today = datetime.now().date()
            daily_loss = self.daily_losses.get(str(today), Decimal("0"))

            max_daily_loss = portfolio.total_krw * Decimal(risk_config['max_daily_loss_pct'] / 100)
            remaining_daily_loss = max_daily_loss - daily_loss

            return {
                'risk_level': risk_level.value,
                'max_position_size': portfolio.total_krw * Decimal(risk_config['max_position_size_pct'] / 100),
                'max_daily_loss': max_daily_loss,
                'current_daily_loss': daily_loss,
                'remaining_daily_loss': max(Decimal("0"), remaining_daily_loss),
                'daily_loss_utilization_pct': float(daily_loss / max_daily_loss * 100) if max_daily_loss > 0 else 0.0,
                'max_open_positions': risk_config['max_open_positions'],
                'stop_loss_pct': risk_config['stop_loss_pct'],
                'take_profit_pct': risk_config['take_profit_pct'],
                'can_trade': remaining_daily_loss > 0 and portfolio.available_krw >= 5000
            }

        except Exception as e:
            logger.error(f"리스크 메트릭 조회 실패: {e}")
            return {}

    def calculate_kelly_criterion(self, win_rate: float, avg_win: float,
                                 avg_loss: float) -> float:
        """켈리 기준을 사용한 최적 베팅 크기 계산"""
        try:
            if avg_loss == 0 or win_rate <= 0 or win_rate >= 1:
                return 0.1  # 기본 10%

            # 켈리 공식: f = (bp - q) / b
            # b = 평균 수익 / 평균 손실, p = 승률, q = 패율
            b = avg_win / abs(avg_loss)
            p = win_rate
            q = 1 - win_rate

            kelly_fraction = (b * p - q) / b

            # 켈리 비율을 안전하게 제한 (최대 25%)
            safe_kelly = max(0.05, min(kelly_fraction * 0.5, 0.25))

            logger.info(f"켈리 기준 계산: {safe_kelly:.3f} "
                       f"(승률: {win_rate:.3f}, 평균수익: {avg_win:.0f}, 평균손실: {avg_loss:.0f})")

            return safe_kelly

        except Exception as e:
            logger.error(f"켈리 기준 계산 실패: {e}")
            return 0.1

    def clean_old_records(self):
        """오래된 기록 정리 (메모리 절약)"""
        try:
            today = datetime.now().date()
            cutoff_date = today - timedelta(days=7)

            # 7일 이전 데이터 삭제
            keys_to_remove = []
            for date_str in self.daily_losses.keys():
                try:
                    record_date = datetime.strptime(date_str, '%Y-%m-%d').date()
                    if record_date < cutoff_date:
                        keys_to_remove.append(date_str)
                except:
                    keys_to_remove.append(date_str)

            for key in keys_to_remove:
                del self.daily_losses[key]

            logger.info(f"오래된 리스크 기록 {len(keys_to_remove)}개 정리")

        except Exception as e:
            logger.error(f"오래된 기록 정리 실패: {e}")

    def get_dynamic_risk_level(self, portfolio: Portfolio,
                              recent_performance: Dict) -> RiskLevel:
        """포트폴리오 성과에 따른 동적 리스크 레벨 조정"""
        try:
            # 기본적으로는 현재 리스크 레벨 유지
            current_level = portfolio.risk_level

            # 최근 승률이 좋으면 리스크 증가
            win_rate = recent_performance.get('win_rate', 0.5)
            net_profit_pct = recent_performance.get('net_profit_pct', 0.0)

            if win_rate > 0.7 and net_profit_pct > 5.0:
                # 승률 70% 이상, 수익률 5% 이상이면 리스크 증가
                if current_level == RiskLevel.LOW:
                    return RiskLevel.MEDIUM
                elif current_level == RiskLevel.MEDIUM:
                    return RiskLevel.HIGH

            elif win_rate < 0.4 or net_profit_pct < -3.0:
                # 승률 40% 미만이거나 손실률 3% 이상이면 리스크 감소
                if current_level == RiskLevel.HIGH:
                    return RiskLevel.MEDIUM
                elif current_level == RiskLevel.MEDIUM:
                    return RiskLevel.LOW

            return current_level

        except Exception as e:
            logger.error(f"동적 리스크 레벨 조정 실패: {e}")
            return RiskLevel.LOW