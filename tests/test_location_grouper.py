"""
LocationGrouper 컴포넌트의 테스트
"""
import pytest
from datetime import datetime, timedelta
from pathlib import Path
import sys
import os
from hypothesis import given, strategies as st

# src 디렉토리를 Python 경로에 추가
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from location_grouper import LocationGrouper
from models import PhotoMetadata, PhotoGroup


class TestLocationGrouper:
    """LocationGrouper 클래스의 단위 테스트"""
    
    def test_calculate_distance_same_location(self):
        """동일한 좌표의 거리는 0이어야 함"""
        grouper = LocationGrouper()
        coords = (12.2388, 109.1967)  # 나트랑 좌표
        
        distance = grouper._calculate_distance(coords, coords)
        
        assert distance == 0.0
    
    def test_calculate_distance_known_locations(self):
        """알려진 두 지점 간 거리 계산 검증"""
        grouper = LocationGrouper()
        
        # 나트랑 해변과 빈펄랜드 (약 3.5km 거리)
        nha_trang_beach = (12.2388, 109.1967)
        vinpearl = (12.2167, 109.1833)
        
        distance = grouper._calculate_distance(nha_trang_beach, vinpearl)
        
        # 대략 2-4km 범위 내에 있어야 함
        assert 2000 < distance < 4000
    
    def test_is_same_location_within_threshold(self):
        """임계값 이내의 좌표는 동일 장소로 판단"""
        grouper = LocationGrouper(distance_threshold_meters=100.0)
        
        # 약 50m 떨어진 좌표
        coords1 = (12.2388, 109.1967)
        coords2 = (12.2392, 109.1967)  # 약 44m 차이
        
        assert grouper._is_same_location(coords1, coords2) is True
    
    def test_is_same_location_beyond_threshold(self):
        """임계값을 초과하는 좌표는 다른 장소로 판단"""
        grouper = LocationGrouper(distance_threshold_meters=100.0)
        
        # 약 3.5km 떨어진 좌표
        coords1 = (12.2388, 109.1967)
        coords2 = (12.2167, 109.1833)
        
        assert grouper._is_same_location(coords1, coords2) is False
    
    def test_is_same_location_both_none(self):
        """둘 다 GPS 정보가 없으면 동일 장소로 판단"""
        grouper = LocationGrouper()
        
        assert grouper._is_same_location(None, None) is True
    
    def test_is_same_location_one_none(self):
        """하나만 GPS 정보가 없으면 다른 장소로 판단"""
        grouper = LocationGrouper()
        
        coords = (12.2388, 109.1967)
        
        assert grouper._is_same_location(coords, None) is False
        assert grouper._is_same_location(None, coords) is False
    
    def test_group_photos_by_date(self):
        """사진을 날짜별로 그룹화"""
        grouper = LocationGrouper()
        
        photos = [
            PhotoMetadata(
                file_path=Path("photo1.jpg"),
                datetime=datetime(2024, 11, 20, 9, 0, 0),
                gps_coords=(12.2388, 109.1967),
                location_name="나트랑해변"
            ),
            PhotoMetadata(
                file_path=Path("photo2.jpg"),
                datetime=datetime(2024, 11, 21, 10, 0, 0),
                gps_coords=(12.2167, 109.1833),
                location_name="빈펄랜드"
            ),
        ]
        
        result = grouper.group_photos(photos)
        
        # 두 개의 날짜 키가 있어야 함
        assert len(result) == 2
        assert "1120" in result
        assert "1121" in result
    
    def test_group_photos_same_location(self):
        """동일 장소의 사진들은 하나의 그룹으로 묶임"""
        grouper = LocationGrouper(distance_threshold_meters=100.0)
        
        photos = [
            PhotoMetadata(
                file_path=Path("photo1.jpg"),
                datetime=datetime(2024, 11, 20, 9, 0, 0),
                gps_coords=(12.2388, 109.1967),
                location_name="나트랑해변"
            ),
            PhotoMetadata(
                file_path=Path("photo2.jpg"),
                datetime=datetime(2024, 11, 20, 9, 30, 0),
                gps_coords=(12.2390, 109.1967),  # 약 22m 차이
                location_name="나트랑해변"
            ),
        ]
        
        result = grouper.group_photos(photos)
        
        # 하나의 날짜에 하나의 그룹
        assert len(result["1120"]) == 1
        assert len(result["1120"][0].photos) == 2
    
    def test_group_photos_different_locations(self):
        """다른 장소의 사진들은 별도 그룹으로 분리"""
        grouper = LocationGrouper(distance_threshold_meters=100.0)
        
        photos = [
            PhotoMetadata(
                file_path=Path("photo1.jpg"),
                datetime=datetime(2024, 11, 20, 9, 0, 0),
                gps_coords=(12.2388, 109.1967),
                location_name="나트랑해변"
            ),
            PhotoMetadata(
                file_path=Path("photo2.jpg"),
                datetime=datetime(2024, 11, 20, 14, 0, 0),
                gps_coords=(12.2167, 109.1833),  # 약 3.5km 차이
                location_name="빈펄랜드"
            ),
        ]
        
        result = grouper.group_photos(photos)
        
        # 하나의 날짜에 두 개의 그룹
        assert len(result["1120"]) == 2
        assert result["1120"][0].location_name == "나트랑해변"
        assert result["1120"][1].location_name == "빈펄랜드"
    
    def test_group_photos_no_gps(self):
        """GPS 정보가 없는 사진 처리"""
        grouper = LocationGrouper()
        
        photos = [
            PhotoMetadata(
                file_path=Path("photo1.jpg"),
                datetime=datetime(2024, 11, 20, 9, 0, 0),
                gps_coords=None,
                location_name=None
            ),
        ]
        
        result = grouper.group_photos(photos)
        
        # 그룹이 생성되고 "위치정보없음"으로 표시
        assert len(result["1120"]) == 1
        assert result["1120"][0].location_name == "위치정보없음"
    
    def test_group_photos_time_range(self):
        """그룹의 시작/종료 시간이 올바르게 설정됨"""
        grouper = LocationGrouper(distance_threshold_meters=100.0)
        
        photos = [
            PhotoMetadata(
                file_path=Path("photo1.jpg"),
                datetime=datetime(2024, 11, 20, 9, 0, 0),
                gps_coords=(12.2388, 109.1967),
                location_name="나트랑해변"
            ),
            PhotoMetadata(
                file_path=Path("photo2.jpg"),
                datetime=datetime(2024, 11, 20, 10, 30, 0),
                gps_coords=(12.2390, 109.1967),
                location_name="나트랑해변"
            ),
        ]
        
        result = grouper.group_photos(photos)
        
        group = result["1120"][0]
        assert group.start_time == datetime(2024, 11, 20, 9, 0, 0)
        assert group.end_time == datetime(2024, 11, 20, 10, 30, 0)
    
    def test_group_photos_empty_list(self):
        """빈 리스트 처리"""
        grouper = LocationGrouper()
        
        result = grouper.group_photos([])
        
        assert result == {}


