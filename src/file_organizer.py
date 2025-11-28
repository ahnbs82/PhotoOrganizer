"""
파일 복사 및 폴더 구조 생성을 담당하는 컴포넌트
"""
import shutil
import logging
import os
from pathlib import Path
from typing import Dict, List

from models import PhotoGroup


# 로깅 설정
logger = logging.getLogger(__name__)


class FileOrganizer:
    """파일 복사 및 폴더 구조 생성을 담당하는 클래스
    
    그룹화된 사진들을 날짜/시간대_장소 폴더 구조로 복사합니다.
    원본 파일은 보존되며, 중복 파일명은 자동으로 처리됩니다.
    """
    
    def __init__(self, target_dir: Path):
        """FileOrganizer를 초기화합니다.
        
        Args:
            target_dir: 사진을 복사할 대상 디렉토리
            
        Raises:
            PermissionError: 대상 디렉토리에 쓰기 권한이 없는 경우
        """
        self.target_dir = Path(target_dir)
        
        # 대상 디렉토리 생성 시도
        try:
            self.target_dir.mkdir(parents=True, exist_ok=True)
            logger.info(f"대상 디렉토리 준비 완료: {self.target_dir}")
        except PermissionError as e:
            logger.error(f"대상 디렉토리 생성 권한이 없습니다: {self.target_dir}")
            raise
        except OSError as e:
            logger.error(f"대상 디렉토리 생성 실패: {self.target_dir}, 오류: {e}")
            raise
    
    def organize_photos(self, grouped_photos: Dict[str, List[PhotoGroup]], dry_run: bool = False) -> int:
        """그룹화된 사진을 폴더 구조에 맞게 복사합니다.
        
        날짜별 폴더를 생성하고, 각 날짜 내에 시간대_장소 하위 폴더를 만들어
        사진을 복사합니다. 원본 파일은 보존됩니다.
        
        Args:
            grouped_photos: 날짜별로 그룹화된 사진들
                           Dict[날짜문자열, List[PhotoGroup]]
            dry_run: True이면 폴더만 생성하고 파일은 복사하지 않음
        
        Returns:
            int: 성공적으로 복사된 파일 수
        """
        copied_count = 0
        failed_count = 0
        
        for date_str, groups in grouped_photos.items():
            for group in groups:
                try:
                    # 폴더 구조 생성
                    target_folder = self._create_folder_structure(date_str, group)
                    
                    # dry-run 모드에서는 폴더만 생성
                    if dry_run:
                        copied_count += len(group.photos)
                        continue
                    
                    # 그룹 내 모든 사진 복사
                    for photo in group.photos:
                        try:
                            if self._copy_photo(photo.file_path, target_folder):
                                copied_count += 1
                        except PermissionError as e:
                            logger.error(f"파일 접근 권한 없음: {photo.file_path}, 오류: {e}")
                            failed_count += 1
                            continue
                        except OSError as e:
                            # 디스크 공간 부족, 네트워크 오류 등
                            if e.errno == 28:  # ENOSPC: No space left on device
                                logger.critical(f"디스크 공간 부족! 작업을 중단합니다.")
                                raise
                            logger.error(f"파일 시스템 오류: {photo.file_path}, 오류: {e}")
                            failed_count += 1
                            continue
                        except Exception as e:
                            logger.error(f"파일 복사 실패: {photo.file_path}, 오류: {type(e).__name__}: {e}")
                            failed_count += 1
                            continue
                            
                except Exception as e:
                    logger.error(f"폴더 생성 실패: {date_str}/{group.location_name}, 오류: {e}")
                    continue
        
        if failed_count > 0:
            logger.warning(f"복사 실패한 파일: {failed_count}개")
        
        return copied_count

    def _create_folder_structure(self, date_str: str, group: PhotoGroup) -> Path:
        """날짜/시간대_장소 폴더 구조를 생성합니다.
        
        폴더 형식:
        - 날짜 폴더: "MMDD" (예: "1120")
        - 시간대 폴더: "HHMM~HHMM_장소명" (예: "0900~1030_나트랑해변")
        
        Args:
            date_str: 날짜 문자열 (MMDD 형식)
            group: 사진 그룹
        
        Returns:
            Path: 생성된 폴더 경로
            
        Raises:
            PermissionError: 폴더 생성 권한이 없는 경우
            OSError: 파일 시스템 오류
        """
        # 날짜 폴더 경로
        date_folder = self.target_dir / date_str
        
        # 장소명 정리 (파일 시스템 금지 문자 제거 및 길이 제한)
        clean_location_name = self._sanitize_folder_name(group.location_name)
        
        # 시간대_장소 폴더명 생성
        start_time_str = group.start_time.strftime("%H%M")
        end_time_str = group.end_time.strftime("%H%M")
        time_location_folder_name = f"{start_time_str}~{end_time_str}_{clean_location_name}"
        
        # 전체 폴더 경로
        full_folder_path = date_folder / time_location_folder_name
        
        # 폴더 생성 (이미 존재하면 무시)
        try:
            full_folder_path.mkdir(parents=True, exist_ok=True)
            logger.debug(f"폴더 생성 완료: {full_folder_path}")
        except PermissionError as e:
            logger.error(f"폴더 생성 권한 없음: {full_folder_path}")
            raise
        except OSError as e:
            logger.error(f"폴더 생성 실패: {full_folder_path}, 오류: {e}")
            raise
        
        return full_folder_path
    
    def _sanitize_folder_name(self, name: str, max_length: int = 100) -> str:
        """폴더명으로 사용 가능하도록 문자열을 정리합니다.
        
        파일 시스템에서 허용되지 않는 문자를 제거하고,
        길이를 제한하며, 공백을 정리합니다.
        
        Args:
            name: 정리할 문자열
            max_length: 최대 길이 (기본값: 100)
        
        Returns:
            str: 정리된 문자열
        """
        if not name or not name.strip():
            return "unknown"
        
        # 파일 시스템 금지 문자 제거
        # Windows: / \ : * ? " < > |
        # Unix: /
        forbidden_chars = ['/', '\\', ':', '*', '?', '"', '<', '>', '|']
        
        cleaned = name
        for char in forbidden_chars:
            cleaned = cleaned.replace(char, '')
        
        # 연속된 공백을 하나로 축소
        cleaned = ' '.join(cleaned.split())
        
        # 길이 제한
        if len(cleaned) > max_length:
            cleaned = cleaned[:max_length].strip()
        
        # 빈 문자열이면 기본값 반환
        if not cleaned:
            return "unknown"
        
        return cleaned
    
    def _copy_photo(self, source: Path, destination_folder: Path) -> bool:
        """사진을 복사하고 중복 시 파일명을 조정합니다.
        
        원본 파일은 보존되며, 대상 폴더에 동일한 이름의 파일이 있으면
        파일명에 번호를 추가합니다.
        
        Args:
            source: 원본 파일 경로
            destination_folder: 대상 폴더 경로
        
        Returns:
            bool: 복사 성공 여부
            
        Raises:
            FileNotFoundError: 원본 파일이 없는 경우
            PermissionError: 파일 접근 권한이 없는 경우
            OSError: 파일 시스템 오류
        """
        # 원본 파일 존재 확인
        if not source.exists():
            logger.error(f"원본 파일을 찾을 수 없습니다: {source}")
            raise FileNotFoundError(f"원본 파일을 찾을 수 없습니다: {source}")
        
        # 원본 파일 읽기 권한 확인
        if not os.access(source, os.R_OK):
            logger.error(f"원본 파일 읽기 권한이 없습니다: {source}")
            raise PermissionError(f"원본 파일 읽기 권한이 없습니다: {source}")
        
        # 대상 파일 경로
        destination = destination_folder / source.name
        
        # 중복 파일명 처리
        if destination.exists():
            logger.debug(f"중복 파일명 감지: {destination}")
            destination = self._handle_duplicate(destination)
        
        # 파일 복사 (메타데이터 보존)
        try:
            shutil.copy2(source, destination)
            logger.debug(f"파일 복사 완료: {source.name} -> {destination}")
            return True
        except PermissionError as e:
            logger.error(f"대상 폴더 쓰기 권한 없음: {destination_folder}")
            raise
        except OSError as e:
            if e.errno == 28:  # ENOSPC: No space left on device
                logger.critical(f"디스크 공간 부족!")
                raise
            logger.error(f"파일 복사 실패: {source} -> {destination}, 오류: {e}")
            raise
        except Exception as e:
            logger.error(f"파일 복사 중 예상치 못한 오류: {source} -> {destination}, 오류: {type(e).__name__}: {e}")
            raise
    
    def _handle_duplicate(self, file_path: Path) -> Path:
        """중복 파일명을 처리합니다.
        
        파일명에 번호를 추가하여 고유한 이름을 생성합니다.
        예: photo.jpg -> photo_1.jpg -> photo_2.jpg
        
        Args:
            file_path: 원본 파일 경로
        
        Returns:
            Path: 고유한 파일 경로
        """
        counter = 1
        stem = file_path.stem  # 확장자를 제외한 파일명
        suffix = file_path.suffix  # 확장자
        parent = file_path.parent
        
        # 고유한 파일명을 찾을 때까지 반복
        while True:
            new_name = f"{stem}_{counter}{suffix}"
            new_path = parent / new_name
            
            if not new_path.exists():
                return new_path
            
            counter += 1
