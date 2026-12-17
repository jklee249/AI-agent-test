# 기능 – 코드 – 테스트 매핑

파일을 고쳤을 때 그 영향 범위의 테스트만 먼저 골라 돌리기 위한 매핑이다. 선별 규칙과 유지 규칙은 `CLAUDE.md` 「공통 규칙」을 따른다. ID 규칙은 「이름 규칙」의 「기능 · 테스트 ID」다.

- 아래 「기능 표」의 한 행 = 기능 하나: 기능 ID | 기능 | 코드(파일:함수) | 테스트(ID → 이름) | 검증 기준 번호
- 테스트 칸에서 테스트가 여럿이면 `<br>`로 나눈다. 테스트 칸이 빈 행(아직 테스트를 만들기 전인 기능)은 ID 검사가 건너뛴다.
- 「공용」 = 모든 화면(또는 여러 앱)이 실행하는 코드다. 바뀐 파일이 공용이거나 이 표에 없으면 테스트를 전부 돌린다.
- 이 파일은 담당 서브에이전트가 직접 쓰지 않고, 보고를 받은 메인 대화가 적는다(CLAUDE.md 「공통 규칙」). 검사: `catalog/tests/test_2_ids.py` · `reservations/tests/test_3_ids.py`가 형식 · 중복 · 테스트 주석과의 어긋남을 잡는다.

## 기능 표 — 문제 1 (상품 목록)

문제 1의 테스트는 베이스라인(`baseline-1`)에서 고정되어 주석에 T- ID가 없다. 그래서 아래 테스트 ID는 이 매핑에서만 매긴다. ID 검사는 주석에 ID가 없는 테스트는 이름으로만 맞춰 본다.

| 기능 ID | 기능 | 코드(파일:함수) | 테스트(ID → 이름) | 검증 기준 |
|---|---|---|---|---|
| F-CATALOG-001 | 판매 중인 상품만 목록에 보인다 | catalog/views.py:product_list | T-CATALOG-001-FUNC-001 → test_r1_inactive_product_hidden | R1 |
| F-CATALOG-002 | 종류 순서대로, 같은 종류 안에서는 상품명 가나다순으로 나열한다 | catalog/views.py:product_list | T-CATALOG-002-FUNC-001 → test_r2_category_order_then_name | R2 |
| F-CATALOG-003 | 주요 재료는 가나다순 3개까지 보이고, 더 있으면 「외 N개」로 줄인다 | catalog/models.py:Product.ingredient_names · catalog/models.py:list_prefetches · catalog/views.py:product_list | T-CATALOG-003-FUNC-001 → test_r3_three_all_shown<br>T-CATALOG-003-FUNC-002 → test_r3_four_shows_three_and_rest<br>T-CATALOG-003-FUNC-003 → test_r3_five_unsorted_input_sorted | R3 |
| F-CATALOG-004 | 재고는 영업 중인 매장만 더하고, 0이면 「품절」로 보인다 | catalog/models.py:Product.stock_total · catalog/models.py:list_prefetches · catalog/views.py:product_list | T-CATALOG-004-FUNC-001 → test_r4_open_stores_only_summed<br>T-CATALOG-004-FUNC-002 → test_r4_only_closed_store_soldout<br>T-CATALOG-004-FUNC-003 → test_r4_zero_open_stock_soldout<br>T-CATALOG-004-FUNC-004 → test_r4_one_in_stock | R4 |
| F-CATALOG-005 | 별점은 숨김 리뷰를 뺀 평균과 리뷰 수로 보이고, 없으면 「리뷰 없음」이다 | catalog/models.py:Product.rating_summary · catalog/models.py:list_prefetches · catalog/views.py:product_list | T-CATALOG-005-FUNC-001 → test_r5_hidden_excluded_round_half_up<br>T-CATALOG-005-FUNC-002 → test_r5_below_half_not_rounded_up<br>T-CATALOG-005-FUNC-003 → test_r5_no_review<br>T-CATALOG-005-FUNC-004 → test_r5_hidden_only_is_no_review<br>T-CATALOG-005-FUNC-005 → test_r5_single_review | R5 |
| F-CATALOG-006 | 상품명을 누르면 그 상품의 상세 화면으로 간다 | templates/catalog/product_list.html · catalog/urls.py | T-CATALOG-006-FUNC-001 → test_r6_name_links_to_detail | R6 |
| F-CATALOG-007 | 재고 · 리뷰를 바꾸면 다음 요청에 바로 보인다 | catalog/views.py:product_list · catalog/models.py:list_prefetches | T-CATALOG-007-FUNC-001 → test_r7_stock_change_next_request<br>T-CATALOG-007-FUNC-002 → test_r7_review_change_next_request | R7 |
| F-CATALOG-008 | 상품 상세의 별점도 목록과 같게 보인다 | catalog/models.py:Product.rating_summary · catalog/shop_views.py:product_detail · templates/catalog/product_detail.html | T-CATALOG-008-FUNC-001 → test_r8_detail_rating_matches_list | R8 |
| F-CATALOG-009 | 종류를 고르면 그 종류의 판매 중인 상품만 보인다 | catalog/views.py:product_list | T-CATALOG-009-FUNC-001 → test_r9_category_filter_only_that_category | R9 |
| F-CATALOG-010 | 목록을 여는 쿼리 수가 상품 수와 무관하다 | catalog/views.py:product_list · catalog/models.py:list_prefetches | T-CATALOG-010-REG-001 → test_g1_query_count_independent_of_products | G1 |

