"""
로깅 설정 모듈

파일과 콘솔에 동시에 로그를 기록하는 설정을 제공합니다.
"""
import logging
import sys
from pathlib import Path
from datetime import datetime


def setup_logging(log_file: str = "photo_organizer.log", 
                  console_level: int = logging.INFO,
                  file_level: int = logging.DEBUG) -> None:
    """로깅 시스템을 설정합니다.
    
    파일과 콘솔에 동시에 로그를 기록하도록 설정합니다.
    파일에는 더 상세한 DEBUG 레벨까지 기록하고,
    콘솔에는 INFO 레벨 이상만 표시합니다.
    
    Args:
        log_file: 로그 파일 경로 (기본값: "photo_organizer.log")
        console_level: 콘솔 로그 레벨 (기본값: logging.INFO)
        file_level: 파일 로그 레벨 (기본값: logging.DEBUG)
    
    Example:
        >>> setup_logging("my_app.log", logging.WARNING, logging.DEBUG)
    """
    # 루트 로거 가져오기
    root_logger = logging.getLogger()
    root_logger.setLevel(logging.DEBUG)  # 가장 낮은 레벨로 설정
    
    # 기존 핸들러 제거 (중복 방지)
    root_logger.handlers.clear()
    
    # 로그 포맷 설정
    detailed_formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    
    simple_formatter = logging.Formatter(
        '%(levelname)s: %(message)s'
    )
    
    # 파일 핸들러 설정
    try:
        file_handler = logging.FileHandler(
            log_file, 
            mode='a',  # append 모드
            encoding='utf-8'
        )
        file_handler.setLevel(file_level)
        file_handler.setFormatter(detailed_formatter)
        root_logger.addHandler(file_handler)
    except (IOError, OSError) as e:
        # 파일 핸들러 생성 실패 시 경고 (콘솔에만 로그)
        print(f"경고: 로그 파일을 생성할 수 없습니다: {e}", file=sys.stderr)
    
    # 콘솔 핸들러 설정
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(console_level)
    console_handler.setFormatter(simple_formatter)
    root_logger.addHandler(console_handler)
    
    # 시작 로그 기록
    root_logger.info("=" * 60)
    root_logger.info(f"Photo Organizer 시작 - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    root_logger.info("=" * 60)


def get_logger(name: str) -> logging.Logger:
    """모듈별 로거를 가져옵니다.
    
    Args:
        name: 로거 이름 (보통 __name__ 사용)
    
    Returns:
        logging.Logger: 로거 인스턴스
    """
    return logging.getLogger(name)
