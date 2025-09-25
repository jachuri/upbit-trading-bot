import { component$, useSignal, useVisibleTask$, useTask$, $ } from "@builder.io/qwik";
import { useWebSocket } from "~/contexts/websocket-context";

interface PriceChartProps {
  symbol: string;
  height?: number;
}

export default component$<PriceChartProps>(({ symbol, height = 300 }) => {
  const canvasRef = useSignal<HTMLCanvasElement>();
  const chartData = useSignal<{ labels: string[]; prices: number[]; volumes: number[] }>({
    labels: [],
    prices: [],
    volumes: [],
  });

  // WebSocket Context에서 데이터 가져오기
  const webSocketContext = useWebSocket();
  const coinData = useSignal<any>(null);

  // WebSocket Context에서 coinData 변화 추적 및 차트 업데이트
  useTask$(({ track }) => {
    // Context의 signals를 직접 추적하여 반응성 확보
    const allCoinData = track(() => webSocketContext.signals.coinData.value);
    const currentCoinData = allCoinData[symbol];

    // coinData signal 업데이트
    coinData.value = currentCoinData || null;

    console.log(`${symbol} 차트: Context에서 데이터 변화 감지`, {
      hasData: !!currentCoinData,
      currentPrice: currentCoinData?.currentPrice,
      volume: currentCoinData?.volume,
      timestamp: new Date().toLocaleTimeString()
    });

    if (currentCoinData && currentCoinData.currentPrice) {
      console.log(`${symbol} 차트: 유효한 데이터로 차트 업데이트`, {
        price: currentCoinData.currentPrice,
        volume: currentCoinData.volume
      });

      const now = new Date().toLocaleTimeString('ko-KR', {
        hour12: false,
        hour: '2-digit',
        minute: '2-digit',
        second: '2-digit'
      });

      // 초기 데이터가 없으면 생성 (10개 히스토리 포인트)
      if (chartData.value.prices.length === 0) {
        const initialData = [];
        const baseTime = new Date();

        for (let i = 9; i >= 0; i--) {
          const time = new Date(baseTime.getTime() - i * 30000); // 30초 간격
          const basePrice = currentCoinData.currentPrice || 0;
          const variation = (Math.random() - 0.5) * basePrice * 0.01; // ±1% 변동
          const price = basePrice + variation;

          initialData.push({
            time: time.toLocaleTimeString('ko-KR', {
              hour12: false,
              hour: '2-digit',
              minute: '2-digit',
              second: '2-digit'
            }),
            price: Math.floor(price),
            volume: Math.floor(Math.random() * 1000000)
          });
        }

        chartData.value = {
          labels: initialData.map(d => d.time),
          prices: initialData.map(d => d.price),
          volumes: initialData.map(d => d.volume)
        };

        console.log(`${symbol} 차트 초기 데이터 생성:`, chartData.value.prices.length, '포인트');
      } else {
        // 새 데이터 추가 (최대 50개 포인트 유지)
        chartData.value = {
          labels: [...chartData.value.labels, now].slice(-50),
          prices: [...chartData.value.prices, currentCoinData.currentPrice || 0].slice(-50),
          volumes: [...chartData.value.volumes, currentCoinData.volume || 0].slice(-50),
        };
      }
    }
  });

  // 차트 데이터가 변경될 때마다 차트 그리기
  useVisibleTask$(({ track }) => {
    track(() => chartData.value);

    // 차트 데이터가 준비되었을 때만 그리기
    if (canvasRef.value && chartData.value.prices.length > 0) {
      console.log(`${symbol} 차트: 캔버스에 차트 그리기`, chartData.value.prices.length, '포인트');
      drawChart();
    }
  });

  // 캔버스에 차트 그리기
  const drawChart = $(() => {
    const canvas = canvasRef.value;
    if (!canvas) return;

    const ctx = canvas.getContext('2d');
    if (!ctx) return;

    const { labels, prices, volumes } = chartData.value;
    if (prices.length < 1) return;

    // 캔버스 크기 설정
    const rect = canvas.getBoundingClientRect();
    canvas.width = rect.width * window.devicePixelRatio;
    canvas.height = height * window.devicePixelRatio;
    ctx.scale(window.devicePixelRatio, window.devicePixelRatio);

    const width = rect.width;
    const chartHeight = height - 60; // 하단 여백
    const padding = { left: 60, right: 20, top: 20, bottom: 40 };

    // 배경 그리기
    ctx.fillStyle = '#ffffff';
    ctx.fillRect(0, 0, width, height);

    // 가격 범위 계산
    const minPrice = Math.min(...prices);
    const maxPrice = Math.max(...prices);
    const priceRange = maxPrice - minPrice || 1;

    // 볼륨 범위 계산
    const maxVolume = volumes.length > 0 ? Math.max(...volumes) : 1;

    // 그리드 라인 그리기
    ctx.strokeStyle = '#f3f4f6';
    ctx.lineWidth = 1;

    // 수평 그리드 라인 (5개)
    for (let i = 0; i <= 5; i++) {
      const y = padding.top + (chartHeight * i) / 5;
      ctx.beginPath();
      ctx.moveTo(padding.left, y);
      ctx.lineTo(width - padding.right, y);
      ctx.stroke();

      // 가격 레이블
      const price = maxPrice - (priceRange * i) / 5;
      ctx.fillStyle = '#6b7280';
      ctx.font = '12px sans-serif';
      ctx.textAlign = 'right';
      ctx.fillText(
        new Intl.NumberFormat('ko-KR').format(Math.round(price)),
        padding.left - 5,
        y + 4
      );
    }

    // 수직 그리드 라인 (시간 표시)
    const timeStep = Math.max(1, Math.floor(labels.length / 6));
    for (let i = 0; i < labels.length; i += timeStep) {
      const x = padding.left + ((width - padding.left - padding.right) * i) / (labels.length - 1);

      ctx.beginPath();
      ctx.moveTo(x, padding.top);
      ctx.lineTo(x, padding.top + chartHeight);
      ctx.stroke();

      // 시간 레이블
      ctx.fillStyle = '#6b7280';
      ctx.font = '11px sans-serif';
      ctx.textAlign = 'center';
      ctx.fillText(labels[i] || '', x, height - 10);
    }

    // 볼륨 바 그리기 (배경)
    ctx.fillStyle = 'rgba(59, 130, 246, 0.1)';
    prices.forEach((_, index) => {
      const x = padding.left + ((width - padding.left - padding.right) * index) / (prices.length - 1);
      const volume = volumes[index] || 0;
      const barHeight = maxVolume > 0 ? (volume / maxVolume) * chartHeight * 0.3 : 0;
      ctx.fillRect(x - 1, padding.top + chartHeight - barHeight, 2, barHeight);
    });

    // 가격 라인 그리기
    if (prices.length >= 1) {
      // 영역 채우기 (그라디언트)
      const gradient = ctx.createLinearGradient(0, padding.top, 0, padding.top + chartHeight);
      gradient.addColorStop(0, 'rgba(34, 197, 94, 0.2)');
      gradient.addColorStop(1, 'rgba(34, 197, 94, 0.05)');

      ctx.beginPath();
      prices.forEach((price, index) => {
        const x = padding.left + ((width - padding.left - padding.right) * index) / (prices.length - 1);
        const y = padding.top + ((maxPrice - price) / priceRange) * chartHeight;

        if (index === 0) {
          ctx.moveTo(x, y);
        } else {
          ctx.lineTo(x, y);
        }
      });

      // 영역 닫기
      const lastX = padding.left + (width - padding.left - padding.right);
      ctx.lineTo(lastX, padding.top + chartHeight);
      ctx.lineTo(padding.left, padding.top + chartHeight);
      ctx.closePath();

      ctx.fillStyle = gradient;
      ctx.fill();

      // 가격 라인 그리기
      ctx.beginPath();
      prices.forEach((price, index) => {
        const x = padding.left + ((width - padding.left - padding.right) * index) / (prices.length - 1);
        const y = padding.top + ((maxPrice - price) / priceRange) * chartHeight;

        if (index === 0) {
          ctx.moveTo(x, y);
        } else {
          ctx.lineTo(x, y);
        }
      });

      ctx.strokeStyle = '#22c55e';
      ctx.lineWidth = 2;
      ctx.stroke();

      // 마지막 포인트에 점 표시
      if (prices.length > 0) {
        const lastIndex = prices.length - 1;
        const lastX = padding.left + ((width - padding.left - padding.right) * lastIndex) / (prices.length - 1);
        const lastPrice = prices[lastIndex] || 0;
        const lastY = padding.top + ((maxPrice - lastPrice) / priceRange) * chartHeight;

        ctx.beginPath();
        ctx.arc(lastX, lastY, 4, 0, 2 * Math.PI);
        ctx.fillStyle = '#22c55e';
        ctx.fill();

        ctx.beginPath();
        ctx.arc(lastX, lastY, 4, 0, 2 * Math.PI);
        ctx.strokeStyle = '#ffffff';
        ctx.lineWidth = 2;
        ctx.stroke();
      }
    }

    // 제목 그리기
    ctx.fillStyle = '#111827';
    ctx.font = 'bold 14px sans-serif';
    ctx.textAlign = 'left';
    ctx.fillText(`${symbol} 실시간 가격`, padding.left, 16);

    // 현재 가격 표시
    if (coinData.value && coinData.value.currentPrice) {
      const currentPrice = new Intl.NumberFormat('ko-KR', {
        style: 'currency',
        currency: 'KRW',
      }).format(coinData.value.currentPrice || 0);

      ctx.fillStyle = '#22c55e';
      ctx.font = 'bold 16px sans-serif';
      ctx.textAlign = 'right';
      ctx.fillText(currentPrice, width - padding.right, 16);
    }
  });

  return (
    <div class="card card-hover">
      <div class="flex items-center justify-between mb-4">
        <h3 class="text-lg font-semibold text-dark-900">
          {symbol} 실시간 차트
        </h3>

        <div class="flex items-center gap-2">
          {webSocketContext.signals.isConnected.value && (
            <div class="flex items-center gap-1 text-success-600 text-sm">
              <div class="pulse-dot w-2 h-2"></div>
              <span>실시간</span>
            </div>
          )}
        </div>
      </div>

      <div class="relative" style={{ height: `${height}px` }}>
        <canvas
          ref={canvasRef}
          class="w-full h-full border border-dark-200 rounded-lg"
          style={{ height: `${height}px` }}
        />

        {chartData.value.prices.length === 0 && (
          <div class="absolute inset-0 flex items-center justify-center bg-dark-50 rounded-lg">
            <div class="text-center">
              <svg class="w-12 h-12 text-dark-300 mx-auto mb-2" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path
                  stroke-linecap="round"
                  stroke-linejoin="round"
                  stroke-width={1}
                  d="M9 19v-6a2 2 0 00-2-2H5a2 2 0 00-2 2v6a2 2 0 002 2h2a2 2 0 002-2zm0 0V9a2 2 0 012-2h2a2 2 0 012 2v10m-6 0a2 2 0 002 2h2a2 2 0 002-2m0 0V5a2 2 0 012-2h2a2 2 0 012 2v14a2 2 0 01-2 2h-2a2 2 0 01-2-2z"
                />
              </svg>
              <p class="text-sm text-dark-500">차트 데이터를 불러오는 중...</p>
            </div>
          </div>
        )}
      </div>

      {/* 차트 범례 */}
      <div class="flex items-center justify-between mt-3 text-sm">
        <div class="flex items-center gap-4">
          <div class="flex items-center gap-1">
            <div class="w-3 h-0.5 bg-success-500"></div>
            <span class="text-dark-600">가격</span>
          </div>
          <div class="flex items-center gap-1">
            <div class="w-3 h-3 bg-primary-200"></div>
            <span class="text-dark-600">거래량</span>
          </div>
        </div>

        <div class="text-dark-500 text-xs">
          {chartData.value.prices.length > 0 ? `${chartData.value.prices.length}개 데이터 포인트` : '데이터 없음'}
        </div>
      </div>
    </div>
  );
});