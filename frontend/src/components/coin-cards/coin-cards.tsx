import { component$, useComputed$ } from "@builder.io/qwik";
import { useWebSocket, sendWebSocketCommand } from "~/contexts/websocket-context";
import {
  formatCurrency,
  formatPercentage,
  formatVolume,
  formatRelativeTime,
  getPriceChangeColor,
  getPriceChangeBgColor,
  getCoinKoreanName
} from "~/lib/utils";

const COIN_SYMBOLS = ['BTC', 'ETH', 'XRP', 'SOL', 'ADA'];

interface CoinCardProps {
  symbol: string;
}

const CoinCard = component$<CoinCardProps>(({ symbol }) => {
  const webSocketContext = useWebSocket();
  const coinData = useComputed$(() => webSocketContext.signals.coinData.value[symbol]);
  const holding = useComputed$(() => {
    const coin = webSocketContext.signals.coinData.value[symbol];
    return coin && coin.position ? {
      symbol: symbol,
      amount: coin.position || 0,
      currentValue: (coin.position || 0) * (coin.currentPrice || coin.price || 0),
      avgBuyPrice: coin.avgBuyPrice || coin.currentPrice || coin.price || 0,
      profitLoss: coin.pnl || 0,
      profitRate: coin.pnl && coin.position && coin.avgBuyPrice
        ? ((coin.currentPrice - coin.avgBuyPrice) / coin.avgBuyPrice) * 100
        : 0
    } : null;
  });

  if (!coinData.value) {
    return (
      <div class="card card-hover animate-pulse">
        <div class="flex items-center justify-between mb-4">
          <div class="flex items-center gap-3">
            <div class="w-12 h-12 bg-dark-200 rounded-full"></div>
            <div>
              <div class="h-4 bg-dark-200 rounded w-16 mb-2"></div>
              <div class="h-3 bg-dark-200 rounded w-12"></div>
            </div>
          </div>
          <div class="text-right">
            <div class="h-4 bg-dark-200 rounded w-20 mb-2"></div>
            <div class="h-3 bg-dark-200 rounded w-16"></div>
          </div>
        </div>
        <div class="space-y-3">
          <div class="h-3 bg-dark-200 rounded"></div>
          <div class="h-3 bg-dark-200 rounded"></div>
          <div class="h-3 bg-dark-200 rounded"></div>
        </div>
      </div>
    );
  }

  const coin = coinData.value;

  return (
    <div class={`card card-hover ${getPriceChangeBgColor(coin.changeRate)} transition-all duration-300`}>
      {/* 코인 헤더 */}
      <div class="flex items-center justify-between mb-4">
        <div class="flex items-center gap-3">
          <div class="relative">
            {/* 코인 아이콘 (실제 구현에서는 이미지로 대체) */}
            <div class="w-12 h-12 bg-gradient-to-br from-primary-400 to-primary-600 rounded-full flex items-center justify-center">
              <span class="text-white font-bold text-sm">{symbol}</span>
            </div>

            {/* 실시간 업데이트 표시 */}
            <div class="absolute -top-1 -right-1 w-4 h-4 bg-success-500 rounded-full animate-pulse border-2 border-white"></div>
          </div>

          <div>
            <h3 class="font-semibold text-dark-900">{getCoinKoreanName(symbol)}</h3>
            <p class="text-sm text-dark-600">{symbol}</p>
          </div>
        </div>

        {/* 현재 가격 */}
        <div class="text-right">
          <div class="text-lg font-bold text-dark-900">
            {formatCurrency(coin.currentPrice)}
          </div>
          <div class={`text-sm font-medium ${getPriceChangeColor(coin.changeRate)}`}>
            {formatPercentage(coin.changeRate)}
          </div>
        </div>
      </div>

      {/* 가격 정보 */}
      <div class="grid grid-cols-2 gap-4 mb-4">
        <div>
          <div class="text-xs text-dark-500 mb-1">24시간 고가</div>
          <div class="text-sm font-semibold text-success-600">
            {formatCurrency(coin.high24h)}
          </div>
        </div>
        <div>
          <div class="text-xs text-dark-500 mb-1">24시간 저가</div>
          <div class="text-sm font-semibold text-danger-600">
            {formatCurrency(coin.low24h)}
          </div>
        </div>
        <div>
          <div class="text-xs text-dark-500 mb-1">거래량</div>
          <div class="text-sm font-semibold text-dark-700">
            {formatVolume(coin.volume)}
          </div>
        </div>
        <div>
          <div class="text-xs text-dark-500 mb-1">시가총액</div>
          <div class="text-sm font-semibold text-dark-700">
            {formatVolume(coin.marketCap)}
          </div>
        </div>
      </div>

      {/* 보유 현황 (보유하고 있는 경우) */}
      {holding.value && (
        <>
          <div class="border-t border-dark-200 pt-4 mb-4">
            <div class="flex items-center justify-between mb-2">
              <span class="text-sm font-medium text-dark-700">보유 현황</span>
              <span class={`text-sm font-semibold ${
                holding.value.profitRate >= 0 ? 'text-success-600' : 'text-danger-600'
              }`}>
                {formatPercentage(holding.value.profitRate)}
              </span>
            </div>

            <div class="grid grid-cols-2 gap-3 text-xs">
              <div>
                <div class="text-dark-500 mb-1">보유 수량</div>
                <div class="font-semibold text-dark-700">
                  {holding.value.amount.toFixed(4)}
                </div>
              </div>
              <div>
                <div class="text-dark-500 mb-1">평균 매입가</div>
                <div class="font-semibold text-dark-700">
                  {formatCurrency(holding.value.avgBuyPrice)}
                </div>
              </div>
              <div>
                <div class="text-dark-500 mb-1">평가 금액</div>
                <div class="font-semibold text-dark-700">
                  {formatCurrency(holding.value.currentValue)}
                </div>
              </div>
              <div>
                <div class="text-dark-500 mb-1">손익</div>
                <div class={`font-semibold ${
                  holding.value.profitLoss >= 0 ? 'text-success-600' : 'text-danger-600'
                }`}>
                  {formatCurrency(holding.value.profitLoss)}
                </div>
              </div>
            </div>
          </div>
        </>
      )}

      {/* 마지막 업데이트 시간 */}
      <div class="flex items-center justify-between text-xs text-dark-500">
        <span>마지막 업데이트</span>
        <span>{formatRelativeTime(coin.lastUpdated)}</span>
      </div>

      {/* 상태 표시등 */}
      <div class="absolute top-4 right-4">
        <div class={`w-2 h-2 rounded-full ${
          Math.abs(coin.changeRate) > 5
            ? 'bg-warning-500 animate-pulse'
            : 'bg-success-500'
        }`}></div>
      </div>
    </div>
  );
});

