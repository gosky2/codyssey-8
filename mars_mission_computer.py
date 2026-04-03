"""Codyssey 문제 8: 문제 7 MissionComputer에 시스템·부하 조회 추가."""

from __future__ import annotations

import os
import platform
import time
from typing import Dict

from mission_computer_core import DummySensor, MissionComputerCore


class MissionComputer(MissionComputerCore):
    """문제 7 미션 컴퓨터 + 문제 8 시스템 정보·부하 조회."""

    def get_mission_computer_info(self) -> Dict[str, str]:
        """운영체제·CPU·메모리 정보 조회. 터미널은 읽기 쉬운 형식으로 출력."""
        info: Dict[str, str] = {
            'operating_system': 'N/A',
            'operating_system_version': 'N/A',
            'cpu_type': 'N/A',
            'cpu_cores': 'N/A',
            'memory_size': 'N/A',
        }
        try:
            info['operating_system'] = platform.system() or 'N/A'
            info['operating_system_version'] = platform.version() or 'N/A'
            info['cpu_type'] = platform.processor() or platform.machine() or 'N/A'
            info['cpu_cores'] = str(os.cpu_count() or 'N/A')
            info['memory_size'] = self._read_total_memory()
        except (OSError, ValueError, RuntimeError) as error:
            info['error'] = f'system info read failed: {error}'

        print('─' * 40)
        print('  [시스템 기본 정보]')
        if self._is_enabled('info.operating_system', True):
            print(f"  · 운영체제: {info['operating_system']}")
        if self._is_enabled('info.operating_system_version', True):
            print(f"  · OS 버전: {info['operating_system_version']}")
        if self._is_enabled('info.cpu_type', True):
            print(f"  · CPU: {info['cpu_type']}")
        if self._is_enabled('info.cpu_cores', True):
            print(f"  · CPU 코어 수: {info['cpu_cores']}")
        if self._is_enabled('info.memory_size', True):
            print(f"  · 총 메모리: {info['memory_size']}")
        if 'error' in info:
            print(f"  · 오류: {info['error']}")
        return info

    def get_mission_computer_load(self) -> Dict[str, str]:
        """CPU·메모리 실시간 사용량 조회. 터미널은 읽기 쉬운 형식으로 출력."""
        load: Dict[str, str] = {
            'cpu_realtime_usage': 'N/A',
            'memory_realtime_usage': 'N/A',
        }
        try:
            load['cpu_realtime_usage'] = self._read_cpu_usage_percent()
            load['memory_realtime_usage'] = self._read_memory_usage_percent()
        except (OSError, ValueError, RuntimeError) as error:
            load['error'] = f'system load read failed: {error}'

        print('─' * 40)
        print('  [시스템 부하 (실시간)]')
        if self._is_enabled('load.cpu_realtime_usage', True):
            print(f"  · CPU 사용률: {load['cpu_realtime_usage']}")
        if self._is_enabled('load.memory_realtime_usage', True):
            print(f"  · 메모리 사용률: {load['memory_realtime_usage']}")
        if 'error' in load:
            print(f"  · 오류: {load['error']}")
        return load

    @staticmethod
    def _read_total_memory() -> str:
        with open('/proc/meminfo', 'r', encoding='utf-8') as file:
            for line in file:
                if line.startswith('MemTotal:'):
                    parts = line.split()
                    kb = int(parts[1])
                    gb = kb / (1024 * 1024)
                    return f'{gb:.2f} GB'
        return 'N/A'

    @staticmethod
    def _read_memory_usage_percent() -> str:
        values: Dict[str, int] = {}
        with open('/proc/meminfo', 'r', encoding='utf-8') as file:
            for line in file:
                key, raw_value = line.split(':', maxsplit=1)
                if key in {'MemTotal', 'MemAvailable'}:
                    values[key] = int(raw_value.strip().split()[0])
        total = values.get('MemTotal')
        available = values.get('MemAvailable')
        if not total or available is None:
            return 'N/A'
        used_percent = ((total - available) / total) * 100
        return f'{used_percent:.2f}%'

    @staticmethod
    def _read_cpu_usage_percent() -> str:
        first = MissionComputer._read_cpu_times()
        time.sleep(0.2)
        second = MissionComputer._read_cpu_times()
        idle_delta = second['idle'] - first['idle']
        total_delta = second['total'] - first['total']
        if total_delta <= 0:
            return 'N/A'
        usage = (1 - (idle_delta / total_delta)) * 100
        return f'{usage:.2f}%'

    @staticmethod
    def _read_cpu_times() -> Dict[str, int]:
        with open('/proc/stat', 'r', encoding='utf-8') as file:
            first_line = file.readline().strip()
        parts = first_line.split()
        if len(parts) < 5 or parts[0] != 'cpu':
            raise ValueError('invalid /proc/stat format')
        times = [int(value) for value in parts[1:]]
        idle = times[3] + (times[4] if len(times) > 4 else 0)
        total = sum(times)
        return {'idle': idle, 'total': total}


def main() -> None:
    """기본 정보 출력 후 메뉴 입력으로 원하는 정보 조회."""
    runComputer = MissionComputer()
    print('[기본 정보]')
    runComputer.get_mission_computer_info()

    while True:
        print('\n[메뉴] 보고 싶은 항목을 선택하세요.')
        print('1) 시스템 기본 정보')
        print('2) 시스템 부하 정보')
        print('3) 센서 데이터 스트림(5초 주기, Ctrl+C로 중단)')
        print('q) 종료')
        choice = input('선택: ').strip().lower()

        if choice == '1':
            runComputer.get_mission_computer_info()
        elif choice == '2':
            runComputer.get_mission_computer_load()
        elif choice == '3':
            runComputer.get_sensor_data()
        elif choice == 'q':
            print('프로그램을 종료합니다.')
            break
        else:
            print("올바른 메뉴를 입력하세요. (1, 2, 3, q)")


if __name__ == '__main__':
    main()
