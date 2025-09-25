#!/usr/bin/env python3
"""
테스트 실행 스크립트

다양한 테스트 시나리오를 쉽게 실행할 수 있는 통합 스크립트입니다.
"""
import os
import sys
import argparse
import subprocess
import time
from datetime import datetime

# 프로젝트 루트 경로 설정
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
sys.path.insert(0, os.path.join(PROJECT_ROOT, 'backend', 'src'))

class TestRunner:
    """테스트 실행 관리자"""

    def __init__(self):
        self.project_root = PROJECT_ROOT
        self.test_dir = os.path.join(self.project_root, 'tests')

    def run_unit_tests(self, coverage=True, verbose=True):
        """단위 테스트 실행"""
        print("🔬 단위 테스트 실행 중...")

        cmd = ['pytest', '-m', 'unit']

        if coverage:
            cmd.extend(['--cov=backend/src', '--cov-report=term-missing'])
        if verbose:
            cmd.append('-v')

        cmd.append('tests/unit/')

        return self._run_command(cmd)

    def run_integration_tests(self, verbose=True):
        """통합 테스트 실행"""
        print("🔗 통합 테스트 실행 중...")

        cmd = ['pytest', '-m', 'integration']

        if verbose:
            cmd.append('-v')

        cmd.append('tests/integration/')

        return self._run_command(cmd)

    def run_performance_tests(self, verbose=True):
        """성능 테스트 실행"""
        print("⚡ 성능 테스트 실행 중...")

        cmd = ['pytest', '-m', 'performance', '--tb=short']

        if verbose:
            cmd.append('-v')

        cmd.append('tests/performance/')

        return self._run_command(cmd)

    def run_all_tests(self, coverage=True, verbose=True, skip_slow=False):
        """모든 테스트 실행"""
        print("🚀 전체 테스트 실행 중...")

        cmd = ['pytest']

        if coverage:
            cmd.extend([
                '--cov=backend/src',
                '--cov-report=html:tests/coverage_html',
                '--cov-report=xml:tests/coverage.xml',
                '--cov-report=term-missing'
            ])

        if verbose:
            cmd.append('-v')

        if skip_slow:
            cmd.extend(['-m', 'not slow'])

        cmd.append('tests/')

        return self._run_command(cmd)

    def run_specific_test(self, test_file, test_function=None, verbose=True):
        """특정 테스트 실행"""
        print(f"🎯 특정 테스트 실행: {test_file}")

        cmd = ['pytest']

        if verbose:
            cmd.append('-v')

        test_path = test_file
        if test_function:
            test_path += f"::{test_function}"

        cmd.append(test_path)

        return self._run_command(cmd)

    def run_api_tests(self):
        """API 관련 테스트만 실행"""
        print("🌐 API 테스트 실행 중...")

        cmd = ['pytest', '-v', '-k', 'api or upbit']
        return self._run_command(cmd)

    def run_websocket_tests(self):
        """WebSocket 관련 테스트만 실행"""
        print("🔌 WebSocket 테스트 실행 중...")

        cmd = ['pytest', '-v', '-m', 'websocket']
        return self._run_command(cmd)

    def run_stress_tests(self):
        """스트레스 테스트 실행"""
        print("💪 스트레스 테스트 실행 중...")

        cmd = ['pytest', '-v', '-k', 'stress or load', '--tb=short']
        return self._run_command(cmd)

    def generate_test_report(self):
        """테스트 리포트 생성"""
        print("📊 테스트 리포트 생성 중...")

        cmd = [
            'pytest',
            '--html=tests/report.html',
            '--self-contained-html',
            '--cov=backend/src',
            '--cov-report=html:tests/coverage_html',
            '--junitxml=tests/junit.xml',
            'tests/'
        ]

        result = self._run_command(cmd)

        if result:
            print("✅ 테스트 리포트가 생성되었습니다:")
            print("  📄 HTML 리포트: tests/report.html")
            print("  📊 커버리지 리포트: tests/coverage_html/index.html")
            print("  📋 JUnit XML: tests/junit.xml")

        return result

    def check_test_environment(self):
        """테스트 환경 확인"""
        print("🔍 테스트 환경 확인 중...")

        checks = [
            ("Python", self._check_python),
            ("pytest", self._check_pytest),
            ("의존성 라이브러리", self._check_dependencies),
            ("프로젝트 구조", self._check_project_structure)
        ]

        all_passed = True
        for check_name, check_func in checks:
            try:
                result = check_func()
                status = "✅" if result else "❌"
                print(f"  {status} {check_name}")
                if not result:
                    all_passed = False
            except Exception as e:
                print(f"  ❌ {check_name}: {e}")
                all_passed = False

        return all_passed

    def _run_command(self, cmd):
        """명령어 실행"""
        try:
            start_time = time.time()
            result = subprocess.run(cmd, cwd=self.project_root, check=True)
            elapsed = time.time() - start_time

            print(f"✅ 테스트 완료 (소요시간: {elapsed:.2f}초)")
            return True

        except subprocess.CalledProcessError as e:
            print(f"❌ 테스트 실패 (종료 코드: {e.returncode})")
            return False
        except FileNotFoundError:
            print("❌ pytest를 찾을 수 없습니다. 'pip install pytest'로 설치해주세요.")
            return False

    def _check_python(self):
        """Python 버전 확인"""
        version = sys.version_info
        if version.major >= 3 and version.minor >= 8:
            print(f"    Python {version.major}.{version.minor}.{version.micro}")
            return True
        return False

    def _check_pytest(self):
        """pytest 설치 확인"""
        try:
            result = subprocess.run(['pytest', '--version'],
                                  capture_output=True, text=True, check=True)
            print(f"    {result.stdout.strip()}")
            return True
        except (subprocess.CalledProcessError, FileNotFoundError):
            return False

    def _check_dependencies(self):
        """테스트 의존성 확인"""
        required_packages = ['pytest', 'pytest-asyncio', 'pytest-mock']
        missing_packages = []

        for package in required_packages:
            try:
                __import__(package.replace('-', '_'))
            except ImportError:
                missing_packages.append(package)

        if missing_packages:
            print(f"    누락된 패키지: {', '.join(missing_packages)}")
            return False

        print(f"    필수 패키지 모두 설치됨")
        return True

    def _check_project_structure(self):
        """프로젝트 구조 확인"""
        required_dirs = [
            'tests/unit',
            'tests/integration',
            'tests/performance',
            'tests/mock',
            'tests/fixtures'
        ]

        missing_dirs = []
        for directory in required_dirs:
            if not os.path.exists(os.path.join(self.project_root, directory)):
                missing_dirs.append(directory)

        if missing_dirs:
            print(f"    누락된 디렉터리: {', '.join(missing_dirs)}")
            return False

        print(f"    테스트 디렉터리 구조 정상")
        return True


