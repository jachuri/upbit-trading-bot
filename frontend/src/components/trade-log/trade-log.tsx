import { component$, useSignal, useComputed$ } from "@builder.io/qwik";
import { useWebSocket, sendWebSocketCommand } from "~/contexts/websocket-context";
import {
  formatCurrency,
  formatRelativeTime,
  formatDate,
  getCoinKoreanName
} from "~/lib/utils";
import type { TradeLog } from "~/types";

export default component$(() => {
  const webSocketContext = useWebSocket();
  const filterSymbol = useSignal<string>('all');
  const filterStatus = useSignal<string>('all');
  const showDetails = useSignal<string | null>(null);

  const filteredTrades = useComputed$(() => {
    let trades = webSocketContext.signals.tradeLogs.value || [];

    if (filterSymbol.value !== 'all') {
      trades = trades.filter((trade: any) => trade.symbol === filterSymbol.value);
    }

    if (filterStatus.value !== 'all') {
      trades = trades.filter((trade: any) => trade.status === filterStatus.value);
    }

    return trades.slice(0, 50); // 최근 50개만 표시
  });

  const tradeStats = useComputed$(() => {
    const trades = webSocketContext.signals.tradeLogs.value || [];
    const totalTrades = trades.length;
    const buyTrades = trades.filter((t: any) => t.type === 'buy').length;
    const sellTrades = trades.filter((t: any) => t.type === 'sell').length;
    const completedTrades = trades.filter((t: any) => t.status === 'completed').length;
    const failedTrades = trades.filter((t: any) => t.status === 'failed').length;

    const totalVolume = trades
      .filter((t: any) => t.status === 'completed')
      .reduce((sum: any, t: any) => sum + t.total, 0);

    return {
      totalTrades,
      buyTrades,
      sellTrades,
      completedTrades,
      failedTrades,
      successRate: totalTrades > 0 ? (completedTrades / totalTrades) * 100 : 0,
      totalVolume,
    };
  });

  const getStatusBadge = (status: any) => {
    switch (status) {
      case 'completed':
        return 'badge badge-success';
      case 'pending':
        return 'badge badge-warning';
      case 'failed':
        return 'badge badge-danger';
      default:
        return 'badge badge-info';
    }
  };

  const getTypeBadge = (type: any) => {
    return type === 'buy' ? 'text-success-600' : 'text-danger-600';
  };

  const getStatusText = (status: string) => {
    switch (status) {
      case 'completed':
        return '완료';
      case 'pending':
        return '진행중';
      case 'failed':
        return '실패';
      default:
        return status;
    }
  };

  const getTypeText = (type: string) => {
    return type === 'buy' ? '매수' : '매도';
  };

  return (
    <div class="card card-hover">
      <div class="flex items-center justify-between mb-6">
        <div>
          <h2 class="text-lg font-semibold text-dark-900">실시간 거래 로그</h2>
          <p class="text-sm text-dark-600 mt-1">
            최근 거래 내역을 실시간으로 확인하세요
          </p>
        </div>

        {/* 새로고침 버튼 */}
        <button
          class="btn btn-outline text-primary-600 border-primary-600"
          onClick$={() => {
            sendWebSocketCommand(webSocketContext.wsRef, {
              action: 'start', // 거래 로그 새로고침 요청
            });
          }}
          title="거래 로그 새로고침"
        >
          <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path
              stroke-linecap="round"
              stroke-linejoin="round"
              stroke-width={2}
              d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15"
            />
          </svg>
          새로고침
        </button>
      </div>

      {/* 거래 통계 */}
      <div class="grid grid-cols-2 md:grid-cols-5 gap-4 mb-6">
        <div class="text-center p-3 bg-primary-50 rounded-lg border border-primary-100">
          <div class="text-xs text-primary-600 mb-1">총 거래</div>
          <div class="text-lg font-bold text-primary-700">
            {tradeStats.value.totalTrades}
          </div>
        </div>

        <div class="text-center p-3 bg-success-50 rounded-lg border border-success-100">
          <div class="text-xs text-success-600 mb-1">매수</div>
          <div class="text-lg font-bold text-success-700">
            {tradeStats.value.buyTrades}
          </div>
        </div>

        <div class="text-center p-3 bg-danger-50 rounded-lg border border-danger-100">
          <div class="text-xs text-danger-600 mb-1">매도</div>
          <div class="text-lg font-bold text-danger-700">
            {tradeStats.value.sellTrades}
          </div>
        </div>

        <div class="text-center p-3 bg-warning-50 rounded-lg border border-warning-100">
          <div class="text-xs text-warning-600 mb-1">성공률</div>
          <div class="text-lg font-bold text-warning-700">
            {tradeStats.value.successRate.toFixed(1)}%
          </div>
        </div>

        <div class="text-center p-3 bg-dark-50 rounded-lg border border-dark-100">
          <div class="text-xs text-dark-500 mb-1">총 거래액</div>
          <div class="text-sm font-bold text-dark-700">
            {formatCurrency(tradeStats.value.totalVolume)}
          </div>
        </div>
      </div>

      {/* 필터 */}
      <div class="flex flex-wrap gap-3 mb-4">
        <div class="flex items-center gap-2">
          <label class="text-sm font-medium text-dark-700">코인:</label>
          <select
            class="input py-1 text-sm"
            value={filterSymbol.value}
            onChange$={(e) => {
              filterSymbol.value = (e.target as HTMLSelectElement).value;
            }}
          >
            <option value="all">전체</option>
            <option value="BTC">비트코인</option>
            <option value="ETH">이더리움</option>
            <option value="XRP">리플</option>
            <option value="SOL">솔라나</option>
            <option value="ADA">에이다</option>
          </select>
        </div>

        <div class="flex items-center gap-2">
          <label class="text-sm font-medium text-dark-700">상태:</label>
          <select
            class="input py-1 text-sm"
            value={filterStatus.value}
            onChange$={(e) => {
              filterStatus.value = (e.target as HTMLSelectElement).value;
            }}
          >
            <option value="all">전체</option>
            <option value="completed">완료</option>
            <option value="pending">진행중</option>
            <option value="failed">실패</option>
          </select>
        </div>
      </div>

      {/* 거래 로그 테이블 */}
      <div class="responsive-table max-h-96 overflow-y-auto custom-scrollbar">
        {filteredTrades.value.length === 0 ? (
          <div class="text-center py-8">
            <svg class="w-12 h-12 text-dark-300 mx-auto mb-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path
                stroke-linecap="round"
                stroke-linejoin="round"
                stroke-width={1}
                d="M9 5H7a2 2 0 00-2 2v10a2 2 0 002 2h8a2 2 0 002-2V7a2 2 0 00-2-2h-2M9 5a2 2 0 002 2h2a2 2 0 002-2M9 5a2 2 0 012-2h2a2 2 0 012 2"
              />
            </svg>
            <p class="text-dark-500">거래 내역이 없습니다.</p>
          </div>
        ) : (
          <table class="w-full">
            <thead class="bg-dark-50 border-b border-dark-200">
              <tr class="text-left">
                <th class="px-4 py-3 text-xs font-semibold text-dark-600 uppercase tracking-wider">
                  시간
                </th>
                <th class="px-4 py-3 text-xs font-semibold text-dark-600 uppercase tracking-wider">
                  코인
                </th>
                <th class="px-4 py-3 text-xs font-semibold text-dark-600 uppercase tracking-wider">
                  유형
                </th>
                <th class="px-4 py-3 text-xs font-semibold text-dark-600 uppercase tracking-wider">
                  수량
                </th>
                <th class="px-4 py-3 text-xs font-semibold text-dark-600 uppercase tracking-wider">
                  가격
                </th>
                <th class="px-4 py-3 text-xs font-semibold text-dark-600 uppercase tracking-wider">
                  총액
                </th>
                <th class="px-4 py-3 text-xs font-semibold text-dark-600 uppercase tracking-wider">
                  상태
                </th>
                <th class="px-4 py-3 text-xs font-semibold text-dark-600 uppercase tracking-wider">
                  전략
                </th>
              </tr>
            </thead>
            <tbody class="divide-y divide-dark-100">
              {filteredTrades.value.map((trade: TradeLog) => (
                <tr
                  key={trade.id}
                  class="hover:bg-dark-50 transition-colors cursor-pointer"
                  onClick$={() => {
                    showDetails.value = showDetails.value === trade.id ? null : trade.id;
                  }}
                >
                  <td class="px-4 py-3 text-sm text-dark-900">
                    <div>{formatRelativeTime(trade.timestamp)}</div>
                    <div class="text-xs text-dark-500">
                      {formatDate(trade.timestamp, 'HH:mm:ss')}
                    </div>
                  </td>
                  <td class="px-4 py-3 text-sm">
                    <div class="font-medium text-dark-900">{trade.symbol}</div>
                    <div class="text-xs text-dark-500">
                      {getCoinKoreanName(trade.symbol)}
                    </div>
                  </td>
                  <td class="px-4 py-3">
                    <span class={`text-sm font-medium ${getTypeBadge(trade.type)}`}>
                      {getTypeText(trade.type)}
                    </span>
                  </td>
                  <td class="px-4 py-3 text-sm text-dark-900 font-mono">
                    {trade.amount.toFixed(6)}
                  </td>
                  <td class="px-4 py-3 text-sm text-dark-900 font-mono">
                    {formatCurrency(trade.price)}
                  </td>
                  <td class="px-4 py-3 text-sm text-dark-900 font-mono">
                    {formatCurrency(trade.total)}
                  </td>
                  <td class="px-4 py-3">
                    <span class={getStatusBadge(trade.status)}>
                      {getStatusText(trade.status)}
                    </span>
                  </td>
                  <td class="px-4 py-3">
                    <span class="text-xs px-2 py-1 bg-primary-100 text-primary-800 rounded-full">
                      {trade.strategy === 'conservative' ? '안전' :
                       trade.strategy === 'moderate' ? '균형' : '공격'}
                    </span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>

      {/* 실시간 업데이트 표시 */}
      {webSocketContext.signals.isConnected.value && (
        <div class="flex items-center justify-center gap-2 mt-4 text-sm text-success-600">
          <div class="pulse-dot"></div>
          <span>실시간 업데이트 중</span>
        </div>
      )}

      {/* 연결 끊김 상태 */}
      {!webSocketContext.signals.isConnected.value && (
        <div class="text-center mt-4">
          <div class="inline-flex items-center gap-2 px-3 py-1 bg-danger-50 border border-danger-200 rounded-full text-danger-600 text-sm">
            <div class="w-2 h-2 bg-danger-500 rounded-full"></div>
            실시간 업데이트 중단됨
          </div>
        </div>
      )}
    </div>
  );
});