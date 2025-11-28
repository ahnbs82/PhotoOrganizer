"""
CLI 모듈의 단위 테스트
"""
import pytest
import tempfile
import shutil
import sys
import os
from pathlib import Path
from unittest.mock import patch

# src 디렉토리를 Python 경로에 추가
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from cli import parse_arguments, validate_inputs


class TestParseArguments:
    """parse_arguments 함수의 단위 테스트"""
    
    def test_parse_required_arguments(self):
        """필수 인자 파싱 테스트"""
        # 명령줄 인자 시뮬레이션
        test_args = ['program', '/source/path', '/target/path']
        
        with patch('sys.argv', test_args):
            args = parse_arguments()
            
            # 검증: 필수 인자가 올바르게 파싱되었는지 확인
            assert args.source_dir == '/source/path'
            assert args.target_dir == '/target/path'
    
    def test_parse_default_distance(self):
        """거리 임계값 기본값 테스트"""
        test_args = ['program', '/source/path', '/target/path']
        
        with patch('sys.argv', test_args):
            args = parse_arguments()
            
            # 검증: 기본값이 500.0인지 확인
            assert args.distance == 500.0
    
    def test_parse_custom_distance(self):
        """사용자 지정 거리 임계값 파싱 테스트"""
        test_args = ['program', '/source/path', '/target/path', '--distance', '200.5']
        
        with patch('sys.argv', test_args):
            args = parse_arguments()
            
            # 검증: 사용자 지정 값이 올바르게 파싱되었는지 확인
            assert args.distance == 200.5
    
    def test_parse_distance_short_option(self):
        """거리 임계값 짧은 옵션 (-d) 파싱 테스트"""
        test_args = ['program', '/source/path', '/target/path', '-d', '150']
        
        with patch('sys.argv', test_args):
            args = parse_arguments()
            
            # 검증: 짧은 옵션이 올바르게 파싱되었는지 확인
            assert args.distance == 150.0
    
    def test_parse_default_cache(self):
        """캐시 파일 기본값 테스트"""
        test_args = ['program', '/source/path', '/target/path']
        
        with patch('sys.argv', test_args):
            args = parse_arguments()
            
            # 검증: 기본값이 None인지 확인
            assert args.cache is None
    
    def test_parse_custom_cache(self):
        """사용자 지정 캐시 파일 파싱 테스트"""
        test_args = ['program', '/source/path', '/target/path', '--cache', 'my_cache.json']
        
        with patch('sys.argv', test_args):
            args = parse_arguments()
            
            # 검증: 사용자 지정 캐시 파일이 올바르게 파싱되었는지 확인
            assert args.cache == 'my_cache.json'
    
    def test_parse_cache_short_option(self):
        """캐시 파일 짧은 옵션 (-c) 파싱 테스트"""
        test_args = ['program', '/source/path', '/target/path', '-c', 'cache.json']
        
        with patch('sys.argv', test_args):
            args = parse_arguments()
            
            # 검증: 짧은 옵션이 올바르게 파싱되었는지 확인
            assert args.cache == 'cache.json'
    
    def test_parse_all_arguments(self):
        """모든 인자를 함께 파싱하는 테스트"""
        test_args = [
            'program', 
            '/source/path', 
            '/target/path',
            '--distance', '250',
            '--cache', 'geocode_cache.json'
        ]
        
        with patch('sys.argv', test_args):
            args = parse_arguments()
            
            # 검증: 모든 인자가 올바르게 파싱되었는지 확인
            assert args.source_dir == '/source/path'
            assert args.target_dir == '/target/path'
            assert args.distance == 250.0
            assert args.cache == 'geocode_cache.json'


