import { component$, useSignal, $ } from "@builder.io/qwik";
import type { RiskLevel } from "~/types";
import { useWebSocket, sendWebSocketCommand } from "~/contexts/websocket-context";
import { getRiskLevelColor } from "~/lib/utils";

interface RiskStrategyOption {
  level: RiskLevel;
  name: string;
  description: string;
  features: string[];
  maxPositionSize: number;
  stopLoss: number;
  takeProfit: number;
}

const RISK_STRATEGIES: RiskStrategyOption[] = [
  {
    level: 'conservative',
    name: '안전 전략',
    description: '안정적인 수익을 추구하는 보수적 전략',
    features: [
      '낮은 변동성 코인 선호',
      '작은 포지션 사이즈',
      '엄격한 손절매',
      '분산 투자 중점'
    ],
    maxPositionSize: 10,
    stopLoss: 3,
    takeProfit: 5,
  },
  {
    level: 'moderate',
    name: '균형 전략',
    description: '안정성과 수익성의 균형을 맞춘 전략',
    features: [
      '중간 위험도 코인 투자',
      '적절한 포지션 사이즈',
      '유연한 손익 관리',
      '기술적 분석 중심'
    ],
    maxPositionSize: 20,
    stopLoss: 5,
    takeProfit: 10,
  },
  {
    level: 'aggressive',
    name: '공격 전략',
    description: '고수익을 추구하는 적극적 전략',
    features: [
      '고변동성 코인 선호',
      '큰 포지션 사이즈',
      '넓은 손절매 범위',
      '빠른 수익 실현'
    ],
    maxPositionSize: 30,
    stopLoss: 8,
    takeProfit: 15,
  },
];

export default component$(() => {
  const webSocketContext = useWebSocket();
  const selectedStrategy = useSignal<RiskLevel>(
    webSocketContext.signals.botStatus.value?.currentStrategy || 'moderate'
  );
  const isChanging = useSignal(false);

  const handleStrategyChange = $(async (newStrategy: RiskLevel) => {
    if (isChanging.value || newStrategy === selectedStrategy.value) return;

    isChanging.value = true;

    try {
      const success = sendWebSocketCommand(webSocketContext.wsRef, {
        action: 'change_strategy',
        strategy: newStrategy,
      });

      if (success) {
        selectedStrategy.value = newStrategy;
        // 성공 메시지 표시 (추후 toast 시스템으로 개선)
        console.log(`전략이 ${RISK_STRATEGIES.find(s => s.level === newStrategy)?.name}으로 변경되었습니다.`);
      } else {
        console.error('전략 변경에 실패했습니다.');
      }
    } finally {
      isChanging.value = false;
    }
  });

  return (
    <div class="card card-hover">
      <div class="flex items-center justify-between mb-6">
        <div>
          <h2 class="text-lg font-semibold text-dark-900">리스크 전략 선택</h2>
          <p class="text-sm text-dark-600 mt-1">
            투자 성향에 맞는 전략을 선택하세요
          </p>
        </div>

        {/* 현재 전략 표시 */}
        <div class="flex items-center gap-2">
          <span class="text-sm text-dark-600">현재 전략:</span>
          <span class={`badge ${getRiskLevelColor(selectedStrategy.value)}`}>
            {RISK_STRATEGIES.find(s => s.level === selectedStrategy.value)?.name}
          </span>
        </div>
      </div>

      {/* 전략 카드들 */}
      <div class="grid grid-cols-1 lg:grid-cols-3 gap-4">
        {RISK_STRATEGIES.map((strategy) => (
          <div
            key={strategy.level}
            class={`border-2 rounded-xl p-4 cursor-pointer transition-all duration-200 ${
              selectedStrategy.value === strategy.level
                ? getRiskLevelColor(strategy.level)
                : 'border-dark-200 hover:border-dark-300 bg-white'
            } ${isChanging.value ? 'opacity-50 pointer-events-none' : ''}`}
            onClick$={() => handleStrategyChange(strategy.level)}
          >
            {/* 전략 헤더 */}
            <div class="flex items-center justify-between mb-3">
              <h3 class="font-semibold text-dark-900">{strategy.name}</h3>
              <div class={`w-4 h-4 rounded-full border-2 ${
                selectedStrategy.value === strategy.level
                  ? 'border-current bg-current'
                  : 'border-dark-300'
              }`}>
                {selectedStrategy.value === strategy.level && (
                  <div class="w-full h-full rounded-full bg-white scale-50"></div>
                )}
              </div>
            </div>

            {/* 전략 설명 */}
            <p class="text-sm text-dark-600 mb-4">{strategy.description}</p>

            {/* 주요 설정값 */}
            <div class="grid grid-cols-2 gap-3 mb-4">
              <div class="text-center p-2 bg-dark-50 rounded-lg">
                <div class="text-xs text-dark-500 mb-1">최대 포지션</div>
                <div class="text-sm font-semibold text-dark-900">
                  {strategy.maxPositionSize}%
                </div>
              </div>
              <div class="text-center p-2 bg-dark-50 rounded-lg">
                <div class="text-xs text-dark-500 mb-1">손절매</div>
                <div class="text-sm font-semibold text-danger-600">
                  -{strategy.stopLoss}%
                </div>
              </div>
              <div class="text-center p-2 bg-dark-50 rounded-lg">
                <div class="text-xs text-dark-500 mb-1">익절매</div>
                <div class="text-sm font-semibold text-success-600">
                  +{strategy.takeProfit}%
                </div>
              </div>
              <div class="text-center p-2 bg-dark-50 rounded-lg">
                <div class="text-xs text-dark-500 mb-1">위험도</div>
                <div class="text-sm font-semibold">
                  {strategy.level === 'conservative' ? '낮음' :
                   strategy.level === 'moderate' ? '중간' : '높음'}
                </div>
              </div>
            </div>

            {/* 특징 목록 */}
            <div class="space-y-2">
              {strategy.features.map((feature, index) => (
                <div key={index} class="flex items-start gap-2">
                  <svg class="w-4 h-4 text-primary-500 mt-0.5 flex-shrink-0" fill="currentColor" viewBox="0 0 20 20">
                    <path
                      fill-rule="evenodd"
                      d="M16.707 5.293a1 1 0 010 1.414l-8 8a1 1 0 01-1.414 0l-4-4a1 1 0 011.414-1.414L8 12.586l7.293-7.293a1 1 0 011.414 0z"
                      clip-rule="evenodd"
                    />
                  </svg>
                  <span class="text-xs text-dark-600">{feature}</span>
                </div>
              ))}
            </div>
          </div>
        ))}
      </div>

      {/* 전략 변경 중 로딩 표시 */}
      {isChanging.value && (
        <div class="mt-4 flex items-center justify-center gap-2 text-primary-600">
          <div class="spinner"></div>
          <span class="text-sm">전략을 변경하고 있습니다...</span>
        </div>
      )}

      {/* 전략별 권장 사항 */}
      <div class="mt-6 p-4 bg-primary-50 border border-primary-200 rounded-lg">
        <h4 class="text-sm font-semibold text-primary-900 mb-2">💡 전략 선택 가이드</h4>
        <div class="text-sm text-primary-800 space-y-1">
          <p><strong>안전 전략:</strong> 투자 초보자나 안정적인 수익을 원하는 경우 추천</p>
          <p><strong>균형 전략:</strong> 적당한 위험을 감수하며 꾸준한 수익을 원하는 경우 추천</p>
          <p><strong>공격 전략:</strong> 경험이 풍부하고 고수익을 추구하는 경우 추천</p>
        </div>
      </div>
    </div>
  );
});