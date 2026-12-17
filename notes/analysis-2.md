# 문제 2 원인 분석 — 골드 회원 금액이 화면마다 다르다

담당 서브에이전트의 분석 메모를 메인 대화가 옮겨 적었다(코드는 고치지 않았다). 근거는 `docs/request-2.md` · `docs/rules-2.md` · `measure.py 2 --label repro` 출력(`harness/results/2/measure-repro.json`) · 직접 읽은 코드다.

## 결론
회원가 계산이 네 곳에 따로 있고 규칙이 서로 다르다. 장바구니(`catalog/shop_views.py:70`)가 정가 × 0.9를 10원 단위로 **반올림**해서 4,350원이 3,915 → 3,920원이 된다. 규칙 P2는 10원 미만 **버림**이다. 주문과 배너는 지금 값은 맞지만 할인율 설정을 읽지 않는다.

## 요청 주소에서 코드를 따라간 결과
| 화면 | 주소 → 코드 | 하는 일 | 규칙 |
|---|---|---|---|
| 목록 | `/products/` → `catalog/views.py` → `templates/catalog/product_list.html:22` → 필터 `catalog/templatetags/member.py:14-18` | 설정 읽기, (100−rate)//100, 10원 미만 버림 | 설정 O · 버림 |
| 상세 | `/products/<slug>/` → `catalog/shop_views.py:14-28` (17-19) | 같은 식 | 설정 O · 버림 |
| 장바구니 | `/cart/` → `shop_views.py:59-75` (68-70) | `Decimal(price*0.9).quantize(Decimal("1E1"), ROUND_HALF_UP)` | 0.9 직접 · **반올림** |
| 주문 | `/order/` POST → `shop_views.py:78-101` (91-92), 완료 `/order/<번호>/` → `shop_views.py:104-106` | `int(price*0.9)//10*10` | 0.9 직접 · 버림 |
| 배너 | 모든 화면 `templates/base.html:57` → `templates/partials/header_extra.html:11` | 문구 「골드 회원 10% 할인」 직접 적음 | 문구 직접 |

## 원인 후보를 잰 숫자로 거르기 (정가 4,350원, 골드 10%, 2개)
| 화면 | 코드대로 계산 | 잰 값(measure repro) | 일치 |
|---|---|---|---|
| 목록 · 상세 | 4350×90//100 = 3915 → 3915−5 = 3910 | 3,910원 | O |
| 장바구니 단가 | 4350×0.9 = 3915.0 → 10원 단위 반올림(HALF_UP) 3,920 | 3,920원 | O |
| 장바구니 합계 | 3920×2 | 7,840원 | O |
| 주문 | int(3915.0)=3915 → //10*10 = 3910, ×2 | 7,820원 | O |
| 배너 | 템플릿 문구 그대로 | 「골드 회원 10% 할인」 | O |

버린 후보: 상세 뷰의 계산(규칙과 일치), 템플릿의 금액 표시(`cart.html:13,15,20` · `order_complete.html:12,14,19`는 뷰 값을 `won`으로 찍을 뿐).

## 두 방법 비교
| 항목 | 안 A (추천): `catalog/pricing.py` 신설 | 안 B: 뷰가 `member.py` 필터를 import |
|---|---|---|
| 바꾸는 파일 | 4개: pricing.py(새) · shop_views.py · templatetags/member.py · header_extra.html | 3개: shop_views.py · member.py · header_extra.html |
| 화면 값 | 그대로(3,910원 등) | 그대로 |
| 규칙 계산 | pricing.py 한 곳 | member.py 한 곳 |
| 다른 화면 영향 | 목록 필터 · 배너도 같은 함수를 부름 | 뷰가 템플릿 태그 모듈에 의존 |
| 위험 | 새 파일 추가(하네스 `APP_CODE`에 이미 포함) | 규칙 계산이 화면 도우미 모듈에 놓임 |
| 제약 1 · 2 · 4 | 모두 지킴 | 모두 지킴 |

갈린 점: 파일 수는 B가 하나 적고 화면 값은 같다. 규칙 계산 위치(화면 코드 밖 한 곳)로 A를 추천한다. 배너는 `member.py`에 할인율 태그를 더하고 `header_extra.html`이 `{% load member %}`로 읽는다(컨텍스트 프로세서는 건드리지 않는다).

## 수정 파일 근거
| 파일 | 왜 | 근거 검색 |
|---|---|---|
| catalog/pricing.py (새) | 설정 읽기 + 10원 미만 버림을 한 곳에 | `settings.MEMBER_DISCOUNT_RATES` 검색: shop_views.py:17, member.py:16뿐 |
| catalog/shop_views.py | 상세 · 장바구니 · 주문의 계산을 함수 호출로 | 계산 줄 17-19 · 68-70 · 91-92 |
| catalog/templatetags/member.py | 목록 필터가 pricing을 부르고 배너용 할인율 태그를 더함 | 사용처 `product_list.html:2,22`뿐 |
| templates/partials/header_extra.html | 「10%」 문구 제거 | `base.html:57`이 포함, 문구 줄 11 |

건드리지 않을 파일: `bakery/settings.py`(제약 3) · `catalog/context_processors.py`(`bakery/settings.py:43`으로 모든 화면에 적용되는 공유 자원, 이번 수정에 필요 없음) · cart.html · order_complete.html · product_detail.html · product_list.html · models.py · urls.py · views.py · catalog/tests/ · harness/ · docs/ · reservations/.

## 영향 범위
상품 목록 회원가 칸 · 상세 회원가 · 장바구니 단가/줄 금액/합계 · 주문 완료 금액과 저장된 줄 금액 · 모든 화면 머리글 배너 · 일반 등급 정가 표시(같은 계산 경로).

영향 요약: 파일 4개를 바꾸면 상품 목록 · 상세 · 장바구니 · 주문 완료의 회원가 계산과 모든 화면 머리글 배너의 할인율 문구가 영향을 받는다.

지킬 기능 체크리스트(`notes/keep-2.md`)에 없는 기능 후보: 머리글 등급 선택 상자 · 장바구니 개수 표시(새 기능, 수정 파일은 건드리지 않지만 `header_extra.html`을 같이 쓴다).

## 할인율 15%로 바꾸려면 (현재 코드)
4곳: 설정 `bakery/settings.py:69` 1곳 + 설정을 읽지 않고 직접 적은 `catalog/shop_views.py:70` · `catalog/shop_views.py:92` · `templates/partials/header_extra.html:11` 3곳. (설정을 읽는 `shop_views.py:17` · `member.py:16`은 자동으로 따라간다.) 측정: 반영 화면 2/5.
수정 뒤 목표: 설정 1곳만 바꾸면 5/5.
