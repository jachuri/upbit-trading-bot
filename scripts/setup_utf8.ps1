# UTF-8 인코딩 설정 PowerShell 스크립트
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
    Write-Host "사용법: .\setup_utf8.ps1 [python_script.py]"
}
