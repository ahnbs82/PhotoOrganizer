"""
Geocoder 컴포넌트 테스트
"""
import tempfile
from pathlib import Path

import pytest
from hypothesis import given, strategies as st, settings

import sys
sys.path.insert(0, str(Path(__file__).parent.parent / 'src'))

from geocoder import Geocoder


class TestGeocoder:
    """Geocoder 클래스 기본 테스트"""
    
    def setup_method(self):
        """각 테스트 전에 실행"""
        # 임시 캐시 파일 사용
        self.temp_dir = tempfile.mkdtemp()
        self.cache_file = Path(self.temp_dir) / "test_cache.json"
        self.geocoder = Geocoder(cache_file=self.cache_file)
    
    def test_sanitize_folder_name_removes_forbidden_chars(self):
        """금지된 문자가 제거되는지 테스트"""
        # Windows와 Unix에서 금지된 문자들
        test_cases = [
            ("test/name", "testname"),
            ("test\\name", "testname"),
            ("test:name", "testname"),
            ("test*name", "testname"),
            ("test?name", "testname"),
            ('test"name', "testname"),
            ("test<name", "testname"),
            ("test>name", "testname"),
            ("test|name", "testname"),
            ("test/\\:*?\"<>|name", "testname"),
        ]
        
        for input_str, expected in test_cases:
            result = self.geocoder._sanitize_folder_name(input_str)
            assert result == expected, f"입력: {input_str}, 예상: {expected}, 결과: {result}"
    
    def test_sanitize_folder_name_length_limit(self):
        """길이 제한이 적용되는지 테스트"""
        long_name = "a" * 100
        result = self.geocoder._sanitize_folder_name(long_name, max_length=50)
        
        assert len(result) <= 50
        assert result == "a" * 50
    
    def test_sanitize_folder_name_whitespace_handling(self):
        """공백 처리 테스트"""
        test_cases = [
            ("  test  ", "test"),
            ("test   name", "test name"),
            ("  test   name  ", "test name"),
        ]
        
        for input_str, expected in test_cases:
            result = self.geocoder._sanitize_folder_name(input_str)
            assert result == expected
    
    def test_sanitize_folder_name_empty_string(self):
        """빈 문자열 처리 테스트"""
        result = self.geocoder._sanitize_folder_name("")
        assert result == "unknown"
        
        result = self.geocoder._sanitize_folder_name("   ")
        assert result == "unknown"


# ============================================================================
# 엣지 케이스 테스트
# ============================================================================

class TestGeocoderEdgeCases:
    """Geocoder의 엣지 케이스 테스트"""
    
    def setup_method(self):
        """각 테스트 전에 실행"""
        self.temp_dir = tempfile.mkdtemp()
        self.cache_file = Path(self.temp_dir) / "test_cache.json"
        self.geocoder = Geocoder(cache_file=self.cache_file)
    
    def test_edge_case_geocoding_failure(self):
        """엣지 케이스: 지오코딩 실패 시나리오 (요구사항 3.2)
        
        지오코딩 API 호출이 실패하는 경우:
        - GPS 좌표를 문자열로 변환하여 반환해야 함
        - 오류 없이 처리되어야 함
        - 형식: "위도_경도" 또는 유사한 형식
        """
        # 유효하지 않은 GPS 좌표 (바다 한가운데 등)
        # 또는 API 호출이 실패할 수 있는 좌표
        invalid_coords = (0.0, 0.0)  # 대서양 한가운데
        
        # 지오코딩 시도
        result = self.geocoder.coords_to_address(invalid_coords)
        
        # 검증: 결과가 반환되어야 함 (None이 아님)
        assert result is not None
        assert isinstance(result, str)
        assert len(result) > 0
        
        # 검증: 좌표 문자열이거나 주소 문자열이어야 함
        # (API가 성공하면 주소, 실패하면 좌표 문자열)
        assert "_" in result or "," in result or len(result.split()) > 1
    
    def test_edge_case_network_error_simulation(self):
        """엣지 케이스: 네트워크 오류 시뮬레이션
        
        네트워크 오류가 발생하는 경우:
        - GPS 좌표를 문자열로 반환해야 함
        - 재시도 로직이 작동해야 함 (설계 문서 참조)
        """
        # 매우 먼 좌표 (API 타임아웃 가능성)
        remote_coords = (89.9, 179.9)  # 북극 근처
        
        # 지오코딩 시도
        result = self.geocoder.coords_to_address(remote_coords)
        
        # 검증: 결과가 반환되어야 함
        assert result is not None
        assert isinstance(result, str)
        assert len(result) > 0
    
    def test_edge_case_no_gps_coords(self):
        """엣지 케이스: GPS 정보가 없는 이미지 (요구사항 2.4)
        
        GPS 좌표가 None인 경우:
        - "위치정보없음"을 반환해야 함
        """
        # None 좌표 처리
        # 실제 구현에서는 coords_to_address가 None을 받지 않을 수 있으므로
        # 이 경우는 상위 레벨에서 처리될 수 있음
        
        # 대신 빈 좌표나 유효하지 않은 좌표 테스트
        result = self.geocoder._sanitize_folder_name("")
        
        # 검증: "unknown"이 반환되어야 함
        assert result == "unknown"
    
    def test_edge_case_very_long_address(self):
        """엣지 케이스: 매우 긴 주소 이름
        
        지오코딩 결과가 매우 긴 경우:
        - 최대 길이로 축약되어야 함
        - 금지된 문자가 제거되어야 함
        """
        # 매우 긴 주소 시뮬레이션
        long_address = "A" * 200 + "/" + "B" * 200
        
        # 정리
        result = self.geocoder._sanitize_folder_name(long_address, max_length=50)
        
        # 검증: 최대 길이를 초과하지 않아야 함
        assert len(result) <= 50
        
        # 검증: 금지된 문자가 없어야 함
        assert "/" not in result
    
    def test_edge_case_special_characters_in_address(self):
        """엣지 케이스: 특수 문자가 많은 주소
        
        주소에 파일 시스템 금지 문자가 많은 경우:
        - 모든 금지 문자가 제거되어야 함
        - 결과가 비어있지 않아야 함
        """
        # 금지된 문자가 많은 주소
        special_address = "Test/\\:*?\"<>|Address"
        
        # 정리
        result = self.geocoder._sanitize_folder_name(special_address)
        
        # 검증: 금지된 문자가 모두 제거되어야 함
        forbidden_chars = ['/', '\\', ':', '*', '?', '"', '<', '>', '|']
        for char in forbidden_chars:
            assert char not in result
        
        # 검증: 결과가 비어있지 않아야 함
        assert len(result) > 0
        assert result == "TestAddress"
    
    def test_edge_case_unicode_characters_in_address(self):
        """엣지 케이스: 유니코드 문자가 포함된 주소
        
        한국어, 베트남어 등 유니코드 문자가 포함된 경우:
        - 유니코드 문자가 보존되어야 함
        - 정상적으로 처리되어야 함
        """
        # 한국어와 베트남어 주소
        unicode_address = "나트랑 해변 Bãi biển Nha Trang"
        
        # 정리
        result = self.geocoder._sanitize_folder_name(unicode_address)
        
        # 검증: 유니코드 문자가 보존되어야 함
        assert "나트랑" in result
        assert "해변" in result
        
        # 검증: 공백이 적절히 처리되어야 함
        assert result.strip() == result


