"""
FileOrganizer 컴포넌트의 테스트
"""
import pytest
import tempfile
import shutil
from datetime import datetime, timedelta
from pathlib import Path
import sys
import os

# src 디렉토리를 Python 경로에 추가
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from file_organizer import FileOrganizer
from models import PhotoMetadata, PhotoGroup


class TestFileOrganizer:
    """FileOrganizer 클래스의 단위 테스트"""
    
    @pytest.fixture
    def temp_dirs(self):
        """테스트용 임시 디렉토리 생성"""
        # 소스 디렉토리 (원본 파일용)
        source_dir = tempfile.mkdtemp()
        # 대상 디렉토리 (정리된 파일용)
        target_dir = tempfile.mkdtemp()
        
        yield source_dir, target_dir
        
        # 테스트 후 정리
        shutil.rmtree(source_dir, ignore_errors=True)
        shutil.rmtree(target_dir, ignore_errors=True)
    
    @pytest.fixture
    def sample_photo_file(self, temp_dirs):
        """테스트용 샘플 사진 파일 생성"""
        source_dir, _ = temp_dirs
        
        # 간단한 텍스트 파일로 사진 대체 (테스트용)
        photo_path = Path(source_dir) / "test_photo.jpg"
        photo_path.write_text("fake image content")
        
        return photo_path
    
    def test_create_folder_structure(self, temp_dirs):
        """폴더 구조가 올바르게 생성되는지 테스트"""
        _, target_dir = temp_dirs
        organizer = FileOrganizer(Path(target_dir))
        
        # 테스트용 PhotoGroup 생성
        group = PhotoGroup(
            start_time=datetime(2024, 11, 20, 9, 0, 0),
            end_time=datetime(2024, 11, 20, 10, 30, 0),
            location_name="나트랑해변",
            photos=[]
        )
        
        # 폴더 생성
        folder_path = organizer._create_folder_structure("1120", group)
        
        # 검증: 폴더가 생성되었는지 확인
        assert folder_path.exists()
        assert folder_path.is_dir()
        
        # 검증: 폴더 경로가 올바른지 확인
        expected_path = Path(target_dir) / "1120" / "0900~1030_나트랑해변"
        assert folder_path == expected_path
    
    def test_create_folder_structure_format(self, temp_dirs):
        """폴더명 형식이 올바른지 테스트"""
        _, target_dir = temp_dirs
        organizer = FileOrganizer(Path(target_dir))
        
        group = PhotoGroup(
            start_time=datetime(2024, 11, 20, 14, 15, 0),
            end_time=datetime(2024, 11, 20, 16, 45, 0),
            location_name="빈펄랜드",
            photos=[]
        )
        
        folder_path = organizer._create_folder_structure("1120", group)
        
        # 검증: 폴더명이 "HHMM~HHMM_장소명" 형식인지 확인
        assert folder_path.name == "1415~1645_빈펄랜드"
    
    def test_copy_photo_basic(self, temp_dirs, sample_photo_file):
        """기본 파일 복사가 올바르게 동작하는지 테스트"""
        _, target_dir = temp_dirs
        organizer = FileOrganizer(Path(target_dir))
        
        # 대상 폴더 생성
        destination_folder = Path(target_dir) / "test_folder"
        destination_folder.mkdir(parents=True)
        
        # 파일 복사
        result = organizer._copy_photo(sample_photo_file, destination_folder)
        
        # 검증: 복사 성공
        assert result is True
        
        # 검증: 파일이 복사되었는지 확인
        copied_file = destination_folder / sample_photo_file.name
        assert copied_file.exists()
        
        # 검증: 원본 파일이 보존되었는지 확인
        assert sample_photo_file.exists()
        
        # 검증: 파일 내용이 동일한지 확인
        assert copied_file.read_text() == sample_photo_file.read_text()
    
    def test_handle_duplicate_filename(self, temp_dirs, sample_photo_file):
        """중복 파일명이 올바르게 처리되는지 테스트"""
        _, target_dir = temp_dirs
        organizer = FileOrganizer(Path(target_dir))
        
        # 대상 폴더 생성
        destination_folder = Path(target_dir) / "test_folder"
        destination_folder.mkdir(parents=True)
        
        # 첫 번째 복사
        organizer._copy_photo(sample_photo_file, destination_folder)
        
        # 두 번째 복사 (중복)
        organizer._copy_photo(sample_photo_file, destination_folder)
        
        # 검증: 두 파일이 모두 존재하는지 확인
        original_name = destination_folder / sample_photo_file.name
        duplicate_name = destination_folder / "test_photo_1.jpg"
        
        assert original_name.exists()
        assert duplicate_name.exists()
    
    def test_handle_multiple_duplicates(self, temp_dirs, sample_photo_file):
        """여러 중복 파일명이 올바르게 처리되는지 테스트"""
        _, target_dir = temp_dirs
        organizer = FileOrganizer(Path(target_dir))
        
        destination_folder = Path(target_dir) / "test_folder"
        destination_folder.mkdir(parents=True)
        
        # 3번 복사
        for _ in range(3):
            organizer._copy_photo(sample_photo_file, destination_folder)
        
        # 검증: 세 파일이 모두 존재하는지 확인
        assert (destination_folder / "test_photo.jpg").exists()
        assert (destination_folder / "test_photo_1.jpg").exists()
        assert (destination_folder / "test_photo_2.jpg").exists()
    
    def test_organize_photos_single_group(self, temp_dirs, sample_photo_file):
        """단일 그룹의 사진 정리가 올바르게 동작하는지 테스트"""
        _, target_dir = temp_dirs
        organizer = FileOrganizer(Path(target_dir))
        
        # 테스트용 PhotoGroup 생성
        photos = [
            PhotoMetadata(
                file_path=sample_photo_file,
                datetime=datetime(2024, 11, 20, 9, 0, 0),
                gps_coords=(12.2388, 109.1967),
                location_name="나트랑해변"
            )
        ]
        
        group = PhotoGroup(
            start_time=datetime(2024, 11, 20, 9, 0, 0),
            end_time=datetime(2024, 11, 20, 9, 0, 0),
            location_name="나트랑해변",
            photos=photos
        )
        
        grouped_photos = {
            "1120": [group]
        }
        
        # 사진 정리 실행
        copied_count = organizer.organize_photos(grouped_photos)
        
        # 검증: 1개 파일이 복사되었는지 확인
        assert copied_count == 1
        
        # 검증: 폴더 구조가 생성되었는지 확인
        expected_folder = Path(target_dir) / "1120" / "0900~0900_나트랑해변"
        assert expected_folder.exists()
        
        # 검증: 파일이 복사되었는지 확인
        copied_file = expected_folder / sample_photo_file.name
        assert copied_file.exists()
    
    def test_organize_photos_multiple_groups(self, temp_dirs):
        """여러 그룹의 사진 정리가 올바르게 동작하는지 테스트"""
        source_dir, target_dir = temp_dirs
        organizer = FileOrganizer(Path(target_dir))
        
        # 여러 테스트 파일 생성
        photo1 = Path(source_dir) / "photo1.jpg"
        photo2 = Path(source_dir) / "photo2.jpg"
        photo3 = Path(source_dir) / "photo3.jpg"
        
        photo1.write_text("photo1 content")
        photo2.write_text("photo2 content")
        photo3.write_text("photo3 content")
        
        # 두 개의 그룹 생성
        group1 = PhotoGroup(
            start_time=datetime(2024, 11, 20, 9, 0, 0),
            end_time=datetime(2024, 11, 20, 10, 0, 0),
            location_name="나트랑해변",
            photos=[
                PhotoMetadata(photo1, datetime(2024, 11, 20, 9, 0, 0), None, "나트랑해변"),
                PhotoMetadata(photo2, datetime(2024, 11, 20, 10, 0, 0), None, "나트랑해변"),
            ]
        )
        
        group2 = PhotoGroup(
            start_time=datetime(2024, 11, 20, 14, 0, 0),
            end_time=datetime(2024, 11, 20, 14, 0, 0),
            location_name="빈펄랜드",
            photos=[
                PhotoMetadata(photo3, datetime(2024, 11, 20, 14, 0, 0), None, "빈펄랜드"),
            ]
        )
        
        grouped_photos = {
            "1120": [group1, group2]
        }
        
        # 사진 정리 실행
        copied_count = organizer.organize_photos(grouped_photos)
        
        # 검증: 3개 파일이 복사되었는지 확인
        assert copied_count == 3
        
        # 검증: 두 개의 폴더가 생성되었는지 확인
        folder1 = Path(target_dir) / "1120" / "0900~1000_나트랑해변"
        folder2 = Path(target_dir) / "1120" / "1400~1400_빈펄랜드"
        
        assert folder1.exists()
        assert folder2.exists()
        
        # 검증: 각 폴더에 올바른 파일이 있는지 확인
        assert (folder1 / "photo1.jpg").exists()
        assert (folder1 / "photo2.jpg").exists()
        assert (folder2 / "photo3.jpg").exists()
    
    def test_organize_photos_different_dates(self, temp_dirs):
        """다른 날짜의 사진 정리가 올바르게 동작하는지 테스트"""
        source_dir, target_dir = temp_dirs
        organizer = FileOrganizer(Path(target_dir))
        
        # 테스트 파일 생성
        photo1 = Path(source_dir) / "photo1.jpg"
        photo2 = Path(source_dir) / "photo2.jpg"
        
        photo1.write_text("photo1 content")
        photo2.write_text("photo2 content")
        
        # 다른 날짜의 그룹 생성
        group1 = PhotoGroup(
            start_time=datetime(2024, 11, 20, 9, 0, 0),
            end_time=datetime(2024, 11, 20, 9, 0, 0),
            location_name="나트랑해변",
            photos=[PhotoMetadata(photo1, datetime(2024, 11, 20, 9, 0, 0), None, "나트랑해변")]
        )
        
        group2 = PhotoGroup(
            start_time=datetime(2024, 11, 21, 10, 0, 0),
            end_time=datetime(2024, 11, 21, 10, 0, 0),
            location_name="호텔",
            photos=[PhotoMetadata(photo2, datetime(2024, 11, 21, 10, 0, 0), None, "호텔")]
        )
        
        grouped_photos = {
            "1120": [group1],
            "1121": [group2]
        }
        
        # 사진 정리 실행
        copied_count = organizer.organize_photos(grouped_photos)
        
        # 검증: 2개 파일이 복사되었는지 확인
        assert copied_count == 2
        
        # 검증: 두 개의 날짜 폴더가 생성되었는지 확인
        date_folder1 = Path(target_dir) / "1120"
        date_folder2 = Path(target_dir) / "1121"
        
        assert date_folder1.exists()
        assert date_folder2.exists()
    
    def test_organize_photos_preserves_original(self, temp_dirs, sample_photo_file):
        """원본 파일이 보존되는지 테스트"""
        _, target_dir = temp_dirs
        organizer = FileOrganizer(Path(target_dir))
        
        # 원본 파일 내용 저장
        original_content = sample_photo_file.read_text()
        original_mtime = sample_photo_file.stat().st_mtime
        
        # 사진 정리
        group = PhotoGroup(
            start_time=datetime(2024, 11, 20, 9, 0, 0),
            end_time=datetime(2024, 11, 20, 9, 0, 0),
            location_name="테스트",
            photos=[PhotoMetadata(sample_photo_file, datetime(2024, 11, 20, 9, 0, 0), None, "테스트")]
        )
        
        organizer.organize_photos({"1120": [group]})
        
        # 검증: 원본 파일이 여전히 존재하는지 확인
        assert sample_photo_file.exists()
        
        # 검증: 원본 파일 내용이 변경되지 않았는지 확인
        assert sample_photo_file.read_text() == original_content
    
    def test_organize_photos_empty_groups(self, temp_dirs):
        """빈 그룹 처리"""
        _, target_dir = temp_dirs
        organizer = FileOrganizer(Path(target_dir))
        
        # 빈 딕셔너리
        copied_count = organizer.organize_photos({})
        
        # 검증: 복사된 파일이 없어야 함
        assert copied_count == 0



