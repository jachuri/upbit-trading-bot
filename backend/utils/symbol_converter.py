"""
업비트-CCXT 심볼 형식 변환 유틸리티
업비트: KRW-BTC ↔ CCXT: BTC/KRW
"""

from typing import Dict, Optional
import logging

logger = logging.getLogger(__name__)

# 업비트-CCXT 심볼 매핑
UPBIT_TO_CCXT_MAPPING = {
    'KRW-BTC': 'BTC/KRW',
    'KRW-ETH': 'ETH/KRW',
    'KRW-XRP': 'XRP/KRW',
    'KRW-SOL': 'SOL/KRW',
    'KRW-ADA': 'ADA/KRW'
}

# 역매핑 생성
CCXT_TO_UPBIT_MAPPING = {v: k for k, v in UPBIT_TO_CCXT_MAPPING.items()}


def upbit_to_ccxt_symbol(upbit_symbol: str) -> Optional[str]:
    """
    업비트 심볼을 CCXT 형식으로 변환

    Args:
        upbit_symbol: 업비트 형식 심볼 (예: 'KRW-BTC')

    Returns:
        CCXT 형식 심볼 (예: 'BTC/KRW') 또는 None
    """
    try:
        ccxt_symbol = UPBIT_TO_CCXT_MAPPING.get(upbit_symbol)
        if not ccxt_symbol:
            logger.warning(f"⚠️ 지원하지 않는 업비트 심볼: {upbit_symbol}")
            return None

        return ccxt_symbol
    except Exception as e:
        logger.error(f"❌ 심볼 변환 오류 {upbit_symbol}: {str(e)}")
        return None


def ccxt_to_upbit_symbol(ccxt_symbol: str) -> Optional[str]:
    """
    CCXT 심볼을 업비트 형식으로 변환

    Args:
        ccxt_symbol: CCXT 형식 심볼 (예: 'BTC/KRW')

    Returns:
        업비트 형식 심볼 (예: 'KRW-BTC') 또는 None
    """
    try:
        upbit_symbol = CCXT_TO_UPBIT_MAPPING.get(ccxt_symbol)
        if not upbit_symbol:
            logger.warning(f"⚠️ 지원하지 않는 CCXT 심볼: {ccxt_symbol}")
            return None

        return upbit_symbol
    except Exception as e:
        logger.error(f"❌ 심볼 변환 오류 {ccxt_symbol}: {str(e)}")
        return None


def validate_symbol_pair(upbit_symbol: str, ccxt_symbol: str) -> bool:
    """
    업비트-CCXT 심볼 쌍의 유효성 검증

    Args:
        upbit_symbol: 업비트 형식 심볼
        ccxt_symbol: CCXT 형식 심볼

    Returns:
        유효성 여부
    """
    try:
        expected_ccxt = upbit_to_ccxt_symbol(upbit_symbol)
        expected_upbit = ccxt_to_upbit_symbol(ccxt_symbol)

        return (expected_ccxt == ccxt_symbol and
                expected_upbit == upbit_symbol)
    except Exception as e:
        logger.error(f"❌ 심볼 검증 오류: {str(e)}")
        return False


def get_all_supported_symbols() -> Dict[str, str]:
    """
    지원하는 모든 심볼 매핑 반환

    Returns:
        {업비트_심볼: CCXT_심볼} 딕셔너리
    """
    return UPBIT_TO_CCXT_MAPPING.copy()


def is_supported_upbit_symbol(symbol: str) -> bool:
    """업비트 심볼 지원 여부 확인"""
    return symbol in UPBIT_TO_CCXT_MAPPING


def is_supported_ccxt_symbol(symbol: str) -> bool:
    """CCXT 심볼 지원 여부 확인"""
    return symbol in CCXT_TO_UPBIT_MAPPING