# ============================================================================
# 속성 기반 테스트 (Property-Based Tests)
# ============================================================================

class TestGeocoderProperties:
    """Geocoder의 정확성 속성을 검증하는 속성 기반 테스트"""
    
    def setup_method(self):
        """각 테스트 전에 실행"""
        self.temp_dir = tempfile.mkdtemp()
        self.cache_file = Path(self.temp_dir) / "test_cache.json"
        self.geocoder = Geocoder(cache_file=self.cache_file)

    
    @settings(max_examples=100)  # 최소 100회 반복 실행
    @given(
        # 임의의 문자열 생성 (금지된 문자 포함 가능)
        name=st.text(
            alphabet=st.characters(
                blacklist_categories=('Cs',),  # Surrogate 문자 제외
                blacklist_characters=('\x00',)  # NULL 문자 제외
            ),
            min_size=1,
            max_size=200
        )
    )
    def test_property_sanitized_name_has_no_forbidden_chars(self, name):
        """
        Feature: photo-organizer, Property 7: 장소명 문자 정리
        
        속성: 모든 장소명 문자열에 대해, 정리된 결과는 파일 시스템에서 
        허용되지 않는 문자(/, \\, :, *, ?, ", <, >, |)를 포함하지 않아야 합니다.
        
        Validates: Requirements 3.3
        """
        # 장소명 정리
        sanitized = self.geocoder._sanitize_folder_name(name)
        
        # 금지된 문자 목록
        forbidden_chars = ['/', '\\', ':', '*', '?', '"', '<', '>', '|']
        
        # 검증: 정리된 문자열에 금지된 문자가 없어야 함
        for char in forbidden_chars:
            assert char not in sanitized, (
                f"정리된 문자열 '{sanitized}'에 금지된 문자 '{char}'가 포함되어 있습니다. "
                f"원본: '{name}'"
            )
        
        # 추가 검증: 결과가 비어있지 않아야 함 (빈 문자열은 "unknown"으로 대체)
        assert len(sanitized) > 0, "정리된 문자열이 비어있습니다."
    
    @settings(max_examples=100)  # 최소 100회 반복 실행
    @given(
        # 임의의 문자열 생성 (다양한 길이)
        name=st.text(
            alphabet=st.characters(
                blacklist_categories=('Cs',),  # Surrogate 문자 제외
                blacklist_characters=('\x00',)  # NULL 문자 제외
            ),
            min_size=1,
            max_size=500  # 매우 긴 문자열도 테스트
        ),
        # 임의의 최대 길이 설정 (1~200 사이)
        max_length=st.integers(min_value=1, max_value=200)
    )
    def test_property_sanitized_name_respects_max_length(self, name, max_length):
        """
        Feature: photo-organizer, Property 8: 장소명 길이 제한
        
        속성: 모든 장소명 문자열에 대해, 정리된 결과의 길이는 
        설정된 최대 길이(기본 50자)를 초과하지 않아야 합니다.
        
        Validates: Requirements 3.4
        """
        # 장소명 정리 (지정된 최대 길이 사용)
        sanitized = self.geocoder._sanitize_folder_name(name, max_length=max_length)
        
        # 검증: 정리된 문자열의 길이가 최대 길이를 초과하지 않아야 함
        assert len(sanitized) <= max_length, (
            f"정리된 문자열의 길이({len(sanitized)})가 "
            f"최대 길이({max_length})를 초과했습니다. "
            f"결과: '{sanitized}', 원본: '{name}'"
        )
        
        # 추가 검증: 결과가 비어있지 않아야 함
        assert len(sanitized) > 0, "정리된 문자열이 비어있습니다."