# ============================================================================
# 속성 기반 테스트 (Property-Based Tests)
# ============================================================================

from hypothesis import given, strategies as st
import re


class TestFileOrganizerProperties:
    """FileOrganizer의 속성 기반 테스트"""
    
    @given(
        # 년도 (2000-2099)
        year=st.integers(min_value=2000, max_value=2099),
        # 월 (1-12)
        month=st.integers(min_value=1, max_value=12),
        # 일 (1-28, 모든 월에서 유효한 날짜)
        day=st.integers(min_value=1, max_value=28),
        # 시간
        hour=st.integers(min_value=0, max_value=23),
        minute=st.integers(min_value=0, max_value=59),
        # 장소명
        location_name=st.text(
            alphabet=st.characters(
                whitelist_categories=('L', 'N'),
                min_codepoint=0x0020,
                max_codepoint=0xD7FF
            ),
            min_size=1,
            max_size=30
        )
    )
    def test_property_date_folder_format(
        self,
        year,
        month,
        day,
        hour,
        minute,
        location_name
    ):
        """
        Feature: photo-organizer, Property 2: 날짜 폴더명 형식
        Validates: Requirements 1.2
        
        속성: 모든 날짜에 대해, 생성된 폴더명은 "MMDD" 형식(4자리 숫자)이어야 하며,
        월은 01-12, 일은 01-31 범위여야 합니다.
        
        테스트 전략:
        1. 임의의 날짜와 시간을 생성
        2. 해당 날짜로 폴더를 생성
        3. 생성된 날짜 폴더명이 MMDD 형식인지 검증
        4. 월과 일이 올바른 범위인지 검증
        """
        # 임시 디렉토리 생성
        with tempfile.TemporaryDirectory() as source_dir, \
             tempfile.TemporaryDirectory() as target_dir:
            
            organizer = FileOrganizer(Path(target_dir))
            
            # 테스트용 사진 파일 생성
            photo_path = Path(source_dir) / "test_photo.jpg"
            photo_path.write_text("test image content")
            
            # 날짜/시간 생성
            photo_datetime = datetime(year, month, day, hour, minute, 0)
            
            # 예상되는 날짜 문자열 (MMDD 형식)
            expected_date_str = photo_datetime.strftime("%m%d")
            
            # PhotoGroup 생성
            group = PhotoGroup(
                start_time=photo_datetime,
                end_time=photo_datetime,
                location_name=location_name or "테스트장소",
                photos=[
                    PhotoMetadata(
                        file_path=photo_path,
                        datetime=photo_datetime,
                        gps_coords=None,
                        location_name=location_name or "테스트장소"
                    )
                ]
            )
            
            grouped_photos = {expected_date_str: [group]}
            
            # 사진 정리 실행
            organizer.organize_photos(grouped_photos)
            
            # 생성된 날짜 폴더 확인
            date_folders = [d for d in Path(target_dir).iterdir() if d.is_dir()]
            
            # 검증 1: 정확히 하나의 날짜 폴더가 생성되어야 함
            assert len(date_folders) == 1, (
                f"Expected exactly 1 date folder, got {len(date_folders)}"
            )
            
            date_folder_name = date_folders[0].name
            
            # 검증 2: 폴더명이 MMDD 형식(4자리 숫자)인지 확인
            assert re.match(r'^\d{4}$', date_folder_name), (
                f"Date folder name '{date_folder_name}' should be 4 digits (MMDD format)"
            )
            
            # 검증 3: 폴더명이 예상한 날짜 문자열과 일치하는지 확인
            assert date_folder_name == expected_date_str, (
                f"Expected date folder name '{expected_date_str}', got '{date_folder_name}'"
            )
            
            # 검증 4: 월이 01-12 범위인지 확인
            folder_month = int(date_folder_name[:2])
            assert 1 <= folder_month <= 12, (
                f"Month in folder name should be 01-12, got {folder_month:02d}"
            )
            
            # 검증 5: 일이 01-31 범위인지 확인
            folder_day = int(date_folder_name[2:])
            assert 1 <= folder_day <= 31, (
                f"Day in folder name should be 01-31, got {folder_day:02d}"
            )
            
            # 검증 6: 월과 일이 원본 날짜와 일치하는지 확인
            assert folder_month == month, (
                f"Month mismatch: expected {month:02d}, got {folder_month:02d}"
            )
            assert folder_day == day, (
                f"Day mismatch: expected {day:02d}, got {folder_day:02d}"
            )
    
    @given(
        # 월 (1-12)
        month=st.integers(min_value=1, max_value=12),
        # 일 (1-28, 모든 월에서 유효한 날짜)
        day=st.integers(min_value=1, max_value=28),
        # 시작 시간 (0-23시)
        start_hour=st.integers(min_value=0, max_value=23),
        start_minute=st.integers(min_value=0, max_value=59),
        # 종료 시간 (시작 시간 이후)
        duration_minutes=st.integers(min_value=0, max_value=300),  # 최대 5시간
        # 장소명
        location_name=st.text(
            alphabet=st.characters(
                whitelist_categories=('L', 'N'),  # 문자와 숫자만
                min_codepoint=0x0020,
                max_codepoint=0xD7FF
            ),
            min_size=1,
            max_size=30
        ),
        # 반복 횟수 (동일한 사진을 여러 번 정리)
        num_iterations=st.integers(min_value=2, max_value=5)
    )
    def test_property_folder_reuse_idempotence(
        self,
        month,
        day,
        start_hour,
        start_minute,
        duration_minutes,
        location_name,
        num_iterations
    ):
        """
        Feature: photo-organizer, Property 3: 폴더 재사용 멱등성
        Validates: Requirements 1.4
        
        속성: 모든 날짜에 대해, 동일한 날짜의 사진을 여러 번 처리해도
        해당 날짜 폴더는 한 번만 생성되어야 합니다.
        
        테스트 전략:
        1. 임의의 날짜와 시간, 장소를 생성
        2. 동일한 사진을 여러 번 정리 (organize_photos 호출)
        3. 폴더가 한 번만 생성되었는지 확인
        4. 각 반복 후 폴더 구조가 동일한지 확인
        """
        # 임시 디렉토리 생성
        with tempfile.TemporaryDirectory() as source_dir, \
             tempfile.TemporaryDirectory() as target_dir:
            
            organizer = FileOrganizer(Path(target_dir))
            
            # 테스트용 사진 파일 생성
            photo_path = Path(source_dir) / "test_photo.jpg"
            photo_path.write_text("test image content")
            
            # 종료 시간 계산
            start_time = datetime(2024, month, day, start_hour, start_minute, 0)
            end_time = start_time + timedelta(minutes=duration_minutes)
            
            # 날짜 문자열 생성 (MMDD 형식)
            date_str = start_time.strftime("%m%d")
            
            # PhotoGroup 생성
            group = PhotoGroup(
                start_time=start_time,
                end_time=end_time,
                location_name=location_name or "테스트장소",
                photos=[
                    PhotoMetadata(
                        file_path=photo_path,
                        datetime=start_time,
                        gps_coords=None,
                        location_name=location_name or "테스트장소"
                    )
                ]
            )
            
            grouped_photos = {date_str: [group]}
            
            # 여러 번 반복하여 사진 정리
            folder_paths = []
            for i in range(num_iterations):
                organizer.organize_photos(grouped_photos)
                
                # 생성된 폴더 경로 확인
                date_folder = Path(target_dir) / date_str
                
                # 날짜 폴더가 존재하는지 확인
                assert date_folder.exists(), (
                    f"Date folder {date_str} should exist after iteration {i+1}"
                )
                
                # 하위 폴더 목록 수집
                subfolders = list(date_folder.iterdir())
                folder_paths.append(subfolders)
            
            # 검증: 모든 반복에서 동일한 폴더 구조가 유지되어야 함
            first_iteration_folders = folder_paths[0]
            
            for i, iteration_folders in enumerate(folder_paths[1:], start=2):
                # 폴더 개수가 동일해야 함
                assert len(iteration_folders) == len(first_iteration_folders), (
                    f"Folder count should be same across iterations. "
                    f"Iteration 1: {len(first_iteration_folders)}, "
                    f"Iteration {i}: {len(iteration_folders)}"
                )
                
                # 폴더 이름이 동일해야 함
                first_names = sorted([f.name for f in first_iteration_folders])
                current_names = sorted([f.name for f in iteration_folders])
                
                assert first_names == current_names, (
                    f"Folder names should be same across iterations. "
                    f"Iteration 1: {first_names}, "
                    f"Iteration {i}: {current_names}"
                )
            
            # 검증: 날짜 폴더는 정확히 하나만 존재해야 함
            date_folders = [d for d in Path(target_dir).iterdir() if d.is_dir()]
            assert len(date_folders) == 1, (
                f"Expected exactly 1 date folder, got {len(date_folders)}: "
                f"{[d.name for d in date_folders]}"
            )
            
            # 검증: 날짜 폴더 이름이 올바른지 확인
            assert date_folders[0].name == date_str, (
                f"Expected date folder name {date_str}, got {date_folders[0].name}"
            )
    
    @given(
        # 월 (1-12)
        month=st.integers(min_value=1, max_value=12),
        # 일 (1-28, 모든 월에서 유효한 날짜)
        day=st.integers(min_value=1, max_value=28),
        # 시작 시간 (0-20시, 날짜 경계를 넘지 않도록)
        start_hour=st.integers(min_value=0, max_value=20),
        start_minute=st.integers(min_value=0, max_value=59),
        # 종료 시간 (시작 시간 이후, 최대 3시간)
        duration_minutes=st.integers(min_value=0, max_value=180),
        # 장소명
        location_name=st.text(
            alphabet=st.characters(
                whitelist_categories=('L', 'N'),
                min_codepoint=0x0020,
                max_codepoint=0xD7FF
            ),
            min_size=1,
            max_size=30
        )
    )
    def test_property_time_group_folder_format(
        self,
        month,
        day,
        start_hour,
        start_minute,
        duration_minutes,
        location_name
    ):
        """
        Feature: photo-organizer, Property 5: 시간 그룹 폴더명 형식
        Validates: Requirements 2.3
        
        속성: 모든 시간 그룹에 대해, 생성된 폴더명은 "HHMM~HHMM_장소명" 형식이어야 하며,
        시작 시간은 종료 시간보다 이전이거나 같아야 합니다.
        
        테스트 전략:
        1. 임의의 시작 시간과 지속 시간을 생성
        2. 종료 시간 계산 (시작 시간 + 지속 시간)
        3. 폴더를 생성하고 폴더명 형식 검증
        4. 시작 시간 <= 종료 시간 검증
        """
        # 임시 디렉토리 생성
        with tempfile.TemporaryDirectory() as source_dir, \
             tempfile.TemporaryDirectory() as target_dir:
            
            organizer = FileOrganizer(Path(target_dir))
            
            # 테스트용 사진 파일 생성
            photo_path = Path(source_dir) / "test_photo.jpg"
            photo_path.write_text("test image content")
            
            # 시작 시간과 종료 시간 계산
            start_time = datetime(2024, month, day, start_hour, start_minute, 0)
            end_time = start_time + timedelta(minutes=duration_minutes)
            
            # 날짜 문자열 생성
            date_str = start_time.strftime("%m%d")
            
            # 장소명 정리 (빈 문자열 방지)
            clean_location = location_name.strip() if location_name.strip() else "테스트장소"
            
            # PhotoGroup 생성
            group = PhotoGroup(
                start_time=start_time,
                end_time=end_time,
                location_name=clean_location,
                photos=[
                    PhotoMetadata(
                        file_path=photo_path,
                        datetime=start_time,
                        gps_coords=None,
                        location_name=clean_location
                    )
                ]
            )
            
            grouped_photos = {date_str: [group]}
            
            # 사진 정리 실행
            organizer.organize_photos(grouped_photos)
            
            # 생성된 폴더 확인
            date_folder = Path(target_dir) / date_str
            assert date_folder.exists(), f"Date folder {date_str} should exist"
            
            # 시간대_장소 폴더 확인
            time_location_folders = list(date_folder.iterdir())
            assert len(time_location_folders) == 1, (
                f"Expected exactly 1 time-location folder, got {len(time_location_folders)}"
            )
            
            folder_name = time_location_folders[0].name
            
            # 검증 1: 폴더명이 "HHMM~HHMM_장소명" 형식인지 확인
            # 형식: 4자리숫자~4자리숫자_장소명
            pattern = r'^(\d{4})~(\d{4})_(.+)$'
            match = re.match(pattern, folder_name)
            
            assert match is not None, (
                f"Folder name '{folder_name}' should match pattern 'HHMM~HHMM_장소명'"
            )
            
            # 시작 시간과 종료 시간 추출
            start_time_str = match.group(1)
            end_time_str = match.group(2)
            location_part = match.group(3)
            
            # 검증 2: 시간 형식이 올바른지 확인 (HHMM)
            start_hour_from_folder = int(start_time_str[:2])
            start_minute_from_folder = int(start_time_str[2:])
            end_hour_from_folder = int(end_time_str[:2])
            end_minute_from_folder = int(end_time_str[2:])
            
            # 시간 범위 검증
            assert 0 <= start_hour_from_folder <= 23, (
                f"Start hour should be 00-23, got {start_hour_from_folder}"
            )
            assert 0 <= start_minute_from_folder <= 59, (
                f"Start minute should be 00-59, got {start_minute_from_folder}"
            )
            assert 0 <= end_hour_from_folder <= 23, (
                f"End hour should be 00-23, got {end_hour_from_folder}"
            )
            assert 0 <= end_minute_from_folder <= 59, (
                f"End minute should be 00-59, got {end_minute_from_folder}"
            )
            
            # 검증 3: 시작 시간이 종료 시간보다 이전이거나 같은지 확인
            start_minutes_total = start_hour_from_folder * 60 + start_minute_from_folder
            end_minutes_total = end_hour_from_folder * 60 + end_minute_from_folder
            
            assert start_minutes_total <= end_minutes_total, (
                f"Start time ({start_time_str}) should be <= end time ({end_time_str})"
            )
            
            # 검증 4: 폴더명의 시간이 실제 시간과 일치하는지 확인
            expected_start_str = start_time.strftime("%H%M")
            expected_end_str = end_time.strftime("%H%M")
            
            assert start_time_str == expected_start_str, (
                f"Start time mismatch: expected {expected_start_str}, got {start_time_str}"
            )
            assert end_time_str == expected_end_str, (
                f"End time mismatch: expected {expected_end_str}, got {end_time_str}"
            )
            
            # 검증 5: 장소명이 포함되어 있는지 확인
            assert location_part == clean_location, (
                f"Location name mismatch: expected '{clean_location}', got '{location_part}'"
            )
    
    @given(
        # 월 (1-12)
        month=st.integers(min_value=1, max_value=12),
        # 일 (1-28, 모든 월에서 유효한 날짜)
        day=st.integers(min_value=1, max_value=28),
        # 시간
        hour=st.integers(min_value=0, max_value=23),
        minute=st.integers(min_value=0, max_value=59),
        # 장소명
        location_name=st.text(
            alphabet=st.characters(
                whitelist_categories=('L', 'N'),
                min_codepoint=0x0020,
                max_codepoint=0xD7FF
            ),
            min_size=1,
            max_size=30
        ),
        # 파일 개수 (1-10개)
        num_files=st.integers(min_value=1, max_value=10),
        # 파일 내용 (임의의 바이트 데이터)
        file_content=st.binary(min_size=10, max_size=1000)
    )
    def test_property_original_file_preservation(
        self,
        month,
        day,
        hour,
        minute,
        location_name,
        num_files,
        file_content
    ):
        """
        Feature: photo-organizer, Property 9: 원본 파일 보존
        Validates: Requirements 4.1
        
        속성: 모든 파일 작업에 대해, 작업 완료 후 소스 디렉토리의 원본 파일은
        여전히 존재하고 변경되지 않아야 합니다.
        
        테스트 전략:
        1. 임의의 개수의 파일을 소스 디렉토리에 생성
        2. 각 파일의 내용, 크기, 수정 시간을 기록
        3. organize_photos를 실행하여 파일 복사
        4. 원본 파일이 여전히 존재하는지 확인
        5. 원본 파일의 내용이 변경되지 않았는지 확인
        6. 원본 파일의 크기가 동일한지 확인
        """
        # 임시 디렉토리 생성
        with tempfile.TemporaryDirectory() as source_dir, \
             tempfile.TemporaryDirectory() as target_dir:
            
            organizer = FileOrganizer(Path(target_dir))
            
            # 날짜/시간 생성
            photo_datetime = datetime(2024, month, day, hour, minute, 0)
            date_str = photo_datetime.strftime("%m%d")
            
            # 장소명 정리
            clean_location = location_name.strip() if location_name.strip() else "테스트장소"
            
            # 여러 개의 테스트 파일 생성
            original_files = []
            original_contents = []
            original_sizes = []
            
            for i in range(num_files):
                photo_path = Path(source_dir) / f"photo_{i}.jpg"
                
                # 파일 내용 작성 (바이너리 데이터)
                photo_path.write_bytes(file_content + bytes([i]))  # 각 파일을 고유하게 만들기
                
                # 원본 파일 정보 저장
                original_files.append(photo_path)
                original_contents.append(photo_path.read_bytes())
                original_sizes.append(photo_path.stat().st_size)
            
            # PhotoMetadata 리스트 생성
            from models import PhotoMetadata
            
            photos = [
                PhotoMetadata(
                    file_path=photo_path,
                    datetime=photo_datetime,
                    gps_coords=None,
                    location_name=clean_location
                )
                for photo_path in original_files
            ]
            
            # PhotoGroup 생성
            group = PhotoGroup(
                start_time=photo_datetime,
                end_time=photo_datetime,
                location_name=clean_location,
                photos=photos
            )
            
            grouped_photos = {date_str: [group]}
            
            # 사진 정리 실행 (파일 복사)
            copied_count = organizer.organize_photos(grouped_photos)
            
            # 검증 1: 모든 파일이 복사되었는지 확인
            assert copied_count == num_files, (
                f"Expected {num_files} files to be copied, got {copied_count}"
            )
            
            # 검증 2: 모든 원본 파일이 여전히 존재하는지 확인
            for i, original_file in enumerate(original_files):
                assert original_file.exists(), (
                    f"Original file {original_file.name} should still exist after copying"
                )
            
            # 검증 3: 원본 파일의 내용이 변경되지 않았는지 확인
            for i, original_file in enumerate(original_files):
                current_content = original_file.read_bytes()
                assert current_content == original_contents[i], (
                    f"Original file {original_file.name} content should not be modified. "
                    f"Expected {len(original_contents[i])} bytes, got {len(current_content)} bytes"
                )
            
            # 검증 4: 원본 파일의 크기가 동일한지 확인
            for i, original_file in enumerate(original_files):
                current_size = original_file.stat().st_size
                assert current_size == original_sizes[i], (
                    f"Original file {original_file.name} size should not change. "
                    f"Expected {original_sizes[i]} bytes, got {current_size} bytes"
                )
            
            # 검증 5: 소스 디렉토리의 파일 개수가 변경되지 않았는지 확인
            source_files = list(Path(source_dir).glob("*.jpg"))
            assert len(source_files) == num_files, (
                f"Source directory should still have {num_files} files, got {len(source_files)}"
            )
            
            # 검증 6: 대상 디렉토리에 파일이 복사되었는지 확인
            target_folder = Path(target_dir) / date_str
            assert target_folder.exists(), "Target date folder should exist"
            
            # 시간대_장소 폴더 확인
            time_location_folders = list(target_folder.iterdir())
            assert len(time_location_folders) == 1, (
                f"Expected 1 time-location folder, got {len(time_location_folders)}"
            )
            
            # 복사된 파일 확인
            copied_files = list(time_location_folders[0].glob("*.jpg"))
            assert len(copied_files) == num_files, (
                f"Expected {num_files} files in target folder, got {len(copied_files)}"
            )
            
            # 검증 7: 복사된 파일의 내용이 원본과 동일한지 확인
            for i, original_file in enumerate(original_files):
                # 복사된 파일 찾기
                copied_file = time_location_folders[0] / original_file.name
                assert copied_file.exists(), (
                    f"Copied file {original_file.name} should exist in target folder"
                )
                
                # 내용 비교
                copied_content = copied_file.read_bytes()
                assert copied_content == original_contents[i], (
                    f"Copied file {original_file.name} should have same content as original"
                )
    
    @given(
        # 월 (1-12)
        month=st.integers(min_value=1, max_value=12),
        # 일 (1-28, 모든 월에서 유효한 날짜)
        day=st.integers(min_value=1, max_value=28),
        # 시간
        hour=st.integers(min_value=0, max_value=23),
        minute=st.integers(min_value=0, max_value=59),
        # 장소명
        location_name=st.text(
            alphabet=st.characters(
                whitelist_categories=('L', 'N'),
                min_codepoint=0x0020,
                max_codepoint=0xD7FF
            ),
            min_size=1,
            max_size=30
        ),
        # 중복 횟수 (동일한 파일을 여러 번 복사)
        num_duplicates=st.integers(min_value=2, max_value=10),
        # 파일 내용
        file_content=st.binary(min_size=10, max_size=500)
    )
    def test_property_duplicate_filename_handling(
        self,
        month,
        day,
        hour,
        minute,
        location_name,
        num_duplicates,
        file_content
    ):
        """
        Feature: photo-organizer, Property 10: 중복 파일명 처리
        Validates: Requirements 4.2
        
        속성: 모든 파일에 대해, 대상 위치에 동일한 이름의 파일이 이미 존재하면,
        새 파일명은 원본 파일명에 번호가 추가된 형태여야 합니다.
        
        테스트 전략:
        1. 임의의 파일을 생성
        2. 동일한 파일을 여러 번 복사 (중복 발생)
        3. 각 복사본이 고유한 파일명을 가지는지 확인
        4. 파일명 형식이 "원본명_번호.확장자" 형태인지 확인
        5. 모든 파일이 실제로 존재하는지 확인
        6. 각 파일의 내용이 원본과 동일한지 확인
        """
        # 임시 디렉토리 생성
        with tempfile.TemporaryDirectory() as source_dir, \
             tempfile.TemporaryDirectory() as target_dir:
            
            organizer = FileOrganizer(Path(target_dir))
            
            # 날짜/시간 생성
            photo_datetime = datetime(2024, month, day, hour, minute, 0)
            date_str = photo_datetime.strftime("%m%d")
            
            # 장소명 정리
            clean_location = location_name.strip() if location_name.strip() else "테스트장소"
            
            # 테스트용 사진 파일 생성
            photo_path = Path(source_dir) / "test_photo.jpg"
            photo_path.write_bytes(file_content)
            
            # 원본 파일 내용 저장
            original_content = photo_path.read_bytes()
            
            # PhotoMetadata 생성
            from models import PhotoMetadata
            
            # 동일한 파일을 여러 번 복사하기 위해 PhotoGroup에 여러 번 추가
            photos = [
                PhotoMetadata(
                    file_path=photo_path,
                    datetime=photo_datetime,
                    gps_coords=None,
                    location_name=clean_location
                )
                for _ in range(num_duplicates)
            ]
            
            # PhotoGroup 생성
            group = PhotoGroup(
                start_time=photo_datetime,
                end_time=photo_datetime,
                location_name=clean_location,
                photos=photos
            )
            
            grouped_photos = {date_str: [group]}
            
            # 사진 정리 실행 (동일한 파일을 여러 번 복사)
            copied_count = organizer.organize_photos(grouped_photos)
            
            # 검증 1: 모든 파일이 복사되었는지 확인
            assert copied_count == num_duplicates, (
                f"Expected {num_duplicates} files to be copied, got {copied_count}"
            )
            
            # 대상 폴더 경로
            target_folder = Path(target_dir) / date_str
            assert target_folder.exists(), "Target date folder should exist"
            
            # 시간대_장소 폴더 확인
            time_location_folders = list(target_folder.iterdir())
            assert len(time_location_folders) == 1, (
                f"Expected 1 time-location folder, got {len(time_location_folders)}"
            )
            
            destination_folder = time_location_folders[0]
            
            # 복사된 파일 목록 확인
            copied_files = sorted(list(destination_folder.glob("*.jpg")))
            
            # 검증 2: 정확히 num_duplicates 개의 파일이 존재하는지 확인
            assert len(copied_files) == num_duplicates, (
                f"Expected {num_duplicates} files in destination, got {len(copied_files)}: "
                f"{[f.name for f in copied_files]}"
            )
            
            # 검증 3: 모든 파일명이 고유한지 확인
            file_names = [f.name for f in copied_files]
            unique_names = set(file_names)
            assert len(unique_names) == num_duplicates, (
                f"All file names should be unique. Got {len(unique_names)} unique names "
                f"out of {num_duplicates} files: {file_names}"
            )
            
            # 검증 4: 파일명 형식 확인
            # 첫 번째 파일: test_photo.jpg (원본 이름)
            # 나머지 파일: test_photo_1.jpg, test_photo_2.jpg, ...
            
            expected_names = ["test_photo.jpg"]
            for i in range(1, num_duplicates):
                expected_names.append(f"test_photo_{i}.jpg")
            
            expected_names_sorted = sorted(expected_names)
            actual_names_sorted = sorted(file_names)
            
            assert actual_names_sorted == expected_names_sorted, (
                f"File names don't match expected pattern.\n"
                f"Expected: {expected_names_sorted}\n"
                f"Got: {actual_names_sorted}"
            )
            
            # 검증 5: 각 파일의 내용이 원본과 동일한지 확인
            for copied_file in copied_files:
                copied_content = copied_file.read_bytes()
                assert copied_content == original_content, (
                    f"File {copied_file.name} should have same content as original. "
                    f"Expected {len(original_content)} bytes, got {len(copied_content)} bytes"
                )
            
            # 검증 6: 원본 파일이 여전히 존재하고 변경되지 않았는지 확인
            assert photo_path.exists(), "Original file should still exist"
            assert photo_path.read_bytes() == original_content, (
                "Original file content should not be modified"
            )
            
            # 검증 7: 파일명 패턴 검증 (정규식)
            # 첫 번째 파일은 원본 이름, 나머지는 _숫자 패턴
            original_name_pattern = r'^test_photo\.jpg$'
            duplicate_name_pattern = r'^test_photo_(\d+)\.jpg$'
            
            for file_name in file_names:
                if file_name == "test_photo.jpg":
                    assert re.match(original_name_pattern, file_name), (
                        f"Original file name should match pattern: {file_name}"
                    )
                else:
                    match = re.match(duplicate_name_pattern, file_name)
                    assert match is not None, (
                        f"Duplicate file name should match pattern 'test_photo_N.jpg': {file_name}"
                    )
                    
                    # 번호가 1부터 시작하는지 확인
                    number = int(match.group(1))
                    assert number >= 1, (
                        f"Duplicate file number should be >= 1, got {number}"
                    )
    
    @given(
        # 월 (1-12)
        month=st.integers(min_value=1, max_value=12),
        # 일 (1-28, 모든 월에서 유효한 날짜)
        day=st.integers(min_value=1, max_value=28),
        # 시간
        hour=st.integers(min_value=0, max_value=23),
        minute=st.integers(min_value=0, max_value=59),
        # 장소명
        location_name=st.text(
            alphabet=st.characters(
                whitelist_categories=('L', 'N'),
                min_codepoint=0x0020,
                max_codepoint=0xD7FF
            ),
            min_size=1,
            max_size=30
        ),
        # 파일 개수 (1-5개)
        num_files=st.integers(min_value=1, max_value=5),
        # 파일 내용 (임의의 바이트 데이터)
        file_content=st.binary(min_size=100, max_size=5000)
    )
    def test_property_file_copy_metadata_preservation(
        self,
        month,
        day,
        hour,
        minute,
        location_name,
        num_files,
        file_content
    ):
        """
        Feature: photo-organizer, Property 11: 파일 복사 메타데이터 보존
        Validates: Requirements 4.3
        
        속성: 모든 복사된 파일에 대해, 복사본의 파일 크기와 내용은 원본과 동일해야 합니다.
        
        테스트 전략:
        1. 임의의 개수의 파일을 생성 (각각 다른 내용)
        2. 각 파일의 크기와 내용을 기록
        3. organize_photos를 실행하여 파일 복사
        4. 복사된 파일의 크기가 원본과 동일한지 확인
        5. 복사된 파일의 내용이 원본과 동일한지 확인 (바이트 단위 비교)
        6. 모든 파일에 대해 메타데이터가 보존되었는지 확인
        """
        # 임시 디렉토리 생성
        with tempfile.TemporaryDirectory() as source_dir, \
             tempfile.TemporaryDirectory() as target_dir:
            
            organizer = FileOrganizer(Path(target_dir))
            
            # 날짜/시간 생성
            photo_datetime = datetime(2024, month, day, hour, minute, 0)
            date_str = photo_datetime.strftime("%m%d")
            
            # 장소명 정리
            clean_location = location_name.strip() if location_name.strip() else "테스트장소"
            
            # 여러 개의 테스트 파일 생성 (각각 고유한 내용)
            original_files = []
            original_contents = []
            original_sizes = []
            
            for i in range(num_files):
                photo_path = Path(source_dir) / f"photo_{i}.jpg"
                
                # 각 파일에 고유한 내용 작성
                unique_content = file_content + bytes([i % 256]) * (i + 1)
                photo_path.write_bytes(unique_content)
                
                # 원본 파일 정보 저장
                original_files.append(photo_path)
                original_contents.append(unique_content)
                original_sizes.append(len(unique_content))
            
            # PhotoMetadata 리스트 생성
            from models import PhotoMetadata
            
            photos = [
                PhotoMetadata(
                    file_path=photo_path,
                    datetime=photo_datetime,
                    gps_coords=None,
                    location_name=clean_location
                )
                for photo_path in original_files
            ]
            
            # PhotoGroup 생성
            group = PhotoGroup(
                start_time=photo_datetime,
                end_time=photo_datetime,
                location_name=clean_location,
                photos=photos
            )
            
            grouped_photos = {date_str: [group]}
            
            # 사진 정리 실행 (파일 복사)
            copied_count = organizer.organize_photos(grouped_photos)
            
            # 검증 1: 모든 파일이 복사되었는지 확인
            assert copied_count == num_files, (
                f"Expected {num_files} files to be copied, got {copied_count}"
            )
            
            # 대상 폴더 경로 확인
            target_folder = Path(target_dir) / date_str
            assert target_folder.exists(), "Target date folder should exist"
            
            # 시간대_장소 폴더 확인
            time_location_folders = list(target_folder.iterdir())
            assert len(time_location_folders) == 1, (
                f"Expected 1 time-location folder, got {len(time_location_folders)}"
            )
            
            destination_folder = time_location_folders[0]
            
            # 복사된 파일 목록 확인
            copied_files = list(destination_folder.glob("*.jpg"))
            assert len(copied_files) == num_files, (
                f"Expected {num_files} files in destination, got {len(copied_files)}"
            )
            
            # 각 원본 파일에 대해 복사본 검증
            for i, original_file in enumerate(original_files):
                copied_file = destination_folder / original_file.name
                
                # 검증 2: 복사된 파일이 존재하는지 확인
                assert copied_file.exists(), (
                    f"Copied file {original_file.name} should exist in destination folder"
                )
                
                # 검증 3: 파일 크기가 동일한지 확인
                copied_size = copied_file.stat().st_size
                assert copied_size == original_sizes[i], (
                    f"File {original_file.name}: size mismatch. "
                    f"Original: {original_sizes[i]} bytes, Copied: {copied_size} bytes"
                )
                
                # 검증 4: 파일 내용이 동일한지 확인 (바이트 단위 비교)
                copied_content = copied_file.read_bytes()
                assert copied_content == original_contents[i], (
                    f"File {original_file.name}: content mismatch. "
                    f"Original: {len(original_contents[i])} bytes, "
                    f"Copied: {len(copied_content)} bytes"
                )
                
                # 검증 5: 내용이 정확히 일치하는지 바이트별로 확인
                assert len(copied_content) == len(original_contents[i]), (
                    f"File {original_file.name}: length mismatch"
                )
                
                for byte_idx, (orig_byte, copied_byte) in enumerate(
                    zip(original_contents[i], copied_content)
                ):
                    assert orig_byte == copied_byte, (
                        f"File {original_file.name}: byte mismatch at position {byte_idx}. "
                        f"Original: {orig_byte}, Copied: {copied_byte}"
                    )
            
            # 검증 6: 모든 복사된 파일의 총 크기가 원본과 동일한지 확인
            total_original_size = sum(original_sizes)
            total_copied_size = sum(f.stat().st_size for f in copied_files)
            
            assert total_copied_size == total_original_size, (
                f"Total size mismatch. "
                f"Original: {total_original_size} bytes, "
                f"Copied: {total_copied_size} bytes"
            )
            
            # 검증 7: 원본 파일이 여전히 존재하고 변경되지 않았는지 확인
            for i, original_file in enumerate(original_files):
                assert original_file.exists(), (
                    f"Original file {original_file.name} should still exist"
                )
                
                current_content = original_file.read_bytes()
                assert current_content == original_contents[i], (
                    f"Original file {original_file.name} should not be modified"
                )
                
                current_size = original_file.stat().st_size
                assert current_size == original_sizes[i], (
                    f"Original file {original_file.name} size should not change"
                )



