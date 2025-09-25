import { component$, useSignal } from "@builder.io/qwik";
import { useWebSocket } from "~/contexts/websocket-context";
import { formatCurrency, formatPercentage } from "~/lib/utils";

export default component$(() => {
  const currentTime = useSignal(new Date().toLocaleString('ko-KR'));
  const webSocketContext = useWebSocket();

  // 실시간 시간 업데이트 (1초마다)
  setInterval(() => {
    currentTime.value = new Date().toLocaleString('ko-KR');
  }, 1000);

  return (
    <header class="bg-white shadow-sm border-b border-dark-200 px-6 py-4">
      <div class="flex items-center justify-between">
        {/* 좌측: 로고 및 제목 */}
        <div class="flex items-center gap-4">
          <div class="flex items-center gap-3">
            <div class="w-10 h-10 bg-gradient-to-br from-primary-500 to-primary-700 rounded-xl flex items-center justify-center">
              <svg
                class="w-6 h-6 text-white"
                fill="none"
                stroke="currentColor"
                viewBox="0 0 24 24"
              >
                <path
                  stroke-linecap="round"
                  stroke-linejoin="round"
                  stroke-width={2}
                  d="M13 7h8m0 0v8m0-8l-8 8-4-4-6 6"
                />
              </svg>
            </div>
            <div>
              <h1 class="text-xl font-bold text-dark-900">업비트 자동투자봇</h1>
              <p class="text-sm text-dark-600">실시간 트레이딩 대시보드</p>
            </div>
          </div>
        </div>

        {/* 중앙: 포트폴리오 요약 - 새로운 서버 데이터 구조에 맞춤 */}
        <div class="flex items-center gap-6">
          {webSocketContext.signals.portfolioData.value && (
            <>
              <div class="text-center">
                <div class="text-sm text-dark-600 mb-1">총 자산</div>
                <div class="text-lg font-bold text-dark-900">
                  {formatCurrency(webSocketContext.signals.portfolioData.value.total_balance || 0)}
                </div>
              </div>

              <div class="w-px h-8 bg-dark-200"></div>

              <div class="text-center">
                <div class="text-sm text-dark-600 mb-1">총 손익</div>
                <div class={`text-lg font-bold ${
                  (webSocketContext.signals.portfolioData.value.total_pnl || 0) >= 0
                    ? 'text-success-600'
                    : 'text-danger-600'
                }`}>
                  {formatCurrency(webSocketContext.signals.portfolioData.value.total_pnl || 0)}
                </div>
              </div>

              <div class="w-px h-8 bg-dark-200"></div>

              <div class="text-center">
                <div class="text-sm text-dark-600 mb-1">수익률</div>
                <div class={`text-lg font-bold ${
                  (webSocketContext.signals.portfolioData.value.total_pnl_rate || 0) >= 0
                    ? 'text-success-600'
                    : 'text-danger-600'
                }`}>
                  {formatPercentage(webSocketContext.signals.portfolioData.value.total_pnl_rate || 0)}
                </div>
              </div>
            </>
          )}

          {/* 봇 상태도 헤더에 추가 */}
          {webSocketContext.signals.botStatus.value && (
            <>
              <div class="w-px h-8 bg-dark-200"></div>
              <div class="text-center">
                <div class="text-sm text-dark-600 mb-1">봇 상태</div>
                <div class={`text-sm font-semibold px-3 py-1 rounded-full ${
                  webSocketContext.signals.botStatus.value.isRunning
                    ? 'bg-success-100 text-success-700'
                    : 'bg-dark-100 text-dark-600'
                }`}>
                  {webSocketContext.signals.botStatus.value.isRunning ? '스캘핑 실행 중' : '정지됨'}
                </div>
              </div>
            </>
          )}
        </div>

        {/* 우측: 연결 상태 및 시간 */}
        <div class="flex items-center gap-4">
          {/* WebSocket 연결 상태 */}
          <div class="flex items-center gap-2">
            <div class={`status-indicator ${
              webSocketContext.signals.isConnected.value ? 'status-running' : 'status-stopped'
            }`}></div>
            <span class={`text-sm font-medium ${
              webSocketContext.signals.isConnected.value ? 'text-success-600' : 'text-danger-600'
            }`}>
              {webSocketContext.signals.isConnected.value ? '연결됨' : '연결 끊김'}
            </span>
          </div>

          <div class="w-px h-6 bg-dark-200"></div>

          {/* 현재 시간 */}
          <div class="text-sm text-dark-600">
            {currentTime.value}
          </div>

          {/* 새로고침 버튼 */}
          <button
            class="p-2 text-dark-600 hover:text-dark-900 hover:bg-dark-100 rounded-lg transition-colors"
            onClick$={() => {
              webSocketContext.actions.reconnect();
            }}
            title="연결 새로고침"
          >
            <svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path
                stroke-linecap="round"
                stroke-linejoin="round"
                stroke-width={2}
                d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15"
              />
            </svg>
          </button>
        </div>
      </div>

      {/* 연결 오류 메시지 */}
      {webSocketContext.signals.connectionError.value && (
        <div class="mt-3 px-4 py-2 bg-danger-50 border border-danger-200 rounded-lg">
          <div class="flex items-center gap-2">
            <svg class="w-4 h-4 text-danger-600" fill="currentColor" viewBox="0 0 20 20">
              <path
                fill-rule="evenodd"
                d="M10 18a8 8 0 100-16 8 8 0 000 16zM8.707 7.293a1 1 0 00-1.414 1.414L8.586 10l-1.293 1.293a1 1 0 101.414 1.414L10 11.414l1.293 1.293a1 1 0 001.414-1.414L11.414 10l1.293-1.293a1 1 0 00-1.414-1.414L10 8.586 8.707 7.293z"
                clip-rule="evenodd"
              />
            </svg>
            <span class="text-sm text-danger-800">{webSocketContext.signals.connectionError.value}</span>
            <button
              class="ml-auto text-sm text-danger-600 hover:text-danger-800 font-medium"
              onClick$={() => webSocketContext.actions.reconnect()}
            >
              재연결 시도
            </button>
          </div>
        </div>
      )}
    </header>
  );
});