## 기능 표 — 문제 2 (회원가, 잠정 ID · 테스트 칸은 3단계에서 채운다)

「지킬 기능」 표가 아직 비어 있어 업무 규칙(P1~P4) 순서 다음 재현(C1 · G1 · G2) 순서로 잠정 번호를 매겼다. 3단계에서 표가 채워지면 번호는 그대로 두고 칸만 맞춘다. `catalog/pricing.py`는 수정할 때 생기는 새 파일이다(추천안 A).

| 기능 ID | 기능 | 코드(파일:함수) | 테스트(ID → 이름) | 검증 기준 |
|---|---|---|---|---|
| F-PRICING-001 | 일반 등급에는 모든 화면에서 정가가 보인다 | catalog/shop_views.py:product_detail · catalog/shop_views.py:cart_view · catalog/shop_views.py:order_create · catalog/templatetags/member.py:member_price · catalog/pricing.py(새) | T-PRICING-001-FUNC-001 → test_p1_basic_sees_list_price | P1 |
| F-PRICING-002 | 골드 회원가는 정가에서 할인율만큼 깎고 10원 미만을 버린 값이다 | catalog/shop_views.py:product_detail · catalog/shop_views.py:cart_view · catalog/shop_views.py:order_create · catalog/templatetags/member.py:member_price · catalog/pricing.py(새) | T-PRICING-002-FUNC-001 → test_p2_gold_price_floors_to_10_won | P2 |
| F-PRICING-003 | 줄 금액은 단가 × 수량이고, 합계는 줄 금액을 더한 값이다 | catalog/shop_views.py:cart_view · catalog/shop_views.py:order_create | T-PRICING-003-FUNC-001 → test_p3_line_total_and_order_total | P3 |
| F-PRICING-004 | 헤더 배너의 할인율은 실제로 적용하는 할인율과 같다 | templates/partials/header_extra.html(공용) · catalog/templatetags/member.py(배너용 태그, 새) · catalog/pricing.py(새) | T-PRICING-004-FUNC-001 → test_p4_banner_rate_matches_applied_rate | P4 |
| F-PRICING-005 | 장바구니 단가도 상세 화면의 회원가와 같다 | catalog/shop_views.py:cart_view · catalog/shop_views.py:order_create | T-PRICING-005-REG-001 → test_c1_cart_unit_matches_detail_price | C1 |
| F-PRICING-006 | 할인율 설정만 바꾸면 다섯 화면이 모두 따라간다 | bakery/settings.py:MEMBER_DISCOUNT_RATES(읽기만) · catalog/shop_views.py · catalog/templatetags/member.py · templates/partials/header_extra.html(공용) · catalog/pricing.py(새) | T-PRICING-006-REG-001 → test_g1_setting_change_reaches_all_five_screens | G1 |
| F-PRICING-007 | 할인율은 설정 한 곳에서만 읽고, 화면 코드에 숫자를 적지 않는다 | catalog/pricing.py(새) · catalog/shop_views.py · catalog/templatetags/member.py · templates/partials/header_extra.html(공용) | T-PRICING-007-REG-001 → test_g2_rate_read_from_setting_only | G2 |

### 문제 2의 영향 범위에 있는 새 기능 (업무 규칙이 없는 공통 화면이라 COMMON)

「테스트」 칸의 「—」는 아직 테스트가 없다는 뜻이다(체크리스트 `notes/keep-2.md`에 없다 — 참여자가 정한다). ID 검사는 「—」만 있는 칸을 건너뛴다.

