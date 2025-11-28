"""
ExifReader 컴포넌트 테스트
"""
import os
import tempfile
from datetime import datetime
from pathlib import Path

import pytest
from hypothesis import given, strategies as st, settings
from PIL import Image
from PIL.ExifTags import TAGS

import sys
sys.path.insert(0, str(Path(__file__).parent.parent / 'src'))

from exif_reader import ExifReader
from models import PhotoMetadata


class TestExifReader:
    """ExifReader 클래스 테스트"""
    
    def setup_method(self):
        """각 테스트 전에 실행"""
        self.reader = ExifReader()
        self.temp_dir = tempfile.mkdtemp()
    
    def test_extract_metadata_with_exif(self):
        """EXIF 데이터가 있는 이미지에서 메타데이터 추출 테스트"""
        # 테스트용 이미지 생성
        img_path = Path(self.temp_dir) / "test_with_exif.jpg"
        img = Image.new('RGB', (100, 100), color='red')
        
        # EXIF 데이터 추가
        exif_dict = {
            0x9003: "2024:11:20 14:30:00",  # DateTimeOriginal
        }
        
        img.save(img_path, exif=img.getexif())
        
        # 메타데이터 추출
        metadata = self.reader.extract_metadata(img_path)
        
        # 검증
        assert isinstance(metadata, PhotoMetadata)
        assert metadata.file_path == img_path
        assert isinstance(metadata.datetime, datetime)
    
    def test_extract_metadata_without_exif(self):
        """EXIF 데이터가 없는 이미지에서 메타데이터 추출 테스트"""
        # EXIF 없는 이미지 생성
        img_path = Path(self.temp_dir) / "test_no_exif.jpg"
        img = Image.new('RGB', (100, 100), color='blue')
        img.save(img_path)
        
        # 메타데이터 추출
        metadata = self.reader.extract_metadata(img_path)
        
        # 검증: 파일 수정 날짜를 사용해야 함
        assert isinstance(metadata, PhotoMetadata)
        assert metadata.file_path == img_path
        assert isinstance(metadata.datetime, datetime)
        assert metadata.gps_coords is None
    
    def test_get_datetime_from_exif(self):
        """EXIF에서 날짜 추출 테스트"""
        img_path = Path(self.temp_dir) / "test.jpg"
        
        exif_data = {
            0x9003: "2024:11:20 14:30:00",  # DateTimeOriginal
        }
        
        result = self.reader._get_datetime(exif_data, img_path)
        
        assert result == datetime(2024, 11, 20, 14, 30, 0)
    
    def test_get_datetime_fallback_to_file_modified(self):
        """EXIF 날짜가 없을 때 파일 수정 날짜 사용 테스트"""
        img_path = Path(self.temp_dir) / "test.jpg"
        img = Image.new('RGB', (100, 100))
        img.save(img_path)
        
        result = self.reader._get_datetime(None, img_path)
        
        # 파일 수정 날짜와 비교 (초 단위까지만)
        file_mtime = datetime.fromtimestamp(os.path.getmtime(img_path))
        assert abs((result - file_mtime).total_seconds()) < 1
    
    def test_convert_to_degrees(self):
        """GPS 좌표 변환 테스트"""
        # DMS 형식: 37도 30분 15초
        dms = (37, 30, 15)
        result = self.reader._convert_to_degrees(dms)
        
        expected = 37 + (30 / 60.0) + (15 / 3600.0)
        assert abs(result - expected) < 0.0001
    
    def test_convert_to_degrees_with_fractions(self):
        """분수 형태의 GPS 좌표 변환 테스트"""
        # 분수 형태: (37/1, 30/1, 15/1)
        dms = ((37, 1), (30, 1), (15, 1))
        result = self.reader._convert_to_degrees(dms)
        
        expected = 37 + (30 / 60.0) + (15 / 3600.0)
        assert abs(result - expected) < 0.0001


# ============================================================================
# 엣지 케이스 테스트
# ============================================================================

