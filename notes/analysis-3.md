# 원인 분석 3 — 받으면 안 되는 픽업 예약이 들어온다

담당 서브에이전트의 분석 메모를 메인 대화가 옮겨 적었다(코드는 고치지 않았다). 근거는 `docs/request-3.md` · `docs/rules-3.md` · `measure.py 3 --label repro` 출력(`harness/results/3/measure-repro.json`) · 직접 읽은 코드다.

## 결론
서로 다른 두 원인이 `reservations/views.py`의 `reservation_new` 안에 있다. (1) 휴무 요일은 요일 번호 체계가 달라 하루 어긋난다. (2) 하루 한도는 합계 범위가 「같은 시각」이라 날짜 합계가 아니다. 고칠 파일은 `reservations/views.py` 하나다.

## 코드 따라가기
요청 주소 `/reservations/new/` → `reservations/urls.py:8` → `views.py:18` `reservation_new` → 입력 해석(30-39) → 규칙 판단(47-70) → 저장과 알림(78-84) → `done.html`. 거절이면 `new.html`(72-75).

| 줄 | 하는 일 |
|---|---|
| views.py:42 | `pickup_at` = 입력 날짜 + 시각(서울 시각, aware) |
| views.py:47-70 | if/elif 사슬 = 우선순위(수량 → 날짜 → 휴무 → 영업시간 → 2시간 → 한도) |
| views.py:51 | 휴무 비교: `int(pickup_date.strftime("%w")) == setting.closed_weekday` |
| views.py:52 | 휴무 안내: `WEEKDAYS[setting.closed_weekday]` (설정 값을 문구로) |
| views.py:63-64 | 한도: `DailyCapacity`(매장 · 상품), 없으면 기본 20 |
| views.py:65-68 | 합계: `Reservation.objects.filter(store, product, pickup_at=pickup_at)`의 `Sum(quantity)` |
| views.py:69-70 | `already + quantity > daily_limit`이면 「남은 수량 N개」 |
| models.py:14 | `closed_weekday`: 0 = 월 … 6 = 일 |

## 세 결과 추적 (본점 closed_weekday = 0, 한도 12)
| 결과 | 계산 | 화면 |
|---|---|---|
| 월요일 12-07 11:00 2개 | `%w`=1, 1 ≠ 0이라 휴무 가지를 지나 통과, 한도 0+2 ≤ 12 | 「예약 완료: 확인 번호 P00001」 |
| 일요일 12-06 11:00 2개 | `%w`=0, 0 == 0이라 휴무, 문구 `WEEKDAYS[0]` = 월 | 「선택한 날(월요일)은 본점 휴무일입니다.」 |
| 11:00 10개 뒤 12:00 3개 (시각만 바꿈) | 필터가 `pickup_at`=12:00인 예약만 → already=0, 0+3 ≤ 12 | 「예약 완료: 확인 번호 P00002」 |
| 시각만 바꿔 10개 + 10개 | 둘째 접수 때도 already=0, 0+10 ≤ 12 → 그날 합계 20개 | 받아짐(요청서의 20개) |

`measure.py 3 --label repro` 출력의 세 경우와 일치했다. 규칙대로면 한도 12에 10+3은 「남은 수량 2개」다. 규칙과 같은 경우는 2/5(한도 10+2, 다른 날 10은 같음)다.

## 한 원인인가 둘인가
둘이다.
- 코드 줄: 51(요일)과 66(합계)로 다르다.
- 값: 요일 번호 `%w`(0=일)와 `closed_weekday`(0=월)의 체계 차이, 대 `pickup_at` 같음과 날짜 같음의 범위 차이.
- 고침: 요일은 `pickup_date.weekday()`로 비교하는 한 식, 합계는 서울 시각 그날 0시 이상 다음 날 0시 미만 범위 조회 한 식이다.
- 한쪽만 고치면 다른 증상은 그대로 남는다.
- 같은 것은 같은 함수 · 같은 파일 안이라는 점뿐이라 수정 파일은 하나다.

## 고칠 방법 두 가지
| 항목 | A(추천) 뷰 안에서 두 식만 수정 | B 판단을 새 모듈 함수로 분리 |
|---|---|---|
| 바꾸는 파일 | `reservations/views.py` 1개 | `views.py` + 새 파일 |
| 화면 값 · 문구 | 그대로 | 그대로(옮기다 바뀔 위험) |
| 규칙 계산 위치 | 지금처럼 뷰 한 곳 | 모듈로 이동 |
| 다른 화면 영향 | 「예약 현황」은 코드 변경 없음(`status.py:25`는 이미 서울 날짜로 묶음) | 같음 |
| 위험 | 날짜 경계 시간대(서울 0시 기준으로 범위를 잡아야 함) | 우선순위 사슬을 건드림 |

제약 1~3(우선순위 · 저장 · 문구와 숫자)은 둘 다 지킬 수 있다. 같은 효과면 파일이 적은 A다. 갈린 점은 파일 수와 우선순위 흐름을 건드리는지다.

## 수정 파일 근거
| 파일 | 구분 | 근거 |
|---|---|---|
| reservations/views.py | 수정 | `closed_weekday` 비교 `:51-52`, 합계 조회 `:65-68`; 검색 `closed_weekday` · `reservation_new`에서 이 뷰 한 곳 |
| reservations/status.py | 건드리지 않음 | `daily_status()`가 이미 `timezone.localtime(...).date()`로 날짜별 합계 `:25-36` |
| reservations/models.py | 건드리지 않음 | `closed_weekday` 정의 0=월 `:14`, 맞는 쪽을 고치지 않음 |
| reservations/seeding.py · bakery/settings.py | 건드리지 않음 | seed · 규칙 숫자 `:72-76`는 지금 그대로(제약 3) |
| templates/reservations/new.html · done.html | 건드리지 않음 | 결과 문구를 출력만 함 |
| reservations/tests/flow.py | 건드리지 않음 | 제공 테스트 도구 |

## 영향 범위
- 휴무 요일 판단(views.py:51): 휴무 요일 거절 · 아닌 요일 접수(새 기능, 재현 C1). 또한 우선순위 3번째 자리(PRIO).
- 하루 한도 합계(views.py:63-70): 같은 시각 외 날짜 합계(RP6, 재현 C2). 합계가 바뀌면 받아지는 예약(OK)도 달라진다.
- 「예약 현황」 표(`status.py:15-40`): 코드는 안 바뀌고, 고친 뒤 접수 판단과 표 합계가 같은 기준이 된다.
- `notes/keep-3.md`에 없는 영향 기능: 휴무 요일 판단과 「예약 현황」 표 합계 비교. 테스트로 지켜야 한다.
