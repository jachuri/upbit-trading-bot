import { component$, createContextId, useContextProvider, useContext, useSignal, useVisibleTask$, Slot, $ } from '@builder.io/qwik';
import type { CoinData, PortfolioData, TradeLog, BotStatus, WebSocketMessage, ControlCommand } from '~/types';

// WebSocket 상태 타입 정의
export interface WebSocketState {
  isConnected: boolean;
  coinData: Record<string, CoinData>;
  portfolioData: PortfolioData | null;
  tradeLogs: TradeLog[];
  botStatus: BotStatus | null;
  connectionError: string | null;
}

// WebSocket Context 생성 (signals와 wsRef 포함)
export const WebSocketContext = createContextId<{
  state: WebSocketState;
  signals: {
    isConnected: any;
    coinData: any;
    portfolioData: any;
    tradeLogs: any;
    botStatus: any;
    connectionError: any;
  };
  wsRef: any; // WebSocket 참조
}>('websocket');

// WebSocket Provider 컴포넌트
export const WebSocketProvider = component$(() => {
  // WebSocket 상태 Signals
  const isConnected = useSignal(false);
  const coinData = useSignal<Record<string, CoinData>>({});
  const portfolioData = useSignal<PortfolioData | null>(null);
  const tradeLogs = useSignal<TradeLog[]>([]);
  const botStatus = useSignal<BotStatus | null>(null);
  const connectionError = useSignal<string | null>(null);
  const wsRef = useSignal<WebSocket | null>(null);
  const reconnectAttempts = useSignal(0);
  const mockDataInterval = useSignal<any>(null);

  // WebSocket 연결 및 관리 로직
  useVisibleTask$(async () => {
    const maxReconnectAttempts = 5;
    const reconnectDelay = 1000;
    const wsUrl = import.meta.env.PROD
      ? 'wss://your-domain.com/ws/legacy'
      : 'ws://localhost:8000/ws/legacy';

    const connect = () => {
      try {
        console.log('WebSocket 연결 시도:', wsUrl);
        wsRef.value = new WebSocket(wsUrl);
        setupEventListeners();
      } catch (error) {
        console.error('WebSocket 연결 실패:', error);
        connectionError.value = '서버 연결에 실패했습니다.';
        scheduleReconnect();
      }
    };

    const setupEventListeners = () => {
      const ws = wsRef.value;
      if (!ws) return;

      ws.onopen = () => {
        console.log('WebSocket 연결 성공:', wsUrl);
        isConnected.value = true;
        connectionError.value = null;
        reconnectAttempts.value = 0;

        // 연결 확인 및 초기 데이터 요청
        setTimeout(() => {
          requestInitialData();
        }, 1000);
      };

      ws.onmessage = (event) => {
        try {
          console.log('WebSocket 원시 메시지:', event.data);
          const message = JSON.parse(event.data);
          handleMessage(message);
        } catch (error) {
          console.error('메시지 파싱 실패:', error, 'Raw data:', event.data);
        }
      };

      ws.onclose = (event) => {
        console.log('WebSocket 연결 종료:', event.code, event.reason);
        isConnected.value = false;

        if (event.code !== 1000) { // 정상 종료가 아닌 경우
          scheduleReconnect();
        }
      };

      ws.onerror = (error) => {
        console.error('WebSocket 오류:', error);
        connectionError.value = 'WebSocket 연결 오류가 발생했습니다.';
      };
    };

    const handleMessage = (message: WebSocketMessage) => {
      console.log('WebSocket 메시지 수신:', message.type, message);

      switch (message.type) {
        case 'welcome':
          console.log('서버 환영 메시지:', message);
          break;

        case 'current_data':
        case 'live_update':
          if (message.data && typeof message.data === 'object') {
            console.log('현재 데이터 수신:', message.data);
            processLiveData(message.data as any);
          }
          break;

        case 'init':
          if (message.data && typeof message.data === 'object') {
            const initData = message.data as any;
            if (initData.bot_status) {
              botStatus.value = initData.bot_status;
            }
            if (initData.coins) {
              coinData.value = initData.coins;
            }
            if (initData.portfolio) {
              portfolioData.value = initData.portfolio;
            }
          }
          break;

        case 'coin_data':
          const coinDataMsg = message.data as CoinData;
          coinData.value = {
            ...coinData.value,
            [coinDataMsg.symbol]: coinDataMsg,
          };
          break;

        case 'coin_data_response':
          if (message.data && typeof message.data === 'object') {
            console.log('코인 데이터 응답 수신:', message.data);
            processLiveData(message.data as any);
          }
          break;

        case 'trade_log_response':
          if (message.data && Array.isArray(message.data)) {
            console.log('거래 로그 응답 수신:', message.data.length, '개');
            if (message.data.length > 0) {
              tradeLogs.value = message.data.slice(0, 100);
            }
          }
          break;

        case 'market_update':
          if (message.data && typeof message.data === 'object') {
            const updateData = message.data as any;
            if (updateData.coins) {
              coinData.value = updateData.coins;
            }
            if (updateData.bot_status) {
              botStatus.value = updateData.bot_status;
            }
          }
          break;

        case 'portfolio_update':
          portfolioData.value = message.data as PortfolioData;
          break;

        case 'trade_log':
          const tradeLog = message.data as TradeLog;
          tradeLogs.value = [tradeLog, ...tradeLogs.value].slice(0, 100);
          break;

        case 'bot_status':
          botStatus.value = message.data as BotStatus;
          break;

        default:
          console.warn('알 수 없는 메시지 타입:', message.type, message);
      }
    };

    const processLiveData = (data: any) => {
      try {
        // 업비트 실시간 데이터를 프론트엔드 형식으로 변환
        const processedCoins: Record<string, CoinData> = {};

        for (const [symbol, coinInfo] of Object.entries(data)) {
          const coin = coinInfo as any;
          if (coin.trade_price) {
            const cleanSymbol = symbol.replace('KRW-', '');
            processedCoins[cleanSymbol] = {
              symbol: cleanSymbol,
              koreanName: getKoreanName(cleanSymbol),
              currentPrice: coin.trade_price,
              changeRate: (coin.change_rate || 0) * 100,
              volume: coin.acc_trade_volume_24h || 0,
              marketCap: (coin.trade_price || 0) * (coin.acc_trade_volume_24h || 0),
              high24h: coin.high_price || 0,
              low24h: coin.low_price || 0,
              lastUpdated: new Date().toISOString()
            };
          }
        }

        if (Object.keys(processedCoins).length > 0) {
          coinData.value = processedCoins;
          console.log('코인 데이터 업데이트됨:', Object.keys(processedCoins));
        }

        // 봇 상태 업데이트 (기본값)
        if (!botStatus.value) {
          botStatus.value = {
            isRunning: true,
            currentStrategy: 'moderate',
            totalTrades: 0,
            successRate: 0,
            lastTradeTime: new Date().toISOString(),
            errorCount: 0
          };
        }

      } catch (error) {
        console.error('실시간 데이터 처리 오류:', error);
      }
    };

    const getKoreanName = (symbol: string): string => {
      const names: Record<string, string> = {
        'BTC': '비트코인',
        'ETH': '이더리움',
        'XRP': '리플',
        'SOL': '솔라나',
        'ADA': '에이다'
      };
      return names[symbol] || symbol;
    };

    const scheduleReconnect = () => {
      if (reconnectAttempts.value < maxReconnectAttempts) {
        reconnectAttempts.value++;
        console.log(`재연결 시도 ${reconnectAttempts.value}/${maxReconnectAttempts}`);

        setTimeout(() => {
          connect();
        }, reconnectDelay * reconnectAttempts.value);
      } else {
        connectionError.value = '서버 연결에 실패했습니다. 페이지를 새로고침해주세요.';
      }
    };

    const requestInitialData = () => {
      const ws = wsRef.value;
      if (!ws || ws.readyState !== WebSocket.OPEN) {
        console.warn('WebSocket이 열려있지 않음, 초기 데이터 요청 취소');
        return;
      }

      console.log('초기 데이터 요청 시작');

      try {
        ws.send(JSON.stringify({
          type: 'ping',
          timestamp: new Date().toISOString()
        }));

        const requests = [
          { type: 'request_coin_data', symbols: ['BTC', 'ETH', 'XRP', 'SOL', 'ADA'] },
          { type: 'request_portfolio' },
          { type: 'request_bot_status' },
          { type: 'request_recent_trades', limit: 50 }
        ];

        requests.forEach((request, index) => {
          setTimeout(() => {
            if (ws && ws.readyState === WebSocket.OPEN) {
              ws.send(JSON.stringify(request));
              console.log('요청 전송:', request.type);
            }
          }, index * 200);
        });
      } catch (error) {
        console.error('초기 데이터 요청 실패:', error);
      }
    };

    // Mock 데이터 시작 (강제 활성화 - 테스트용)
    const startMockData = () => {
      console.log('🎭 Mock 데이터 모드 강제 활성화 (테스트용)');

      setTimeout(() => {
        console.log('📡 Mock 데이터로 차트 테스트 중');
        connectionError.value = null;
        isConnected.value = true;

        // 초기 Mock 데이터 설정
        generateMockCoinData();
        generateMockPortfolioData();
        generateMockBotStatus();

        // Mock 데이터 주기적 업데이트
        mockDataInterval.value = setInterval(() => {
          generateMockCoinData();
        }, 2000);
      }, 1000); // 1초 후 바로 Mock 데이터 활성화
    };

    const generateMockCoinData = () => {
      const baseData = {
        BTC: { price: 90000000, change: 0.02 },
        ETH: { price: 3500000, change: -0.01 },
        XRP: { price: 650, change: 0.05 },
        SOL: { price: 180000, change: 0.03 },
        ADA: { price: 480, change: -0.02 }
      };

      const mockCoins: Record<string, CoinData> = {};

      for (const [symbol, base] of Object.entries(baseData)) {
        const priceVariation = (Math.random() - 0.5) * 0.02;
        const changeVariation = (Math.random() - 0.5) * 0.1;

        mockCoins[symbol] = {
          symbol,
          koreanName: getKoreanName(symbol),
          currentPrice: Math.floor(base.price * (1 + priceVariation)),
          changeRate: Number(((base.change + changeVariation) * 100).toFixed(2)),
          volume: Math.floor(Math.random() * 1000000000),
          marketCap: Math.floor(Math.random() * 100000000000),
          high24h: Math.floor(base.price * 1.05),
          low24h: Math.floor(base.price * 0.95),
          lastUpdated: new Date().toISOString()
        };
      }

      coinData.value = mockCoins;
    };

    const generateMockPortfolioData = () => {
      portfolioData.value = {
        total_balance: 1250000,
        total_pnl: 125000,
        total_pnl_rate: 11.25,
        invested_amount: 1125000,
        available_balance: 125000,
        coin_holdings: [
          {
            symbol: 'BTC',
            amount: 0.005,
            avg_buy_price: 85000000,
            current_value: 450000,
            profit_loss: 25000,
            profit_rate: 5.88
          },
          {
            symbol: 'ETH',
            amount: 0.2,
            avg_buy_price: 3400000,
            current_value: 700000,
            profit_loss: 20000,
            profit_rate: 2.94
          }
        ]
      };
    };

    const generateMockBotStatus = () => {
      botStatus.value = {
        isRunning: true,
        currentStrategy: 'moderate',
        totalTrades: 47,
        successRate: 76.6,
        lastTradeTime: new Date().toISOString(),
        errorCount: 0
      };
    };

    // 초기화
    connect();
    startMockData();

    // Cleanup
    return () => {
      if (mockDataInterval.value) {
        clearInterval(mockDataInterval.value);
      }
      if (wsRef.value) {
        wsRef.value.close(1000, '사용자가 연결을 종료했습니다.');
      }
    };
  });


  // Context 상태 제공 (QRL 에러 방지를 위해 signals와 wsRef만 전달)
  const contextValue = {
    state: {
      isConnected: isConnected.value,
      coinData: coinData.value,
      portfolioData: portfolioData.value,
      tradeLogs: tradeLogs.value,
      botStatus: botStatus.value,
      connectionError: connectionError.value,
    },
    signals: {
      isConnected,
      coinData,
      portfolioData,
      tradeLogs,
      botStatus,
      connectionError,
    },
    // WebSocket 참조를 전달하여 각 컴포넌트에서 직접 명령 전송 가능
    wsRef,
  };

  useContextProvider(WebSocketContext, contextValue);

  return <Slot />;
});

// WebSocket Context 사용 훅
export const useWebSocket = () => {
  return useContext(WebSocketContext);
};

// WebSocket 명령 전송을 위한 헬퍼 함수
export const sendWebSocketCommand = (wsRef: any, command: any) => {
  const ws = wsRef.value;
  if (!ws || ws.readyState !== WebSocket.OPEN) {
    console.error('WebSocket이 연결되지 않았습니다.');
    return false;
  }

  try {
    ws.send(JSON.stringify({
      type: 'control_command',
      data: command,
      timestamp: new Date().toISOString(),
    }));
    return true;
  } catch (error) {
    console.error('명령 전송 실패:', error);
    return false;
  }
};