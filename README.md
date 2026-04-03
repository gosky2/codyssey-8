# codyssey-8

## 실행 방법

```bash
python3 mars_mission_computer.py
```

과제 제출 파일명: `mars_mission_computer.py` (class_codyssey-8 요구사항)

## 구현 내용

- 문제 7의 `DummySensor`·`MissionComputer`·`get_sensor_data()`를 한 파일에 유지하고, 문제 8 메서드 추가
- `MissionComputer`에 `get_mission_computer_info()` 구현
- 운영체계/버전/CPU 타입/코어 수/메모리 크기를 JSON 출력
- `get_mission_computer_load()` 구현
- CPU 실시간 사용량, 메모리 실시간 사용량을 JSON 출력
- 시스템 정보 수집 구간에 예외 처리 적용

## 참고

- 외부 라이브러리 없이 표준 라이브러리와 리눅스 시스템 파일(`/proc`)만 사용
- `setting.txt`에서 출력 항목을 `true/false`로 제어 가능