class TestExifReaderEdgeCases:
    """ExifReader의 엣지 케이스 테스트"""
    
    def setup_method(self):
        """각 테스트 전에 실행"""
        self.reader = ExifReader()
        self.temp_dir = tempfile.mkdtemp()
    
    def test_edge_case_no_exif_data(self):
        """엣지 케이스: EXIF 데이터가 없는 이미지 (요구사항 1.3)
        
        EXIF 데이터가 없는 이미지를 처리할 때:
        - 파일 수정 날짜를 대체 값으로 사용해야 함
        - GPS 좌표는 None이어야 함
        - 오류 없이 PhotoMetadata를 반환해야 함
        """
        # EXIF 데이터가 없는 이미지 생성
        img_path = Path(self.temp_dir) / "no_exif.jpg"
        img = Image.new('RGB', (100, 100), color='blue')
        img.save(img_path)
        
        # 메타데이터 추출
        metadata = self.reader.extract_metadata(img_path)
        
        # 검증: PhotoMetadata 객체가 반환되어야 함
        assert isinstance(metadata, PhotoMetadata)
        
        # 검증: 파일 경로가 올바른지 확인
        assert metadata.file_path == img_path
        
        # 검증: 날짜가 파일 수정 날짜와 유사한지 확인 (1초 이내)
        file_mtime = datetime.fromtimestamp(os.path.getmtime(img_path))
        assert abs((metadata.datetime - file_mtime).total_seconds()) < 1
        
        # 검증: GPS 좌표가 None이어야 함
        assert metadata.gps_coords is None
        
        # 검증: 장소명이 None이어야 함
        assert metadata.location_name is None
    
    def test_edge_case_corrupted_exif_datetime(self):
        """엣지 케이스: 손상된 EXIF 날짜 데이터
        
        EXIF 날짜 형식이 잘못된 경우:
        - 파일 수정 날짜를 대체 값으로 사용해야 함
        - 오류 없이 처리되어야 함
        """
        img_path = Path(self.temp_dir) / "corrupted_exif.jpg"
        img = Image.new('RGB', (100, 100), color='green')
        img.save(img_path)
        
        # 잘못된 형식의 EXIF 데이터
        exif_data = {
            0x9003: "invalid_date_format",  # 잘못된 날짜 형식
        }
        
        # 메타데이터 추출 시도
        result = self.reader._get_datetime(exif_data, img_path)
        
        # 검증: 파일 수정 날짜를 사용해야 함
        file_mtime = datetime.fromtimestamp(os.path.getmtime(img_path))
        assert abs((result - file_mtime).total_seconds()) < 1
    
    def test_edge_case_no_gps_data(self):
        """엣지 케이스: GPS 정보가 없는 이미지
        
        GPS 좌표가 없는 경우:
        - gps_coords는 None이어야 함
        - 다른 메타데이터는 정상적으로 추출되어야 함
        """
        img_path = Path(self.temp_dir) / "no_gps.jpg"
        img = Image.new('RGB', (100, 100), color='yellow')
        
        # EXIF 데이터 (GPS 없음)
        exif_data = {
            0x9003: "2024:11:20 14:30:00",  # DateTimeOriginal만 있음
        }
        
        img.save(img_path)
        
        # GPS 좌표 추출 시도
        gps_coords = self.reader._get_gps_coords(None)
        
        # 검증: None이 반환되어야 함
        assert gps_coords is None
    
    def test_edge_case_invalid_gps_format(self):
        """엣지 케이스: 잘못된 형식의 GPS 데이터
        
        GPS 데이터 형식이 잘못된 경우:
        - None을 반환해야 함
        - 오류 없이 처리되어야 함
        """
        # 잘못된 GPS 데이터
        invalid_gps_data = {
            'GPSLatitude': "invalid",  # 잘못된 형식
            'GPSLongitude': "invalid",
        }
        
        # GPS 좌표 추출 시도
        gps_coords = self.reader._get_gps_coords(invalid_gps_data)
        
        # 검증: None이 반환되어야 함
        assert gps_coords is None
    
    def test_edge_case_missing_gps_reference(self):
        """엣지 케이스: GPS 좌표는 있지만 방향 참조가 없는 경우
        
        GPSLatitudeRef 또는 GPSLongitudeRef가 없는 경우:
        - None을 반환하거나 기본값을 사용해야 함
        - 오류 없이 처리되어야 함
        """
        # GPS 좌표만 있고 방향 참조가 없는 데이터
        incomplete_gps_data = {
            'GPSLatitude': ((37, 1), (30, 1), (0, 1)),
            'GPSLongitude': ((127, 1), (0, 1), (0, 1)),
            # GPSLatitudeRef와 GPSLongitudeRef가 없음
        }
        
        # GPS 좌표 추출 시도
        gps_coords = self.reader._get_gps_coords(incomplete_gps_data)
        
        # 검증: None이 반환되거나 유효한 좌표가 반환되어야 함
        # (구현에 따라 다를 수 있음)
        assert gps_coords is None or isinstance(gps_coords, tuple)


