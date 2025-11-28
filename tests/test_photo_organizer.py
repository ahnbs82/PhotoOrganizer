"""
PhotoOrganizer 메인 오케스트레이터의 테스트
"""
import pytest
import tempfile
import shutil
from datetime import datetime
from pathlib import Path
import sys
import os
from hypothesis import given, strategies as st, settings

# src 디렉토리를 Python 경로에 추가
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from photo_organizer import PhotoOrganizer
from models import PhotoMetadata


class TestPhotoOrganizer:
    """PhotoOrganizer 클래스의 단위 테스트"""
    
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
    
    def test_find_image_files_basic(self, temp_dirs):
        """기본 이미지 파일 검색 테스트"""
        source_dir, target_dir = temp_dirs
        organizer = PhotoOrganizer(Path(source_dir), Path(target_dir))
        
        # 테스트용 이미지 파일 생성
        (Path(source_dir) / "photo1.jpg").write_text("image1")
        (Path(source_dir) / "photo2.png").write_text("image2")
        (Path(source_dir) / "photo3.heic").write_text("image3")
        
        # 이미지 파일 검색
        image_files = organizer._find_image_files()
        
        # 검증: 3개의 이미지 파일이 발견되어야 함
        assert len(image_files) == 3
        
        # 검증: 파일명 확인
        file_names = sorted([f.name for f in image_files])
        assert file_names == ["photo1.jpg", "photo2.png", "photo3.heic"]
    
    def test_find_image_files_recursive(self, temp_dirs):
        """재귀적 이미지 파일 검색 테스트"""
        source_dir, target_dir = temp_dirs
        organizer = PhotoOrganizer(Path(source_dir), Path(target_dir))
        
        # 하위 디렉토리 생성
        sub_dir1 = Path(source_dir) / "subdir1"
        sub_dir2 = Path(source_dir) / "subdir1" / "subdir2"
        sub_dir1.mkdir()
        sub_dir2.mkdir()
        
        # 여러 레벨에 이미지 파일 생성
        (Path(source_dir) / "photo1.jpg").write_text("image1")
        (sub_dir1 / "photo2.jpg").write_text("image2")
        (sub_dir2 / "photo3.jpg").write_text("image3")
        
        # 이미지 파일 검색
        image_files = organizer._find_image_files()
        
        # 검증: 모든 하위 디렉토리의 이미지 파일이 발견되어야 함
        assert len(image_files) == 3
    
    def test_find_image_files_extension_filter(self, temp_dirs):
        """이미지 확장자 필터링 테스트"""
        source_dir, target_dir = temp_dirs
        organizer = PhotoOrganizer(Path(source_dir), Path(target_dir))
        
        # 다양한 확장자의 파일 생성
        (Path(source_dir) / "photo1.jpg").write_text("image1")
        (Path(source_dir) / "photo2.png").write_text("image2")
        (Path(source_dir) / "document.txt").write_text("text")
        (Path(source_dir) / "video.mp4").write_text("video")
        (Path(source_dir) / "photo3.JPEG").write_text("image3")  # 대문자 확장자
        
        # 이미지 파일 검색
        image_files = organizer._find_image_files()
        
        # 검증: 이미지 파일만 발견되어야 함
        assert len(image_files) == 3
        
        # 검증: 파일명 확인
        file_names = sorted([f.name for f in image_files])
        assert file_names == ["photo1.jpg", "photo2.png", "photo3.JPEG"]
    
    def test_find_image_files_empty_directory(self, temp_dirs):
        """빈 디렉토리 처리 테스트"""
        source_dir, target_dir = temp_dirs
        organizer = PhotoOrganizer(Path(source_dir), Path(target_dir))
        
        # 이미지 파일 검색 (빈 디렉토리)
        image_files = organizer._find_image_files()
        
        # 검증: 파일이 없어야 함
        assert len(image_files) == 0
    
    def test_organize_empty_directory(self, temp_dirs):
        """빈 디렉토리 정리 테스트"""
        source_dir, target_dir = temp_dirs
        organizer = PhotoOrganizer(Path(source_dir), Path(target_dir))
        
        # 정리 작업 실행
        stats = organizer.organize()
        
        # 검증: 통계가 모두 0이어야 함
        assert stats['total_files'] == 0
        assert stats['processed_files'] == 0
        assert stats['copied_files'] == 0
        assert stats['folders_created'] == 0
    
    def test_organize_with_progress_callback(self, temp_dirs):
        """진행 상황 콜백 테스트"""
        source_dir, target_dir = temp_dirs
        organizer = PhotoOrganizer(Path(source_dir), Path(target_dir))
        
        # 테스트용 이미지 파일 생성
        (Path(source_dir) / "photo1.jpg").write_text("image1")
        (Path(source_dir) / "photo2.jpg").write_text("image2")
        
        # 진행 상황 추적
        progress_calls = []
        
        def progress_callback(filename, current, total):
            progress_calls.append((filename, current, total))
        
        # 정리 작업 실행 (콜백 포함)
        stats = organizer.organize(progress_callback=progress_callback)
        
        # 검증: 콜백이 호출되었는지 확인
        assert len(progress_calls) > 0
        
        # 검증: 통계 확인
        assert stats['total_files'] == 2
        assert stats['processed_files'] == 2
    
    def test_image_extensions_supported(self, temp_dirs):
        """지원하는 이미지 확장자 테스트"""
        source_dir, target_dir = temp_dirs
        organizer = PhotoOrganizer(Path(source_dir), Path(target_dir))
        
        # 지원하는 모든 확장자로 파일 생성
        extensions = ['.jpg', '.jpeg', '.png', '.heic', '.heif', '.gif', '.bmp', '.tiff', '.tif']
        
        for i, ext in enumerate(extensions):
            (Path(source_dir) / f"photo{i}{ext}").write_text(f"image{i}")
        
        # 이미지 파일 검색
        image_files = organizer._find_image_files()
        
        # 검증: 모든 확장자의 파일이 발견되어야 함
        assert len(image_files) == len(extensions)
    
    def test_organize_statistics_accuracy(self, temp_dirs):
        """작업 통계 정확성 테스트"""
        source_dir, target_dir = temp_dirs
        organizer = PhotoOrganizer(Path(source_dir), Path(target_dir))
        
        # 테스트용 이미지 파일 생성
        num_files = 5
        for i in range(num_files):
            (Path(source_dir) / f"photo{i}.jpg").write_text(f"image{i}")
        
        # 정리 작업 실행
        stats = organizer.organize()
        
        # 검증: 통계가 정확한지 확인
        assert stats['total_files'] == num_files
        assert stats['processed_files'] == num_files
        assert stats['copied_files'] == num_files
        
        # 검증: 실제로 복사된 파일 수 확인
        copied_files = list(Path(target_dir).rglob("*.jpg"))
        assert len(copied_files) == num_files