# ============================================================================
# 속성 기반 테스트 (Property-Based Tests)
# ============================================================================

class TestLocationGrouperProperties:
    """LocationGrouper의 속성 기반 테스트"""
    
    @given(
        # 기준 좌표 생성 (나트랑 지역 범위)
        base_lat=st.floats(min_value=12.0, max_value=12.5),
        base_lon=st.floats(min_value=109.0, max_value=109.5),
        # 동일 장소 내 사진 개수 (2-10개)
        num_photos=st.integers(min_value=2, max_value=10),
        # 거리 임계값
        threshold=st.floats(min_value=50.0, max_value=200.0),
    )
    def test_property_same_location_grouping(self, base_lat, base_lon, num_photos, threshold):
        """
        Feature: photo-organizer, Property 4: 동일 장소 그룹화
        Validates: Requirements 2.2
        
        속성: 모든 동일한 GPS 좌표(거리 임계값 이내)를 가진 사진 세트에 대해,
        해당 사진들은 하나의 시간 그룹으로 묶여야 합니다.
        
        테스트 전략:
        1. 임의의 기준 좌표를 생성
        2. 연속된 사진들이 서로 거리 임계값 이내에 있도록 좌표 생성
        3. 모든 사진이 동일한 날짜에 촬영되었다고 가정
        4. 그룹화 후 하나의 그룹만 생성되는지 확인
        
        주의: LocationGrouper는 연속된 사진들 간의 거리를 비교하므로,
        각 사진이 이전 사진과 임계값 이내에 있어야 함
        """
        grouper = LocationGrouper(distance_threshold_meters=threshold)
        
        # 동일 날짜의 기준 시간
        base_datetime = datetime(2024, 11, 20, 9, 0, 0)
        
        # 연속된 사진들이 서로 임계값 이내에 있도록 좌표 생성
        # 각 사진은 이전 사진으로부터 임계값의 절반 이내로 이동
        photos = []
        current_lat = base_lat
        current_lon = base_lon
        
        for i in range(num_photos):
            photo = PhotoMetadata(
                file_path=Path(f"photo{i}.jpg"),
                datetime=base_datetime + timedelta(minutes=i * 10),  # 10분 간격
                gps_coords=(current_lat, current_lon),
                location_name=f"장소_{i}"
            )
            photos.append(photo)
            
            # 다음 사진을 위해 아주 작은 거리만큼 이동 (임계값의 10% 이내)
            # 1도 위도 ≈ 111km
            if i < num_photos - 1:  # 마지막 사진이 아니면
                lat_offset = (threshold * 0.1) / 111000  # 임계값의 10%를 도로 변환
                lon_offset = (threshold * 0.1) / (111000 * abs(current_lat) / 90)
                
                # 다음 위치로 조금 이동 (항상 같은 방향으로)
                current_lat += lat_offset
                current_lon += lon_offset
        
        # 그룹화 실행
        result = grouper.group_photos(photos)
        
        # 검증: 하나의 날짜 키만 존재해야 함
        assert len(result) == 1, f"Expected 1 date group, got {len(result)}"
        
        date_key = "1120"
        assert date_key in result, f"Expected date key {date_key} not found"
        
        # 검증: 해당 날짜에 하나의 시간 그룹만 존재해야 함
        groups = result[date_key]
        assert len(groups) == 1, (
            f"Expected 1 location group for same-location photos, got {len(groups)}. "
            f"Threshold: {threshold}m, Photos: {num_photos}"
        )
        
        # 검증: 그룹에 모든 사진이 포함되어야 함
        assert len(groups[0].photos) == num_photos, (
            f"Expected {num_photos} photos in group, got {len(groups[0].photos)}"
        )
    
    @given(
        # 첫 번째 장소 좌표 (나트랑 지역)
        location1_lat=st.floats(min_value=12.0, max_value=12.3),
        location1_lon=st.floats(min_value=109.0, max_value=109.3),
        # 두 번째 장소 좌표 (나트랑 지역, 첫 번째와 충분히 떨어진 곳)
        location2_lat=st.floats(min_value=12.3, max_value=12.5),
        location2_lon=st.floats(min_value=109.3, max_value=109.5),
        # 각 장소에서 촬영한 사진 개수
        photos_at_location1=st.integers(min_value=1, max_value=5),
        photos_at_location2=st.integers(min_value=1, max_value=5),
        # 거리 임계값
        threshold=st.floats(min_value=50.0, max_value=200.0),
    )
    def test_property_location_change_splits_groups(
        self, 
        location1_lat, 
        location1_lon, 
        location2_lat, 
        location2_lon,
        photos_at_location1,
        photos_at_location2,
        threshold
    ):
        """
        Feature: photo-organizer, Property 6: 장소 변경 시 그룹 분리
        Validates: Requirements 2.5
        
        속성: 모든 사진 시퀀스에 대해, GPS 좌표가 임계값 이상 변경되면
        새로운 시간 그룹이 생성되어야 합니다.
        
        테스트 전략:
        1. 두 개의 서로 다른 장소 좌표를 생성 (충분히 떨어진 곳)
        2. 첫 번째 장소에서 여러 사진 촬영
        3. 두 번째 장소로 이동하여 여러 사진 촬영
        4. 그룹화 후 최소 2개의 그룹이 생성되는지 확인
        """
        # 두 장소가 임계값보다 충분히 떨어져 있는지 확인
        grouper = LocationGrouper(distance_threshold_meters=threshold)
        distance = grouper._calculate_distance(
            (location1_lat, location1_lon),
            (location2_lat, location2_lon)
        )
        
        # 두 장소가 임계값의 2배 이상 떨어져 있어야 함
        # (그래야 확실히 다른 장소로 인식됨)
        if distance <= threshold * 2:
            # 이 경우는 테스트 조건에 맞지 않으므로 스킵
            return
        
        # 동일 날짜의 기준 시간
        base_datetime = datetime(2024, 11, 20, 9, 0, 0)
        
        photos = []
        
        # 첫 번째 장소에서 촬영한 사진들
        for i in range(photos_at_location1):
            photo = PhotoMetadata(
                file_path=Path(f"photo_loc1_{i}.jpg"),
                datetime=base_datetime + timedelta(minutes=i * 10),
                gps_coords=(location1_lat, location1_lon),
                location_name="장소1"
            )
            photos.append(photo)
        
        # 두 번째 장소에서 촬영한 사진들
        # 시간은 첫 번째 장소 이후부터 시작
        time_offset = photos_at_location1 * 10
        for i in range(photos_at_location2):
            photo = PhotoMetadata(
                file_path=Path(f"photo_loc2_{i}.jpg"),
                datetime=base_datetime + timedelta(minutes=time_offset + i * 10),
                gps_coords=(location2_lat, location2_lon),
                location_name="장소2"
            )
            photos.append(photo)
        
        # 그룹화 실행
        result = grouper.group_photos(photos)
        
        # 검증: 하나의 날짜 키만 존재해야 함
        assert len(result) == 1, f"Expected 1 date group, got {len(result)}"
        
        date_key = "1120"
        assert date_key in result, f"Expected date key {date_key} not found"
        
        # 검증: 해당 날짜에 최소 2개의 시간 그룹이 존재해야 함
        groups = result[date_key]
        assert len(groups) >= 2, (
            f"Expected at least 2 location groups when location changes, got {len(groups)}. "
            f"Distance between locations: {distance:.2f}m, Threshold: {threshold}m, "
            f"Photos at location 1: {photos_at_location1}, Photos at location 2: {photos_at_location2}"
        )
        
        # 검증: 첫 번째 그룹에는 첫 번째 장소의 사진들만 포함
        assert len(groups[0].photos) == photos_at_location1, (
            f"Expected {photos_at_location1} photos in first group, got {len(groups[0].photos)}"
        )
        
        # 검증: 두 번째 그룹에는 두 번째 장소의 사진들이 포함
        # (중간에 다른 그룹이 생성될 수도 있으므로 마지막 그룹 확인)
        assert len(groups[-1].photos) == photos_at_location2, (
            f"Expected {photos_at_location2} photos in last group, got {len(groups[-1].photos)}"
        )
    
    @given(
        # 기준 좌표 (나트랑 지역)
        base_lat=st.floats(min_value=12.0, max_value=12.5),
        base_lon=st.floats(min_value=109.0, max_value=109.5),
        # 거리 임계값 (50m ~ 500m)
        threshold=st.floats(min_value=50.0, max_value=500.0),
        # 테스트할 거리 비율 (임계값의 배수)
        # 0.5 = 임계값의 50% (이내), 1.5 = 임계값의 150% (초과)
        distance_ratio=st.floats(min_value=0.1, max_value=2.0),
    )
    def test_property_gps_distance_based_location_judgment(
        self,
        base_lat,
        base_lon,
        threshold,
        distance_ratio
    ):
        """
        Feature: photo-organizer, Property 15: GPS 거리 기반 동일 장소 판단
        Validates: Requirements 7.2
        
        속성: 모든 GPS 좌표 쌍과 거리 임계값에 대해,
        두 좌표 간 실제 거리가 임계값 이내이면 동일 장소로 판단되어야 하고,
        초과하면 다른 장소로 판단되어야 합니다.
        
        테스트 전략:
        1. 임의의 기준 좌표와 거리 임계값을 생성
        2. 기준 좌표로부터 특정 거리만큼 떨어진 두 번째 좌표를 생성
        3. 실제 거리가 임계값 이내인지 초과인지 확인
        4. _is_same_location() 메서드의 결과가 예상과 일치하는지 검증
        
        주의사항:
        - 위도 1도 ≈ 111km
        - 경도 1도 ≈ 111km * cos(위도)
        - 작은 거리에서는 근사값 사용 가능
        """
        grouper = LocationGrouper(distance_threshold_meters=threshold)
        
        # 목표 거리 계산 (임계값의 배수)
        target_distance = threshold * distance_ratio
        
        # 기준 좌표로부터 target_distance만큼 떨어진 좌표 생성
        # 간단하게 북쪽으로만 이동 (위도만 변경)
        # 위도 1도 ≈ 111,000m
        lat_offset = target_distance / 111000.0
        
        coords1 = (base_lat, base_lon)
        coords2 = (base_lat + lat_offset, base_lon)
        
        # 실제 거리 계산
        actual_distance = grouper._calculate_distance(coords1, coords2)
        
        # _is_same_location() 메서드 호출
        is_same = grouper._is_same_location(coords1, coords2)
        
        # 검증: 실제 거리가 임계값 이내이면 True, 초과하면 False
        expected_result = actual_distance <= threshold
        
        assert is_same == expected_result, (
            f"Distance judgment mismatch: "
            f"actual_distance={actual_distance:.2f}m, "
            f"threshold={threshold:.2f}m, "
            f"is_same={is_same}, "
            f"expected={expected_result}, "
            f"distance_ratio={distance_ratio:.2f}"
        )

    @given(
        # 행정 구역 이름 생성
        admin_area=st.text(min_size=1, max_size=20, alphabet=st.characters(blacklist_characters=',')),
        # 동일 행정 구역 내 사진 개수
        num_photos=st.integers(min_value=2, max_value=10),
    )
    def test_property_admin_area_grouping(self, admin_area, num_photos):
        """
        Feature: photo-organizer, Property 16: 행정 구역 기반 그룹 통합
        Validates: Requirements 8.1
        
        속성: 모든 사진 세트에 대해, 행정 구역 기반 통합이 활성화되면
        같은 행정 구역(시/도, 구/군)의 사진들은 하나의 그룹으로 묶여야 합니다.
        
        테스트 전략:
        1. 행정 구역 기반 그룹화를 활성화
        2. 동일한 행정 구역을 가진 여러 사진 생성
        3. GPS 좌표는 서로 다르게 설정 (거리 임계값 초과)
        4. 그룹화 후 하나의 그룹만 생성되는지 확인
        """
        # 행정 구역 기반 그룹화 활성화
        grouper = LocationGrouper(
            distance_threshold_meters=100.0,
            use_admin_area_grouping=True
        )
        
        # 동일 날짜의 기준 시간
        base_datetime = datetime(2024, 11, 20, 9, 0, 0)
        
        # 동일한 행정 구역을 가진 사진들 생성
        # GPS 좌표는 서로 멀리 떨어져 있음 (거리 임계값 초과)
        photos = []
        for i in range(num_photos):
            # 각 사진의 GPS 좌표를 다르게 설정 (약 1km씩 떨어짐)
            lat = 12.2 + (i * 0.01)  # 약 1.1km씩 증가
            lon = 109.2 + (i * 0.01)
            
            # 동일한 행정 구역을 포함하는 주소
            location_name = f"건물{i}, 거리{i}, {admin_area}, 베트남"
            
            photo = PhotoMetadata(
                file_path=Path(f"photo{i}.jpg"),
                datetime=base_datetime + timedelta(minutes=i * 10),
                gps_coords=(lat, lon),
                location_name=location_name
            )
            photos.append(photo)
        
        # 그룹화 실행
        result = grouper.group_photos(photos)
        
        # 검증: 하나의 날짜 키만 존재해야 함
        assert len(result) == 1, f"Expected 1 date group, got {len(result)}"
        
        date_key = "1120"
        assert date_key in result, f"Expected date key {date_key} not found"
        
        # 검증: 해당 날짜에 하나의 그룹만 존재해야 함
        # (같은 행정 구역이므로)
        groups = result[date_key]
        assert len(groups) == 1, (
            f"Expected 1 group for same admin area, got {len(groups)}. "
            f"Admin area: {admin_area}, Photos: {num_photos}"
        )
        
        # 검증: 그룹에 모든 사진이 포함되어야 함
        assert len(groups[0].photos) == num_photos, (
            f"Expected {num_photos} photos in group, got {len(groups[0].photos)}"
        )
    
    @given(
        # 첫 번째 행정 구역
        admin_area1=st.text(min_size=1, max_size=20, alphabet=st.characters(blacklist_characters=',')),
        # 두 번째 행정 구역 (첫 번째와 다름)
        admin_area2=st.text(min_size=1, max_size=20, alphabet=st.characters(blacklist_characters=',')),
        # 각 행정 구역에서 촬영한 사진 개수
        photos_at_area1=st.integers(min_value=1, max_value=5),
        photos_at_area2=st.integers(min_value=1, max_value=5),
    )
    def test_property_admin_area_change_splits_groups(
        self,
        admin_area1,
        admin_area2,
        photos_at_area1,
        photos_at_area2
    ):
        """
        Feature: photo-organizer, Property 17: 행정 구역 변경 시 그룹 분리
        Validates: Requirements 8.4
        
        속성: 모든 사진 시퀀스에 대해, 행정 구역 기반 통합이 활성화되면
        행정 구역이 변경될 때 새로운 그룹이 생성되어야 합니다.
        
        테스트 전략:
        1. 행정 구역 기반 그룹화를 활성화
        2. 첫 번째 행정 구역에서 여러 사진 촬영
        3. 두 번째 행정 구역으로 이동하여 여러 사진 촬영
        4. 그룹화 후 최소 2개의 그룹이 생성되는지 확인
        """
        # 두 행정 구역이 같으면 테스트 의미가 없으므로 스킵
        if admin_area1 == admin_area2:
            return
        
        # 행정 구역 기반 그룹화 활성화
        grouper = LocationGrouper(
            distance_threshold_meters=100.0,
            use_admin_area_grouping=True
        )
        
        # 동일 날짜의 기준 시간
        base_datetime = datetime(2024, 11, 20, 9, 0, 0)
        
        photos = []
        
        # 첫 번째 행정 구역에서 촬영한 사진들
        for i in range(photos_at_area1):
            location_name = f"건물{i}, 거리{i}, {admin_area1}, 베트남"
            photo = PhotoMetadata(
                file_path=Path(f"photo_area1_{i}.jpg"),
                datetime=base_datetime + timedelta(minutes=i * 10),
                gps_coords=(12.2 + i * 0.001, 109.2 + i * 0.001),
                location_name=location_name
            )
            photos.append(photo)
        
        # 두 번째 행정 구역에서 촬영한 사진들
        time_offset = photos_at_area1 * 10
        for i in range(photos_at_area2):
            location_name = f"건물{i}, 거리{i}, {admin_area2}, 베트남"
            photo = PhotoMetadata(
                file_path=Path(f"photo_area2_{i}.jpg"),
                datetime=base_datetime + timedelta(minutes=time_offset + i * 10),
                gps_coords=(12.3 + i * 0.001, 109.3 + i * 0.001),
                location_name=location_name
            )
            photos.append(photo)
        
        # 그룹화 실행
        result = grouper.group_photos(photos)
        
        # 검증: 하나의 날짜 키만 존재해야 함
        assert len(result) == 1, f"Expected 1 date group, got {len(result)}"
        
        date_key = "1120"
        assert date_key in result, f"Expected date key {date_key} not found"
        
        # 검증: 해당 날짜에 최소 2개의 그룹이 존재해야 함
        # (행정 구역이 변경되었으므로)
        groups = result[date_key]
        assert len(groups) >= 2, (
            f"Expected at least 2 groups when admin area changes, got {len(groups)}. "
            f"Admin area 1: {admin_area1}, Admin area 2: {admin_area2}, "
            f"Photos at area 1: {photos_at_area1}, Photos at area 2: {photos_at_area2}"
        )
        
        # 검증: 첫 번째 그룹에는 첫 번째 행정 구역의 사진들만 포함
        assert len(groups[0].photos) == photos_at_area1, (
            f"Expected {photos_at_area1} photos in first group, got {len(groups[0].photos)}"
        )
        
        # 검증: 마지막 그룹에는 두 번째 행정 구역의 사진들이 포함
        assert len(groups[-1].photos) == photos_at_area2, (
            f"Expected {photos_at_area2} photos in last group, got {len(groups[-1].photos)}"
        )
