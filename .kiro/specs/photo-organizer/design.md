# 설계 문서

## 개요

Photo Organizer는 사진 파일의 EXIF 메타데이터를 분석하여 날짜와 GPS 거리 기반으로 자동 분류하는 Python 애플리케이션입니다. 시스템은 촬영 날짜별로 최상위 폴더를 생성하고, 각 날짜 내에서 GPS 거리 임계값(기본 500m)을 기준으로 시간대와 장소별로 하위 폴더를 만들어 사진을 복사합니다. 선택적으로 행정 구역 기반 통합을 활성화하여 같은 지역 내 이동을 하나의 그룹으로 묶을 수 있습니다. GPS 좌표는 읽기 쉬운 행정 구역명으로 변환되어 폴더명에 표시됩니다.

## 아키텍처

시스템은 다음과 같은 레이어로 구성됩니다:

```
┌─────────────────────────────────────┐
│      CLI Interface Layer            │
│  (사용자 입력, 진행 상황 표시)        │
└─────────────────────────────────────┘
              ↓
┌─────────────────────────────────────┐
│    Orchestration Layer              │
│  (PhotoOrganizer - 전체 흐름 제어)   │
└─────────────────────────────────────┘
              ↓
┌──────────────┬──────────────┬───────────────┐
│ EXIF Reader  │  Geocoder    │ File Manager  │
│   Layer      │    Layer     │    Layer      │
└──────────────┴──────────────┴───────────────┘
              ↓
┌─────────────────────────────────────┐
│      File System / External APIs    │
└─────────────────────────────────────┘
```

**레이어 설명:**
- **CLI Interface**: 사용자와의 상호작용 담당
- **Orchestration**: 전체 작업 흐름 조율
- **EXIF Reader**: 이미지 메타데이터 추출
- **Geocoder**: GPS 좌표를 주소로 변환
- **File Manager**: 파일 복사 및 폴더 생성

## 컴포넌트 및 인터페이스

### 1. PhotoMetadata (데이터 클래스)

사진의 메타데이터를 담는 데이터 클래스입니다.

```python
@dataclass
class PhotoMetadata:
    file_path: Path
    datetime: datetime
    gps_coords: Optional[Tuple[float, float]]  # (latitude, longitude)
    location_name: Optional[str]
```

### 2. ExifReader

EXIF 데이터를 추출하는 컴포넌트입니다.

```python
class ExifReader:
    def extract_metadata(self, image_path: Path) -> PhotoMetadata:
        """이미지 파일에서 메타데이터를 추출합니다."""
        pass
    
    def _get_datetime(self, exif_data) -> datetime:
        """EXIF에서 촬영 날짜를 추출합니다."""
        pass
    
    def _get_gps_coords(self, exif_data) -> Optional[Tuple[float, float]]:
        """EXIF에서 GPS 좌표를 추출합니다."""
        pass
```

### 3. Geocoder

GPS 좌표를 주소로 변환하는 컴포넌트입니다.

```python
class Geocoder:
    def __init__(self, cache_file: Optional[Path] = None):
        """지오코더를 초기화합니다. 캐시 파일로 API 호출을 최소화합니다."""
        pass
    
    def coords_to_address(self, coords: Tuple[float, float]) -> str:
        """GPS 좌표를 한국어 주소 문자열로 변환합니다.
        
        geopy의 Nominatim을 사용하며, language='ko' 파라미터로 한국어 결과를 받습니다.
        주소는 전체 형식으로 반환되며, 행정 구역 추출은 LocationGrouper에서 처리합니다.
        """
        pass
    
    def _sanitize_folder_name(self, name: str, max_length: int = 50) -> str:
        """폴더명으로 사용 가능하도록 문자열을 정리합니다.
        
        파일 시스템에서 허용되지 않는 문자(/, \, :, *, ?, ", <, >, |)를 제거하고,
        최대 길이를 초과하면 축약합니다.
        """
        pass
```

### 4. LocationGrouper

시간과 GPS 거리를 기준으로 사진을 그룹화하는 컴포넌트입니다.