export default component$(() => {
  const webSocketContext = useWebSocket();
  return (
    <div class="space-y-6">
      <div class="flex items-center justify-between">
        <div>
          <h2 class="text-lg font-semibold text-dark-900">코인 현황</h2>
          <p class="text-sm text-dark-600 mt-1">
            5개 주요 코인의 실시간 시세 및 보유 현황
          </p>
        </div>

        {/* 전체 새로고침 버튼 */}
        <button
          class="btn btn-outline text-primary-600 border-primary-600"
          onClick$={() => {
            // 코인 데이터 새로고침 요청
            COIN_SYMBOLS.forEach(symbol => {
              sendWebSocketCommand(webSocketContext.wsRef, {
                action: 'start',
                symbol,
              });
            });
          }}
          title="코인 데이터 새로고침"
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

      {/* 코인 카드 그리드 */}
      <div class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 xl:grid-cols-5 gap-4">
        {COIN_SYMBOLS.map((symbol) => (
          <CoinCard key={symbol} symbol={symbol} />
        ))}
      </div>

      {/* 연결 상태가 좋지 않을 때 경고 메시지 */}
      {!webSocketContext.signals.isConnected.value && (
        <div class="text-center py-8">
          <div class="inline-flex items-center gap-2 px-4 py-2 bg-warning-50 border border-warning-200 rounded-lg text-warning-800">
            <svg class="w-5 h-5" fill="currentColor" viewBox="0 0 20 20">
              <path
                fill-rule="evenodd"
                d="M8.257 3.099c.765-1.36 2.722-1.36 3.486 0l5.58 9.92c.75 1.334-.213 2.98-1.742 2.98H4.42c-1.53 0-2.493-1.646-1.743-2.98l5.58-9.92zM11 13a1 1 0 11-2 0 1 1 0 012 0zm-1-8a1 1 0 00-1 1v3a1 1 0 002 0V6a1 1 0 00-1-1z"
                clip-rule="evenodd"
              />
            </svg>
            실시간 데이터 수신이 중단되었습니다. 연결을 확인해주세요.
          </div>
        </div>
      )}
    </div>
  );
});