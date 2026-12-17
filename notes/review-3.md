# 코드 리뷰 — 문제 3 (review-diff 결과, 비교 기준 fixed-2)

결론: 필수 수정은 없다. 바뀐 줄은 원인 두 개를 고치는 것뿐이고, 요청의 완료 조건을 모두 채웠다.

## 확인한 결과

| 구분 | 항목 | 결과 | 근거 |
|---|---|---|---|
| 범위 | 앱 파일 변경 | 승인한 파일만 바뀜 | `git status --short`는 `reservations/views.py`만 수정으로 표시하고 untracked 파일이 없다. `git diff --stat fixed-2`도 이 파일 하나(+6 −2)다. |
| 범위 | 테스트 · 검증 도구 · seed · `diagnostics.py` | 그대로 | `git diff --stat baseline-3`에 `catalog/tests`, `reservations/tests`, `harness`, 두 `seeding.py`, `bakery/diagnostics.py`의 변경이 없다. 변경은 문제 2의 파일과 `notes/review-2.md`뿐이다. |
| 범위 | 원인과 무관한 변경, 테스트 값에 맞춘 분기 · 상수 | 없음 | 바뀐 줄은 `views.py:51`(휴무 요일 비교)과 `views.py:65-71`(한도 합계 범위)뿐이다. `analysis-3.md`의 원인 (1) · (2)에 대응한다. |
| 범위 | `[범위]` 줄 | 부른 쪽 출력으로 확인 | 리뷰어는 `--label after`를 돌리지 않았다. `git diff fixed-2`로 범위를 직접 확인했다. 메인 대화의 `check.py 3 --label after --base fixed-2`는 `[범위] 통과 — fixed-2 뒤 수정 파일 1개 중 1개 바뀜 · 범위 밖 0개 · 테스트와 검증 도구 그대로`였다. |
| 기능 | 휴무 요일(RP1) | 규칙과 같음 | `pickup_date.weekday()`는 0이 월요일이고 `closed_weekday`도 0이 월요일이다(`models.py:14`). 안내 문구(`views.py:52`)는 그대로다. |
| 기능 | 하루 한도(RP6) | 규칙과 같음 | 합계를 서울 시각 그날 0시 이상 다음 날 0시 미만의 `pickup_at` 범위로 구한다. 한도 · 남은 수량 문구와 `already + quantity > daily_limit` 식은 그대로다. 서울은 서머타임이 없어 `make_aware`가 안전하다(`TIME_ZONE="Asia/Seoul"`, `USE_TZ=True`). |
| 기능 | 우선순위(제약 1) | 유지 | if/elif 순서(수량 → 날짜 → 휴무 → 영업시간 → 2시간 → 한도)가 그대로다. |
| 기능 | 저장과 알림, 문구와 숫자(제약 2 · 3) | 유지 | 저장 단계는 diff에 없다. |
| 기능 | 「예약 현황」 표 | 접수 판단과 같은 기준 | `status.py:25`는 서울 시각 날짜로 묶는다. 접수 합계도 서울 날짜 범위가 되어 기준이 같아졌고 `status.py`는 수정하지 않았다. |
| 기능 | 영향 범위 표 5곳 | 테스트가 모두 있음 | `[영향 범위] 바꿀 코드 5곳 → 영향을 받는 기능 8개 · 그중 테스트가 없는 기능 0개` |
| 기능 | `check.py 3`(`--label` 없음, 리뷰어가 실행) | 통과 | `[회귀 테스트] 7개 중 7개 통과` · `[재현 테스트] 3개 중 3개 통과` · `test_3_ids.py — 3개 중 3개 통과` |
| 요청 | 완료 조건 1: 요청의 세 경우가 규칙대로 | 충족 | 재현 C1 · C2 · C3 통과 |
| 요청 | 완료 조건 2: RP2~RP5 · 문구와 우선순위 · 저장과 알림은 그대로 | 충족 | 회귀 7개 중 7개 통과, 해당 줄은 diff에 없다. |
| 요청 | `check.py all` | 부른 쪽 출력으로 확인 | 리뷰어는 돌리지 않았다. 메인 대화의 `check.py all`에서 문제 1 · 2 · 3 모두 통과다. |

## 지적