```python
@dataclass
class PhotoGroup:
    start_time: datetime
    end_time: datetime
    location_name: str
    photos: List[PhotoMetadata]

class LocationGrouper:
    def __init__(self, distance_threshold_meters: float = 500.0, 
                 use_admin_area_grouping: bool = False):
        """거리 임계값과 행정 구역 기반 그룹화 옵션을 설정합니다.
        
        Args:
            distance_threshold_meters: GPS 거리 임계값 (기본 500m)
            use_admin_area_grouping: 행정 구역 기반 통합 활성화 여부
        """
        pass
    
    def group_photos(self, photos: List[PhotoMetadata]) -> Dict[str, List[PhotoGroup]]:
        """사진을 날짜별, GPS 거리 또는 행정 구역 기준으로 그룹화합니다.
        
        use_admin_area_grouping이 True이면 행정 구역 기반으로 그룹화하고,
        False이면 GPS 거리 기반으로 그룹화합니다.
        
        Returns:
            Dict[날짜문자열, List[PhotoGroup]]
        """
        pass
    
    def _calculate_distance(self, coords1: Tuple[float, float], 
                           coords2: Tuple[float, float]) -> float:
        """두 GPS 좌표 간 거리를 Haversine 공식으로 계산합니다 (미터)."""
        pass
    
    def _is_same_location(self, coords1: Optional[Tuple[float, float]], 
                         coords2: Optional[Tuple[float, float]]) -> bool:
        """두 좌표가 거리 임계값 이내인지 판단합니다."""
        pass
    
    def _extract_admin_area(self, location_name: Optional[str]) -> str:
        """주소에서 행정 구역(시/도, 구/군)을 추출합니다.
        
        예: "Pizza 4P, 26-28, Trần Phú, 프억호아, 냐짱(나트랑), 카인호아성, 57131, 베트남"
           → "카인호아성"
        """
        pass
```

### 5. FileOrganizer

파일 복사 및 폴더 구조 생성을 담당하는 컴포넌트입니다.

```python
class FileOrganizer:
    def __init__(self, target_dir: Path):
        """대상 디렉토리를 설정합니다."""
        pass
    
    def organize_photos(self, grouped_photos: Dict[str, List[PhotoGroup]]) -> int:
        """그룹화된 사진을 폴더 구조에 맞게 복사합니다.
        
        Returns:
            복사된 파일 수
        """
        pass
    
    def _create_folder_structure(self, date_str: str, group: PhotoGroup) -> Path:
        """날짜/시간대_장소 폴더 구조를 생성합니다."""
        pass
    
    def _copy_photo(self, source: Path, destination: Path) -> bool:
        """사진을 복사하고 중복 시 파일명을 조정합니다."""
        pass
    
    def _handle_duplicate(self, file_path: Path) -> Path:
        """중복 파일명을 처리합니다 (예: photo.jpg -> photo_1.jpg)."""
        pass
```

### 6. PhotoOrganizer (메인 오케스트레이터)

전체 작업을 조율하는 메인 컴포넌트입니다.

```python
class PhotoOrganizer:
    def __init__(self, source_dir: Path, target_dir: Path, 
                 distance_threshold: float = 500.0,
                 use_admin_area_grouping: bool = False):
        """Photo Organizer를 초기화합니다.
        
        Args:
            source_dir: 원본 사진 디렉토리
            target_dir: 정리된 사진을 복사할 디렉토리
            distance_threshold: GPS 거리 임계값 (기본 500m)
            use_admin_area_grouping: 행정 구역 기반 통합 활성화 여부
        """
        self.exif_reader = ExifReader()
        self.geocoder = Geocoder()
        self.grouper = LocationGrouper(distance_threshold, use_admin_area_grouping)
        self.file_organizer = FileOrganizer(target_dir)
    
    def organize(self, progress_callback: Optional[Callable] = None) -> None:
        """전체 정리 작업을 실행합니다."""
        pass
    
    def _find_image_files(self) -> List[Path]:
        """소스 디렉토리에서 이미지 파일을 찾습니다."""
        pass
    
    def _extract_all_metadata(self, image_files: List[Path], 
                             progress_callback: Optional[Callable]) -> List[PhotoMetadata]:
        """모든 이미지에서 메타데이터를 추출합니다."""
        pass
```

