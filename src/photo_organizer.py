"""
전체 사진 정리 작업을 조율하는 메인 오케스트레이터
"""
import logging
from pathlib import Path
from typing import Callable, List, Optional

from models import PhotoMetadata
from exif_reader import ExifReader
from geocoder import Geocoder
from location_grouper import LocationGrouper
from file_organizer import FileOrganizer


# 로깅 설정
logger = logging.getLogger(__name__)


class PhotoOrganizer:
    """전체 사진 정리 작업을 조율하는 메인 클래스
    
    소스 디렉토리에서 이미지 파일을 찾아 메타데이터를 추출하고,
    날짜와 장소별로 그룹화한 후 대상 디렉토리에 복사합니다.
    """
    
    # 지원하는 이미지 확장자
    IMAGE_EXTENSIONS = {'.jpg', '.jpeg', '.png', '.heic', '.heif', '.gif', '.bmp', '.tiff', '.tif'}
    
    def __init__(self, 
                 source_dir: Path, 
                 target_dir: Path, 
                 distance_threshold: float = 500.0,
                 use_admin_area_grouping: bool = False,
                 cache_file: Optional[Path] = None,
                 dry_run: bool = False):
        """PhotoOrganizer를 초기화합니다.
        
        Args:
            source_dir: 정리할 사진이 있는 소스 디렉토리
            target_dir: 정리된 사진을 복사할 대상 디렉토리
            distance_threshold: 동일 장소로 판단할 거리 임계값 (미터, 기본값: 500)
            use_admin_area_grouping: 행정 구역 기반 통합 활성화 여부 (기본값: False)
            cache_file: 지오코딩 캐시 파일 경로 (선택사항)
            dry_run: True이면 폴더만 생성하고 사진은 복사하지 않음
            
        Raises:
            FileNotFoundError: 소스 디렉토리가 존재하지 않는 경우
            NotADirectoryError: 소스 경로가 디렉토리가 아닌 경우
        """
        self.source_dir = Path(source_dir)
        self.target_dir = Path(target_dir)
        self.dry_run = dry_run
        
        # 소스 디렉토리 검증
        if not self.source_dir.exists():
            logger.error(f"소스 디렉토리를 찾을 수 없습니다: {self.source_dir}")
            raise FileNotFoundError(f"소스 디렉토리를 찾을 수 없습니다: {self.source_dir}")
        
        if not self.source_dir.is_dir():
            logger.error(f"소스 경로가 디렉토리가 아닙니다: {self.source_dir}")
            raise NotADirectoryError(f"소스 경로가 디렉토리가 아닙니다: {self.source_dir}")
        
        # 컴포넌트 초기화
        try:
            self.exif_reader = ExifReader()
            self.geocoder = Geocoder(cache_file=cache_file)
            self.grouper = LocationGrouper(
                distance_threshold_meters=distance_threshold,
                use_admin_area_grouping=use_admin_area_grouping
            )
            self.file_organizer = FileOrganizer(target_dir=target_dir)
            logger.info("PhotoOrganizer 초기화 완료")
        except Exception as e:
            logger.error(f"PhotoOrganizer 초기화 실패: {e}")
            raise
    
    def organize(self, progress_callback: Optional[Callable[[str, int, int], None]] = None) -> dict:
        """전체 정리 작업을 실행합니다.
        
        1. 소스 디렉토리에서 이미지 파일 검색
        2. 각 이미지에서 메타데이터 추출
        3. GPS 좌표를 주소로 변환
        4. 날짜와 장소별로 그룹화
        5. 대상 디렉토리에 복사
        
        Args:
            progress_callback: 진행 상황 콜백 함수
                              (현재_파일명: str, 처리된_수: int, 전체_수: int) -> None
        
        Returns:
            dict: 작업 통계
                - total_files: 전체 파일 수
                - processed_files: 처리된 파일 수
                - copied_files: 복사된 파일 수
                - folders_created: 생성된 폴더 수
        """
        logger.info(f"사진 정리 작업 시작: {self.source_dir} -> {self.target_dir}")
        
        # 1. 이미지 파일 검색
        logger.info("이미지 파일 검색 중...")
        image_files = self._find_image_files()
        total_files = len(image_files)
        
        if total_files == 0:
            logger.warning("이미지 파일을 찾을 수 없습니다.")
            return {
                'total_files': 0,
                'processed_files': 0,
                'copied_files': 0,
                'folders_created': 0
            }
        
        logger.info(f"총 {total_files}개의 이미지 파일을 찾았습니다.")
        
        # 2. 메타데이터 추출
        logger.info("메타데이터 추출 중...")
        photos = self._extract_all_metadata(image_files, progress_callback)
        
        # 3. GPS 좌표를 주소로 변환
        logger.info("GPS 좌표를 주소로 변환 중...")
        self._geocode_photos(photos, progress_callback)
        
        # 4. 날짜와 장소별로 그룹화
        logger.info("사진 그룹화 중...")
        grouped_photos = self.grouper.group_photos(photos)
        
        # 폴더 수 계산
        folders_created = sum(len(groups) for groups in grouped_photos.values())
        
        # 5. 파일 복사
        if self.dry_run:
            logger.info("[DRY-RUN] 폴더 구조만 생성하고 파일은 복사하지 않습니다.")
            # dry-run 모드에서는 폴더만 생성
            copied_files = self.file_organizer.organize_photos(grouped_photos, dry_run=True)
        else:
            logger.info("파일 복사 중...")
            copied_files = self.file_organizer.organize_photos(grouped_photos)
        
        logger.info(f"작업 완료: {copied_files}개 파일 복사, {folders_created}개 폴더 생성")
        
        return {
            'total_files': total_files,
            'processed_files': len(photos),
            'copied_files': copied_files,
            'folders_created': folders_created
        }
    
    def _find_image_files(self) -> List[Path]:
        """소스 디렉토리에서 이미지 파일을 재귀적으로 검색합니다.
        
        하위 디렉토리를 포함하여 모든 이미지 파일을 찾습니다.
        지원하는 확장자: .jpg, .jpeg, .png, .heic, .heif, .gif, .bmp, .tiff, .tif
        
        Returns:
            List[Path]: 이미지 파일 경로 리스트
        """
        image_files = []
        
        # 재귀적으로 모든 파일 검색
        for file_path in self.source_dir.rglob('*'):
            # 파일인지 확인
            if not file_path.is_file():
                continue
            
            # 확장자 확인 (대소문자 구분 없음)
            if file_path.suffix.lower() in self.IMAGE_EXTENSIONS:
                image_files.append(file_path)
        
        return image_files
    
    def _extract_all_metadata(self, 
                             image_files: List[Path], 
                             progress_callback: Optional[Callable[[str, int, int], None]]) -> List[PhotoMetadata]:
        """모든 이미지에서 메타데이터를 추출합니다.
        
        Args:
            image_files: 이미지 파일 경로 리스트
            progress_callback: 진행 상황 콜백 함수
        
        Returns:
            List[PhotoMetadata]: 추출된 메타데이터 리스트
        """
        photos = []
        failed_count = 0
        total = len(image_files)
        
        for idx, image_path in enumerate(image_files, 1):
            try:
                # 진행 상황 콜백 호출
                if progress_callback:
                    progress_callback(str(image_path.name), idx, total)
                
                # 메타데이터 추출
                metadata = self.exif_reader.extract_metadata(image_path)
                photos.append(metadata)
                
            except (FileNotFoundError, PermissionError) as e:
                # 파일 접근 오류
                logger.error(f"파일 접근 실패: {image_path}, 오류: {e}")
                failed_count += 1
                continue
            except Exception as e:
                # 기타 오류
                logger.error(f"메타데이터 추출 실패: {image_path}, 오류: {type(e).__name__}: {e}")
                failed_count += 1
                continue
        
        if failed_count > 0:
            logger.warning(f"메타데이터 추출 실패: {failed_count}개 파일")
        
        return photos
    
    def _geocode_photos(self, 
                       photos: List[PhotoMetadata], 
                       progress_callback: Optional[Callable[[str, int, int], None]]) -> None:
        """사진의 GPS 좌표를 주소로 변환합니다.
        
        PhotoMetadata의 location_name 필드를 업데이트합니다.
        
        Args:
            photos: 메타데이터 리스트
            progress_callback: 진행 상황 콜백 함수
        """
        total = len(photos)
        failed_count = 0
        
        for idx, photo in enumerate(photos, 1):
            try:
                # 진행 상황 콜백 호출
                if progress_callback:
                    progress_callback(f"지오코딩: {photo.file_path.name}", idx, total)
                
                # GPS 좌표가 있으면 주소로 변환
                if photo.gps_coords:
                    photo.location_name = self.geocoder.coords_to_address(photo.gps_coords)
                else:
                    photo.location_name = None
                    
            except Exception as e:
                # 오류 발생 시 로그에 기록하고 계속 진행
                logger.error(f"지오코딩 실패: {photo.file_path}, 오류: {type(e).__name__}: {e}")
                photo.location_name = None
                failed_count += 1
                continue
        
        if failed_count > 0:
            logger.warning(f"지오코딩 실패: {failed_count}개 파일")
