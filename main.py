"""
Photo Organizer 메인 진입점

사진을 날짜와 위치 기반으로 자동 정리하는 프로그램입니다.

이 스크립트는 CLI 인터페이스를 통해 사용자로부터 소스 디렉토리와
대상 디렉토리를 입력받아 사진 정리 작업을 실행합니다.

사용법:
    python main.py <소스_디렉토리> <대상_디렉토리> [옵션]

예시:
    python main.py "C:/Photos/Source" "C:/Photos/Organized"
    python main.py "C:/Photos/Source" "C:/Photos/Organized" --distance 200
    python main.py "C:/Photos/Source" "C:/Photos/Organized" --cache cache.json

자세한 옵션은 --help를 참조하세요:
    python main.py --help
"""
import sys
from pathlib import Path

# src 디렉토리를 Python 경로에 추가
sys.path.insert(0, str(Path(__file__).parent / 'src'))

from cli import main

if __name__ == '__main__':
    main()
