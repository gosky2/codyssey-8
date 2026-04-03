"""Codyssey 공용 코어: 문제 7 센서 수집 로직."""

from __future__ import annotations

import json
import random
import time
from datetime import datetime
from pathlib import Path
from typing import Dict

_SENSOR_LABELS: tuple[tuple[str, str], ...] = (
    ('mars_base_internal_temperature', '내부 온도'),
    ('mars_base_external_temperature', '외부 온도'),
    ('mars_base_internal_humidity', '내부 습도 (%)'),
    ('mars_base_external_illuminance', '외부 조도 (lux)'),
    ('mars_base_internal_co2', '내부 CO₂'),
    ('mars_base_internal_oxygen', '내부 산소 (%)'),
)


_DEFAULT_SETTINGS_TEXT = """# 출력 항목 설정 파일 (true/false)
# 형식: key=value

# 시스템 기본 정보
info.operating_system=true
info.operating_system_version=true
info.cpu_type=true
info.cpu_cores=true
info.memory_size=true

# 시스템 부하 정보
load.cpu_realtime_usage=true
load.memory_realtime_usage=true

# 센서 스트림 표시 항목
sensor.timestamp=true
sensor.mars_base_internal_temperature=true
sensor.mars_base_external_temperature=true
sensor.mars_base_internal_humidity=true
sensor.mars_base_external_illuminance=true
sensor.mars_base_internal_co2=true
sensor.mars_base_internal_oxygen=true
"""


class DummySensor:
    """문제 7과 동일한 더미 센서."""

    def __init__(self) -> None:
        self.env_values: Dict[str, float] = {
            'mars_base_internal_temperature': 0.0,
            'mars_base_external_temperature': 0.0,
            'mars_base_internal_humidity': 0.0,
            'mars_base_external_illuminance': 0.0,
            'mars_base_internal_co2': 0.0,
            'mars_base_internal_oxygen': 0.0,
        }

    def set_env(self) -> None:
        self.env_values['mars_base_internal_temperature'] = round(random.uniform(18.0, 30.0), 2)
        self.env_values['mars_base_external_temperature'] = round(random.uniform(0.0, 21.0), 2)
        self.env_values['mars_base_internal_humidity'] = round(random.uniform(50.0, 60.0), 2)
        self.env_values['mars_base_external_illuminance'] = round(random.uniform(500.0, 715.0), 2)
        self.env_values['mars_base_internal_co2'] = round(random.uniform(0.02, 0.1), 4)
        self.env_values['mars_base_internal_oxygen'] = round(random.uniform(4.0, 7.0), 2)

    def get_env(self) -> Dict[str, float]:
        return self.env_values


class MissionComputerCore:
    """문제 7: 센서값을 주기적으로 수집·출력하는 코어 클래스."""

    def __init__(self, ds: DummySensor | None = None) -> None:
        self.ds = ds if ds is not None else DummySensor()
        self.settings = self._load_settings()
        self.env_values: Dict[str, float] = {
            'mars_base_internal_temperature': 0.0,
            'mars_base_external_temperature': 0.0,
            'mars_base_internal_humidity': 0.0,
            'mars_base_external_illuminance': 0.0,
            'mars_base_internal_co2': 0.0,
            'mars_base_internal_oxygen': 0.0,
        }

    def get_sensor_data(self) -> None:
        """문제 7: 5초마다 센서값 수집. 터미널은 읽기 쉬운 형식, 로그는 JSON."""
        try:
            while True:
                self.ds.set_env()
                self.env_values = self.ds.get_env().copy()
                print('─' * 40)
                self._print_sensor_env_terminal(self.env_values)
                self._write_sensor_log(self.env_values)
                time.sleep(5)
        except KeyboardInterrupt:
            print('Sytem stoped….')

    def _print_sensor_env_terminal(self, env_values: Dict[str, float]) -> None:
        """터미널용: setting.txt에 따라 센서 출력 항목을 필터링."""
        if self._is_enabled('sensor.timestamp', True):
            print(f'  시각: {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}')
        for key, label in _SENSOR_LABELS:
            if not self._is_enabled(f'sensor.{key}', True):
                continue
            value = env_values.get(key)
            if value is None:
                continue
            print(f'  · {label}: {value}')

    def _load_settings(self) -> Dict[str, bool]:
        """setting.txt를 읽어 출력 설정을 로드한다."""
        setting_path = Path(__file__).resolve().parent / 'setting.txt'
        if not setting_path.exists():
            setting_path.write_text(_DEFAULT_SETTINGS_TEXT, encoding='utf-8')

        loaded: Dict[str, bool] = {}
        try:
            with setting_path.open('r', encoding='utf-8') as file:
                for raw_line in file:
                    line = raw_line.strip()
                    if not line or line.startswith('#') or '=' not in line:
                        continue
                    key, raw_value = line.split('=', maxsplit=1)
                    key = key.strip()
                    loaded[key] = raw_value.strip().lower() == 'true'
        except OSError:
            return {}
        return loaded

    def _is_enabled(self, key: str, default: bool) -> bool:
        """설정이 있으면 사용하고, 없으면 기본값을 사용."""
        return self.settings.get(key, default)

    @staticmethod
    def _write_sensor_log(env_values: Dict[str, float]) -> None:
        try:
            log_dir = Path(__file__).resolve().parent / 'logs'
            log_dir.mkdir(exist_ok=True)
            log_file = log_dir / 'sensor_stream.log'
            payload = {'timestamp': datetime.now().isoformat(timespec='seconds')}
            payload.update(env_values)
            with log_file.open('a', encoding='utf-8') as file:
                file.write(json.dumps(payload, ensure_ascii=False) + '\n')
        except OSError:
            pass
