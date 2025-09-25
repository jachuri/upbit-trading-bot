# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## 🌐 Korean Communication Required

All conversations and documentation must be in Korean:
- 모든 사용자와의 대화는 **반드시 한국어로** 진행해야 합니다
- 코드 주석이나 문서도 가능한 한 한국어로 작성합니다
- 에러 메시지나 설명도 한국어로 번역하여 제공합니다
- 기술 용어는 한국어와 영어를 병행 표기할 수 있습니다 (예: "컴포넌트(Component)")

## 🏗️ Project Architecture: Upbit Trading Bot

This is a **scalable automated trading system for Upbit exchange** with the following architecture:

### Core Components

**Backend (Trading Engine)**
- FastAPI-based REST API server (port 3000)
- WebSocket server for real-time communication (port 8080)
- Trading engine with paper/live trading modes
- 5-coin simultaneous monitoring (BTC, ETH, XRP, SOL, ADA)
- Scalable capital management (50,000 KRW → 500,000,000 KRW)

**Frontend (Dashboard)**
- Qwik Framework-based real-time dashboard (port 5173)
- TypeScript + TailwindCSS styling
- Real-time WebSocket communication with backend
- Risk strategy management interface

**Key Architecture Patterns:**
- Async/await pattern throughout trading engine
- WebSocket manager for client connection handling
- Pydantic for configuration management and validation
- Docker containerization with docker-compose orchestration

## 🚀 Common Development Commands

### Backend Development
```bash
# Setup and installation
make install                    # Install Python + Node.js dependencies
make install-dev               # Install dev dependencies (pytest, black, flake8, mypy)

# Running servers
make run-backend               # Run FastAPI server (backend/main.py)
make run-frontend              # Run Qwik dev server (frontend)
make run                       # Run both servers simultaneously
python backend/main.py         # Direct backend execution
cd frontend && npm run dev     # Direct frontend execution

# Testing
make test                      # Run all tests
make test-backend              # Run Python tests only (pytest)
make test-coverage             # Generate test coverage report
pytest tests/ -v -m unit      # Run unit tests only
pytest tests/ -v -m integration  # Run integration tests only

# Code quality
make lint                      # Run linting (black, flake8, eslint)
make format                    # Format code (black, prettier)
make type-check               # Type checking (mypy, TypeScript)

# Docker
make docker-up                 # Start with docker-compose
make docker-down               # Stop docker containers
make build-docker             # Build docker images
```

### Frontend-specific Commands
```bash
cd frontend
npm run build                  # Build for production
npm run lint                   # ESLint checking
npm run fmt                    # Prettier formatting
npm run build.types           # TypeScript compilation
```

## 🔧 Development Workflow & Architecture Understanding

### Trading System Flow
1. **TradingEngine** (`backend/core/trading_engine.py`) - Core trading logic
2. **WebSocketManager** (`backend/core/websocket_manager.py`) - Real-time communication
3. **Settings** (`config/settings.py`) - Pydantic-based configuration with environment variables
4. **API Routes** (`backend/api/routes.py`) - REST endpoints for frontend integration

### Key Configuration Files
- `.env` - Environment variables (API keys, trading mode)
- `config/settings.py` - Scalable capital management and risk strategies
- `tests/pytest.ini` - Test configuration with coverage settings
- `docker-compose.yml` - Multi-service container orchestration

### Critical Architecture Patterns
- **Paper Trading Mode**: Default mode for safe testing (TRADING_MODE=paper)
- **Risk Strategy System**: Three-tier risk management (LOW/MEDIUM/HIGH_RISK)
- **Scalable Position Sizing**: Automatic position calculation based on total balance
- **WebSocket Event Handling**: Real-time price data and trading signals
- **Async Trading Engine**: Non-blocking operations with asyncio

### Testing Strategy
- **Unit tests** (fast, no external dependencies)
- **Integration tests** (API calls, database interactions)
- **Performance tests** (trading engine benchmarks)
- Coverage target: 80% minimum (configured in pytest.ini)

## ⚠️ Important Development Notes

### Environment Setup
- Python 3.13+ required (current: 3.13.7)
- Node.js 22.18.0 with npm 10.9.3
- Virtual environment recommended for Python dependencies
- Environment variables must be configured in `.env` file

### Security Considerations
- Never commit API keys to version control
- Use paper trading mode for development (TRADING_MODE=paper)
- Production deployment requires HTTPS and secure environment variable management

### Performance Requirements
- System uptime target: 99%
- API response time: <500ms average
- Memory usage: <512MB
- CPU usage: <30% average

### External Dependencies
- **Upbit API**: Requires valid API keys for live trading
- **ccxt library**: Used for exchange connectivity
- **TA-Lib**: Technical analysis indicators (requires system-level installation)
- **Redis**: Optional for caching (docker-compose includes redis service)

## 🚨 File Organization Rules

**NEVER save working files, text/mds and tests to the root folder**

Use these directories:
- `backend/` - Python backend code
- `frontend/` - Qwik frontend code
- `tests/` - All test files
- `docs/` - Documentation and markdown files
- `config/` - Configuration files
- `scripts/` - Utility scripts
- `data/` - Database and data files
- `logs/` - Log files

## 🚀 Quick Start Development

```bash
# 1. Setup environment
cp .env.example .env  # Configure API keys if needed
make install          # Install all dependencies

# 2. Run in development mode (recommended)
make run             # Starts both backend and frontend

# 3. Or run services separately
make run-backend     # http://localhost:3000 (API docs at /api/docs)
make run-frontend    # http://localhost:5173 (Qwik dev server)

# 4. Run tests
make test           # Full test suite
make test-backend   # Python tests only

# 5. Code quality checks
make lint           # Linting and formatting
make format         # Auto-format code
```

## 🔄 Concurrent Development Patterns

**CRITICAL: ALL operations MUST be concurrent/parallel in a single message**

### Claude Code Task Tool Usage
When spawning multiple agents for complex tasks, use Claude Code's Task tool:

```javascript
// ✅ CORRECT: Single message with multiple concurrent agents
Task("Backend Developer", "Implement FastAPI trading endpoints", "backend-dev")
Task("Frontend Developer", "Create Qwik real-time dashboard", "coder")
Task("Test Engineer", "Write comprehensive test suite", "tester")
Task("Security Reviewer", "Audit trading system security", "reviewer")

// Batch all file operations
TodoWrite({ todos: [...multiple todos...] })
Read("file1"), Read("file2"), Read("file3")
Write("backend/new_feature.py"), Write("tests/test_feature.py")
```

### MCP Tools (Optional Coordination)
- MCP tools coordinate strategy, Claude Code executes work
- Available MCP servers: claude-flow, ruv-swarm, flow-nexus
- Use for complex multi-agent coordination only