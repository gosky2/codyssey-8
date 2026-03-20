#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""미션 컴퓨터 시스템 상태 조회 (챕터 8)."""

import json
import os
import platform
import re
import subprocess
import time
from pathlib import Path


class MissionComputer:
    """화성 미션 컴퓨터 시뮬레이션: 로컬 호스트 시스템 정보/부하 조회."""

    _SETTING_KEYS = (
        'operating_system',
        'operating_system_version',
        'cpu_type',
        'cpu_core_count',
        'memory_size',
        'cpu_usage',
        'memory_usage',
    )

    def __init__(self):
        self._settings = self.load_settings()

    def load_settings(self):
        """setting.txt에서 출력 항목 on/off 로드. 실패 시 전부 True."""
        defaults = {k: True for k in self._SETTING_KEYS}
        path = Path(__file__).resolve().parent / 'setting.txt'
        try:
            if not path.is_file():
                return defaults
            text = path.read_text(encoding='utf-8', errors='replace')
        except OSError:
            return defaults

        for raw_line in text.splitlines():
            line = raw_line.strip()
            if not line or line.startswith('#'):
                continue
            if '=' not in line:
                continue
            key, _, val = line.partition('=')
            key = key.strip()
            val = val.strip().lower()
            if key in defaults:
                defaults[key] = val in ('true', '1', 'yes', 'on')
        return defaults

    def _filter_by_settings(self, data):
        """설정이 False인 키는 결과에서 제외."""
        return {k: v for k, v in data.items() if self._settings.get(k, True)}

    def _print_json(self, data):
        print(json.dumps(data, indent=4, ensure_ascii=False))

    @staticmethod
    def _bytes_to_gb_str(num_bytes):
        if num_bytes is None or num_bytes <= 0:
            return '확인 불가'
        gb = num_bytes / (1024 ** 3)
        return f'{gb:.2f} GB'

    def _get_total_memory(self):
        """총 실제 메모리 크기(byte). 실패 시 None."""
        system = platform.system()
        if system == 'Linux':
            try:
                with open('/proc/meminfo', encoding='utf-8', errors='replace') as f:
                    for line in f:
                        if line.startswith('MemTotal:'):
                            parts = line.split()
                            kb = int(parts[1])
                            return kb * 1024
            except (OSError, ValueError, IndexError):
                return None
        elif system == 'Darwin':
            try:
                out = subprocess.run(
                    ['sysctl', '-n', 'hw.memsize'],
                    capture_output=True,
                    text=True,
                    timeout=5,
                    check=False,
                )
                if out.returncode == 0 and out.stdout.strip():
                    return int(out.stdout.strip())
            except (OSError, ValueError, subprocess.SubprocessError):
                return None
        elif system == 'Windows':
            try:
                out = subprocess.run(
                    [
                        'powershell',
                        '-NoProfile',
                        '-Command',
                        '(Get-CimInstance Win32_ComputerSystem).TotalPhysicalMemory',
                    ],
                    capture_output=True,
                    text=True,
                    timeout=10,
                    check=False,
                )
                if out.returncode == 0 and out.stdout.strip():
                    return int(out.stdout.strip())
            except (OSError, ValueError, subprocess.SubprocessError):
                try:
                    out = subprocess.run(
                        ['wmic', 'computersystem', 'get', 'TotalPhysicalMemory'],
                        capture_output=True,
                        text=True,
                        timeout=10,
                        check=False,
                    )
                    if out.returncode == 0:
                        lines = [
                            ln.strip()
                            for ln in out.stdout.splitlines()
                            if ln.strip() and 'TotalPhysicalMemory' not in ln
                        ]
                        if lines:
                            return int(lines[0])
                except (OSError, ValueError, subprocess.SubprocessError):
                    return None
        return None

    def _get_cpu_usage(self):
        """CPU 사용률 0~100 (float). 실패 시 None."""
        system = platform.system()
        if system == 'Linux':
            try:
                def read_cpu_times():
                    with open('/proc/stat', encoding='utf-8', errors='replace') as f:
                        line = f.readline()
                    parts = line.split()
                    if len(parts) < 5:
                        return None
                    nums = [int(x) for x in parts[1:]]
                    idle = nums[3] + (nums[4] if len(nums) > 4 else 0)
                    total = sum(nums)
                    return idle, total

                t1 = read_cpu_times()
                if t1 is None:
                    return None
                idle1, total1 = t1
                time.sleep(0.1)
                t2 = read_cpu_times()
                if t2 is None:
                    return None
                idle2, total2 = t2
                didle = idle2 - idle1
                dtotal = total2 - total1
                if dtotal <= 0:
                    return None
                pct = (1.0 - (didle / dtotal)) * 100.0
                return max(0.0, min(100.0, pct))
            except (OSError, ValueError, IndexError):
                return None
        elif system == 'Darwin':
            try:
                out = subprocess.run(
                    ['top', '-l', '2', '-s', '1', '-stats', 'cpu'],
                    capture_output=True,
                    text=True,
                    timeout=15,
                    check=False,
                )
                if out.returncode != 0 or 'CPU usage:' not in out.stdout:
                    out = subprocess.run(
                        ['top', '-l', '2', '-s', '1'],
                        capture_output=True,
                        text=True,
                        timeout=15,
                        check=False,
                    )
                if out.returncode != 0:
                    return None
                last = None
                for ln in out.stdout.splitlines():
                    if 'CPU usage:' in ln:
                        last = ln
                if not last:
                    return None
                m = re.search(
                    r'CPU usage:\s*([\d.]+)%\s*user,\s*([\d.]+)%\s*sys',
                    last,
                )
                if not m:
                    m = re.search(r'CPU usage:\s*([\d.]+)%\s*user', last)
                if m:
                    user = float(m.group(1))
                    sys_p = float(m.group(2)) if len(m.groups()) > 1 else 0.0
                    return max(0.0, min(100.0, user + sys_p))
            except (OSError, ValueError, subprocess.SubprocessError):
                return None
        elif system == 'Windows':
            try:
                out = subprocess.run(
                    [
                        'powershell',
                        '-NoProfile',
                        '-Command',
                        (
                            '(Get-CimInstance Win32_Processor | '
                            'Measure-Object -Property LoadPercentage -Average).Average'
                        ),
                    ],
                    capture_output=True,
                    text=True,
                    timeout=10,
                    check=False,
                )
                if out.returncode == 0 and out.stdout.strip():
                    val = float(out.stdout.strip())
                    return max(0.0, min(100.0, val))
                out2 = subprocess.run(
                    ['wmic', 'cpu', 'get', 'loadpercentage'],
                    capture_output=True,
                    text=True,
                    timeout=10,
                    check=False,
                )
                if out2.returncode == 0:
                    for ln in out2.stdout.splitlines():
                        ln = ln.strip()
                        if ln.isdigit():
                            return max(0.0, min(100.0, float(ln)))
            except (OSError, ValueError, subprocess.SubprocessError):
                return None
        return None

    def _get_memory_usage(self):
        """메모리 사용률 0~100 (float). 실패 시 None."""
        system = platform.system()
        if system == 'Linux':
            try:
                mem = {}
                with open('/proc/meminfo', encoding='utf-8', errors='replace') as f:
                    for line in f:
                        if ':' in line:
                            k, v = line.split(':', 1)
                            k = k.strip()
                            parts = v.split()
                            if parts:
                                mem[k] = int(parts[0]) * 1024
                total = mem.get('MemTotal')
                avail = mem.get('MemAvailable')
                if total is None or total <= 0:
                    return None
                if avail is None:
                    free = mem.get('MemFree', 0)
                    cached = mem.get('Cached', 0)
                    buffers = mem.get('Buffers', 0)
                    avail = free + cached + buffers
                used = total - avail
                if used < 0:
                    used = 0
                return max(0.0, min(100.0, (used / total) * 100.0))
            except (OSError, ValueError, KeyError, ZeroDivisionError):
                return None
        elif system == 'Darwin':
            try:
                out = subprocess.run(
                    ['top', '-l', '1'],
                    capture_output=True,
                    text=True,
                    timeout=10,
                    check=False,
                )
                if out.returncode != 0:
                    return None

                def to_bytes(num, unit):
                    u = (unit or 'M').upper()
                    mult = {'K': 1024, 'M': 1024 ** 2, 'G': 1024 ** 3}.get(u, 1024 ** 2)
                    return int(float(num) * mult)

                m = re.search(
                    r'PhysMem:\s*([0-9.]+)([KMG]?)\s+used'
                    r'(?:\s*\([^)]*\))?'
                    r'\s*,\s*'
                    r'([0-9.]+)([KMG]?)\s+unused',
                    out.stdout,
                    re.DOTALL | re.IGNORECASE,
                )
                if not m:
                    return None
                used_b = to_bytes(m.group(1), m.group(2))
                unused_b = to_bytes(m.group(3), m.group(4))
                total_b = used_b + unused_b
                if total_b <= 0:
                    return None
                return max(0.0, min(100.0, (used_b / total_b) * 100.0))
            except (OSError, ValueError, subprocess.SubprocessError):
                return None
        elif system == 'Windows':
            try:
                ps = (
                    '$os = Get-CimInstance Win32_OperatingSystem; '
                    '$t = [double]$os.TotalVisibleMemorySize * 1024; '
                    '$f = [double]$os.FreePhysicalMemory * 1024; '
                    'if ($t -le 0) { exit 1 }; '
                    '100.0 * ($t - $f) / $t'
                )
                out = subprocess.run(
                    ['powershell', '-NoProfile', '-Command', ps],
                    capture_output=True,
                    text=True,
                    timeout=10,
                    check=False,
                )
                if out.returncode == 0 and out.stdout.strip():
                    return max(
                        0.0,
                        min(100.0, float(out.stdout.strip())),
                    )
            except (OSError, ValueError, subprocess.SubprocessError):
                return None
        return None

    def get_mission_computer_info(self):
        raw = {}

        try:
            raw['operating_system'] = platform.system()
        except Exception:
            raw['operating_system'] = '확인 불가'

        try:
            rel = platform.release()
            if rel:
                raw['operating_system_version'] = rel
            else:
                ver = platform.version()
                raw['operating_system_version'] = ver if ver else '확인 불가'
        except Exception:
            raw['operating_system_version'] = '확인 불가'

        try:
            cpu = platform.processor()
            if not cpu or not str(cpu).strip():
                cpu = platform.machine()
            raw['cpu_type'] = cpu or '확인 불가'
        except Exception:
            raw['cpu_type'] = '확인 불가'

        try:
            n = os.cpu_count()
            raw['cpu_core_count'] = n if n is not None else 'N/A'
        except Exception:
            raw['cpu_core_count'] = 'N/A'

        try:
            b = self._get_total_memory()
            raw['memory_size'] = self._bytes_to_gb_str(b) if b else '확인 불가'
        except Exception:
            raw['memory_size'] = '확인 불가'

        result = self._filter_by_settings(raw)
        self._print_json(result)
        return result

    def get_mission_computer_load(self):
        raw = {}

        try:
            cpu = self._get_cpu_usage()
            raw['cpu_usage'] = (
                f'{cpu:.2f}%' if cpu is not None else '확인 불가'
            )
        except Exception:
            raw['cpu_usage'] = '확인 불가'

        try:
            mem = self._get_memory_usage()
            raw['memory_usage'] = (
                f'{mem:.2f}%' if mem is not None else '확인 불가'
            )
        except Exception:
            raw['memory_usage'] = '확인 불가'

        result = self._filter_by_settings(raw)
        self._print_json(result)
        return result


runComputer = MissionComputer()
runComputer.get_mission_computer_info()
runComputer.get_mission_computer_load()
