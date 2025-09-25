// 코인 데이터 타입
export interface CoinData {
  symbol: string;
  koreanName: string;
  currentPrice: number;
  changeRate: number;
  volume: number;
  marketCap: number;
  high24h: number;
  low24h: number;
  lastUpdated: string;
}

// 포트폴리오 데이터 타입
export interface PortfolioData {
  totalAssets: number;
  totalProfitLoss: number;
  profitRate: number;
  investedAmount: number;
  availableBalance: number;
  coinHoldings: CoinHolding[];
}

export interface CoinHolding {
  symbol: string;
  amount: number;
  avgBuyPrice: number;
  currentValue: number;
  profitLoss: number;
  profitRate: number;
}

// 리스크 전략 타입
export type RiskLevel = 'conservative' | 'moderate' | 'aggressive';

export interface RiskStrategy {
  level: RiskLevel;
  name: string;
  description: string;
  maxPositionSize: number;
  stopLoss: number;
  takeProfit: number;
  maxDailyTrades: number;
}

// 거래 로그 타입
export interface TradeLog {
  id: string;
  timestamp: string;
  symbol: string;
  type: 'buy' | 'sell';
  amount: number;
  price: number;
  total: number;
  status: 'completed' | 'pending' | 'failed';
  strategy: RiskLevel;
}

// 봇 상태 타입
export interface BotStatus {
  isRunning: boolean;
  currentStrategy: RiskLevel;
  totalTrades: number;
  successRate: number;
  lastTradeTime: string;
  errorCount: number;
}

// WebSocket 메시지 타입
export interface WebSocketMessage {
  type: 'welcome' | 'current_data' | 'live_update' | 'coin_data' | 'portfolio_update' | 'trade_log' | 'bot_status' | 'trading_update' | 'system_status' | 'pong' | 'error' | 'coin_data_response' | 'trade_log_response' | 'command_response';
  data?: any;
  timestamp: string;
  message?: string;
}

// 차트 데이터 타입
export interface ChartDataPoint {
  timestamp: string;
  price: number;
  volume: number;
}

export interface ChartData {
  symbol: string;
  interval: string;
  data: ChartDataPoint[];
}

// 컨트롤 명령 타입
export interface ControlCommand {
  action: 'start' | 'stop' | 'liquidate' | 'change_strategy';
  strategy?: RiskLevel;
  symbol?: string;
}