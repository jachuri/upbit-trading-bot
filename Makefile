# 업비트 초단타 자동투자봇 Makefile

# 변수 설정
PYTHON = python
PIP = pip
NPM = npm
DOCKER = docker
DOCKER_COMPOSE = docker-compose

# 기본 타겟
.DEFAULT_GOAL := help

# 도움말
.PHONY: help
help: ## 사용 가능한 명령어 표시
	@echo "업비트 초단타 자동투자봇 - 사용 가능한 명령어:"
	@echo ""
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | sort | awk 'BEGIN {FS = ":.*?## "}; {printf "\033[36m%-20s\033[0m %s\n", $$1, $$2}'

# 개발 환경 설정
.PHONY: install
install: ## 개발 환경 설정 (Python + Node.js 의존성 설치)
	@echo "📦 백엔드 의존성 설치 중..."
	cd backend && $(PIP) install -r requirements.txt
	@echo "📦 프론트엔드 의존성 설치 중..."
	cd frontend && $(NPM) install
	@echo "✅ 설치 완료!"

.PHONY: install-dev
install-dev: install ## 개발 환경 + 개발 도구 설치
	@echo "🔧 개발 도구 설치 중..."
	$(PIP) install pytest pytest-asyncio pytest-mock black flake8 mypy
	cd frontend && $(NPM) install --save-dev
	@echo "✅ 개발 환경 설치 완료!"

# 실행 관련
.PHONY: run-backend
run-backend: ## 백엔드 서버 실행
	@echo "🚀 백엔드 서버 실행 중..."
	cd backend && $(PYTHON) main.py

.PHONY: run-frontend
run-frontend: ## 프론트엔드 개발 서버 실행
	@echo "🚀 프론트엔드 서버 실행 중..."
	cd frontend && $(NPM) run dev

.PHONY: run
run: ## 백엔드 + 프론트엔드 동시 실행
	@echo "🚀 전체 시스템 실행 중..."
	@$(MAKE) -j2 run-backend run-frontend

# 테스트 관련
.PHONY: test
test: ## 전체 테스트 실행
	@echo "🧪 테스트 실행 중..."
	cd backend && $(PYTHON) -m pytest tests/ -v
	cd frontend && $(NPM) test

.PHONY: test-backend
test-backend: ## 백엔드 테스트만 실행
	@echo "🧪 백엔드 테스트 실행 중..."
	cd backend && $(PYTHON) -m pytest tests/ -v

.PHONY: test-settings
test-settings: ## 설정 파일 테스트 실행
	@echo "🧪 설정 테스트 실행 중..."
	$(PYTHON) -m pytest tests/test_settings.py -v

.PHONY: test-coverage
test-coverage: ## 테스트 커버리지 생성
	@echo "📊 테스트 커버리지 생성 중..."
	cd backend && $(PYTHON) -m pytest --cov=. --cov-report=html tests/
	@echo "📊 커버리지 리포트: backend/htmlcov/index.html"

# 코드 품질
.PHONY: lint
lint: ## 코드 린팅 실행
	@echo "🔍 코드 린팅 중..."
	cd backend && black . --check
	cd backend && flake8 .
	cd frontend && $(NPM) run lint

.PHONY: format
format: ## 코드 포맷팅 실행
	@echo "✨ 코드 포맷팅 중..."
	cd backend && black .
	cd frontend && $(NPM) run fmt

.PHONY: type-check
type-check: ## 타입 체크 실행
	@echo "🔍 타입 체크 중..."
	cd backend && mypy .
	cd frontend && $(NPM) run build.types

# 빌드 관련
.PHONY: build
build: ## 프로덕션 빌드
	@echo "🏗️ 프로덕션 빌드 중..."
	cd frontend && $(NPM) run build
	@echo "✅ 빌드 완료!"

.PHONY: build-docker
build-docker: ## Docker 이미지 빌드
	@echo "🐳 Docker 이미지 빌드 중..."
	$(DOCKER_COMPOSE) build
	@echo "✅ Docker 빌드 완료!"

# Docker 관련
.PHONY: docker-up
docker-up: ## Docker Compose로 전체 시스템 실행
	@echo "🐳 Docker 시스템 실행 중..."
	$(DOCKER_COMPOSE) up -d
	@echo "✅ Docker 시스템 실행됨!"

.PHONY: docker-down
docker-down: ## Docker 시스템 종료
	@echo "🐳 Docker 시스템 종료 중..."
	$(DOCKER_COMPOSE) down
	@echo "✅ Docker 시스템 종료됨!"

.PHONY: docker-logs
docker-logs: ## Docker 로그 확인
	$(DOCKER_COMPOSE) logs -f