class TestValidateInputs:
    """validate_inputs 함수의 단위 테스트"""
    
    @pytest.fixture
    def temp_dirs(self):
        """테스트용 임시 디렉토리 생성"""
        source_dir = tempfile.mkdtemp()
        target_dir = tempfile.mkdtemp()
        
        yield Path(source_dir), Path(target_dir)
        
        # 테스트 후 정리
        shutil.rmtree(source_dir, ignore_errors=True)
        shutil.rmtree(target_dir, ignore_errors=True)
    
    def test_validate_existing_source_directory(self, temp_dirs):
        """존재하는 소스 디렉토리 검증 테스트"""
        source_dir, target_dir = temp_dirs
        
        # 검증: 유효한 입력이면 True 반환
        result = validate_inputs(source_dir, target_dir, 100.0)
        assert result is True
    
    def test_validate_nonexistent_source_directory(self, temp_dirs):
        """존재하지 않는 소스 디렉토리 검증 테스트 (요구사항 5.2)"""
        _, target_dir = temp_dirs
        
        # 존재하지 않는 경로 생성
        nonexistent_dir = Path(tempfile.gettempdir()) / "nonexistent_dir_12345"
        
        # 검증: 소스 디렉토리가 없으면 False 반환
        result = validate_inputs(nonexistent_dir, target_dir, 100.0)
        assert result is False
    
    def test_validate_source_is_file_not_directory(self, temp_dirs):
        """소스 경로가 파일인 경우 검증 테스트"""
        _, target_dir = temp_dirs
        
        # 파일 생성 (디렉토리가 아님)
        temp_file = Path(tempfile.gettempdir()) / "test_file.txt"
        temp_file.write_text("test")
        
        try:
            # 검증: 소스가 디렉토리가 아니면 False 반환
            result = validate_inputs(temp_file, target_dir, 100.0)
            assert result is False
        finally:
            temp_file.unlink(missing_ok=True)
    
    def test_validate_positive_distance(self, temp_dirs):
        """양수 거리 임계값 검증 테스트"""
        source_dir, target_dir = temp_dirs
        
        # 검증: 양수 거리는 유효함
        result = validate_inputs(source_dir, target_dir, 100.0)
        assert result is True
        
        result = validate_inputs(source_dir, target_dir, 0.1)
        assert result is True
    
    def test_validate_zero_distance(self, temp_dirs):
        """0 거리 임계값 검증 테스트"""
        source_dir, target_dir = temp_dirs
        
        # 검증: 0은 유효하지 않음
        result = validate_inputs(source_dir, target_dir, 0.0)
        assert result is False
    
    def test_validate_negative_distance(self, temp_dirs):
        """음수 거리 임계값 검증 테스트"""
        source_dir, target_dir = temp_dirs
        
        # 검증: 음수는 유효하지 않음
        result = validate_inputs(source_dir, target_dir, -50.0)
        assert result is False
    
    def test_validate_creates_target_directory(self, temp_dirs):
        """대상 디렉토리 자동 생성 테스트"""
        source_dir, _ = temp_dirs
        
        # 존재하지 않는 대상 디렉토리 경로
        new_target_dir = Path(tempfile.gettempdir()) / "new_target_dir_12345"
        
        # 대상 디렉토리가 없는지 확인
        assert not new_target_dir.exists()
        
        try:
            # 검증: 대상 디렉토리가 자동으로 생성되고 True 반환
            result = validate_inputs(source_dir, new_target_dir, 100.0)
            assert result is True
            assert new_target_dir.exists()
            assert new_target_dir.is_dir()
        finally:
            # 정리
            if new_target_dir.exists():
                shutil.rmtree(new_target_dir, ignore_errors=True)
    
    def test_validate_existing_target_directory(self, temp_dirs):
        """이미 존재하는 대상 디렉토리 검증 테스트"""
        source_dir, target_dir = temp_dirs
        
        # 대상 디렉토리가 이미 존재함
        assert target_dir.exists()
        
        # 검증: 이미 존재하는 대상 디렉토리도 유효함
        result = validate_inputs(source_dir, target_dir, 100.0)
        assert result is True
    
    def test_validate_all_valid_inputs(self, temp_dirs):
        """모든 입력이 유효한 경우 테스트"""
        source_dir, target_dir = temp_dirs
        
        # 검증: 모든 입력이 유효하면 True 반환
        result = validate_inputs(source_dir, target_dir, 150.0)
        assert result is True
    
    def test_validate_multiple_invalid_conditions(self, temp_dirs):
        """여러 조건이 동시에 유효하지 않은 경우 테스트"""
        _, target_dir = temp_dirs
        
        # 존재하지 않는 소스 디렉토리 + 음수 거리
        nonexistent_dir = Path(tempfile.gettempdir()) / "nonexistent_dir_99999"
        
        # 검증: 하나라도 유효하지 않으면 False 반환
        result = validate_inputs(nonexistent_dir, target_dir, -100.0)
        assert result is False
