"""
GPS 좌표를 주소로 변환하는 지오코더 컴포넌트
"""
import json
import re
from pathlib import Path
from typing import Optional, Tuple
import time
import logging

from geopy.geocoders import Nominatim
from geopy.exc import GeocoderTimedOut, GeocoderServiceError, GeocoderUnavailable


# 로거 설정
logger = logging.getLogger(__name__)


class Geocoder:
    """GPS 좌표를 주소로 변환하는 클래스
    
    geopy의 Nominatim을 사용하여 역지오코딩을 수행하고,
    결과를 JSON 파일에 캐시하여 API 호출을 최소화합니다.
    """
    
    def __init__(self, cache_file: Optional[Path] = None):
        """지오코더를 초기화합니다.
        
        Args:
            cache_file: 캐시를 저장할 JSON 파일 경로 (기본값: geocode_cache.json)
        """
        self.cache_file = cache_file or Path("geocode_cache.json")
        self.cache = self._load_cache()
        
        # Nominatim 지오코더 초기화 (한국어 결과 요청)
        self.geolocator = Nominatim(
            user_agent="photo_organizer",
            timeout=10
        )
    
    def coords_to_address(self, coords: Tuple[float, float], max_retries: int = 3) -> str:
        """GPS 좌표를 한국어 주소 문자열로 변환합니다.
        
        캐시를 먼저 확인하고, 없으면 API를 호출합니다.
        API 실패 시 GPS 좌표를 문자열로 반환합니다.
        
        Args:
            coords: (위도, 경도) 튜플
            max_retries: API 호출 최대 재시도 횟수
            
        Returns:
            str: 한국어 주소 또는 GPS 좌표 문자열
        """
        # 좌표 유효성 검증
        if not (-90 <= coords[0] <= 90 and -180 <= coords[1] <= 180):
            logger.error(f"유효하지 않은 GPS 좌표: {coords}")
            return "유효하지않은좌표"
        
        # 캐시 키 생성 (소수점 6자리까지만 사용)
        cache_key = f"{coords[0]:.6f},{coords[1]:.6f}"
        
        # 캐시에서 확인
        if cache_key in self.cache:
            logger.debug(f"캐시에서 주소 찾음: {coords} -> {self.cache[cache_key]}")
            return self.cache[cache_key]
        
        # API 호출 (재시도 로직 포함)
        last_error = None
        for attempt in range(max_retries):
            try:
                logger.debug(f"지오코딩 시도 {attempt + 1}/{max_retries}: {coords}")
                
                # language='ko' 파라미터로 한국어 결과 요청
                location = self.geolocator.reverse(
                    f"{coords[0]}, {coords[1]}",
                    language='ko'
                )
                
                if location and location.address:
                    # 주소를 폴더명으로 사용 가능하도록 정리
                    address = self._sanitize_folder_name(location.address)
                    
                    logger.info(f"지오코딩 성공: {coords} -> {address}")
                    
                    # 캐시에 저장
                    self.cache[cache_key] = address
                    self._save_cache()
                    
                    return address
                else:
                    # 주소를 찾지 못한 경우
                    logger.warning(f"주소를 찾을 수 없습니다: {coords}")
                    break
                    
            except GeocoderTimedOut as e:
                last_error = e
                logger.warning(f"지오코딩 타임아웃 (시도 {attempt + 1}/{max_retries}): {coords}")
                if attempt < max_retries - 1:
                    time.sleep(1)  # 1초 대기 후 재시도
                    continue
                else:
                    logger.error(f"지오코딩 최종 실패 (타임아웃): {coords}")
                    break
                    
            except GeocoderServiceError as e:
                last_error = e
                logger.warning(f"지오코딩 서비스 오류 (시도 {attempt + 1}/{max_retries}): {coords}, 오류: {e}")
                if attempt < max_retries - 1:
                    time.sleep(2)  # 2초 대기 후 재시도
                    continue
                else:
                    logger.error(f"지오코딩 최종 실패 (서비스 오류): {coords}")
                    break
                    
            except GeocoderUnavailable as e:
                last_error = e
                logger.error(f"지오코딩 서비스를 사용할 수 없습니다: {coords}, 오류: {e}")
                break
                    
            except Exception as e:
                last_error = e
                logger.error(f"지오코딩 중 예상치 못한 오류: {coords}, 오류: {type(e).__name__}: {e}")
                break
        
        # API 실패 시 GPS 좌표를 문자열로 반환
        coords_str = f"{coords[0]:.6f}_{coords[1]:.6f}"
        logger.info(f"지오코딩 실패, GPS 좌표 사용: {coords} -> {coords_str}")
        
        # 캐시에 저장
        self.cache[cache_key] = coords_str
        self._save_cache()
        
        return coords_str
    
    def _sanitize_folder_name(self, name: str, max_length: int = 50) -> str:
        """폴더명으로 사용 가능하도록 문자열을 정리합니다.
        
        파일 시스템에서 허용되지 않는 문자를 제거하고,
        길이를 제한합니다.
        
        Args:
            name: 원본 문자열
            max_length: 최대 길이 (기본값: 50자)
            
        Returns:
            str: 정리된 문자열
        """
        # 파일 시스템에서 허용되지 않는 문자 제거
        # Windows: / \ : * ? " < > |
        # Unix: /
        forbidden_chars = r'[/\\:*?"<>|]'
        sanitized = re.sub(forbidden_chars, '', name)
        
        # 연속된 공백을 하나로 축약
        sanitized = re.sub(r'\s+', ' ', sanitized)
        
        # 앞뒤 공백 제거
        sanitized = sanitized.strip()
        
        # 빈 문자열인 경우 기본값 반환
        if not sanitized:
            sanitized = "unknown"
        
        # 길이 제한 (기본값에도 적용)
        if len(sanitized) > max_length:
            sanitized = sanitized[:max_length].strip()
        
        return sanitized
    
    def _load_cache(self) -> dict:
        """캐시 파일에서 데이터를 로드합니다.
        
        Returns:
            dict: 캐시 데이터 (좌표 -> 주소 매핑)
        """
        if self.cache_file.exists():
            try:
                with open(self.cache_file, 'r', encoding='utf-8') as f:
                    cache_data = json.load(f)
                    logger.info(f"캐시 파일 로드 완료: {len(cache_data)}개 항목")
                    return cache_data
            except json.JSONDecodeError as e:
                logger.error(f"캐시 파일이 손상되었습니다: {self.cache_file}, 오류: {e}")
                return {}
            except IOError as e:
                logger.error(f"캐시 파일을 읽을 수 없습니다: {self.cache_file}, 오류: {e}")
                return {}
        else:
            logger.debug(f"캐시 파일이 없습니다. 새로 생성됩니다: {self.cache_file}")
        return {}
    
    def _save_cache(self) -> None:
        """캐시 데이터를 파일에 저장합니다."""
        try:
            with open(self.cache_file, 'w', encoding='utf-8') as f:
                json.dump(self.cache, f, ensure_ascii=False, indent=2)
            logger.debug(f"캐시 파일 저장 완료: {len(self.cache)}개 항목")
        except IOError as e:
            # 저장 실패 시 경고 (캐시는 선택적 기능)
            logger.warning(f"캐시 파일 저장 실패: {self.cache_file}, 오류: {e}")
        except Exception as e:
            logger.error(f"캐시 저장 중 예상치 못한 오류: {e}")
