"""
업비트 거래 엔진 Paper Trading 모드 테스트
"""

import asyncio
import sys
import os

# 프로젝트 루트 경로를 Python path에 추가
project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
sys.path.insert(0, project_root)

# 환경 변수 설정 (테스트용)
os.environ['TRADING_MODE'] = 'paper'
os.environ['UPBIT_ACCESS_KEY'] = 'test_key'
os.environ['UPBIT_SECRET_KEY'] = 'test_secret'

from backend.core.trading_engine import TradingEngine
from config.settings import settings

async def test_paper_trading_initialization():
    """Paper trading 모드 초기화 테스트"""
    print("🚀 Paper Trading 모드 초기화 테스트 시작...")

    # 설정 확인
    print(f"📋 현재 거래 모드: {settings.TRADING_MODE}")

    # 거래 엔진 생성 및 초기화
    engine = TradingEngine()

    # 초기화 테스트
    try:
        result = await engine.initialize()
        if result:
            print("✅ 거래 엔진 초기화 성공!")

            # 상태 확인
            status = engine.get_status()
            print(f"📊 엔진 상태:")
            print(f"   - 실행 상태: {status['is_running']}")
            print(f"   - 현재 전략: {status['current_strategy']}")
            print(f"   - 현재 잔고: {status['current_balance']:,.0f}원")
            print(f"   - 모니터링 코인: {status['monitored_coins']}")

            # Paper trading 전용 정보 출력
            if engine.trading_mode == 'paper':
                print(f"💰 Paper Trading 잔고:")
                print(f"   - KRW 잔고: {engine.paper_balance['KRW']['total']:,.0f}원")
                print(f"   - 사용 가능: {engine.paper_balance['KRW']['free']:,.0f}원")

            return True
        else:
            print("❌ 거래 엔진 초기화 실패!")
            return False

    except Exception as e:
        print(f"❌ 초기화 중 오류 발생: {str(e)}")
        return False

async def test_market_data_fetch():
    """시장 데이터 가져오기 테스트"""
    print("\n📈 시장 데이터 가져오기 테스트...")

    engine = TradingEngine()
    await engine.initialize()

    # BTC 데이터 가져오기 테스트
    test_coin = "KRW-BTC"
    try:
        await engine._update_market_data(test_coin)

        if test_coin in engine.market_data:
            data = engine.market_data[test_coin]
            print(f"✅ {test_coin} 시장 데이터 수집 성공:")
            print(f"   - 현재가: {data['current_price']:,.0f}원")
            print(f"   - 호가: {data['bid']:,.0f} / {data['ask']:,.0f}")
            print(f"   - 24시간 변동률: {data['change_24h']:.2f}%")
            return True
        else:
            print(f"❌ {test_coin} 데이터 수집 실패")
            return False

    except Exception as e:
        print(f"❌ 시장 데이터 가져오기 오류: {str(e)}")
        return False

async def test_paper_trading_simulation():
    """Paper trading 시뮬레이션 테스트"""
    print("\n🎭 Paper Trading 시뮬레이션 테스트...")

    engine = TradingEngine()
    await engine.initialize()

    # 시장 데이터 업데이트
    test_coin = "KRW-BTC"
    await engine._update_market_data(test_coin)

    # 가상 매수 테스트
    try:
        current_price = engine.market_data[test_coin]['current_price']
        quantity = 50000 / current_price  # 5만원어치

        # Paper trade 실행
        order_id = engine._execute_paper_trade(test_coin, "BUY", quantity, current_price, 50000)

        if order_id:
            print(f"✅ Paper 매수 주문 성공: {order_id}")
            print(f"   - 매수량: {quantity:.6f}")
            print(f"   - 매수가: {current_price:,.0f}원")
            print(f"   - 남은 KRW: {engine.paper_balance['KRW']['free']:,.0f}원")
            print(f"   - {test_coin} 보유량: {engine.paper_holdings[test_coin]:.6f}")

            # 가상 매도 테스트
            sell_price = current_price * 1.02  # 2% 상승 가정
            sell_order_id = engine._execute_paper_trade(test_coin, "SELL", quantity, sell_price, 0)

            if sell_order_id:
                print(f"✅ Paper 매도 주문 성공: {sell_order_id}")
                print(f"   - 매도량: {quantity:.6f}")
                print(f"   - 매도가: {sell_price:,.0f}원")
                print(f"   - 최종 KRW: {engine.paper_balance['KRW']['free']:,.0f}원")

                # 수익 계산
                profit = (sell_price - current_price) * quantity
                print(f"   - 예상 수익: {profit:+,.0f}원")

                return True
            else:
                print("❌ Paper 매도 주문 실패")
                return False
        else:
            print("❌ Paper 매수 주문 실패")
            return False

    except Exception as e:
        print(f"❌ Paper trading 시뮬레이션 오류: {str(e)}")
        return False

async def main():
    """메인 테스트 함수"""
    print("=" * 60)
    print("업비트 거래 엔진 Paper Trading 테스트")
    print("=" * 60)

    test_results = []

    # 1. 초기화 테스트
    test_results.append(await test_paper_trading_initialization())

    # 2. 시장 데이터 테스트
    test_results.append(await test_market_data_fetch())

    # 3. Paper trading 시뮬레이션 테스트
    test_results.append(await test_paper_trading_simulation())

    # 결과 요약
    print("\n" + "=" * 60)
    print("테스트 결과 요약")
    print("=" * 60)

    passed = sum(test_results)
    total = len(test_results)

    print(f"✅ 통과: {passed}/{total}")
    print(f"❌ 실패: {total - passed}/{total}")

    if passed == total:
        print("\n🎉 모든 테스트가 성공적으로 완료되었습니다!")
        return True
    else:
        print("\n⚠️ 일부 테스트가 실패했습니다. 로그를 확인해주세요.")
        return False

if __name__ == "__main__":
    asyncio.run(main())