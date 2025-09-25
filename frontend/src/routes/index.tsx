import { component$, useVisibleTask$ } from "@builder.io/qwik";
import type { DocumentHead } from "@builder.io/qwik-city";
import Header from "~/components/header/header";
import RiskStrategy from "~/components/risk-strategy/risk-strategy";
import CoinCards from "~/components/coin-cards/coin-cards";
import ControlPanel from "~/components/control-panel/control-panel";
import TradeLog from "~/components/trade-log/trade-log";
import PriceChart from "~/components/chart/price-chart";
import { useWebSocket } from "~/contexts/websocket-context";

export default component$(() => {
  const webSocketContext = useWebSocket();

  // 페이지 로드 시 WebSocket 연결 초기화
  useVisibleTask$(() => {
    console.log('대시보드 페이지 로드됨, WebSocket 연결 상태:', webSocketContext.signals.isConnected.value);

    // 5초마다 연결 상태 확인 (Context Provider가 자동으로 재연결을 처리함)
    const healthCheck = setInterval(() => {
      if (!webSocketContext.signals.isConnected.value) {
        console.log('WebSocket 연결 끊어짐 - Context Provider가 자동 재연결 처리 중');
      }
    }, 5000);

    // 컴포넌트 언마운트 시 정리
    return () => {
      clearInterval(healthCheck);
    };
  });

  return (
    <div class="min-h-screen bg-dark-50">
      {/* 헤더 */}
      <Header />

      {/* 메인 컨텐츠 */}
      <div class="max-w-7xl mx-auto px-6 py-6 space-y-6">
        {/* 리스크 전략 선택 섹션 */}
        <section class="animate-fade-in">
          <RiskStrategy />
        </section>

        {/* 차트 및 컨트롤 패널 섹션 */}
        <section class="grid grid-cols-1 lg:grid-cols-3 gap-6 animate-slide-up">
          {/* 메인 차트 (BTC) */}
          <div class="lg:col-span-2">
            <PriceChart symbol="BTC" height={350} />
          </div>

          {/* 컨트롤 패널 */}
          <div>
            <ControlPanel />
          </div>
        </section>

        {/* 코인 현황 카드들 */}
        <section class="animate-slide-up" style={{ animationDelay: '100ms' }}>
          <CoinCards />
        </section>

        {/* 추가 차트들 */}
        <section class="grid grid-cols-1 lg:grid-cols-2 gap-6 animate-slide-up" style={{ animationDelay: '200ms' }}>
          <PriceChart symbol="ETH" height={250} />
          <PriceChart symbol="SOL" height={250} />
        </section>

        {/* 거래 로그 */}
        <section class="animate-slide-up" style={{ animationDelay: '300ms' }}>
          <TradeLog />
        </section>

        {/* 실시간 상태 표시 바 */}
        <div class="fixed bottom-4 right-4 z-50">
          <div class={`
            px-4 py-2 rounded-full shadow-lg transition-all duration-300
            ${webSocketContext.signals.isConnected.value
              ? 'bg-success-600 text-white'
              : 'bg-danger-600 text-white animate-pulse'
            }
          `}>
            <div class="flex items-center gap-2 text-sm">
              <div class={`w-2 h-2 rounded-full ${
                webSocketContext.signals.isConnected.value ? 'bg-white' : 'bg-white animate-pulse'
              }`}></div>
              <span>
                {webSocketContext.signals.isConnected.value ? '실시간 연결됨' : '연결 끊어짐'}
              </span>
              {/* 재연결 상태 표시 (자동 재연결 처리됨) */}
              {!webSocketContext.signals.isConnected.value && (
                <div class="ml-2 px-2 py-1 bg-white text-danger-600 text-xs rounded">
                  자동 재연결 중...
                </div>
              )}
            </div>
            {/* 에러 메시지 표시 */}
            {webSocketContext.signals.connectionError.value && (
              <div class="text-xs mt-1 opacity-90">
                {webSocketContext.signals.connectionError.value}
              </div>
            )}
          </div>
        </div>

        {/* 푸터 정보 */}
        <footer class="text-center py-6 text-sm text-dark-500 border-t border-dark-200 mt-12">
          <div class="space-y-2">
            <p>⚠️ 투자 위험 고지: 가상자산 투자는 원금 손실 위험이 있습니다.</p>
            <p>본 시스템은 투자 참고용이며, 투자 결정은 본인의 판단과 책임하에 이루어져야 합니다.</p>
            <p class="text-xs text-dark-400 mt-4">
              © 2024 업비트 자동투자봇 대시보드 |
              실시간 데이터 제공: 업비트 API |
              마지막 업데이트: {new Date().toLocaleString('ko-KR')}
            </p>
          </div>
        </footer>
      </div>
    </div>
  );
});

export const head: DocumentHead = {
  title: "업비트 자동투자봇 대시보드",
  meta: [
    {
      name: "description",
      content: "실시간 업비트 자동투자봇 대시보드 - 포트폴리오 관리, 리스크 전략 선택, 실시간 거래 현황 모니터링",
    },
    {
      name: "keywords",
      content: "업비트, 자동투자, 트레이딩봇, 암호화폐, 비트코인, 이더리움, 실시간 대시보드",
    },
    {
      property: "og:title",
      content: "업비트 자동투자봇 실시간 대시보드",
    },
    {
      property: "og:description",
      content: "실시간 암호화폐 자동투자 현황을 한눈에 확인하고 제어하세요",
    },
  ],
};