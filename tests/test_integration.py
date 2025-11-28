"""
엔드투엔드 통합 테스트
전체 사진 정리 프로세스를 검증합니다.
"""
import pytest
import tempfile
import shutil
from datetime import datetime
from pathlib import Path
import sys
import os
from PIL import Image
from PIL.ExifTags import TAGS, GPSTAGS

# src 디렉토리를 Python 경로에 추가
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from photo_organizer import PhotoOrganizer


class TestEndToEndIntegration:
    """엔드투엔드 통합 테스트
    
    전체 사진 정리 프로세스를 실제 이미지 파일로 테스트합니다.
    """
    
    @pytest.fixture
    def temp_dirs(self):
        """테스트용 임시 디렉토리 생성"""
        source_dir = tempfile.mkdtemp()
        target_dir = tempfile.mkdtemp()
        
        yield source_dir, target_dir
        
        # 테스트 후 정리
        shutil.rmtree(source_dir, ignore_errors=True)
        shutil.rmtree(target_dir, ignore_errors=True)
    
    def _create_test_image_with_exif(self, 
                                     file_path: Path, 
                                     datetime_str: str = "2024:11:20 10:30:00",
                                     gps_coords: tuple = None):
        """EXIF 데이터를 포함한 테스트 이미지를 생성합니다.
        
        Args:
            file_path: 생성할 이미지 파일 경로
            datetime_str: EXIF 날짜 문자열 (YYYY:MM:DD HH:MM:SS 형식)
            gps_coords: GPS 좌표 (latitude, longitude) 또는 None
        """
        import piexif
        
        # 간단한 이미지 생성 (100x100 빨간색)
        img = Image.new('RGB', (100, 100), color='red')
        
        exif_dict = {
            "0th": {},
            "Exif": {},
            "GPS": {},
            "1st": {},
            "thumbnail": None
        }
        
        # 날짜 정보 추가
        exif_dict["Exif"][piexif.ExifIFD.DateTimeOriginal] = datetime_str.encode()
        exif_dict["0th"][piexif.ImageIFD.DateTime] = datetime_str.encode()
        
        # GPS 정보 추가 (있는 경우)
        if gps_coords:
            lat, lon = gps_coords
            
            # 위도 변환
            lat_deg = int(abs(lat))
            lat_min = int((abs(lat) - lat_deg) * 60)
            lat_sec = int(((abs(lat) - lat_deg) * 60 - lat_min) * 60 * 100)
            
            # 경도 변환
            lon_deg = int(abs(lon))
            lon_min = int((abs(lon) - lon_deg) * 60)
            lon_sec = int(((abs(lon) - lon_deg) * 60 - lon_min) * 60 * 100)
            
            exif_dict["GPS"][piexif.GPSIFD.GPSLatitude] = [(lat_deg, 1), (lat_min, 1), (lat_sec, 100)]
            exif_dict["GPS"][piexif.GPSIFD.GPSLatitudeRef] = b'N' if lat >= 0 else b'S'
            exif_dict["GPS"][piexif.GPSIFD.GPSLongitude] = [(lon_deg, 1), (lon_min, 1), (lon_sec, 100)]
            exif_dict["GPS"][piexif.GPSIFD.GPSLongitudeRef] = b'E' if lon >= 0 else b'W'
        
        # EXIF 데이터를 바이트로 변환
        exif_bytes = piexif.dump(exif_dict)
        
        # 이미지 저장
        img.save(str(file_path), "JPEG", exif=exif_bytes)
    
    def test_complete_workflow_with_gps(self, temp_dirs):
        """GPS 정보가 있는 사진의 전체 워크플로우 테스트
        
        시나리오:
        1. 여러 날짜, 여러 장소의 사진 생성
        2. 전체 정리 작업 실행
        3. 폴더 구조 검증
        4. 복사된 파일 검증
        """
        source_dir, target_dir = temp_dirs
        
        # 테스트 이미지 생성
        # 날짜 1: 11월 20일, 장소 A (서울)
        self._create_test_image_with_exif(
            Path(source_dir) / "photo1.jpg",
            "2024:11:20 09:00:00",
            (37.5665, 126.9780)  # 서울
        )
        self._create_test_image_with_exif(
            Path(source_dir) / "photo2.jpg",
            "2024:11:20 09:30:00",
            (37.5665, 126.9780)  # 서울 (같은 장소)
        )
        
        # 날짜 1: 11월 20일, 장소 B (부산)
        self._create_test_image_with_exif(
            Path(source_dir) / "photo3.jpg",
            "2024:11:20 14:00:00",
            (35.1796, 129.0756)  # 부산
        )
        
        # 날짜 2: 11월 21일, 장소 C (제주)
        self._create_test_image_with_exif(
            Path(source_dir) / "photo4.jpg",
            "2024:11:21 10:00:00",
            (33.4996, 126.5312)  # 제주
        )
        
        # PhotoOrganizer 실행
        organizer = PhotoOrganizer(
            Path(source_dir), 
            Path(target_dir),
            distance_threshold=100.0
        )
        
        stats = organizer.organize()
        
        # 통계 검증
        assert stats['total_files'] == 4, "전체 파일 수가 4개여야 함"
        assert stats['processed_files'] == 4, "처리된 파일 수가 4개여야 함"
        assert stats['copied_files'] == 4, "복사된 파일 수가 4개여야 함"
        assert stats['folders_created'] >= 2, "최소 2개 이상의 폴더가 생성되어야 함"
        
        # 폴더 구조 검증
        target_path = Path(target_dir)
        
        # 날짜 폴더 확인
        date_folders = [d for d in target_path.iterdir() if d.is_dir()]
        assert len(date_folders) >= 2, "최소 2개의 날짜 폴더가 있어야 함"
        
        # 날짜 폴더명 형식 확인 (MMDD)
        for date_folder in date_folders:
            assert len(date_folder.name) == 4, f"날짜 폴더명이 4자리여야 함: {date_folder.name}"
            assert date_folder.name.isdigit(), f"날짜 폴더명이 숫자여야 함: {date_folder.name}"
        
        # 복사된 파일 확인
        copied_files = list(target_path.rglob("*.jpg"))
        assert len(copied_files) == 4, "4개의 파일이 복사되어야 함"
        
        # 원본 파일 보존 확인
        source_files = list(Path(source_dir).glob("*.jpg"))
        assert len(source_files) == 4, "원본 파일이 보존되어야 함"
    
    def test_complete_workflow_without_gps(self, temp_dirs):
        """GPS 정보가 없는 사진의 전체 워크플로우 테스트
        
        시나리오:
        1. GPS 정보가 없는 사진 생성
        2. 전체 정리 작업 실행
        3. "위치정보없음" 폴더 생성 확인
        """
        source_dir, target_dir = temp_dirs
        
        # GPS 정보 없는 테스트 이미지 생성
        self._create_test_image_with_exif(
            Path(source_dir) / "photo1.jpg",
            "2024:11:20 10:00:00",
            None  # GPS 정보 없음
        )
        self._create_test_image_with_exif(
            Path(source_dir) / "photo2.jpg",
            "2024:11:20 11:00:00",
            None  # GPS 정보 없음
        )
        
        # PhotoOrganizer 실행
        organizer = PhotoOrganizer(
            Path(source_dir), 
            Path(target_dir)
        )
        
        stats = organizer.organize()
        
        # 통계 검증
        assert stats['total_files'] == 2
        assert stats['processed_files'] == 2
        assert stats['copied_files'] == 2
        
        # "위치정보없음" 폴더 확인
        target_path = Path(target_dir)
        all_folders = list(target_path.rglob("*위치정보없음*"))
        assert len(all_folders) > 0, "위치정보없음 폴더가 생성되어야 함"
    
    def test_complete_workflow_with_subdirectories(self, temp_dirs):
        """하위 디렉토리가 있는 소스의 전체 워크플로우 테스트
        
        시나리오:
        1. 여러 하위 디렉토리에 사진 생성
        2. 재귀적 검색 및 정리 작업 실행
        3. 모든 사진이 처리되었는지 확인
        """
        source_dir, target_dir = temp_dirs
        
        # 하위 디렉토리 생성
        sub_dir1 = Path(source_dir) / "vacation"
        sub_dir2 = Path(source_dir) / "vacation" / "day1"
        sub_dir1.mkdir()
        sub_dir2.mkdir()
        
        # 여러 레벨에 이미지 생성
        self._create_test_image_with_exif(
            Path(source_dir) / "photo1.jpg",
            "2024:11:20 10:00:00"
        )
        self._create_test_image_with_exif(
            sub_dir1 / "photo2.jpg",
            "2024:11:20 11:00:00"
        )
        self._create_test_image_with_exif(
            sub_dir2 / "photo3.jpg",
            "2024:11:20 12:00:00"
        )
        
        # PhotoOrganizer 실행
        organizer = PhotoOrganizer(
            Path(source_dir), 
            Path(target_dir)
        )
        
        stats = organizer.organize()
        
        # 모든 사진이 처리되었는지 확인
        assert stats['total_files'] == 3, "하위 디렉토리의 모든 파일이 검색되어야 함"
        assert stats['processed_files'] == 3
        assert stats['copied_files'] == 3
    
    def test_complete_workflow_with_mixed_extensions(self, temp_dirs):
        """다양한 확장자의 파일이 섞인 소스의 전체 워크플로우 테스트
        
        시나리오:
        1. 이미지와 비이미지 파일 혼합 생성
        2. 이미지 파일만 처리되는지 확인
        """
        source_dir, target_dir = temp_dirs
        
        # 이미지 파일 생성
        self._create_test_image_with_exif(
            Path(source_dir) / "photo1.jpg",
            "2024:11:20 10:00:00"
        )
        self._create_test_image_with_exif(
            Path(source_dir) / "photo2.png",
            "2024:11:20 11:00:00"
        )
        
        # 비이미지 파일 생성
        (Path(source_dir) / "document.txt").write_text("text file")
        (Path(source_dir) / "video.mp4").write_text("video file")
        
        # PhotoOrganizer 실행
        organizer = PhotoOrganizer(
            Path(source_dir), 
            Path(target_dir)
        )
        
        stats = organizer.organize()
        
        # 이미지 파일만 처리되었는지 확인
        assert stats['total_files'] == 2, "이미지 파일만 검색되어야 함"
        assert stats['processed_files'] == 2
        assert stats['copied_files'] == 2
    
    def test_complete_workflow_with_duplicate_filenames(self, temp_dirs):
        """중복 파일명 처리를 포함한 전체 워크플로우 테스트
        
        시나리오:
        1. 동일한 파일명의 사진을 같은 그룹에 생성
        2. 중복 파일명이 올바르게 처리되는지 확인
        """
        source_dir, target_dir = temp_dirs
        
        # 하위 디렉토리에 동일한 파일명 생성
        sub_dir = Path(source_dir) / "folder1"
        sub_dir.mkdir()
        
        # 같은 날짜, 같은 시간대의 사진 (같은 그룹에 속함)
        self._create_test_image_with_exif(
            Path(source_dir) / "photo.jpg",
            "2024:11:20 10:00:00"
        )
        self._create_test_image_with_exif(
            sub_dir / "photo.jpg",
            "2024:11:20 10:05:00"
        )
        
        # PhotoOrganizer 실행
        organizer = PhotoOrganizer(
            Path(source_dir), 
            Path(target_dir)
        )
        
        stats = organizer.organize()
        
        # 두 파일 모두 복사되었는지 확인
        assert stats['copied_files'] == 2, "중복 파일명이 처리되어 2개 파일이 복사되어야 함"
        
        # 대상 디렉토리에서 파일 확인
        target_path = Path(target_dir)
        copied_files = list(target_path.rglob("photo*.jpg"))
        assert len(copied_files) == 2, "2개의 파일이 있어야 함"
        
        # 파일명이 다른지 확인 (하나는 photo.jpg, 다른 하나는 photo_1.jpg 등)
        file_names = [f.name for f in copied_files]
        assert len(set(file_names)) == 2, "파일명이 서로 달라야 함"
    
    def test_complete_workflow_with_progress_callback(self, temp_dirs):
        """진행 상황 콜백을 포함한 전체 워크플로우 테스트
        
        시나리오:
        1. 여러 사진 생성
        2. 진행 상황 콜백이 올바르게 호출되는지 확인
        """
        source_dir, target_dir = temp_dirs
        
        # 테스트 이미지 생성
        for i in range(5):
            self._create_test_image_with_exif(
                Path(source_dir) / f"photo{i}.jpg",
                f"2024:11:20 {10+i:02d}:00:00"
            )
        
        # 진행 상황 추적
        progress_calls = []
        
        def progress_callback(filename, current, total):
            progress_calls.append((filename, current, total))
        
        # PhotoOrganizer 실행
        organizer = PhotoOrganizer(
            Path(source_dir), 
            Path(target_dir)
        )
        
        stats = organizer.organize(progress_callback=progress_callback)
        
        # 콜백이 호출되었는지 확인
        assert len(progress_calls) > 0, "진행 상황 콜백이 호출되어야 함"
        
        # 통계 확인
        assert stats['total_files'] == 5
        assert stats['processed_files'] == 5
        assert stats['copied_files'] == 5
    
    def test_complete_workflow_empty_source(self, temp_dirs):
        """빈 소스 디렉토리의 전체 워크플로우 테스트
        
        시나리오:
        1. 빈 소스 디렉토리
        2. 오류 없이 처리되는지 확인
        """
        source_dir, target_dir = temp_dirs
        
        # PhotoOrganizer 실행 (빈 디렉토리)
        organizer = PhotoOrganizer(
            Path(source_dir), 
            Path(target_dir)
        )
        
        stats = organizer.organize()
        
        # 통계가 모두 0인지 확인
        assert stats['total_files'] == 0
        assert stats['processed_files'] == 0
        assert stats['copied_files'] == 0
        assert stats['folders_created'] == 0
    
    def test_complete_workflow_with_different_distance_thresholds(self, temp_dirs):
        """다양한 거리 임계값으로 전체 워크플로우 테스트
        
        시나리오:
        1. 가까운 거리의 GPS 좌표를 가진 사진 생성
        2. 다른 거리 임계값으로 그룹화 결과가 달라지는지 확인
        """
        source_dir, target_dir = temp_dirs
        
        # 가까운 거리의 GPS 좌표 (약 50m 차이)
        self._create_test_image_with_exif(
            Path(source_dir) / "photo1.jpg",
            "2024:11:20 10:00:00",
            (37.5665, 126.9780)
        )
        self._create_test_image_with_exif(
            Path(source_dir) / "photo2.jpg",
            "2024:11:20 10:05:00",
            (37.5670, 126.9785)  # 약 50m 차이
        )
        
        # 임계값 100m로 실행 (같은 그룹)
        organizer1 = PhotoOrganizer(
            Path(source_dir), 
            Path(target_dir),
            distance_threshold=100.0
        )
        stats1 = organizer1.organize()
        
        # 대상 디렉토리 정리
        shutil.rmtree(target_dir, ignore_errors=True)
        target_dir_new = tempfile.mkdtemp()
        
        try:
            # 임계값 10m로 실행 (다른 그룹)
            organizer2 = PhotoOrganizer(
                Path(source_dir), 
                Path(target_dir_new),
                distance_threshold=10.0
            )
            stats2 = organizer2.organize()
            
            # 임계값에 따라 폴더 수가 달라져야 함
            # 100m: 1개 그룹, 10m: 2개 그룹
            assert stats1['folders_created'] <= stats2['folders_created'], \
                "거리 임계값이 작을수록 더 많은 그룹이 생성되어야 함"
        
        finally:
            shutil.rmtree(target_dir_new, ignore_errors=True)
    
    def test_folder_structure_format(self, temp_dirs):
        """생성된 폴더 구조 형식 검증
        
        시나리오:
        1. 사진 생성 및 정리
        2. 폴더명 형식이 올바른지 확인 (MMDD/HHMM~HHMM_장소명)
        """
        source_dir, target_dir = temp_dirs
        
        # 테스트 이미지 생성
        self._create_test_image_with_exif(
            Path(source_dir) / "photo1.jpg",
            "2024:11:20 09:30:00",
            (37.5665, 126.9780)
        )
        
        # PhotoOrganizer 실행
        organizer = PhotoOrganizer(
            Path(source_dir), 
            Path(target_dir)
        )
        
        stats = organizer.organize()
        
        # 폴더 구조 확인
        target_path = Path(target_dir)
        
        # 날짜 폴더 확인
        date_folders = [d for d in target_path.iterdir() if d.is_dir()]
        assert len(date_folders) > 0, "날짜 폴더가 생성되어야 함"
        
        # 날짜 폴더명 형식 확인 (MMDD)
        date_folder = date_folders[0]
        assert len(date_folder.name) == 4, "날짜 폴더명이 4자리여야 함"
        assert date_folder.name == "1120", "날짜 폴더명이 1120이어야 함"
        
        # 시간 그룹 폴더 확인
        time_folders = [d for d in date_folder.iterdir() if d.is_dir()]
        assert len(time_folders) > 0, "시간 그룹 폴더가 생성되어야 함"
        
        # 시간 그룹 폴더명 형식 확인 (HHMM~HHMM_장소명)
        time_folder = time_folders[0]
        assert "~" in time_folder.name, "시간 그룹 폴더명에 ~가 있어야 함"
        assert "_" in time_folder.name, "시간 그룹 폴더명에 _가 있어야 함"