| 기능 ID | 기능 | 코드(파일:함수) | 테스트(ID → 이름) | 검증 기준 |
|---|---|---|---|---|
| F-COMMON-001 | 머리글의 회원 등급 선택 상자에서 고른 등급이 화면에 유지된다 | templates/partials/header_extra.html(공용) · catalog/shop_views.py:set_tier | — | (지킬 기능 표에 없음) |

- 아직 번호를 매기지 않은 새 기능 후보(영향 범위 표에는 없음): 회원가 칸 표시 여부(`catalog/context_processors.py:11`) · 장바구니 개수(`catalog/context_processors.py:12` · `nav_extra.html:1`).
- 고칠 때 주석에도 `0.9` · `10%`를 적지 않는다(하드코딩 검사가 세는지는 추측).

## 기능 표 — 문제 3 (픽업 예약, 잠정 ID · 테스트 칸은 3단계에서 채운다)

번호는 업무 규칙 순서(OK · RP2~RP6 · PRIO) 다음 재현(C1 · C2) 순서로 잠정 부여했다. 「예약 현황」 표(010)는 영향 범위에서 나온 기능으로, 재현 C3가 지킨다.

| 기능 ID | 기능 | 코드(파일:함수) | 테스트(ID → 이름) | 검증 기준 |
|---|---|---|---|---|
| F-PICKUP-001 | 규칙을 모두 지킨 예약은 받고, 예약 1건과 매장 알림 1건을 저장한다 | reservations/views.py:reservation_new | T-PICKUP-001-FUNC-001 → test_ok_valid_reservation_saved_once | OK |
| F-PICKUP-002 | 픽업 시각은 영업시간 안, 마감 30분 전까지만 받는다 | reservations/views.py:reservation_new | T-PICKUP-002-FUNC-001 → test_rp2_pickup_time_window_edges | RP2 |
| F-PICKUP-003 | 픽업은 지금부터 2시간 뒤부터 받는다 | reservations/views.py:reservation_new | T-PICKUP-003-FUNC-001 → test_rp3_two_hours_ahead_edges | RP3 |
| F-PICKUP-004 | 픽업 날짜는 오늘부터 7일 이내만 받는다 | reservations/views.py:reservation_new | T-PICKUP-004-FUNC-001 → test_rp4_within_seven_days_edges | RP4 |
| F-PICKUP-005 | 한 번에 1~10개만 받는다 | reservations/views.py:reservation_new | T-PICKUP-005-FUNC-001 → test_rp5_quantity_one_to_ten_edges | RP5 |
| F-PICKUP-006 | 하루 한도를 넘는 예약은 남은 수량을 안내하고 거절한다 | reservations/views.py:reservation_new | T-PICKUP-006-FUNC-001 → test_rp6_over_daily_limit_rejected_with_remaining | RP6 |
| F-PICKUP-007 | 여러 규칙을 함께 어기면 우선순위가 가장 높은 안내 하나만 보인다 | reservations/views.py:reservation_new | T-PICKUP-007-FUNC-001 → test_prio_highest_priority_message_only | PRIO |
| F-PICKUP-008 | 휴무 요일에는 거절하고, 휴무가 아닌 요일에는 받는다 | reservations/views.py:reservation_new | T-PICKUP-008-REG-001 → test_c1_closed_weekday_monday_rejected_sunday_accepted | C1 |
| F-PICKUP-009 | 하루 한도는 시각이 달라도 그날 합계로 센다 | reservations/views.py:reservation_new | T-PICKUP-009-REG-001 → test_c2_daily_total_counts_other_times | C2 |
| F-PICKUP-010 | 「예약 현황」 표의 그날 합계와 한도 비교(새 기능 후보) | reservations/status.py:daily_status | T-PICKUP-010-REG-001 → test_c3_status_table_total_follows_daily_rule | C3 |

## 공용 코드 — 바뀌면 테스트를 전부 돌린다

| 코드 | 공용인 이유 |
|---|---|
| catalog/models.py (공용) | `Product` · `Store`를 catalog 화면 전부와 reservations(`reservations/models.py:5` · `reservations/views.py:10`)가 쓴다. |
| templates/base.html (공용) | 모든 화면 템플릿이 확장한다. |
| templates/partials/header_extra.html · templates/partials/nav_extra.html (공용) | `base.html`이 포함해 catalog와 reservations 모든 화면 머리글에 나온다. 문제 2가 `header_extra.html`을 바꾸면 픽업 화면도 영향을 받는다. |
| catalog/context_processors.py:member (공용) | 설정의 템플릿 컨텍스트 프로세서라 모든 화면에 값을 넘긴다. |
| bakery/settings.py · bakery/urls.py · bakery/diagnostics.py (공용) | 모든 요청이 거친다. |