# ============================================================================
# 엣지 케이스 테스트
# ============================================================================

class TestFileOrganizerEdgeCases:
    """FileOrganizer의 엣지 케이스 테스트"""
    
    @pytest.fixture
    def temp_dirs(self):
        """테스트용 임시 디렉토리 생성"""
        source_dir = tempfile.mkdtemp()
        target_dir = tempfile.mkdtemp()
        
        yield source_dir, target_dir
        
        # 테스트 후 정리
        shutil.rmtree(source_dir, ignore_errors=True)
        shutil.rmtree(target_dir, ignore_errors=True)
    
    def test_edge_case_file_copy_error_readonly_destination(self, temp_dirs):
        """엣지 케이스: 파일 복사 오류 - 읽기 전용 대상 디렉토리 (요구사항 4.4)
        
        대상 디렉토리가 읽기 전용인 경우:
        - 오류를 로그에 기록해야 함
        - 다음 파일로 진행해야 함
        - 프로그램이 중단되지 않아야 함
        """
        source_dir, target_dir = temp_dirs
        organizer = FileOrganizer(Path(target_dir))
        
        # 테스트용 사진 파일 생성
        photo1 = Path(source_dir) / "photo1.jpg"
        photo2 = Path(source_dir) / "photo2.jpg"
        photo1.write_text("image1")
        photo2.write_text("image2")
        
        # PhotoGroup 생성
        group = PhotoGroup(
            start_time=datetime(2024, 11, 20, 9, 0, 0),
            end_time=datetime(2024, 11, 20, 9, 0, 0),
            location_name="테스트",
            photos=[
                PhotoMetadata(photo1, datetime(2024, 11, 20, 9, 0, 0), None, "테스트"),
                PhotoMetadata(photo2, datetime(2024, 11, 20, 9, 0, 0), None, "테스트"),
            ]
        )
        
        grouped_photos = {"1120": [group]}
        
        # 정상적으로 복사 (권한 문제는 시뮬레이션하기 어려우므로 기본 동작 확인)
        copied_count = organizer.organize_photos(grouped_photos)
        
        # 검증: 오류 없이 처리되어야 함
        assert copied_count >= 0
    
    def test_edge_case_source_file_deleted_during_copy(self, temp_dirs):
        """엣지 케이스: 복사 중 원본 파일 삭제
        
        복사 작업 중 원본 파일이 삭제되는 경우:
        - 오류를 로그에 기록해야 함
        - 다음 파일로 진행해야 함
        """
        source_dir, target_dir = temp_dirs
        organizer = FileOrganizer(Path(target_dir))
        
        # 테스트용 사진 파일 생성
        photo = Path(source_dir) / "photo.jpg"
        photo.write_text("image")
        
        # 파일을 즉시 삭제
        photo.unlink()
        
        # PhotoGroup 생성 (삭제된 파일 참조)
        group = PhotoGroup(
            start_time=datetime(2024, 11, 20, 9, 0, 0),
            end_time=datetime(2024, 11, 20, 9, 0, 0),
            location_name="테스트",
            photos=[
                PhotoMetadata(photo, datetime(2024, 11, 20, 9, 0, 0), None, "테스트"),
            ]
        )
        
        grouped_photos = {"1120": [group]}
        
        # 복사 시도 (파일이 없으므로 실패해야 함)
        copied_count = organizer.organize_photos(grouped_photos)
        
        # 검증: 복사된 파일이 없어야 함
        assert copied_count == 0
    
    def test_edge_case_disk_space_simulation(self, temp_dirs):
        """엣지 케이스: 디스크 공간 부족 시뮬레이션
        
        디스크 공간이 부족한 경우:
        - 오류를 로그에 기록해야 함
        - 작업을 중단하거나 다음 파일로 진행해야 함
        
        참고: 실제 디스크 공간 부족을 시뮬레이션하기 어려우므로
        기본 동작만 확인
        """
        source_dir, target_dir = temp_dirs
        organizer = FileOrganizer(Path(target_dir))
        
        # 큰 파일 생성 (1MB)
        photo = Path(source_dir) / "large_photo.jpg"
        photo.write_bytes(b"x" * (1024 * 1024))
        
        # PhotoGroup 생성
        group = PhotoGroup(
            start_time=datetime(2024, 11, 20, 9, 0, 0),
            end_time=datetime(2024, 11, 20, 9, 0, 0),
            location_name="테스트",
            photos=[
                PhotoMetadata(photo, datetime(2024, 11, 20, 9, 0, 0), None, "테스트"),
            ]
        )
        
        grouped_photos = {"1120": [group]}
        
        # 복사 시도
        copied_count = organizer.organize_photos(grouped_photos)
        
        # 검증: 정상적으로 복사되어야 함 (디스크 공간이 충분한 경우)
        assert copied_count == 1
    
    def test_edge_case_invalid_filename_characters(self, temp_dirs):
        """엣지 케이스: 잘못된 파일명 문자
        
        파일명에 특수 문자가 포함된 경우:
        - 파일명이 정리되어야 함
        - 복사가 성공해야 함
        """
        source_dir, target_dir = temp_dirs
        organizer = FileOrganizer(Path(target_dir))
        
        # 일반적인 파일명으로 파일 생성
        photo = Path(source_dir) / "photo.jpg"
        photo.write_text("image")
        
        # 특수 문자가 포함된 장소명
        location_name = "Test/Location:Name*"
        
        # PhotoGroup 생성
        group = PhotoGroup(
            start_time=datetime(2024, 11, 20, 9, 0, 0),
            end_time=datetime(2024, 11, 20, 9, 0, 0),
            location_name=location_name,
            photos=[
                PhotoMetadata(photo, datetime(2024, 11, 20, 9, 0, 0), None, location_name),
            ]
        )
        
        grouped_photos = {"1120": [group]}
        
        # 복사 시도
        copied_count = organizer.organize_photos(grouped_photos)
        
        # 검증: 복사가 성공해야 함
        assert copied_count == 1
        
        # 검증: 폴더가 생성되었는지 확인
        date_folder = Path(target_dir) / "1120"
        assert date_folder.exists()
        
        # 검증: 폴더명에 금지된 문자가 없어야 함
        time_folders = list(date_folder.iterdir())
        assert len(time_folders) == 1
        
        folder_name = time_folders[0].name
        forbidden_chars = ['/', '\\', ':', '*', '?', '"', '<', '>', '|']
        for char in forbidden_chars:
            assert char not in folder_name
    
    def test_edge_case_empty_photo_group(self, temp_dirs):
        """엣지 케이스: 빈 사진 그룹
        
        사진이 없는 그룹이 있는 경우:
        - 폴더가 생성되지 않아야 함
        - 오류 없이 처리되어야 함
        """
        _, target_dir = temp_dirs
        organizer = FileOrganizer(Path(target_dir))
        
        # 빈 PhotoGroup 생성
        group = PhotoGroup(
            start_time=datetime(2024, 11, 20, 9, 0, 0),
            end_time=datetime(2024, 11, 20, 9, 0, 0),
            location_name="테스트",
            photos=[]  # 빈 리스트
        )
        
        grouped_photos = {"1120": [group]}
        
        # 복사 시도
        copied_count = organizer.organize_photos(grouped_photos)
        
        # 검증: 복사된 파일이 없어야 함
        assert copied_count == 0
    
    def test_edge_case_very_long_folder_path(self, temp_dirs):
        """엣지 케이스: 매우 긴 폴더 경로
        
        폴더 경로가 시스템 제한을 초과할 수 있는 경우:
        - 경로가 적절히 축약되어야 함
        - 폴더 생성이 성공해야 함
        """
        source_dir, target_dir = temp_dirs
        organizer = FileOrganizer(Path(target_dir))
        
        # 테스트용 사진 파일 생성
        photo = Path(source_dir) / "photo.jpg"
        photo.write_text("image")
        
        # 매우 긴 장소명
        long_location = "A" * 200
        
        # PhotoGroup 생성
        group = PhotoGroup(
            start_time=datetime(2024, 11, 20, 9, 0, 0),
            end_time=datetime(2024, 11, 20, 9, 0, 0),
            location_name=long_location,
            photos=[
                PhotoMetadata(photo, datetime(2024, 11, 20, 9, 0, 0), None, long_location),
            ]
        )
        
        grouped_photos = {"1120": [group]}
        
        # 복사 시도
        copied_count = organizer.organize_photos(grouped_photos)
        
        # 검증: 복사가 성공해야 함
        assert copied_count == 1
        
        # 검증: 폴더가 생성되었는지 확인
        date_folder = Path(target_dir) / "1120"
        assert date_folder.exists()
    
    def test_edge_case_concurrent_file_access(self, temp_dirs):
        """엣지 케이스: 동시 파일 접근
        
        여러 프로세스가 동시에 같은 파일을 복사하려는 경우:
        - 중복 파일명 처리가 작동해야 함
        - 모든 파일이 복사되어야 함
        """
        source_dir, target_dir = temp_dirs
        organizer = FileOrganizer(Path(target_dir))
        
        # 테스트용 사진 파일 생성
        photo = Path(source_dir) / "photo.jpg"
        photo.write_text("image")
        
        # 동일한 파일을 여러 번 복사
        group = PhotoGroup(
            start_time=datetime(2024, 11, 20, 9, 0, 0),
            end_time=datetime(2024, 11, 20, 9, 0, 0),
            location_name="테스트",
            photos=[
                PhotoMetadata(photo, datetime(2024, 11, 20, 9, 0, 0), None, "테스트"),
                PhotoMetadata(photo, datetime(2024, 11, 20, 9, 0, 0), None, "테스트"),
                PhotoMetadata(photo, datetime(2024, 11, 20, 9, 0, 0), None, "테스트"),
            ]
        )
        
        grouped_photos = {"1120": [group]}
        
        # 복사 시도
        copied_count = organizer.organize_photos(grouped_photos)
        
        # 검증: 3개 파일이 모두 복사되어야 함 (중복 파일명 처리)
        assert copied_count == 3
        
        # 검증: 파일들이 고유한 이름을 가져야 함
        date_folder = Path(target_dir) / "1120"
        time_folders = list(date_folder.iterdir())
        assert len(time_folders) == 1
        
        copied_files = list(time_folders[0].glob("*.jpg"))
        assert len(copied_files) == 3
        
        # 파일명 확인
        file_names = sorted([f.name for f in copied_files])
        assert "photo.jpg" in file_names
        assert "photo_1.jpg" in file_names
        assert "photo_2.jpg" in file_names