class TestPerformance:
    """성능 테스트
    
    대용량 이미지 세트 처리와 메모리 사용량을 테스트합니다.
    """
    
    @pytest.fixture
    def temp_dirs(self):
        """테스트용 임시 디렉토리 생성"""
        source_dir = tempfile.mkdtemp()
        target_dir = tempfile.mkdtemp()
        
        yield source_dir, target_dir
        
        # 테스트 후 정리
        shutil.rmtree(source_dir, ignore_errors=True)
        shutil.rmtree(target_dir, ignore_errors=True)
    
    def _create_test_image_with_exif(self, 
                                     file_path: Path, 
                                     datetime_str: str = "2024:11:20 10:30:00",
                                     gps_coords: tuple = None):
        """EXIF 데이터를 포함한 테스트 이미지를 생성합니다."""
        import piexif
        
        # 간단한 이미지 생성 (100x100)
        img = Image.new('RGB', (100, 100), color='red')
        
        exif_dict = {
            "0th": {},
            "Exif": {},
            "GPS": {},
            "1st": {},
            "thumbnail": None
        }
        
        # 날짜 정보 추가
        exif_dict["Exif"][piexif.ExifIFD.DateTimeOriginal] = datetime_str.encode()
        exif_dict["0th"][piexif.ImageIFD.DateTime] = datetime_str.encode()
        
        # GPS 정보 추가 (있는 경우)
        if gps_coords:
            lat, lon = gps_coords
            
            # 위도 변환
            lat_deg = int(abs(lat))
            lat_min = int((abs(lat) - lat_deg) * 60)
            lat_sec = int(((abs(lat) - lat_deg) * 60 - lat_min) * 60 * 100)
            
            # 경도 변환
            lon_deg = int(abs(lon))
            lon_min = int((abs(lon) - lon_deg) * 60)
            lon_sec = int(((abs(lon) - lon_deg) * 60 - lon_min) * 60 * 100)
            
            exif_dict["GPS"][piexif.GPSIFD.GPSLatitude] = [(lat_deg, 1), (lat_min, 1), (lat_sec, 100)]
            exif_dict["GPS"][piexif.GPSIFD.GPSLatitudeRef] = b'N' if lat >= 0 else b'S'
            exif_dict["GPS"][piexif.GPSIFD.GPSLongitude] = [(lon_deg, 1), (lon_min, 1), (lon_sec, 100)]
            exif_dict["GPS"][piexif.GPSIFD.GPSLongitudeRef] = b'E' if lon >= 0 else b'W'
        
        # EXIF 데이터를 바이트로 변환
        exif_bytes = piexif.dump(exif_dict)
        
        # 이미지 저장
        img.save(str(file_path), "JPEG", exif=exif_bytes)
    
    def test_large_image_set_processing(self, temp_dirs):
        """대용량 이미지 세트 처리 테스트
        
        시나리오:
        1. 100개 이상의 이미지 파일 생성
        2. 전체 처리 시간 측정
        3. 모든 파일이 성공적으로 처리되는지 확인
        """
        import time
        
        source_dir, target_dir = temp_dirs
        
        # 100개의 테스트 이미지 생성
        num_images = 100
        print(f"\n{num_images}개의 테스트 이미지 생성 중...")
        
        # 다양한 날짜와 장소로 이미지 생성
        for i in range(num_images):
            # 날짜: 11월 20일 ~ 11월 24일 (5일)
            day = 20 + (i // 20)
            # 시간: 09:00 ~ 18:00
            hour = 9 + (i % 10)
            minute = (i * 5) % 60
            
            # GPS 좌표: 서울 주변 (약간씩 다른 위치)
            lat = 37.5665 + (i % 10) * 0.001
            lon = 126.9780 + (i % 10) * 0.001
            
            self._create_test_image_with_exif(
                Path(source_dir) / f"photo_{i:03d}.jpg",
                f"2024:11:{day:02d} {hour:02d}:{minute:02d}:00",
                (lat, lon)
            )
        
        print(f"{num_images}개의 이미지 생성 완료")
        
        # 처리 시작 시간 기록
        start_time = time.time()
        
        # PhotoOrganizer 실행
        organizer = PhotoOrganizer(
            Path(source_dir), 
            Path(target_dir),
            distance_threshold=100.0
        )
        
        stats = organizer.organize()
        
        # 처리 종료 시간 기록
        end_time = time.time()
        elapsed_time = end_time - start_time
        
        # 성능 통계 출력
        print(f"\n=== 성능 통계 ===")
        print(f"총 처리 시간: {elapsed_time:.2f}초")
        print(f"처리된 파일 수: {stats['processed_files']}")
        print(f"복사된 파일 수: {stats['copied_files']}")
        print(f"생성된 폴더 수: {stats['folders_created']}")
        print(f"파일당 평균 처리 시간: {elapsed_time / num_images:.3f}초")
        
        # 검증
        assert stats['total_files'] == num_images, f"전체 파일 수가 {num_images}개여야 함"
        assert stats['processed_files'] == num_images, f"처리된 파일 수가 {num_images}개여야 함"
        assert stats['copied_files'] == num_images, f"복사된 파일 수가 {num_images}개여야 함"
        
        # 성능 기준: 파일당 평균 1초 이내 처리 (느슨한 기준)
        avg_time_per_file = elapsed_time / num_images
        assert avg_time_per_file < 1.0, \
            f"파일당 평균 처리 시간이 너무 깁니다: {avg_time_per_file:.3f}초"
        
        # 복사된 파일 확인
        target_path = Path(target_dir)
        copied_files = list(target_path.rglob("*.jpg"))
        assert len(copied_files) == num_images, f"{num_images}개의 파일이 복사되어야 함"
        
        print(f"\n✓ 대용량 이미지 세트 처리 테스트 통과")
    
    def test_memory_usage_monitoring(self, temp_dirs):
        """메모리 사용량 모니터링 테스트
        
        시나리오:
        1. 처리 전 메모리 사용량 측정
        2. 50개 이미지 처리
        3. 처리 후 메모리 사용량 측정
        4. 메모리 증가량이 합리적인 범위 내인지 확인
        """
        try:
            import psutil
        except ImportError:
            pytest.skip("psutil이 설치되지 않아 메모리 테스트를 건너뜁니다")
        
        import gc
        
        source_dir, target_dir = temp_dirs
        
        # 50개의 테스트 이미지 생성
        num_images = 50
        print(f"\n{num_images}개의 테스트 이미지 생성 중...")
        
        for i in range(num_images):
            day = 20 + (i // 10)
            hour = 9 + (i % 10)
            minute = (i * 5) % 60
            
            lat = 37.5665 + (i % 5) * 0.001
            lon = 126.9780 + (i % 5) * 0.001
            
            self._create_test_image_with_exif(
                Path(source_dir) / f"photo_{i:03d}.jpg",
                f"2024:11:{day:02d} {hour:02d}:{minute:02d}:00",
                (lat, lon)
            )
        
        print(f"{num_images}개의 이미지 생성 완료")
        
        # 가비지 컬렉션 실행
        gc.collect()
        
        # 현재 프로세스 가져오기
        process = psutil.Process()
        
        # 처리 전 메모리 사용량 측정
        memory_before = process.memory_info().rss / 1024 / 1024  # MB 단위
        print(f"\n처리 전 메모리 사용량: {memory_before:.2f} MB")
        
        # PhotoOrganizer 실행
        organizer = PhotoOrganizer(
            Path(source_dir), 
            Path(target_dir),
            distance_threshold=100.0
        )
        
        stats = organizer.organize()
        
        # 가비지 컬렉션 실행
        gc.collect()
        
        # 처리 후 메모리 사용량 측정
        memory_after = process.memory_info().rss / 1024 / 1024  # MB 단위
        print(f"처리 후 메모리 사용량: {memory_after:.2f} MB")
        
        # 메모리 증가량 계산
        memory_increase = memory_after - memory_before
        print(f"메모리 증가량: {memory_increase:.2f} MB")
        
        # 파일당 메모리 사용량
        memory_per_file = memory_increase / num_images
        print(f"파일당 메모리 증가량: {memory_per_file:.3f} MB")
        
        # 검증
        assert stats['processed_files'] == num_images, f"처리된 파일 수가 {num_images}개여야 함"
        assert stats['copied_files'] == num_images, f"복사된 파일 수가 {num_images}개여야 함"
        
        # 메모리 증가량이 합리적인 범위 내인지 확인
        # 50개 파일 처리에 100MB 이상 증가하면 문제가 있을 수 있음
        assert memory_increase < 100.0, \
            f"메모리 증가량이 너무 큽니다: {memory_increase:.2f} MB"
        
        # 파일당 메모리 사용량이 2MB 이하여야 함 (느슨한 기준)
        assert memory_per_file < 2.0, \
            f"파일당 메모리 사용량이 너무 큽니다: {memory_per_file:.3f} MB"
        
        print(f"\n✓ 메모리 사용량 모니터링 테스트 통과")
    
    def test_performance_with_subdirectories(self, temp_dirs):
        """하위 디렉토리가 많은 경우의 성능 테스트
        
        시나리오:
        1. 여러 하위 디렉토리에 이미지 분산 생성
        2. 재귀적 검색 성능 확인
        3. 처리 시간이 합리적인지 확인
        """
        import time
        
        source_dir, target_dir = temp_dirs
        
        # 10개의 하위 디렉토리 생성, 각각 10개의 이미지
        num_subdirs = 10
        images_per_subdir = 10
        total_images = num_subdirs * images_per_subdir
        
        print(f"\n{num_subdirs}개의 하위 디렉토리에 {total_images}개의 이미지 생성 중...")
        
        for subdir_idx in range(num_subdirs):
            subdir = Path(source_dir) / f"folder_{subdir_idx:02d}"
            subdir.mkdir()
            
            for img_idx in range(images_per_subdir):
                i = subdir_idx * images_per_subdir + img_idx
                day = 20 + (i // 20)
                hour = 9 + (i % 10)
                minute = (i * 5) % 60
                
                lat = 37.5665 + (i % 10) * 0.001
                lon = 126.9780 + (i % 10) * 0.001
                
                self._create_test_image_with_exif(
                    subdir / f"photo_{img_idx:03d}.jpg",
                    f"2024:11:{day:02d} {hour:02d}:{minute:02d}:00",
                    (lat, lon)
                )
        
        print(f"{total_images}개의 이미지 생성 완료")
        
        # 처리 시작 시간 기록
        start_time = time.time()
        
        # PhotoOrganizer 실행
        organizer = PhotoOrganizer(
            Path(source_dir), 
            Path(target_dir),
            distance_threshold=100.0
        )
        
        stats = organizer.organize()
        
        # 처리 종료 시간 기록
        end_time = time.time()
        elapsed_time = end_time - start_time
        
        # 성능 통계 출력
        print(f"\n=== 하위 디렉토리 성능 통계 ===")
        print(f"총 처리 시간: {elapsed_time:.2f}초")
        print(f"처리된 파일 수: {stats['processed_files']}")
        print(f"복사된 파일 수: {stats['copied_files']}")
        print(f"파일당 평균 처리 시간: {elapsed_time / total_images:.3f}초")
        
        # 검증
        assert stats['total_files'] == total_images, f"전체 파일 수가 {total_images}개여야 함"
        assert stats['processed_files'] == total_images, f"처리된 파일 수가 {total_images}개여야 함"
        assert stats['copied_files'] == total_images, f"복사된 파일 수가 {total_images}개여야 함"
        
        # 성능 기준: 파일당 평균 1초 이내 처리
        avg_time_per_file = elapsed_time / total_images
        assert avg_time_per_file < 1.0, \
            f"파일당 평균 처리 시간이 너무 깁니다: {avg_time_per_file:.3f}초"
        
        print(f"\n✓ 하위 디렉토리 성능 테스트 통과")
