#!/usr/bin/env python3
"""
테스트 시스템 검증 스크립트

생성된 테스트 시스템이 올바르게 구성되었는지 검증합니다.
"""
import os
import sys
import importlib.util
from datetime import datetime

class TestSystemValidator:
    """테스트 시스템 검증기"""

    def __init__(self):
        self.project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
        self.test_root = os.path.join(self.project_root, 'tests')
        self.validation_results = []

    def validate_all(self):
        """전체 검증 실행"""
        print("🔍 업비트 자동투자봇 테스트 시스템 검증")
        print("=" * 60)
        print(f"📁 테스트 디렉토리: {self.test_root}")
        print(f"⏰ 검증 시작: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print()

        # 각 검증 단계 실행
        validations = [
            ("디렉토리 구조", self._validate_directory_structure),
            ("테스트 파일 존재", self._validate_test_files),
            ("설정 파일", self._validate_config_files),
            ("모의 데이터 시스템", self._validate_mock_system),
            ("픽스처 시스템", self._validate_fixtures),
            ("테스트 실행 스크립트", self._validate_scripts),
            ("Python 문법", self._validate_python_syntax)
        ]

        all_passed = True
        for validation_name, validation_func in validations:
            try:
                result = validation_func()
                status = "✅" if result else "❌"
                print(f"{status} {validation_name}")

                if not result:
                    all_passed = False

            except Exception as e:
                print(f"❌ {validation_name}: 검증 중 오류 - {str(e)}")
                all_passed = False

        print("\n" + "=" * 60)
        if all_passed:
            print("🎉 테스트 시스템이 성공적으로 구축되었습니다!")
            self._print_usage_guide()
        else:
            print("💥 일부 검증에 실패했습니다. 위 오류를 확인하고 수정해주세요.")

        return all_passed

    def _validate_directory_structure(self):
        """디렉토리 구조 검증"""
        required_dirs = [
            'unit',
            'integration',
            'performance',
            'mock',
            'fixtures'
        ]

        for directory in required_dirs:
            dir_path = os.path.join(self.test_root, directory)
            if not os.path.exists(dir_path):
                print(f"    ❌ 누락된 디렉토리: {directory}")
                return False

        return True

    def _validate_test_files(self):
        """테스트 파일 존재 검증"""
        required_test_files = [
            'unit/test_upbit_api.py',
            'unit/test_technical_analysis.py',
            'unit/test_capital_management.py',
            'unit/test_websocket_client.py',
            'integration/test_trading_engine.py',
            'performance/test_latency.py',
            'performance/test_load.py'
        ]

        missing_files = []
        for test_file in required_test_files:
            file_path = os.path.join(self.test_root, test_file)
            if not os.path.exists(file_path):
                missing_files.append(test_file)

        if missing_files:
            print(f"    ❌ 누락된 테스트 파일: {', '.join(missing_files)}")
            return False

        return True

    def _validate_config_files(self):
        """설정 파일 검증"""
        config_files = [
            'conftest.py',
            'pytest.ini',
            'requirements.txt'
        ]

        for config_file in config_files:
            file_path = os.path.join(self.test_root, config_file)
            if not os.path.exists(file_path):
                print(f"    ❌ 누락된 설정 파일: {config_file}")
                return False

            # 파일 내용 기본 검증
            if not os.path.getsize(file_path) > 0:
                print(f"    ❌ 빈 설정 파일: {config_file}")
                return False

        return True

    def _validate_mock_system(self):
        """모의 데이터 시스템 검증"""
        mock_file = os.path.join(self.test_root, 'mock', 'upbit_mock_data.py')

        if not os.path.exists(mock_file):
            print("    ❌ 모의 데이터 파일 누락")
            return False

        try:
            # 모의 데이터 생성기 클래스 존재 확인
            with open(mock_file, 'r', encoding='utf-8') as f:
                content = f.read()

            required_components = [
                'UpbitMockDataGenerator',
                'generate_account_balance',
                'generate_ticker_data',
                'generate_websocket_ticker'
            ]

            for component in required_components:
                if component not in content:
                    print(f"    ❌ 모의 데이터 구성요소 누락: {component}")
                    return False

        except Exception as e:
            print(f"    ❌ 모의 데이터 파일 읽기 오류: {e}")
            return False

        return True

    def _validate_fixtures(self):
        """픽스처 시스템 검증"""
        fixture_file = os.path.join(self.test_root, 'fixtures', 'sample_data.py')

        if not os.path.exists(fixture_file):
            print("    ❌ 픽스처 파일 누락")
            return False

        try:
            with open(fixture_file, 'r', encoding='utf-8') as f:
                content = f.read()

            required_data = [
                'TEST_COINS',
                'BASE_PRICES',
                'CAPITAL_SCENARIOS',
                'STRATEGY_CONFIGS',
                'SAMPLE_TECHNICAL_INDICATORS'
            ]

            for data in required_data:
                if data not in content:
                    print(f"    ❌ 픽스처 데이터 누락: {data}")
                    return False

        except Exception as e:
            print(f"    ❌ 픽스처 파일 읽기 오류: {e}")
            return False

        return True

    def _validate_scripts(self):
        """테스트 실행 스크립트 검증"""
        scripts = [
            'run_tests.py',
            'test_scenarios.py'
        ]

        for script in scripts:
            script_path = os.path.join(self.test_root, script)

            if not os.path.exists(script_path):
                print(f"    ❌ 누락된 스크립트: {script}")
                return False

            # 실행 가능한 스크립트인지 확인
            try:
                with open(script_path, 'r', encoding='utf-8') as f:
                    first_line = f.readline().strip()

                if not first_line.startswith('#!'):
                    print(f"    ❌ 실행 가능한 스크립트가 아님: {script}")
                    return False

            except Exception as e:
                print(f"    ❌ 스크립트 읽기 오류 {script}: {e}")
                return False

        return True

    def _validate_python_syntax(self):
        """Python 문법 검증"""
        python_files = []

        # 모든 .py 파일 찾기
        for root, dirs, files in os.walk(self.test_root):
            for file in files:
                if file.endswith('.py') and not file.startswith('__'):
                    python_files.append(os.path.join(root, file))

        syntax_errors = []

        for py_file in python_files:
            try:
                with open(py_file, 'r', encoding='utf-8') as f:
                    source_code = f.read()

                # Python 문법 검사
                compile(source_code, py_file, 'exec')

            except SyntaxError as e:
                syntax_errors.append(f"{os.path.basename(py_file)}: {e}")
            except Exception as e:
                syntax_errors.append(f"{os.path.basename(py_file)}: {e}")

        if syntax_errors:
            print(f"    ❌ 문법 오류가 있는 파일들:")
            for error in syntax_errors[:3]:  # 최대 3개만 표시
                print(f"      - {error}")
            if len(syntax_errors) > 3:
                print(f"      ... 및 {len(syntax_errors) - 3}개 더")
            return False

        print(f"    ✅ {len(python_files)}개 Python 파일 문법 검증 완료")
        return True

    def _print_usage_guide(self):
        """사용법 가이드 출력"""
        print("\n📚 테스트 시스템 사용법:")
        print("\n1️⃣ 기본 테스트 실행:")
        print("   python tests/run_tests.py")

        print("\n2️⃣ 특정 유형 테스트:")
        print("   python tests/run_tests.py --type unit          # 단위 테스트")
        print("   python tests/run_tests.py --type integration   # 통합 테스트")
        print("   python tests/run_tests.py --type performance   # 성능 테스트")

        print("\n3️⃣ 실전 시나리오 테스트:")
        print("   python tests/test_scenarios.py")

        print("\n4️⃣ 테스트 리포트 생성:")
        print("   python tests/run_tests.py --report")

        print("\n5️⃣ pytest 직접 사용:")
        print("   pytest tests/ -v")
        print("   pytest tests/unit/ --cov=backend/src")

        print("\n📊 주요 테스트 범위:")
        print("   • API 연동 및 인증 시스템")
        print("   • 기술적 분석 지표 정확성")
        print("   • 자금 관리 및 리스크 제어")
        print("   • WebSocket 실시간 데이터 처리")
        print("   • 거래 엔진 통합 동작")
        print("   • 성능 및 확장성 검증")
        print("   • 5만원~5억원 자금 규모 대응")

    def count_test_files(self):
        """테스트 파일 통계"""
        stats = {
            'total_files': 0,
            'unit_tests': 0,
            'integration_tests': 0,
            'performance_tests': 0,
            'total_lines': 0
        }

        for root, dirs, files in os.walk(self.test_root):
            for file in files:
                if file.endswith('.py') and file.startswith('test_'):
                    stats['total_files'] += 1

                    file_path = os.path.join(root, file)

                    # 카테고리별 분류
                    if 'unit' in root:
                        stats['unit_tests'] += 1
                    elif 'integration' in root:
                        stats['integration_tests'] += 1
                    elif 'performance' in root:
                        stats['performance_tests'] += 1

                    # 라인 수 계산
                    try:
                        with open(file_path, 'r', encoding='utf-8') as f:
                            stats['total_lines'] += len(f.readlines())
                    except:
                        pass

        return stats


def main():
    """메인 실행 함수"""
    validator = TestSystemValidator()

    # 전체 검증 실행
    success = validator.validate_all()

    # 통계 정보 출력
    if success:
        print("\n📈 테스트 시스템 통계:")
        stats = validator.count_test_files()
        print(f"   📄 총 테스트 파일: {stats['total_files']}개")
        print(f"   🔬 단위 테스트: {stats['unit_tests']}개")
        print(f"   🔗 통합 테스트: {stats['integration_tests']}개")
        print(f"   ⚡ 성능 테스트: {stats['performance_tests']}개")
        print(f"   📏 총 코드 라인: {stats['total_lines']:,}줄")

    return success


if __name__ == '__main__':
    success = main()
    sys.exit(0 if success else 1)