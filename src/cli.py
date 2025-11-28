"""
명령줄 인터페이스 (CLI) 모듈

사용자로부터 명령줄 인자를 받아 사진 정리 작업을 실행합니다.
"""
import argparse
import sys
import logging
from pathlib import Path
from tqdm import tqdm

from photo_organizer import PhotoOrganizer
from logging_config import setup_logging


logger = logging.getLogger(__name__)


def parse_arguments() -> argparse.Namespace:
    """명령줄 인자를 파싱합니다.
    
    Returns:
        argparse.Namespace: 파싱된 인자들
    """
    parser = argparse.ArgumentParser(
        description='사진을 날짜와 위치 기반으로 자동 정리합니다.',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
사용 예시:
  python main.py "C:/Photos/Source" "C:/Photos/Organized"
  python main.py "C:/Photos/Source" "C:/Photos/Organized" --distance 200
  python main.py "C:/Photos/Source" "C:/Photos/Organized" --use-admin-area-grouping
  python main.py "C:/Photos/Source" "C:/Photos/Organized" --cache geocode_cache.json
        """
    )
    
    # 필수 인자
    parser.add_argument(
        'source_dir',
        type=str,
        help='정리할 사진이 있는 소스 디렉토리 경로'
    )
    
    parser.add_argument(
        'target_dir',
        type=str,
        help='정리된 사진을 복사할 대상 디렉토리 경로'
    )
    
    # 선택 인자
    parser.add_argument(
        '-d', '--distance',
        type=float,
        default=500.0,
        metavar='METERS',
        help='동일 장소로 판단할 거리 임계값 (미터 단위, 기본값: 500)'
    )
    
    parser.add_argument(
        '-c', '--cache',
        type=str,
        default=None,
        metavar='FILE',
        help='지오코딩 캐시 파일 경로 (선택사항)'
    )
    
    parser.add_argument(
        '--use-admin-area-grouping',
        action='store_true',
        help='행정 구역 기반 그룹화 활성화 (같은 행정 구역의 사진들을 하나로 묶음)'
    )
    
    parser.add_argument(
        '--dry-run',
        action='store_true',
        help='폴더 구조만 생성하고 사진은 복사하지 않음 (테스트용)'
    )
    
    return parser.parse_args()


def validate_inputs(source_dir: Path, target_dir: Path, distance: float) -> bool:
    """입력값을 검증합니다.
    
    Args:
        source_dir: 소스 디렉토리 경로
        target_dir: 대상 디렉토리 경로
        distance: 거리 임계값
    
    Returns:
        bool: 검증 성공 여부
    """
    # 소스 디렉토리 존재 확인
    if not source_dir.exists():
        logger.error(f"오류: 소스 디렉토리가 존재하지 않습니다: {source_dir}")
        return False
    
    if not source_dir.is_dir():
        logger.error(f"오류: 소스 경로가 디렉토리가 아닙니다: {source_dir}")
        return False
    
    # 거리 임계값 검증
    if distance <= 0:
        logger.error(f"오류: 거리 임계값은 양수여야 합니다: {distance}")
        return False
    
    # 대상 디렉토리가 없으면 생성 시도
    if not target_dir.exists():
        try:
            target_dir.mkdir(parents=True, exist_ok=True)
            logger.info(f"대상 디렉토리를 생성했습니다: {target_dir}")
        except Exception as e:
            logger.error(f"오류: 대상 디렉토리를 생성할 수 없습니다: {target_dir}, {e}")
            return False
    
    return True


def main() -> None:
    """CLI 메인 함수
    
    명령줄 인자를 파싱하고 사진 정리 작업을 실행합니다.
    작업 진행 상황을 표시하고 완료 후 통계를 출력합니다.
    
    Raises:
        SystemExit: 오류 발생 시 종료 코드와 함께 종료
    """
    # 로깅 설정 (가장 먼저 실행)
    setup_logging(
        log_file="photo_organizer.log",
        console_level=logging.INFO,
        file_level=logging.DEBUG
    )
    
    # 인자 파싱
    args = parse_arguments()
    
    # 경로 객체 생성
    source_dir = Path(args.source_dir)
    target_dir = Path(args.target_dir)
    cache_file = Path(args.cache) if args.cache else None
    
    # 입력 검증
    if not validate_inputs(source_dir, target_dir, args.distance):
        sys.exit(1)
    
    # 작업 시작 메시지
    print("\n" + "="*60)
    print("사진 정리 작업을 시작합니다")
    if args.dry_run:
        print("[DRY-RUN 모드] 폴더만 생성하고 사진은 복사하지 않습니다")
    print("="*60)
    print(f"소스 디렉토리: {source_dir}")
    print(f"대상 디렉토리: {target_dir}")
    print(f"거리 임계값: {args.distance}m")
    if args.use_admin_area_grouping:
        print("그룹화 방식: 행정 구역 기반")
    else:
        print("그룹화 방식: GPS 거리 기반")
    if cache_file:
        print(f"캐시 파일: {cache_file}")
    print("="*60 + "\n")
    
    try:
        # PhotoOrganizer 초기화
        organizer = PhotoOrganizer(
            source_dir=source_dir,
            target_dir=target_dir,
            distance_threshold=args.distance,
            use_admin_area_grouping=args.use_admin_area_grouping,
            cache_file=cache_file,
            dry_run=args.dry_run
        )
        
        # 진행률 표시를 위한 tqdm 객체
        pbar = None
        current_stage = ""
        
        def progress_callback(filename: str, current: int, total: int):
            """진행 상황을 tqdm으로 표시하는 콜백 함수"""
            nonlocal pbar, current_stage
            
            # 새로운 단계 감지 (파일명 패턴으로 판단)
            if "지오코딩:" in filename:
                stage = "지오코딩"
            else:
                stage = "메타데이터 추출"
            
            # 단계가 변경되면 새로운 진행률 바 생성
            if stage != current_stage:
                if pbar:
                    pbar.close()
                current_stage = stage
                pbar = tqdm(total=total, desc=current_stage, unit="파일")
            
            # 진행률 업데이트
            if pbar:
                pbar.n = current
                pbar.set_postfix_str(filename[:50])  # 파일명 길이 제한
                pbar.refresh()
        
        # 정리 작업 실행
        stats = organizer.organize(progress_callback=progress_callback)
        
        # 진행률 바 닫기
        if pbar:
            pbar.close()
        
        # 작업 완료 메시지
        print("\n" + "="*60)
        print("작업이 완료되었습니다!")
        print("="*60)
        print(f"전체 파일 수:     {stats['total_files']:>6}개")
        print(f"처리된 파일 수:   {stats['processed_files']:>6}개")
        print(f"복사된 파일 수:   {stats['copied_files']:>6}개")
        print(f"생성된 폴더 수:   {stats['folders_created']:>6}개")
        print("="*60 + "\n")
        
        logger.info("사진 정리 작업이 성공적으로 완료되었습니다.")
        
    except KeyboardInterrupt:
        print("\n\n작업이 사용자에 의해 중단되었습니다.")
        logger.warning("작업이 사용자에 의해 중단되었습니다.")
        sys.exit(1)
        
    except FileNotFoundError as e:
        print(f"\n\n오류: 파일 또는 디렉토리를 찾을 수 없습니다: {e}")
        logger.error(f"파일 또는 디렉토리를 찾을 수 없습니다: {e}")
        sys.exit(1)
        
    except PermissionError as e:
        print(f"\n\n오류: 파일 또는 디렉토리 접근 권한이 없습니다: {e}")
        logger.error(f"권한 오류: {e}")
        sys.exit(1)
        
    except OSError as e:
        if e.errno == 28:  # ENOSPC: No space left on device
            print(f"\n\n오류: 디스크 공간이 부족합니다!")
            logger.critical(f"디스크 공간 부족: {e}")
        else:
            print(f"\n\n파일 시스템 오류가 발생했습니다: {e}")
            logger.error(f"파일 시스템 오류: {e}", exc_info=True)
        sys.exit(1)
        
    except Exception as e:
        print(f"\n\n예상치 못한 오류가 발생했습니다: {e}")
        logger.error(f"예상치 못한 오류 발생: {type(e).__name__}: {e}", exc_info=True)
        sys.exit(1)
    
    finally:
        # 로그 파일 위치 안내
        logger.info("상세 로그는 photo_organizer.log 파일을 확인하세요.")


if __name__ == '__main__':
    main()