## 데이터 모델

### PhotoMetadata
- `file_path`: 원본 파일 경로
- `datetime`: 촬영 날짜/시간
- `gps_coords`: GPS 좌표 (위도, 경도) 또는 None
- `location_name`: 장소명 (지오코딩 결과) 또는 None

### PhotoGroup
- `start_time`: 그룹의 시작 시간
- `end_time`: 그룹의 종료 시간
- `location_name`: 장소명
- `photos`: 그룹에 속한 사진들의 메타데이터 리스트

### 폴더 구조
```
대상_디렉토리/
├── 1120/
│   ├── 0900~1030_나트랑해변/
│   │   ├── photo1.jpg
│   │   └── photo2.jpg
│   ├── 1100~1200_나트랑시내/
│   │   └── photo3.jpg
│   └── 1400~1600_빈펄랜드/
│       └── photo4.jpg
└── 1121/
    └── 0800~0900_호텔/
        └── photo5.jpg
```



## 정확성 속성

*속성(Property)은 시스템의 모든 유효한 실행에서 참이어야 하는 특성 또는 동작입니다. 본질적으로 시스템이 무엇을 해야 하는지에 대한 형식적 진술입니다. 속성은 사람이 읽을 수 있는 명세와 기계가 검증 가능한 정확성 보장 사이의 다리 역할을 합니다.*

### 속성 1: EXIF 날짜 추출 정확성
*모든* 유효한 EXIF 데이터를 포함한 이미지 파일에 대해, 추출된 촬영 날짜는 EXIF에 저장된 원본 날짜와 일치해야 합니다.
**검증: 요구사항 1.1**

### 속성 2: 날짜 폴더명 형식
*모든* 날짜에 대해, 생성된 폴더명은 "MMDD" 형식(4자리 숫자)이어야 하며, 월은 01-12, 일은 01-31 범위여야 합니다.
**검증: 요구사항 1.2**

### 속성 3: 폴더 재사용 멱등성
*모든* 날짜에 대해, 동일한 날짜의 사진을 여러 번 처리해도 해당 날짜 폴더는 한 번만 생성되어야 합니다.
**검증: 요구사항 1.4**

### 속성 4: 동일 장소 그룹화
*모든* 동일한 GPS 좌표(거리 임계값 이내)를 가진 사진 세트에 대해, 해당 사진들은 하나의 시간 그룹으로 묶여야 합니다.
**검증: 요구사항 2.2**

### 속성 5: 시간 그룹 폴더명 형식
*모든* 시간 그룹에 대해, 생성된 폴더명은 "HHMM~HHMM_장소명" 형식이어야 하며, 시작 시간은 종료 시간보다 이전이거나 같아야 합니다.
**검증: 요구사항 2.3**

### 속성 6: 장소 변경 시 그룹 분리
*모든* 사진 시퀀스에 대해, GPS 좌표가 임계값 이상 변경되면 새로운 시간 그룹이 생성되어야 합니다.
**검증: 요구사항 2.5**

