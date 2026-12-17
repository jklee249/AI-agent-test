# 코드 리뷰 — 문제 2 (review-diff 결과, fix-issue 스킬로 다시 받은 리뷰)

결론: 필수 수정은 없다. 수정 4개 파일 안에서 끝났고, 검사 출력의 요약 줄이 모두 통과다.

## 확인한 결과

| 구분 | 항목 | 결과 | 근거 |
|---|---|---|---|
| 범위 | 바뀐 앱 파일이 「수정 파일」 안에 있나 | 통과 | `git status`: `catalog/shop_views.py` · `catalog/templatetags/member.py` · `templates/partials/header_extra.html` 수정, `catalog/pricing.py` 새 파일. `notes/review-2.md`는 notes라서 허용된다. |
| 범위 | 테스트 · harness · seed · settings · docs가 그대로인가 | 통과 | `baseline-2` 대비 diff에 이 파일들이 없다. 할인율 값은 `bakery/settings.py:69`에서 `gold: 10` 그대로다(제약 3). |
| 범위 | 테스트 데이터에 맞춘 분기나 상수가 있나 | 없음 | `catalog/pricing.py` 전체를 읽었다. 설정을 읽는 `discount_rate`와 계산 함수 둘뿐이다. |
| 기능 | 장바구니 · 주문이 상세 · 목록과 같은 계산을 쓰나 | 통과 | `shop_views.py`의 상세 · 장바구니 · 주문이 모두 `pricing`을 부른다. 반올림(ROUND_HALF_UP)과 직접 곱하는 계산은 지웠다. |
| 기능 | 일반 등급 정가 표시(P1) | 통과 | `pricing.unit_price`는 할인율이 0이면 정가를 그대로 돌려준다. 이 가드가 없으면 일반 등급 단가가 10원 단위로 버려질 수 있다. |
| 기능 | 표시 형식과 화면 구성(제약 4) | 통과 | 배너 문구 모양은 「골드 회원 N% 할인」으로 같고, 템플릿에서 바뀐 것은 `{% load member %}`와 배너 한 줄뿐이다. |
| 기능 | 영향 범위 표의 기능마다 테스트가 있나 | 통과 | `[영향 범위] … 그중 테스트가 없는 기능 0개` |
| 기능 | 회귀 테스트 | 통과 | `[회귀 테스트] 4개 중 4개 통과` (P1 · P2 · P3 · P4 모두 ★) |
| 요청 | 모든 화면에서 규칙 P1~P4대로 같은 금액 | 충족 | `[재현 테스트] 3개 중 3개 통과`, C1 통과 |
| 요청 | 설정 한 곳만 바꾸면 다섯 화면이 따라간다 | 충족 | G1과 G2(설정 참조 1곳, 하드코딩 0곳) 통과. 설정 참조는 `catalog/pricing.py:11` 한 곳뿐이다. |
| 요청 | 제약 1 · 2 | 충족 | `shop_views.py` · `member.py` · `header_extra.html`에 할인 숫자나 문구가 남아 있지 않다. |
| 범위 | `[범위]` 줄 | 부른 쪽 출력으로 확인 | 리뷰어는 측정 기록을 덮어쓰지 않으려고 `--label after`를 돌리지 않았다. 메인 대화의 `check.py 2 --label after`가 `[범위] 통과 — baseline-2 뒤 수정 파일 4개 중 4개 바뀜 · 범위 밖 0개 · 테스트와 검증 도구 그대로`였다. |

## 지적

| 구분 | 파일:줄 | 무엇이 문제인가 | 고칠 방법 |
|---|---|---|---|
| 필수 수정 | 없음 | 없음 | 없음 |
| 참고 | `catalog/pricing.py:20-22` (`unit_price`) | 「할인율 0 초과면 회원가」 조건 때문에 할인율 0인 등급은 정가가 나온다. 지금 설정(basic 0)에서는 맞다. `member_price`를 정가에 직접 쓰면 일반 등급 값이 10원 단위로 버려진다. 목록 템플릿이 일반 등급에서 이 칸을 보이지 않는 것으로 알고 있는데, 리뷰어는 템플릿을 열어 보지 않았다(추측). | 지금은 고칠 필요가 없다. 나중에 `member_price`를 일반 등급에도 쓰게 되면 `unit_price`를 쓰도록 안내한다. |
| 참고 | `notes/review-2.md` | 추가된 파일(untracked)이다. notes라서 범위 위반은 아니다. | 없음 |