class TestPhotoOrganizerProperties:
    """PhotoOrganizer의 속성 기반 테스트"""
    
    # Feature: photo-organizer, Property 12: 재귀적 이미지 파일 검색
    # 모든 디렉토리 구조에 대해, 하위 디렉토리를 포함한 모든 이미지 파일이 검색되어야 합니다.
    # **검증: 요구사항 5.3**
    @settings(max_examples=100)
    @given(
        # 디렉토리 구조: 각 요소는 (경로_깊이, 파일명, 확장자) 튜플
        # 깊이는 0-3, 파일명은 영숫자, 확장자는 이미지 또는 비이미지
        file_structure=st.lists(
            st.tuples(
                st.integers(min_value=0, max_value=3),  # 디렉토리 깊이
                st.text(alphabet=st.characters(whitelist_categories=('Lu', 'Ll', 'Nd')), 
                       min_size=1, max_size=10),  # 파일명
                st.sampled_from(['.jpg', '.jpeg', '.png', '.heic', '.gif', '.bmp', 
                               '.txt', '.mp4', '.doc'])  # 확장자 (이미지 + 비이미지)
            ),
            min_size=0,
            max_size=20
        )
    )
    def test_property_recursive_image_search(self, file_structure):
        """속성 12: 재귀적 이미지 파일 검색
        
        모든 디렉토리 구조에 대해, _find_image_files()는 
        하위 디렉토리를 포함한 모든 이미지 파일을 찾아야 합니다.
        """
        # Windows 예약된 장치 이름 (파일명으로 사용 불가)
        RESERVED_NAMES = {
            'CON', 'PRN', 'AUX', 'NUL',
            'COM1', 'COM2', 'COM3', 'COM4', 'COM5', 'COM6', 'COM7', 'COM8', 'COM9',
            'LPT1', 'LPT2', 'LPT3', 'LPT4', 'LPT5', 'LPT6', 'LPT7', 'LPT8', 'LPT9'
        }
        """속성 12: 재귀적 이미지 파일 검색
        
        모든 디렉토리 구조에 대해, _find_image_files()는 
        하위 디렉토리를 포함한 모든 이미지 파일을 찾아야 합니다.
        """
        # 각 테스트 실행마다 새로운 임시 디렉토리 생성
        source_dir = tempfile.mkdtemp()
        target_dir = tempfile.mkdtemp()
        
        try:
            organizer = PhotoOrganizer(Path(source_dir), Path(target_dir))
            
            # 예상되는 이미지 파일 경로 추적 (중복 방지를 위해 set 사용)
            expected_image_files = set()
            
            # 파일 구조 생성
            for depth, filename, extension in file_structure:
                # 파일명이 비어있거나 Windows 예약어이면 건너뛰기
                if not filename.strip() or filename.upper() in RESERVED_NAMES:
                    continue
                
                # 디렉토리 경로 생성
                dir_path = Path(source_dir)
                for i in range(depth):
                    dir_path = dir_path / f"subdir_{i}"
                
                # 디렉토리 생성
                dir_path.mkdir(parents=True, exist_ok=True)
                
                # 파일 생성
                file_path = dir_path / f"{filename}{extension}"
                try:
                    file_path.write_text(f"content_{filename}", encoding='utf-8')
                except Exception as e:
                    # 파일 생성 실패 시 건너뛰기 (예: 잘못된 파일명)
                    continue
                
                # 파일이 실제로 생성되었는지 확인하고, 이미지 파일이면 예상 set에 추가
                if extension.lower() in organizer.IMAGE_EXTENSIONS:
                    if file_path.exists():
                        expected_image_files.add(file_path)
            
            # 이미지 파일 검색
            found_files = organizer._find_image_files()
            
            # 검증: 찾은 파일 수가 예상과 일치해야 함
            assert len(found_files) == len(expected_image_files), \
                f"예상: {len(expected_image_files)}개, 실제: {len(found_files)}개"
            
            # 검증: 모든 예상 파일이 검색 결과에 포함되어야 함
            found_file_set = set(found_files)
            
            assert found_file_set == expected_image_files, \
                f"누락된 파일: {expected_image_files - found_file_set}, " \
                f"추가된 파일: {found_file_set - expected_image_files}"
        
        finally:
            # 테스트 후 정리
            shutil.rmtree(source_dir, ignore_errors=True)
            shutil.rmtree(target_dir, ignore_errors=True)
    
    # Feature: photo-organizer, Property 13: 이미지 확장자 필터링
    # 모든 파일 세트에 대해, 검색 결과는 지정된 이미지 확장자(.jpg, .jpeg, .png, .heic 등)를 가진 파일만 포함해야 합니다.
    # **검증: 요구사항 5.4**
    @settings(max_examples=100)
    @given(
        # 다양한 확장자를 가진 파일 리스트 생성
        files=st.lists(
            st.tuples(
                st.text(alphabet=st.characters(whitelist_categories=('Lu', 'Ll', 'Nd')), 
                       min_size=1, max_size=10),  # 파일명
                st.sampled_from([
                    # 이미지 확장자
                    '.jpg', '.jpeg', '.png', '.heic', '.heif', '.gif', '.bmp', '.tiff', '.tif',
                    '.JPG', '.JPEG', '.PNG', '.HEIC',  # 대문자 버전
                    # 비이미지 확장자
                    '.txt', '.doc', '.docx', '.pdf', '.mp4', '.avi', '.mov', 
                    '.mp3', '.wav', '.zip', '.exe', '.py', '.js', '.html'
                ])
            ),
            min_size=0,
            max_size=30
        )
    )
    def test_property_image_extension_filtering(self, files):
        """속성 13: 이미지 확장자 필터링
        
        모든 파일 세트에 대해, _find_image_files()는 
        지정된 이미지 확장자를 가진 파일만 반환해야 합니다.
        """
        # Windows 예약된 장치 이름 (파일명으로 사용 불가)
        RESERVED_NAMES = {
            'CON', 'PRN', 'AUX', 'NUL',
            'COM1', 'COM2', 'COM3', 'COM4', 'COM5', 'COM6', 'COM7', 'COM8', 'COM9',
            'LPT1', 'LPT2', 'LPT3', 'LPT4', 'LPT5', 'LPT6', 'LPT7', 'LPT8', 'LPT9'
        }
        
        # 각 테스트 실행마다 새로운 임시 디렉토리 생성
        source_dir = tempfile.mkdtemp()
        target_dir = tempfile.mkdtemp()
        
        try:
            organizer = PhotoOrganizer(Path(source_dir), Path(target_dir))
            
            # 예상되는 이미지 파일 추적
            expected_image_files = set()
            
            # 파일 생성
            for filename, extension in files:
                # 파일명이 비어있거나 Windows 예약어이면 건너뛰기
                if not filename.strip() or filename.upper() in RESERVED_NAMES:
                    continue
                
                # 파일 생성
                file_path = Path(source_dir) / f"{filename}{extension}"
                try:
                    file_path.write_text(f"content_{filename}", encoding='utf-8')
                except Exception:
                    # 파일 생성 실패 시 건너뛰기
                    continue
                
                # 파일이 실제로 생성되었는지 확인하고, 이미지 파일이면 예상 set에 추가
                if file_path.exists() and extension.lower() in organizer.IMAGE_EXTENSIONS:
                    expected_image_files.add(file_path)
            
            # 이미지 파일 검색
            found_files = organizer._find_image_files()
            found_file_set = set(found_files)
            
            # 검증 1: 모든 검색된 파일은 이미지 확장자를 가져야 함
            for file_path in found_files:
                assert file_path.suffix.lower() in organizer.IMAGE_EXTENSIONS, \
                    f"비이미지 파일이 검색됨: {file_path}"
            
            # 검증 2: 모든 이미지 파일이 검색되어야 함
            assert found_file_set == expected_image_files, \
                f"누락된 파일: {expected_image_files - found_file_set}, " \
                f"추가된 파일: {found_file_set - expected_image_files}"
            
            # 검증 3: 검색된 파일 수가 예상과 일치해야 함
            assert len(found_files) == len(expected_image_files), \
                f"예상: {len(expected_image_files)}개, 실제: {len(found_files)}개"
        
        finally:
            # 테스트 후 정리
            shutil.rmtree(source_dir, ignore_errors=True)
            shutil.rmtree(target_dir, ignore_errors=True)

    # Feature: photo-organizer, Property 14: 처리 통계 정확성
    # 모든 파일 세트에 대해, 작업 완료 후 보고된 처리 파일 수는 실제로 복사된 파일 수와 일치해야 합니다.
    # **검증: 요구사항 6.3**
    @settings(max_examples=100)
    @given(
        # 다양한 수의 이미지 파일 생성
        num_files=st.integers(min_value=0, max_value=20)
    )
    def test_property_processing_statistics_accuracy(self, num_files):
        """속성 14: 처리 통계 정확성
        
        모든 파일 세트에 대해, organize() 메서드가 반환하는 통계는
        실제로 처리되고 복사된 파일 수와 정확히 일치해야 합니다.
        """
        # 각 테스트 실행마다 새로운 임시 디렉토리 생성
        source_dir = tempfile.mkdtemp()
        target_dir = tempfile.mkdtemp()
        
        try:
            organizer = PhotoOrganizer(Path(source_dir), Path(target_dir))
            
            # 테스트용 이미지 파일 생성
            for i in range(num_files):
                file_path = Path(source_dir) / f"photo_{i}.jpg"
                file_path.write_text(f"image_content_{i}", encoding='utf-8')
            
            # 정리 작업 실행
            stats = organizer.organize()
            
            # 실제로 복사된 파일 수 확인
            copied_files = list(Path(target_dir).rglob("*.jpg"))
            actual_copied_count = len(copied_files)
            
            # 검증 1: 보고된 total_files가 실제 파일 수와 일치해야 함
            assert stats['total_files'] == num_files, \
                f"total_files 불일치: 예상 {num_files}, 실제 {stats['total_files']}"
            
            # 검증 2: 보고된 processed_files가 실제 처리된 파일 수와 일치해야 함
            # (EXIF 추출 실패가 없다면 total_files와 같아야 함)
            assert stats['processed_files'] == num_files, \
                f"processed_files 불일치: 예상 {num_files}, 실제 {stats['processed_files']}"
            
            # 검증 3: 보고된 copied_files가 실제로 복사된 파일 수와 일치해야 함
            assert stats['copied_files'] == actual_copied_count, \
                f"copied_files 불일치: 보고된 {stats['copied_files']}, 실제 {actual_copied_count}"
            
            # 검증 4: copied_files는 processed_files와 같아야 함 (복사 실패가 없다면)
            assert stats['copied_files'] == stats['processed_files'], \
                f"copied_files와 processed_files 불일치: " \
                f"copied={stats['copied_files']}, processed={stats['processed_files']}"
            
            # 검증 5: folders_created는 0 이상이어야 함
            assert stats['folders_created'] >= 0, \
                f"folders_created는 음수일 수 없음: {stats['folders_created']}"
            
            # 검증 6: 파일이 있으면 최소 1개 이상의 폴더가 생성되어야 함
            if num_files > 0:
                assert stats['folders_created'] >= 1, \
                    f"파일이 {num_files}개 있는데 폴더가 생성되지 않음"
        
        finally:
            # 테스트 후 정리
            shutil.rmtree(source_dir, ignore_errors=True)
            shutil.rmtree(target_dir, ignore_errors=True)