### 속성 7: 장소명 문자 정리
*모든* 장소명 문자열에 대해, 정리된 결과는 파일 시스템에서 허용되지 않는 문자(/, \, :, *, ?, ", <, >, |)를 포함하지 않아야 합니다.
**검증: 요구사항 3.3**

### 속성 8: 장소명 길이 제한
*모든* 장소명 문자열에 대해, 정리된 결과의 길이는 설정된 최대 길이(기본 50자)를 초과하지 않아야 합니다.
**검증: 요구사항 3.4**

### 속성 9: 원본 파일 보존
*모든* 파일 작업에 대해, 작업 완료 후 소스 디렉토리의 원본 파일은 여전히 존재하고 변경되지 않아야 합니다.
**검증: 요구사항 4.1**

### 속성 10: 중복 파일명 처리
*모든* 파일에 대해, 대상 위치에 동일한 이름의 파일이 이미 존재하면, 새 파일명은 원본 파일명에 번호가 추가된 형태여야 합니다.
**검증: 요구사항 4.2**

### 속성 11: 파일 복사 메타데이터 보존
*모든* 복사된 파일에 대해, 복사본의 파일 크기와 내용은 원본과 동일해야 합니다.
**검증: 요구사항 4.3**

### 속성 12: 재귀적 이미지 파일 검색
*모든* 디렉토리 구조에 대해, 하위 디렉토리를 포함한 모든 이미지 파일이 검색되어야 합니다.
**검증: 요구사항 5.3**

### 속성 13: 이미지 확장자 필터링
*모든* 파일 세트에 대해, 검색 결과는 지정된 이미지 확장자(.jpg, .jpeg, .png, .heic 등)를 가진 파일만 포함해야 합니다.
**검증: 요구사항 5.4**

### 속성 14: 처리 통계 정확성
*모든* 파일 세트에 대해, 작업 완료 후 보고된 처리 파일 수는 실제로 복사된 파일 수와 일치해야 합니다.
**검증: 요구사항 6.3**

### 속성 15: GPS 거리 기반 동일 장소 판단
*모든* GPS 좌표 쌍과 거리 임계값에 대해, 두 좌표 간 실제 거리가 임계값(기본 500m) 이내이면 동일 장소로 판단되어야 하고, 초과하면 다른 장소로 판단되어야 합니다.
**검증: 요구사항 7.2**

### 속성 16: 행정 구역 기반 그룹 통합
*모든* 사진 세트에 대해, 행정 구역 기반 통합이 활성화되면 같은 행정 구역(시/도, 구/군)의 사진들은 하나의 그룹으로 묶여야 합니다.
**검증: 요구사항 8.1**

### 속성 17: 행정 구역 변경 시 그룹 분리
*모든* 사진 시퀀스에 대해, 행정 구역 기반 통합이 활성화되면 행정 구역이 변경될 때 새로운 그룹이 생성되어야 합니다.
**검증: 요구사항 8.4**

## 오류 처리

### EXIF 데이터 누락
- EXIF 데이터에 촬영 날짜가 없는 경우: 파일의 수정 날짜를 대체 값으로 사용
- GPS 좌표가 없는 경우: "위치정보없음"을 장소명으로 사용
- 손상된 EXIF 데이터: 로그에 경고를 기록하고 파일 메타데이터 사용

### 지오코딩 실패
- API 호출 실패: GPS 좌표를 문자열로 변환하여 사용 (예: "12.345_67.890")
- 네트워크 오류: 재시도 로직 적용 (최대 3회), 실패 시 좌표 사용
- 캐시 활용: 동일한 좌표에 대한 반복 API 호출 방지

### 파일 시스템 오류
- 파일 복사 실패: 오류를 로그에 기록하고 다음 파일로 진행
- 폴더 생성 실패: 상위 폴더부터 재귀적으로 생성 시도
- 권한 오류: 명확한 오류 메시지와 함께 작업 중단
- 디스크 공간 부족: 작업 중단 및 사용자에게 알림

### 입력 검증 오류
- 소스 디렉토리 미존재: 명확한 오류 메시지와 함께 즉시 종료
- 대상 디렉토리 생성 불가: 권한 확인 후 오류 메시지 표시
- 잘못된 거리 임계값: 기본값(100m) 사용 및 경고 표시

## 테스트 전략

### 단위 테스트

각 컴포넌트의 핵심 기능을 독립적으로 테스트합니다:

**ExifReader 테스트:**
- EXIF 데이터가 있는 이미지에서 날짜 추출
- EXIF 데이터가 없는 이미지 처리 (파일 수정 날짜 사용)
- GPS 좌표 추출 및 변환
- 손상된 EXIF 데이터 처리

**Geocoder 테스트:**
- 유효한 GPS 좌표를 한국어 주소로 변환
- 캐시 동작 확인
- 장소명 문자 정리 (특수 문자 제거)
- 장소명 길이 제한
- API 실패 시 좌표 문자열 반환

**LocationGrouper 테스트:**
- 동일 장소 사진 그룹화
- 장소 변경 시 그룹 분리
- GPS 거리 계산 정확성
- 시간순 정렬
- GPS 정보 없는 사진 처리

**FileOrganizer 테스트:**
- 폴더 구조 생성 (날짜/시간대_장소)
- 파일 복사 및 원본 보존
- 중복 파일명 처리
- 메타데이터 보존

### 속성 기반 테스트 (Property-Based Testing)

**사용 라이브러리:** Python의 `hypothesis` 라이브러리

**테스트 구성:**
- 각 속성 기반 테스트는 최소 100회 반복 실행
- 각 테스트는 설계 문서의 정확성 속성을 명시적으로 참조
- 태그 형식: `# Feature: photo-organizer, Property {번호}: {속성 텍스트}`

**주요 속성 테스트:**

1. **날짜 폴더명 형식 속성 (속성 2)**
   - 임의의 날짜 생성
   - 폴더명이 MMDD 형식인지 검증

2. **동일 장소 그룹화 속성 (속성 4)**
   - 임의의 GPS 좌표와 거리 임계값 생성
   - 임계값 이내의 사진들이 하나의 그룹으로 묶이는지 검증

3. **장소명 문자 정리 속성 (속성 7)**
   - 특수 문자가 포함된 임의의 문자열 생성
   - 정리된 결과에 금지된 문자가 없는지 검증

4. **장소명 길이 제한 속성 (속성 8)**
   - 임의 길이의 문자열 생성
   - 정리된 결과가 최대 길이를 초과하지 않는지 검증

5. **원본 파일 보존 속성 (속성 9)**
   - 임의의 파일 생성 및 복사
   - 원본 파일이 여전히 존재하고 변경되지 않았는지 검증

6. **중복 파일명 처리 속성 (속성 10)**
   - 동일한 파일을 여러 번 복사
   - 각 복사본이 고유한 파일명을 가지는지 검증

7. **이미지 확장자 필터링 속성 (속성 13)**
   - 다양한 확장자의 파일 생성
   - 이미지 파일만 선택되는지 검증

8. **GPS 거리 기반 판단 속성 (속성 15)**
   - 임의의 GPS 좌표 쌍과 임계값 생성
   - 거리 계산 및 동일 장소 판단이 올바른지 검증

### 통합 테스트

전체 시스템의 엔드투엔드 동작을 테스트합니다:

- 샘플 이미지 세트로 전체 정리 프로세스 실행
- 생성된 폴더 구조 검증
- 복사된 파일 수 및 내용 검증
- 다양한 거리 임계값으로 재그룹화 테스트

### 엣지 케이스 테스트

- EXIF 데이터가 없는 이미지
- GPS 정보가 없는 이미지
- 지오코딩 API 실패 시나리오
- 파일 복사 중 오류 발생
- 소스 디렉토리 미존재
- 매우 긴 장소명
- 특수 문자가 많은 장소명
- 동일한 시간에 촬영된 사진들
- 빈 디렉토리

### 테스트 데이터

- 실제 EXIF 데이터를 포함한 샘플 이미지 세트
- 베트남 나트랑 지역의 GPS 좌표 샘플
- 다양한 날짜/시간대의 사진
- GPS 정보가 있는/없는 사진 혼합

## 구현 고려사항

### 성능 최적화
- 지오코딩 결과 캐싱으로 API 호출 최소화
- 대용량 이미지 처리 시 메모리 효율적인 스트리밍
- 병렬 처리 가능성 검토 (멀티스레딩)

### 확장성
- 다양한 지오코딩 서비스 지원 (Nominatim, Google Maps 등)
- 설정 파일을 통한 커스터마이징
- 플러그인 방식의 장소명 번역기

### 사용성
- 명확한 진행 상황 표시
- 상세한 로그 파일 생성
- 드라이런(dry-run) 모드 지원
- 작업 취소 기능

### 의존성
- **Pillow**: 이미지 처리 및 EXIF 읽기
- **geopy**: 지오코딩 (Nominatim 사용)
- **hypothesis**: 속성 기반 테스트
- **pytest**: 테스트 프레임워크
- **tqdm**: 진행 상황 표시