| 구분 | 파일:줄 | 무엇이 문제인가 | 고칠 방법 |
|---|---|---|---|
| 필수 수정 | 없음 | 없음 | 없음 |
| 참고 | `reservations/views.py:65-66` | 하루 범위 계산을 코드에서 직접 한다. `make_aware(combine(...))`로 0시와 다음 날 0시를 만들고, `pickup_at`과 같은 방식이라 일관된다. 동작 문제는 아니다. | 조치 필요 없음. |

---

# 두 번째 리뷰 — code-review (범위: `fixed-2`..`HEAD`)

결론: 필수 수정 없음. 문제 3의 두 원인(휴무 요일 비교, 하루 한도 합계 범위)만 고쳤고 명세와 맞다. 참고 1건뿐이다.

담당 서브에이전트가 `code-review` 스킬의 두 축(Standards · Spec)을 직접 수행했다. 명세는 `docs/request-3.md` · `docs/rules-3.md` · `harness/CONTRACT-3.md`, 규칙은 `CLAUDE.md`와 smell 기준이다(이슈 트래커 없음). 범위의 커밋은 `a9b539c 문제 3 수정` 하나이고 `reservations/views.py`(+6 −2)와 `notes/review-3.md`만 바뀌었다. 담당이 직접 돌린 `check.py 3`(`--label` 없음)은 회귀 7/7 · 재현 3/3 · test_3_ids 3/3 통과였다. `baseline-3` 뒤 `reservations/tests` · `harness/` · `CONTRACT-3.md`는 바뀌지 않았다.

## Standards

저장소 규칙(`CLAUDE.md`) 위반은 없다. 수정 파일이 확정 범위 안이고 seed · `diagnostics.py` · 테스트 도구는 그대로이며 안내 문구도 그대로다.

| 구분 | 파일:줄 | 무엇이 문제인가 | 고칠 방법 |
|---|---|---|---|
| 참고 | `reservations/views.py:41`, `:65-66` | smell 판단: Duplicated Code. `make_aware(datetime.combine(날짜, 시각))`이 `pickup_at` · `day_start` · `day_end`로 세 번 되풀이된다. 규칙 위반도 동작 문제도 아니다. | 선택 사항: 「그날 서울 0시」 계산을 작은 헬퍼로 뽑는다. 지금 규모(한 번 쓰는 두 줄)에서는 그대로 둬도 된다. |

## Spec

| 구분 | 파일:줄 | 무엇이 문제인가 | 고칠 방법 |
|---|---|---|---|
| 없음 | | | |

명세 대조:
- RP1: `views.py:51`이 `pickup_date.weekday()`와 `closed_weekday`(둘 다 0 = 월요일)를 비교한다. 월요일 거절 · 일요일 예약 완료가 규칙대로고 안내 문구는 그대로다.
- RP6: `views.py:65-71`이 그날 서울 0시 이상, 다음 날 0시 미만 합계를 구한다. 10+3 > 12 거절 · 10+2 = 12 예약 완료가 맞다. 판정식과 「남은 수량」 문구는 그대로다.
- 자정 경계: `TIME_ZONE="Asia/Seoul"` · `USE_TZ=True`이고 서울은 서머타임이 없어 하루 범위가 항상 24시간이다. 00:00 예약은 그날, 23:xx도 그날로 세고 다음 날 00:00은 제외한다. `daily_status()`(`status.py:25`)도 서울 날짜로 묶어 접수 판단과 「예약 현황」 표의 기준이 같다. 계산상 문제는 못 찾았다. 자정 전후 예약을 직접 넣어 본 것은 아니므로 코드 읽기 기반이고, 실행 확인은 「추측」이다.
- 제약 1(우선순위) · 제약 2(저장과 알림): 그대로다. 범위 넘침(b)과 틀려 보이는 것(c)은 없다.
- `[범위]`는 담당이 `--label` 금지라 직접 보지 못했다. 메인 대화의 `check.py 3 --label after --base fixed-2`가 `[범위] 통과 — fixed-2 뒤 수정 파일 1개 중 1개 바뀜 · 범위 밖 0개`였다.

축별 요약: Standards 지적 1건(필수 0 · 참고 1), Spec 지적 0건. 가장 나쁜 것은 없다.