def main():
    """메인 실행 함수"""
    parser = argparse.ArgumentParser(description='업비트 자동투자봇 테스트 실행기')

    parser.add_argument('--type', choices=['unit', 'integration', 'performance', 'all'],
                       default='all', help='실행할 테스트 유형')
    parser.add_argument('--coverage', action='store_true', default=True,
                       help='코드 커버리지 측정')
    parser.add_argument('--no-coverage', dest='coverage', action='store_false',
                       help='코드 커버리지 측정 비활성화')
    parser.add_argument('--verbose', '-v', action='store_true', default=True,
                       help='상세 출력')
    parser.add_argument('--quiet', '-q', dest='verbose', action='store_false',
                       help='간단 출력')
    parser.add_argument('--skip-slow', action='store_true',
                       help='느린 테스트 건너뛰기')
    parser.add_argument('--file', help='특정 테스트 파일 실행')
    parser.add_argument('--function', help='특정 테스트 함수 실행')
    parser.add_argument('--check-env', action='store_true',
                       help='테스트 환경만 확인')
    parser.add_argument('--report', action='store_true',
                       help='테스트 리포트 생성')
    parser.add_argument('--api', action='store_true',
                       help='API 테스트만 실행')
    parser.add_argument('--websocket', action='store_true',
                       help='WebSocket 테스트만 실행')
    parser.add_argument('--stress', action='store_true',
                       help='스트레스 테스트 실행')

    args = parser.parse_args()

    print(f"🤖 업비트 자동투자봇 테스트 시스템")
    print(f"⏰ 시작 시간: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 50)

    runner = TestRunner()

    # 환경 확인만 실행
    if args.check_env:
        success = runner.check_test_environment()
        sys.exit(0 if success else 1)

    # 환경 확인 먼저 수행
    if not runner.check_test_environment():
        print("\n❌ 테스트 환경에 문제가 있습니다. 먼저 해결해주세요.")
        sys.exit(1)

    success = True

    # 특정 기능별 테스트
    if args.api:
        success = runner.run_api_tests()
    elif args.websocket:
        success = runner.run_websocket_tests()
    elif args.stress:
        success = runner.run_stress_tests()
    elif args.file:
        success = runner.run_specific_test(args.file, args.function, args.verbose)
    elif args.report:
        success = runner.generate_test_report()
    else:
        # 일반 테스트 타입
        if args.type == 'unit':
            success = runner.run_unit_tests(args.coverage, args.verbose)
        elif args.type == 'integration':
            success = runner.run_integration_tests(args.verbose)
        elif args.type == 'performance':
            success = runner.run_performance_tests(args.verbose)
        elif args.type == 'all':
            success = runner.run_all_tests(args.coverage, args.verbose, args.skip_slow)

    print("\n" + "=" * 50)
    if success:
        print("🎉 모든 테스트가 성공적으로 완료되었습니다!")
        print(f"⏰ 종료 시간: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    else:
        print("💥 일부 테스트가 실패했습니다.")
        print("📋 상세한 오류 내용을 확인하고 수정해주세요.")

    sys.exit(0 if success else 1)


if __name__ == '__main__':
    main()