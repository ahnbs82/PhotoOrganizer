"""
사진을 시간과 장소 기준으로 그룹화하는 컴포넌트
"""
from datetime import datetime
from typing import Dict, List, Optional, Tuple
import math

from models import PhotoMetadata, PhotoGroup


class LocationGrouper:
    """시간과 장소를 기준으로 사진을 그룹화하는 클래스
    
    동일한 날짜 내에서 연속된 시간대와 유사한 GPS 좌표를 가진
    사진들을 하나의 그룹으로 묶습니다.
    """
    
    def __init__(self, distance_threshold_meters: float = 500.0, 
                 use_admin_area_grouping: bool = False):
        """LocationGrouper를 초기화합니다.
        
        Args:
            distance_threshold_meters: 동일 장소로 판단할 거리 임계값 (미터, 기본값: 500)
            use_admin_area_grouping: 행정 구역 기반 통합 활성화 여부 (기본값: False)
        """
        self.distance_threshold = distance_threshold_meters
        self.use_admin_area_grouping = use_admin_area_grouping
    
    def group_photos(self, photos: List[PhotoMetadata]) -> Dict[str, List[PhotoGroup]]:
        """사진을 날짜별, 시간대/장소별로 그룹화합니다.
        
        Args:
            photos: 그룹화할 사진 메타데이터 리스트
            
        Returns:
            Dict[날짜문자열, List[PhotoGroup]]: 날짜별로 그룹화된 사진들
            날짜 형식은 "MMDD" (예: "1120")
        """
        if not photos:
            return {}
        
        # 촬영 시간순으로 정렬
        sorted_photos = sorted(photos, key=lambda p: p.datetime)
        
        # 날짜별로 분류
        photos_by_date: Dict[str, List[PhotoMetadata]] = {}
        for photo in sorted_photos:
            date_key = photo.datetime.strftime("%m%d")
            if date_key not in photos_by_date:
                photos_by_date[date_key] = []
            photos_by_date[date_key].append(photo)
        
        # 각 날짜별로 시간대/장소 그룹화
        result: Dict[str, List[PhotoGroup]] = {}
        for date_key, date_photos in photos_by_date.items():
            result[date_key] = self._group_by_time_and_location(date_photos)
        
        return result
    
    def _group_by_time_and_location(self, photos: List[PhotoMetadata]) -> List[PhotoGroup]:
        """동일 날짜의 사진들을 시간대와 장소별로 그룹화합니다.
        
        use_admin_area_grouping이 True이면 행정 구역 기반으로 그룹화하고,
        False이면 GPS 거리 기반으로 그룹화합니다.
        
        Args:
            photos: 동일 날짜의 사진들 (시간순 정렬됨)
            
        Returns:
            List[PhotoGroup]: 시간대/장소별 그룹 리스트
        """
        if not photos:
            return []
        
        if self.use_admin_area_grouping:
            # 행정 구역 기반 그룹화
            return self._group_by_admin_area(photos)
        else:
            # GPS 거리 기반 그룹화
            return self._group_by_gps_distance(photos)
    
    def _group_by_gps_distance(self, photos: List[PhotoMetadata]) -> List[PhotoGroup]:
        """GPS 거리 기반으로 사진을 그룹화합니다.
        
        연속된 사진들의 GPS 좌표 간 거리가 임계값 이내이면 같은 그룹으로 묶습니다.
        
        Args:
            photos: 동일 날짜의 사진들 (시간순 정렬됨)
            
        Returns:
            List[PhotoGroup]: 시간대/장소별 그룹 리스트
        """
        if not photos:
            return []
        
        groups: List[PhotoGroup] = []
        current_group_photos: List[PhotoMetadata] = [photos[0]]
        
        for i in range(1, len(photos)):
            current_photo = photos[i]
            previous_photo = current_group_photos[-1]
            
            # GPS 거리로 비교
            if self._is_same_location(previous_photo.gps_coords, current_photo.gps_coords):
                # 같은 장소에 있으면 그룹에 추가
                current_group_photos.append(current_photo)
            else:
                # 다른 장소로 이동 - 이전 그룹 저장
                groups.append(self._create_photo_group(current_group_photos))
                # 새로운 그룹 시작
                current_group_photos = [current_photo]
        
        # 마지막 그룹 저장
        if current_group_photos:
            groups.append(self._create_photo_group(current_group_photos))
        
        return groups
    
    def _group_by_admin_area(self, photos: List[PhotoMetadata]) -> List[PhotoGroup]:
        """행정 구역 기반으로 사진을 그룹화합니다.
        
        같은 행정 구역(시/도, 구/군)의 사진들을 하나의 그룹으로 묶습니다.
        행정 구역이 변경되면 새로운 그룹을 생성합니다.
        
        Args:
            photos: 동일 날짜의 사진들 (시간순 정렬됨)
            
        Returns:
            List[PhotoGroup]: 시간대/장소별 그룹 리스트
        """
        if not photos:
            return []
        
        groups: List[PhotoGroup] = []
        current_group_photos: List[PhotoMetadata] = [photos[0]]
        current_admin_area = self._extract_admin_area(photos[0].location_name)
        
        for i in range(1, len(photos)):
            current_photo = photos[i]
            photo_admin_area = self._extract_admin_area(current_photo.location_name)
            
            # 행정 구역으로 비교
            if photo_admin_area == current_admin_area:
                # 같은 행정 구역이면 그룹에 추가
                current_group_photos.append(current_photo)
            else:
                # 다른 행정 구역으로 이동 - 이전 그룹 저장
                groups.append(self._create_photo_group(current_group_photos))
                # 새로운 그룹 시작
                current_group_photos = [current_photo]
                current_admin_area = photo_admin_area
        
        # 마지막 그룹 저장
        if current_group_photos:
            groups.append(self._create_photo_group(current_group_photos))
        
        return groups
    
    def _extract_admin_area(self, location_name: Optional[str]) -> str:
        """주소에서 행정 구역(시/도, 구/군)을 추출합니다.
        
        건물명 등의 차이를 무시하고 행정구역 정보만 추출합니다.
        숫자만 있는 부분(우편번호)을 제외한 마지막 2개 부분을 사용합니다.
        
        예: "Pizza 4P, 26-28, Trần Phú, 프억호아, 냐짱(나트랑), 카인호아성, 57131, 베트남"
           → "카인호아성, 베트남"
        
        Args:
            location_name: 주소 문자열
            
        Returns:
            str: 행정 구역 (시/도, 구/군)
        """
        if not location_name:
            return "위치정보없음"
        
        # 쉼표로 분리
        parts = [p.strip() for p in location_name.split(',')]
        
        # 숫자만 있는 부분(우편번호)을 제외
        # 뒤에서부터 숫자만 있는 부분을 제거
        while parts and parts[-1].isdigit():
            parts.pop()
        
        # 마지막 2개 부분 사용 (성/도, 국가)
        if len(parts) >= 2:
            admin_area = ', '.join(parts[-2:])
        elif len(parts) > 0:
            admin_area = parts[-1]
        else:
            admin_area = "위치정보없음"
        
        return admin_area
    
    def _create_photo_group(self, photos: List[PhotoMetadata]) -> PhotoGroup:
        """사진 리스트로부터 PhotoGroup을 생성합니다.
        
        Args:
            photos: 그룹에 포함될 사진들
            
        Returns:
            PhotoGroup: 생성된 사진 그룹
        """
        start_time = min(p.datetime for p in photos)
        end_time = max(p.datetime for p in photos)
        
        # 장소명 결정 (첫 번째 사진의 location_name 사용)
        # location_name이 없으면 "위치정보없음" 사용
        location_name = photos[0].location_name or "위치정보없음"
        
        return PhotoGroup(
            start_time=start_time,
            end_time=end_time,
            location_name=location_name,
            photos=photos
        )
    
    def _is_same_location(self, 
                         coords1: Optional[Tuple[float, float]], 
                         coords2: Optional[Tuple[float, float]]) -> bool:
        """두 GPS 좌표가 동일 장소인지 판단합니다.
        
        거리 임계값 이내이면 동일 장소로 판단합니다.
        둘 다 None이면 동일 장소로 판단합니다.
        
        Args:
            coords1: 첫 번째 GPS 좌표 (위도, 경도) 또는 None
            coords2: 두 번째 GPS 좌표 (위도, 경도) 또는 None
            
        Returns:
            bool: 동일 장소 여부
        """
        # 둘 다 GPS 정보가 없으면 동일 장소로 간주
        if coords1 is None and coords2 is None:
            return True
        
        # 하나만 GPS 정보가 없으면 다른 장소
        if coords1 is None or coords2 is None:
            return False
        
        # 거리 계산
        distance = self._calculate_distance(coords1, coords2)
        
        # 임계값 이내이면 동일 장소
        return distance <= self.distance_threshold
    
    def _calculate_distance(self, 
                           coords1: Tuple[float, float], 
                           coords2: Tuple[float, float]) -> float:
        """두 GPS 좌표 간 거리를 Haversine 공식으로 계산합니다.
        
        Args:
            coords1: 첫 번째 GPS 좌표 (위도, 경도)
            coords2: 두 번째 GPS 좌표 (위도, 경도)
            
        Returns:
            float: 두 좌표 간 거리 (미터)
        """
        # 지구 반지름 (미터)
        R = 6371000
        
        lat1, lon1 = coords1
        lat2, lon2 = coords2
        
        # 라디안으로 변환
        lat1_rad = math.radians(lat1)
        lat2_rad = math.radians(lat2)
        delta_lat = math.radians(lat2 - lat1)
        delta_lon = math.radians(lon2 - lon1)
        
        # Haversine 공식
        a = (math.sin(delta_lat / 2) ** 2 +
             math.cos(lat1_rad) * math.cos(lat2_rad) *
             math.sin(delta_lon / 2) ** 2)
        c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
        
        distance = R * c
        
        return distance
