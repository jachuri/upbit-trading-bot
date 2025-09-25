# 업비트 초단타 자동투자봇 프론트엔드 Dockerfile
FROM node:20-alpine

# 작업 디렉토리 설정
WORKDIR /app

# package.json과 package-lock.json 복사
COPY package*.json ./

# Node.js 의존성 설치
RUN npm ci --only=production

# 애플리케이션 코드 복사
COPY . .

# TypeScript 컴파일 및 빌드
RUN npm run build

# 비root 사용자 생성 (보안)
RUN addgroup -g 1001 -S nodejs && \
    adduser -S qwik -u 1001 && \
    chown -R qwik:nodejs /app
USER qwik

# 포트 노출
EXPOSE 5173

# 헬스체크
HEALTHCHECK --interval=30s --timeout=10s --start-period=30s --retries=3 \
    CMD wget --no-verbose --tries=1 --spider http://localhost:5173/ || exit 1

# 애플리케이션 시작
CMD ["npm", "run", "preview"]