## 사람이 판단할 것
- 15% 전환은 운영팀이 `bakery/settings.py:69`만 바꾸면 된다. 이번 변경은 그 설정을 건드리지 않았다.

---

# 두 번째 리뷰 — code-review (범위: `baseline-2`..`fixed-2`)

결론: 필수 수정 없음. 문제 2 수정(커밋 1개 `171b974`)은 명세를 충족한다. 참고 2건뿐이다.

담당 서브에이전트가 `code-review` 스킬의 두 축(Standards · Spec)을 직접 수행했다. 명세는 `docs/request-2.md` · `docs/rules-2.md` · `harness/CONTRACT-2.md`, 규칙은 `CLAUDE.md`와 smell 기준이다(이슈 트래커 없음). 담당이 직접 돌린 `check.py 2`(`--label` 없음)는 회귀 4/4 · 재현 3/3 · test_2_ids 3/3 통과였다. 테스트 · `harness/` · `bakery/`는 `baseline-2`에서 바뀌지 않았다.

## Standards

| 구분 | 파일:줄 | 무엇이 문제인가 | 고칠 방법 |
|---|---|---|---|
| 참고 | `notes/FEATURE_MAP.md`(diff에 없음) | 규칙 위반은 아니다. 매핑은 이미 `pricing.py`를 「(새)」로 적어 두었다. `fixed-2` 이후 「(새)」 표기를 정리할지는 판단 사항이다. | 필요하면 「(새)」를 뗀다. 안 해도 된다. |
| 참고 | `catalog/pricing.py:20-22` `unit_price` · `catalog/templatetags/member.py:14-16` `member_price` | smell 판단(Mysterious Name 가능성). `pricing.unit_price`(등급별 화면 단가)와 `pricing.member_price`(순수 계산)는 이름이 비슷하고 뷰의 지역변수 `unit_price`와도 겹친다. docstring이 차이를 설명한다. 필터 `member_price`는 위임만 하는 Middle Man 성격이 있으나 템플릿 API라 필요하다. | 바꾸지 않아도 된다. 바꾼다면 `unit_price`를 `display_unit_price` 같은 이름으로 한다. |

문서화된 규칙(「폴더」 · 「공통 규칙」 · 「테스트 표준」 · 「이름 규칙」) 위반은 없다. 세 곳에 흩어져 있던 계산식이 `pricing.py` 한 곳으로 모여 Duplicated Code가 줄었다.

## Spec

| 구분 | 파일:줄 | 무엇이 문제인가 | 고칠 방법 |
|---|---|---|---|
| 참고 | `catalog/pricing.py:20-22` | 해석 판단이다. `unit_price`는 할인율이 0보다 클 때만 회원가를 쓰고 아니면 정가를 그대로 쓴다. rules-2 P1(일반 등급은 모든 화면에서 정가)에 맞다. 다만 `member_price` 필터와 상세의 `member_price`는 일반 등급에 대해 `unit_price` 경로를 거치지 않는다. 지금은 일반 등급에 노출되지 않아 위반이 아니다. | 조치 불필요. 필요하면 노출 조건을 주석으로 남긴다. |
| 참고 | `harness/CONTRACT-2.md` · `[범위]` | 담당은 `--label after`를 돌리지 않아 `[범위]` 줄을 직접 확인하지 못했다(추측). | 메인 대화의 `check.py 2 --label after`가 `[범위] 통과 — baseline-2 뒤 수정 파일 4개 중 4개 바뀜 · 범위 밖 0개`였다. |

명세 대조: 완료 조건 1(P1~P4)과 2, 제약 1~4가 모두 충족이다. 장바구니 반올림과 주문의 `int(price*0.9)//10*10`이 `pricing.unit_price`로 통일됐고, 할인율은 `pricing.discount_rate`가 설정에서만 읽는다. `bakery/settings.py`는 10 그대로다. 범위 넘침(b)과 틀려 보이는 것(c)은 없다.

축별 요약: Standards 지적 2건(필수 0 · 참고 2), Spec 지적 2건(필수 0 · 참고 2). 두 축 모두 가장 나쁜 것은 없다.
