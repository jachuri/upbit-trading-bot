import { component$, useSignal, useComputed$, $ } from "@builder.io/qwik";
import { useWebSocket, sendWebSocketCommand } from "~/contexts/websocket-context";
import { formatCurrency } from "~/lib/utils";
import type { RiskLevel } from "~/types";

export default component$(() => {
  const webSocketContext = useWebSocket();
  const isProcessing = useSignal(false);
  const confirmAction = useSignal<string | null>(null);

  const botStatus = useComputed$(() => webSocketContext.signals.botStatus.value);
  const isConnected = useComputed$(() => webSocketContext.signals.isConnected.value);

  const executeCommand = $(async (action: 'start' | 'stop' | 'liquidate', strategy?: RiskLevel) => {
    if (isProcessing.value || !isConnected.value) return;

    isProcessing.value = true;
    confirmAction.value = null;

    try {
      const success = sendWebSocketCommand(webSocketContext.wsRef, {
        action,
        strategy,
      });

      if (success) {
        console.log(`명령 실행: ${action}${strategy ? ` (${strategy})` : ''}`);
      } else {
        console.error('명령 실행에 실패했습니다.');
      }
    } finally {
      setTimeout(() => {
        isProcessing.value = false;
      }, 1000);
    }
  });

  const handleStartBot = $(() => {
    if (!botStatus.value) return;
    executeCommand('start', botStatus.value.currentStrategy);
  });

  const handleStopBot = $(() => {
    if (confirmAction.value === 'stop') {
      executeCommand('stop');
    } else {
      confirmAction.value = 'stop';
      setTimeout(() => {
        if (confirmAction.value === 'stop') {
          confirmAction.value = null;
        }
      }, 3000);
    }
  });

  const handleLiquidate = $(() => {
    if (confirmAction.value === 'liquidate') {
      executeCommand('liquidate');
    } else {
      confirmAction.value = 'liquidate';
      setTimeout(() => {
        if (confirmAction.value === 'liquidate') {
          confirmAction.value = null;
        }
      }, 3000);
    }
  });

  return (
    <div class="card card-hover">
      <div class="flex items-center justify-between mb-6">
        <div>
          <h2 class="text-lg font-semibold text-dark-900">실시간 컨트롤</h2>
          <p class="text-sm text-dark-600 mt-1">
            봇의 동작을 실시간으로 제어합니다
          </p>
        </div>

        {/* 봇 상태 표시 */}
        <div class="flex items-center gap-2">
          <div class={`status-indicator ${
            botStatus.value?.isRunning ? 'status-running' : 'status-stopped'
          }`}></div>
          <span class={`text-sm font-medium ${
            botStatus.value?.isRunning ? 'text-success-600' : 'text-dark-600'
          }`}>
            {botStatus.value?.isRunning ? '실행 중' : '정지됨'}
          </span>
        </div>
      </div>

      {/* 봇 통계 */}
      {botStatus.value && (
        <div class="grid grid-cols-2 md:grid-cols-4 gap-4 mb-6">
          <div class="text-center p-3 bg-primary-50 rounded-lg border border-primary-100">
            <div class="text-xs text-primary-600 mb-1">활성 거래</div>
            <div class="text-lg font-bold text-primary-700">
              {(botStatus.value.active_trades || 0).toLocaleString()}
            </div>
          </div>

          <div class="text-center p-3 bg-success-50 rounded-lg border border-success-100">
            <div class="text-xs text-success-600 mb-1">일일 수익</div>
            <div class="text-lg font-bold text-success-700">
              {formatCurrency(botStatus.value.daily_pnl || 0)}
            </div>
          </div>

          <div class="text-center p-3 bg-warning-50 rounded-lg border border-warning-100">
            <div class="text-xs text-warning-600 mb-1">전략</div>
            <div class="text-lg font-bold text-warning-700">
              {botStatus.value.strategy || 'MEDIUM'}
            </div>
          </div>

          <div class="text-center p-3 bg-dark-50 rounded-lg border border-dark-100">
            <div class="text-xs text-dark-500 mb-1">총 잔고</div>
            <div class="text-sm font-medium text-dark-700">
              {formatCurrency(botStatus.value.total_balance || 0)}
            </div>
          </div>
        </div>
      )}

      {/* 컨트롤 버튼들 */}
      <div class="space-y-4">
        {/* 시작/정지 버튼 그룹 */}
        <div class="flex gap-3">
          <button
            class={`flex-1 btn ${
              botStatus.value?.isRunning
                ? 'bg-dark-200 text-dark-500 cursor-not-allowed'
                : 'btn-success'
            } ${isProcessing.value ? 'opacity-50 cursor-not-allowed' : ''}`}
            disabled={botStatus.value?.isRunning || isProcessing.value || !isConnected.value}
            onClick$={handleStartBot}
          >
            {isProcessing.value ? (
              <>
                <div class="spinner"></div>
                시작하는 중...
              </>
            ) : (
              <>
                <svg class="w-4 h-4" fill="currentColor" viewBox="0 0 20 20">
                  <path
                    fill-rule="evenodd"
                    d="M10 18a8 8 0 100-16 8 8 0 000 16zM9.555 7.168A1 1 0 008 8v4a1 1 0 001.555.832l3-2a1 1 0 000-1.664l-3-2z"
                    clip-rule="evenodd"
                  />
                </svg>
                봇 시작
              </>
            )}
          </button>

          <button
            class={`flex-1 btn ${
              !botStatus.value?.isRunning
                ? 'bg-dark-200 text-dark-500 cursor-not-allowed'
                : confirmAction.value === 'stop'
                  ? 'btn-warning'
                  : 'btn-danger'
            } ${isProcessing.value ? 'opacity-50 cursor-not-allowed' : ''}`}
            disabled={!botStatus.value?.isRunning || isProcessing.value || !isConnected.value}
            onClick$={handleStopBot}
          >
            {isProcessing.value ? (
              <>
                <div class="spinner"></div>
                정지하는 중...
              </>
            ) : confirmAction.value === 'stop' ? (
              <>
                <svg class="w-4 h-4" fill="currentColor" viewBox="0 0 20 20">
                  <path
                    fill-rule="evenodd"
                    d="M18 10a8 8 0 11-16 0 8 8 0 0116 0zm-7-4a1 1 0 11-2 0 1 1 0 012 0zM9 9a1 1 0 000 2v3a1 1 0 001 1h1a1 1 0 100-2v-3a1 1 0 00-1-1H9z"
                    clip-rule="evenodd"
                  />
                </svg>
                정말 정지하시겠습니까?
              </>
            ) : (
              <>
                <svg class="w-4 h-4" fill="currentColor" viewBox="0 0 20 20">
                  <path
                    fill-rule="evenodd"
                    d="M10 18a8 8 0 100-16 8 8 0 000 16zM8 7a1 1 0 00-1 1v4a1 1 0 001 1h4a1 1 0 001-1V8a1 1 0 00-1-1H8z"
                    clip-rule="evenodd"
                  />
                </svg>
                봇 정지
              </>
            )}
          </button>
        </div>

        {/* 전체 청산 버튼 */}
        <button
          class={`w-full btn ${
            confirmAction.value === 'liquidate'
              ? 'btn-danger bg-danger-700 hover:bg-danger-800'
              : 'btn-outline border-danger-600 text-danger-600 hover:bg-danger-600 hover:text-white'
          } ${isProcessing.value ? 'opacity-50 cursor-not-allowed' : ''}`}
          disabled={isProcessing.value || !isConnected.value}
          onClick$={handleLiquidate}
        >
          {isProcessing.value ? (
            <>
              <div class="spinner"></div>
              청산하는 중...
            </>
          ) : confirmAction.value === 'liquidate' ? (
            <>
              <svg class="w-4 h-4" fill="currentColor" viewBox="0 0 20 20">
                <path
                  fill-rule="evenodd"
                  d="M18 10a8 8 0 11-16 0 8 8 0 0116 0zm-7-4a1 1 0 11-2 0 1 1 0 012 0zM9 9a1 1 0 000 2v3a1 1 0 001 1h1a1 1 0 100-2v-3a1 1 0 00-1-1H9z"
                  clip-rule="evenodd"
                />
              </svg>
              ⚠️ 정말 전체 청산하시겠습니까?
            </>
          ) : (
            <>
              <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path
                  stroke-linecap="round"
                  stroke-linejoin="round"
                  stroke-width={2}
                  d="M12 9v3m0 0v3m0-3h3m-3 0H9m12 0a9 9 0 11-18 0 9 9 0 0118 0z"
                />
              </svg>
              전체 청산
            </>
          )}
        </button>

        {/* 경고 메시지 */}
        {(confirmAction.value === 'stop' || confirmAction.value === 'liquidate') && (
          <div class="p-3 bg-warning-50 border border-warning-200 rounded-lg">
            <div class="flex items-start gap-2">
              <svg class="w-5 h-5 text-warning-600 mt-0.5 flex-shrink-0" fill="currentColor" viewBox="0 0 20 20">
                <path
                  fill-rule="evenodd"
                  d="M8.257 3.099c.765-1.36 2.722-1.36 3.486 0l5.58 9.92c.75 1.334-.213 2.98-1.742 2.98H4.42c-1.53 0-2.493-1.646-1.743-2.98l5.58-9.92zM11 13a1 1 0 11-2 0 1 1 0 012 0zm-1-8a1 1 0 00-1 1v3a1 1 0 002 0V6a1 1 0 00-1-1z"
                  clip-rule="evenodd"
                />
              </svg>
              <div class="text-sm text-warning-800">
                {confirmAction.value === 'stop' && (
                  <p>봇을 정지하면 진행 중인 거래가 중단됩니다. 다시 한번 클릭하여 확인해주세요. (3초 후 자동 취소)</p>
                )}
                {confirmAction.value === 'liquidate' && (
                  <p>전체 청산 시 모든 보유 포지션이 시장가로 매도됩니다. <strong>되돌릴 수 없으니</strong> 신중히 결정해주세요. (3초 후 자동 취소)</p>
                )}
              </div>
            </div>
          </div>
        )}

        {/* 연결 상태 경고 */}
        {!isConnected.value && (
          <div class="p-3 bg-danger-50 border border-danger-200 rounded-lg">
            <div class="flex items-center gap-2">
              <svg class="w-4 h-4 text-danger-600" fill="currentColor" viewBox="0 0 20 20">
                <path
                  fill-rule="evenodd"
                  d="M10 18a8 8 0 100-16 8 8 0 000 16zM8.707 7.293a1 1 0 00-1.414 1.414L8.586 10l-1.293 1.293a1 1 0 101.414 1.414L10 11.414l1.293 1.293a1 1 0 001.414-1.414L11.414 10l1.293-1.293a1 1 0 00-1.414-1.414L10 8.586 8.707 7.293z"
                  clip-rule="evenodd"
                />
              </svg>
              <span class="text-sm text-danger-800">서버 연결이 끊어져 제어 기능을 사용할 수 없습니다.</span>
            </div>
          </div>
        )}
      </div>
    </div>
  );
});