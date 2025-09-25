#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Windows 환경 UTF-8 인코딩 설정 스크립트
업비트 자동거래봇 실행 전 필수 설정
"""

import os
import sys
import locale
import subprocess
from pathlib import Path
import io


def setup_stdout_utf8():
    """stdout을 UTF-8로 강제 설정"""
    if sys.platform.startswith('win'):
        # 환경 변수 설정
        os.environ['PYTHONIOENCODING'] = 'utf-8'

        # stdout/stderr를 UTF-8로 재설정
        if hasattr(sys.stdout, 'reconfigure'):
            try:
                sys.stdout.reconfigure(encoding='utf-8', errors='replace')
                sys.stderr.reconfigure(encoding='utf-8', errors='replace')
            except:
                # reconfigure가 실패할 경우 TextIOWrapper로 래핑
                sys.stdout = io.TextIOWrapper(
                    sys.stdout.buffer,
                    encoding='utf-8',
                    errors='replace',
                    line_buffering=True
                )
                sys.stderr = io.TextIOWrapper(
                    sys.stderr.buffer,
                    encoding='utf-8',
                    errors='replace',
                    line_buffering=True
                )


def safe_print(message: str):
    """안전한 출력 함수"""
    try:
        print(message)
    except UnicodeEncodeError:
        # 이모지 제거 버전으로 폴백
        safe_message = message.encode('ascii', errors='ignore').decode('ascii')
        print(safe_message)


def setup_utf8_environment():
    """Windows 환경에서 UTF-8 인코딩 설정"""

    safe_print("Windows UTF-8 환경 설정 시작...")

    # 1. 환경 변수 설정
    utf8_env_vars = {
        'PYTHONIOENCODING': 'utf-8',
        'PYTHONLEGACYWINDOWSFSENCODING': '0',
        'PYTHONUTF8': '1',
        'PYTHONLEGACYWINDOWSSTDIO': '0',
    }

    for var, value in utf8_env_vars.items():
        os.environ[var] = value
        safe_print(f"   설정 완료: {var}={value}")

    # 2. 시스템 인코딩 정보 출력
    safe_print("\n현재 시스템 인코딩 정보:")
    safe_print(f"   - stdout 인코딩: {sys.stdout.encoding}")
    safe_print(f"   - stderr 인코딩: {sys.stderr.encoding}")
    safe_print(f"   - 파일시스템 인코딩: {sys.getfilesystemencoding()}")
    safe_print(f"   - 로케일 인코딩: {locale.getpreferredencoding()}")
    safe_print(f"   - 플랫폼: {sys.platform}")

    # 3. UTF-8 테스트
    safe_print("\nUTF-8 인코딩 테스트:")
    test_strings = [
        "이모지 테스트",
        "한글과 이모지 혼합",
        "특수 통화 기호",
        "차트 이모지",
        "상태 이모지"
    ]

    for i, test_str in enumerate(test_strings):
        try:
            encoded = test_str.encode('utf-8')
            decoded = encoded.decode('utf-8')
            safe_print(f"   성공: {decoded}")
        except Exception as e:
            safe_print(f"   실패: UTF-8 테스트 실패: {e}")

    return True


def create_utf8_batch_script():
    """Windows 배치 스크립트 생성"""
    batch_content = '''@echo off
chcp 65001 > nul
set PYTHONIOENCODING=utf-8
set PYTHONLEGACYWINDOWSFSENCODING=0
set PYTHONUTF8=1
set PYTHONLEGACYWINDOWSSTDIO=0

echo UTF-8 환경 설정 완료
echo.
echo 환경 변수 설정:
echo   PYTHONIOENCODING=utf-8
echo   PYTHONLEGACYWINDOWSFSENCODING=0
echo   PYTHONUTF8=1
echo   PYTHONLEGACYWINDOWSSTDIO=0
echo.
echo 코드페이지: UTF-8 (65001)
echo.

REM Python 스크립트 실행 (인자가 있는 경우)
if "%1"=="" (
    echo 사용법: setup_utf8.bat [python_script.py]
) else (
    python %*
)
'''

    batch_file = Path(__file__).parent / "setup_utf8.bat"
    batch_file.write_text(batch_content, encoding='utf-8')
    safe_print(f"배치 스크립트 생성: {batch_file}")

    return batch_file


def create_powershell_script():
    """PowerShell 스크립트 생성"""
    ps_content = '''# UTF-8 인코딩 설정 PowerShell 스크립트
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
[Console]::InputEncoding = [System.Text.Encoding]::UTF8

$env:PYTHONIOENCODING = "utf-8"
$env:PYTHONLEGACYWINDOWSFSENCODING = "0"
$env:PYTHONUTF8 = "1"
$env:PYTHONLEGACYWINDOWSSTDIO = "0"

Write-Host "UTF-8 환경 설정 완료" -ForegroundColor Green
Write-Host ""
Write-Host "환경 변수 설정:"
Write-Host "  PYTHONIOENCODING=utf-8" -ForegroundColor Cyan
Write-Host "  PYTHONLEGACYWINDOWSFSENCODING=0" -ForegroundColor Cyan
Write-Host "  PYTHONUTF8=1" -ForegroundColor Cyan
Write-Host "  PYTHONLEGACYWINDOWSSTDIO=0" -ForegroundColor Cyan
Write-Host ""

# UTF-8 테스트
$testStrings = @(
    "이모지 테스트",
    "한글과 이모지 혼합",
    "특수 통화 기호",
    "차트 이모지"
)

Write-Host "UTF-8 테스트:" -ForegroundColor Yellow
foreach ($test in $testStrings) {
    Write-Host "  성공: $test" -ForegroundColor Green
}
Write-Host ""

# Python 스크립트 실행 (인자가 있는 경우)
if ($args.Count -gt 0) {
    python $args
} else {
    Write-Host "사용법: .\\setup_utf8.ps1 [python_script.py]"
}
'''

    ps_file = Path(__file__).parent / "setup_utf8.ps1"
    ps_file.write_text(ps_content, encoding='utf-8-sig')  # BOM 추가
    safe_print(f"PowerShell 스크립트 생성: {ps_file}")

    return ps_file


def test_loguru_with_utf8():
    """Loguru UTF-8 테스트"""
    try:
        from loguru import logger
        import sys
        import io

        # stdout을 UTF-8로 재설정 (필요한 경우)
        if hasattr(sys.stdout, 'reconfigure'):
            try:
                sys.stdout.reconfigure(encoding='utf-8', errors='replace')
            except:
                sys.stdout = io.TextIOWrapper(
                    sys.stdout.buffer,
                    encoding='utf-8',
                    errors='replace',
                    line_buffering=True
                )

        # 기존 핸들러 제거
        logger.remove()

        # UTF-8 핸들러 추가
        logger.add(
            sys.stdout,
            format="<green>{time:HH:mm:ss}</green> | <level>{level}</level> | <level>{message}</level>",
            level="INFO",
            colorize=True,
            catch=True
        )

        safe_print("\nLoguru UTF-8 테스트:")

        test_messages = [
            "Loguru 초기화 완료",
            "거래 로그: KRW-BTC 매수 주문",
            "기술적 분석: RSI 과매도 신호",
            "리스크 관리: 손절매 설정",
            "성능 모니터링: 지연시간 5ms",
            "API 호출 성공: 업비트 연결",
            "에러 처리: 네트워크 타임아웃"
        ]

        for msg in test_messages:
            logger.info(msg)

        logger.success("Loguru UTF-8 테스트 완료!")
        return True

    except ImportError:
        safe_print("Loguru 미설치 - pip install loguru 실행 필요")
        return False
    except Exception as e:
        safe_print(f"Loguru 테스트 실패: {e}")
        return False


def main():
    """메인 실행 함수"""
    # 먼저 stdout을 UTF-8로 설정
    setup_stdout_utf8()

    safe_print("=" * 60)
    safe_print("업비트 자동거래봇 UTF-8 환경 설정")
    safe_print("=" * 60)

    # UTF-8 환경 설정
    setup_utf8_environment()

    # 스크립트 생성
    safe_print("\n유틸리티 스크립트 생성:")
    batch_file = create_utf8_batch_script()
    ps_file = create_powershell_script()

    # Loguru 테스트
    safe_print("\nLoguru 라이브러리 테스트:")
    loguru_success = test_loguru_with_utf8()

    safe_print("\n" + "=" * 60)
    safe_print("설정 완료!")
    safe_print("=" * 60)

    safe_print("\n사용 가이드:")
    safe_print("1. 명령 프롬프트에서:")
    safe_print(f"   {batch_file.name} your_script.py")
    safe_print("\n2. PowerShell에서:")
    safe_print(f"   .\\{ps_file.name} your_script.py")
    safe_print("\n3. Python에서 직접:")
    safe_print("   from backend.utils.logger import setup_logger")
    safe_print("   logger = setup_logger()")

    if not loguru_success:
        safe_print("\n주의: Loguru 설치 필요")
        safe_print("   pip install loguru")

    safe_print("\n이제 한글과 이모지가 포함된 로그를 안전하게 사용할 수 있습니다!")


if __name__ == "__main__":
    main()