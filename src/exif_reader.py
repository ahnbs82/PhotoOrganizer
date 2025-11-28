"""
EXIF 데이터를 추출하는 컴포넌트
"""
from datetime import datetime
from pathlib import Path
from typing import Optional, Tuple
import os
import logging

from PIL import Image, UnidentifiedImageError
from PIL.ExifTags import TAGS, GPSTAGS

from models import PhotoMetadata


# 로거 설정
logger = logging.getLogger(__name__)


class ExifReader:
    """이미지 파일에서 EXIF 메타데이터를 추출하는 클래스"""
    
    def extract_metadata(self, image_path: Path) -> PhotoMetadata:
        """이미지 파일에서 메타데이터를 추출합니다.
        
        Args:
            image_path: 이미지 파일 경로
            
        Returns:
            PhotoMetadata: 추출된 메타데이터
            
        Raises:
            FileNotFoundError: 파일이 존재하지 않는 경우
            PermissionError: 파일 접근 권한이 없는 경우
        """
        # 파일 존재 확인
        if not image_path.exists():
            logger.error(f"파일을 찾을 수 없습니다: {image_path}")
            raise FileNotFoundError(f"파일을 찾을 수 없습니다: {image_path}")
        
        # 파일 접근 권한 확인
        if not os.access(image_path, os.R_OK):
            logger.error(f"파일 읽기 권한이 없습니다: {image_path}")
            raise PermissionError(f"파일 읽기 권한이 없습니다: {image_path}")
        
        try:
            with Image.open(image_path) as img:
                exif_data = img._getexif()
                
                # EXIF 데이터가 없는 경우 경고
                if exif_data is None:
                    logger.warning(f"EXIF 데이터가 없습니다. 파일 메타데이터를 사용합니다: {image_path}")
                
                # EXIF 데이터 추출
                photo_datetime = self._get_datetime(exif_data, image_path)
                gps_coords = self._get_gps_coords(exif_data)
                
                if gps_coords is None:
                    logger.debug(f"GPS 정보가 없습니다: {image_path}")
                
                return PhotoMetadata(
                    file_path=image_path,
                    datetime=photo_datetime,
                    gps_coords=gps_coords,
                    location_name=None  # Geocoder에서 나중에 채움
                )
                
        except UnidentifiedImageError:
            # 이미지 파일이 아니거나 손상된 경우
            logger.error(f"이미지 파일을 인식할 수 없습니다 (손상되었거나 지원하지 않는 형식): {image_path}")
            # 파일 메타데이터로 대체
            return PhotoMetadata(
                file_path=image_path,
                datetime=self._get_file_modified_datetime(image_path),
                gps_coords=None,
                location_name=None
            )
            
        except OSError as e:
            # 파일 시스템 오류 (디스크 오류, 네트워크 드라이브 문제 등)
            logger.error(f"파일 시스템 오류: {image_path}, 오류: {e}")
            # 파일 메타데이터로 대체
            return PhotoMetadata(
                file_path=image_path,
                datetime=self._get_file_modified_datetime(image_path),
                gps_coords=None,
                location_name=None
            )
            
        except Exception as e:
            # 기타 예상치 못한 오류
            logger.error(f"예상치 못한 오류 발생: {image_path}, 오류: {type(e).__name__}: {e}")
            # 파일 메타데이터로 대체
            return PhotoMetadata(
                file_path=image_path,
                datetime=self._get_file_modified_datetime(image_path),
                gps_coords=None,
                location_name=None
            )
    
    def _get_datetime(self, exif_data: Optional[dict], image_path: Path) -> datetime:
        """EXIF에서 촬영 날짜를 추출합니다.
        
        EXIF 데이터가 없거나 날짜 정보가 없으면 파일 수정 날짜를 사용합니다.
        
        Args:
            exif_data: EXIF 데이터 딕셔너리
            image_path: 이미지 파일 경로 (fallback용)
            
        Returns:
            datetime: 촬영 날짜/시간
        """
        if exif_data is None:
            logger.debug(f"EXIF 데이터가 없어 파일 수정 날짜를 사용합니다: {image_path}")
            return self._get_file_modified_datetime(image_path)
        
        try:
            # EXIF 태그를 이름으로 매핑
            exif_dict = {}
            for tag_id, value in exif_data.items():
                tag_name = TAGS.get(tag_id, tag_id)
                exif_dict[tag_name] = value
            
            # DateTimeOriginal (촬영 날짜) 우선 사용
            datetime_str = exif_dict.get('DateTimeOriginal') or exif_dict.get('DateTime')
            
            if datetime_str:
                try:
                    # EXIF 날짜 형식: "YYYY:MM:DD HH:MM:SS"
                    return datetime.strptime(datetime_str, '%Y:%m:%d %H:%M:%S')
                except ValueError as e:
                    logger.warning(f"EXIF 날짜 형식이 올바르지 않습니다: {datetime_str}, 파일: {image_path}")
            
            # EXIF에 날짜가 없으면 파일 수정 날짜 사용
            logger.debug(f"EXIF에 날짜 정보가 없어 파일 수정 날짜를 사용합니다: {image_path}")
            return self._get_file_modified_datetime(image_path)
            
        except Exception as e:
            logger.error(f"날짜 추출 중 오류 발생: {image_path}, 오류: {e}")
            return self._get_file_modified_datetime(image_path)
    
    def _get_gps_coords(self, exif_data: Optional[dict]) -> Optional[Tuple[float, float]]:
        """EXIF에서 GPS 좌표를 추출하고 십진법으로 변환합니다.
        
        Args:
            exif_data: EXIF 데이터 딕셔너리
            
        Returns:
            Optional[Tuple[float, float]]: (위도, 경도) 또는 None
        """
        if exif_data is None:
            return None
        
        try:
            # GPS 정보 추출
            gps_info = {}
            for tag_id, value in exif_data.items():
                tag_name = TAGS.get(tag_id, tag_id)
                if tag_name == 'GPSInfo':
                    for gps_tag_id, gps_value in value.items():
                        gps_tag_name = GPSTAGS.get(gps_tag_id, gps_tag_id)
                        gps_info[gps_tag_name] = gps_value
                    break
            
            if not gps_info:
                return None
            
            # 위도와 경도 추출
            try:
                lat = self._convert_to_degrees(gps_info.get('GPSLatitude'))
                lon = self._convert_to_degrees(gps_info.get('GPSLongitude'))
                
                # 남위/서경 처리
                if gps_info.get('GPSLatitudeRef') == 'S':
                    lat = -lat
                if gps_info.get('GPSLongitudeRef') == 'W':
                    lon = -lon
                
                # 좌표 유효성 검증
                if not (-90 <= lat <= 90 and -180 <= lon <= 180):
                    logger.warning(f"GPS 좌표가 유효 범위를 벗어났습니다: ({lat}, {lon})")
                    return None
                
                return (lat, lon)
                
            except (TypeError, ValueError, KeyError) as e:
                logger.debug(f"GPS 좌표 변환 실패: {e}")
                return None
                
        except Exception as e:
            logger.error(f"GPS 정보 추출 중 오류 발생: {e}")
            return None
    
    def _convert_to_degrees(self, value) -> float:
        """GPS 좌표를 도분초(DMS) 형식에서 십진법으로 변환합니다.
        
        Args:
            value: DMS 형식의 좌표 (degrees, minutes, seconds)
            
        Returns:
            float: 십진법 좌표
        """
        if value is None:
            raise ValueError("GPS coordinate value is None")
        
        d, m, s = value
        # 분수 형태로 저장된 경우 처리
        d = float(d) if not isinstance(d, tuple) else float(d[0]) / float(d[1])
        m = float(m) if not isinstance(m, tuple) else float(m[0]) / float(m[1])
        s = float(s) if not isinstance(s, tuple) else float(s[0]) / float(s[1])
        
        return d + (m / 60.0) + (s / 3600.0)
    
    def _get_file_modified_datetime(self, file_path: Path) -> datetime:
        """파일의 수정 날짜를 가져옵니다.
        
        Args:
            file_path: 파일 경로
            
        Returns:
            datetime: 파일 수정 날짜/시간
        """
        timestamp = os.path.getmtime(file_path)
        return datetime.fromtimestamp(timestamp)