.PHONY: docker-restart
docker-restart: ## Docker 시스템 재시작
	@$(MAKE) docker-down
	@$(MAKE) docker-up

# 데이터베이스 관련
.PHONY: db-init
db-init: ## 데이터베이스 초기화
	@echo "🗄️ 데이터베이스 초기화 중..."
	mkdir -p data
	@echo "✅ 데이터베이스 초기화 완료!"

.PHONY: db-backup
db-backup: ## 데이터베이스 백업
	@echo "💾 데이터베이스 백업 중..."
	mkdir -p backups
	cp data/trading_bot.db "backups/backup_$(shell date +%Y%m%d_%H%M%S).db" 2>/dev/null || echo "백업할 데이터베이스가 없습니다."
	@echo "✅ 데이터베이스 백업 완료!"

# 로그 관리
.PHONY: logs-clean
logs-clean: ## 로그 파일 정리
	@echo "🧹 로그 파일 정리 중..."
	find logs -name "*.log" -mtime +7 -delete 2>/dev/null || echo "정리할 로그가 없습니다."
	@echo "✅ 로그 정리 완료!"

.PHONY: logs-view
logs-view: ## 최신 로그 확인
	@echo "📋 최신 로그:"
	@tail -f logs/trading_bot_$(shell date +%Y%m%d).log 2>/dev/null || echo "로그 파일이 없습니다."

# 모니터링
.PHONY: status
status: ## 시스템 상태 확인
	@echo "📊 시스템 상태:"
	@echo "백엔드 서버: $(shell curl -s http://localhost:3000/api/v1/health > /dev/null && echo '✅ 실행 중' || echo '❌ 중지됨')"
	@echo "프론트엔드: $(shell curl -s http://localhost:5173 > /dev/null && echo '✅ 실행 중' || echo '❌ 중지됨')"

.PHONY: health-check
health-check: ## 헬스 체크 실행
	@echo "🏥 헬스 체크 실행 중..."
	@curl -f http://localhost:3000/api/v1/health || echo "백엔드 서버가 응답하지 않습니다."
	@curl -f http://localhost:5173 > /dev/null || echo "프론트엔드 서버가 응답하지 않습니다."

# 성능 테스트
.PHONY: benchmark
benchmark: ## 성능 벤치마크 실행
	@echo "⚡ 성능 벤치마크 실행 중..."
	cd backend && $(PYTHON) -m pytest tests/test_performance.py -v

.PHONY: load-test
load-test: ## 부하 테스트 실행
	@echo "💪 부하 테스트 실행 중..."
	@echo "부하 테스트 도구가 필요합니다. (artillery, ab, wrk 등)"

# 보안
.PHONY: security-check
security-check: ## 보안 검사 실행
	@echo "🔒 보안 검사 중..."
	cd backend && $(PIP) install safety bandit
	cd backend && safety check
	cd backend && bandit -r .
	cd frontend && $(NPM) audit

# 정리
.PHONY: clean
clean: ## 임시 파일 및 캐시 정리
	@echo "🧹 정리 중..."
	find . -type f -name "*.pyc" -delete
	find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name ".pytest_cache" -exec rm -rf {} + 2>/dev/null || true
	cd frontend && $(NPM) run clean 2>/dev/null || true
	@echo "✅ 정리 완료!"

.PHONY: clean-all
clean-all: clean ## 전체 정리 (node_modules, 빌드 파일 포함)
	@echo "🧹 전체 정리 중..."
	rm -rf frontend/node_modules
	rm -rf frontend/dist
	rm -rf frontend/.qwik
	rm -rf backend/htmlcov
	rm -rf backend/.coverage
	@echo "✅ 전체 정리 완료!"

# 배포 준비
.PHONY: pre-deploy
pre-deploy: ## 배포 전 검사
	@echo "🚀 배포 전 검사 중..."
	@$(MAKE) lint
	@$(MAKE) test
	@$(MAKE) security-check
	@$(MAKE) build
	@echo "✅ 배포 준비 완료!"

# 백업
.PHONY: backup
backup: ## 전체 백업 (데이터베이스 + 로그)
	@echo "💾 전체 백업 중..."
	@$(MAKE) db-backup
	mkdir -p backups/logs
	cp -r logs/* backups/logs/ 2>/dev/null || echo "백업할 로그가 없습니다."
	@echo "✅ 백업 완료!"

# 환경 정보
.PHONY: env-info
env-info: ## 환경 정보 표시
	@echo "🖥️ 환경 정보:"
	@echo "Python: $(shell $(PYTHON) --version)"
	@echo "Node.js: $(shell node --version)"
	@echo "npm: $(shell $(NPM) --version)"
	@echo "Docker: $(shell $(DOCKER) --version | head -n1)"
	@echo "운영체제: $(shell uname -s)"