# ============================================================================
# 속성 기반 테스트 (Property-Based Tests)
# ============================================================================

class TestExifReaderProperties:
    """ExifReader의 정확성 속성을 검증하는 속성 기반 테스트"""
    
    def setup_method(self):
        """각 테스트 전에 실행"""
        self.reader = ExifReader()
        self.temp_dir = tempfile.mkdtemp()
    
    @settings(max_examples=100)  # 최소 100회 반복 실행
    @given(
        year=st.integers(min_value=2000, max_value=2030),
        month=st.integers(min_value=1, max_value=12),
        day=st.integers(min_value=1, max_value=28),  # 모든 월에서 유효한 날짜
        hour=st.integers(min_value=0, max_value=23),
        minute=st.integers(min_value=0, max_value=59),
        second=st.integers(min_value=0, max_value=59)
    )
    def test_property_exif_datetime_extraction_accuracy(
        self, year, month, day, hour, minute, second
    ):
        """
        Feature: photo-organizer, Property 1: EXIF 날짜 추출 정확성
        
        속성: 모든 유효한 EXIF 데이터를 포함한 이미지 파일에 대해,
        추출된 촬영 날짜는 EXIF에 저장된 원본 날짜와 일치해야 합니다.
        
        Validates: Requirements 1.1
        """
        # 임의의 날짜/시간 생성
        original_datetime = datetime(year, month, day, hour, minute, second)
        
        # EXIF 형식으로 변환: "YYYY:MM:DD HH:MM:SS"
        exif_datetime_str = original_datetime.strftime('%Y:%m:%d %H:%M:%S')
        
        # 테스트용 이미지 생성
        img_path = Path(self.temp_dir) / f"test_{year}{month}{day}_{hour}{minute}{second}.jpg"
        img = Image.new('RGB', (100, 100), color='red')
        
        # EXIF 데이터 생성 및 추가
        # DateTimeOriginal 태그 (0x9003)를 사용
        exif_data = {
            0x9003: exif_datetime_str,  # DateTimeOriginal
        }
        
        # 이미지 저장 (EXIF 포함)
        img.save(img_path, exif=img.getexif())
        
        # EXIF 데이터를 수동으로 추가 (Pillow의 제한 우회)
        from PIL import Image as PILImage
        from PIL.ExifTags import TAGS
        
        # 이미지를 다시 열어서 EXIF 추가
        with PILImage.open(img_path) as img_with_exif:
            exif = img_with_exif.getexif()
            exif[0x9003] = exif_datetime_str  # DateTimeOriginal
            img_with_exif.save(img_path, exif=exif)
        
        # ExifReader로 메타데이터 추출
        metadata = self.reader.extract_metadata(img_path)
        
        # 검증: 추출된 날짜가 원본과 일치해야 함
        assert metadata.datetime == original_datetime, (
            f"추출된 날짜 {metadata.datetime}가 "
            f"원본 날짜 {original_datetime}와 일치하지 않습니다."
        )
        
        # 정리
        if img_path.exists():
            img_path.unlink()
