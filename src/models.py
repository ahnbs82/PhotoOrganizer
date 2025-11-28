"""
사진 정리 시스템의 데이터 모델을 정의합니다.
"""
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import List, Optional, Tuple


@dataclass
class PhotoMetadata:
    """사진의 메타데이터를 담는 데이터 클래스
    
    Attributes:
        file_path: 원본 파일 경로
        datetime: 촬영 날짜/시간
        gps_coords: GPS 좌표 (위도, 경도) 또는 None
        location_name: 장소명 (지오코딩 결과) 또는 None
    """
    file_path: Path
    datetime: datetime
    gps_coords: Optional[Tuple[float, float]]  # (latitude, longitude)
    location_name: Optional[str]


@dataclass
class PhotoGroup:
    """시간대와 장소별로 그룹화된 사진들을 담는 데이터 클래스
    
    Attributes:
        start_time: 그룹의 시작 시간 (가장 이른 사진의 촬영 시간)
        end_time: 그룹의 종료 시간 (가장 늦은 사진의 촬영 시간)
        location_name: 장소명 (지오코딩 결과 또는 "위치정보없음")
        photos: 그룹에 속한 사진들의 메타데이터 리스트
    """
    start_time: datetime
    end_time: datetime
    location_name: str
    photos: List[PhotoMetadata]
