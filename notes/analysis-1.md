# 문제 1 상품 목록 — 원인 분석 (코드는 고치지 않았다)

## 1. 왜 느린가 (요청 주소 → 뷰 → 템플릿 → 모델)

| 단계 | 위치 | 하는 일 | 쿼리 |
|---|---|---|---|
| 주소 | `catalog/urls.py:9` | `/products/` → `views.product_list` | |
| 뷰 | `catalog/views.py:29` | `Product.objects.filter(is_active=True).order_by(...)` — `select_related` · `prefetch_related` 없음 | 상품 목록 1 (템플릿 5번 줄 `products\|length`에서 실행, 이후 결과 재사용) |
| 뷰 | `catalog/views.py:33` | `?category=`가 있을 때만 `get_object_or_404(Category)` | 종류 선택 시 +1 |
| 뷰 | `catalog/views.py:37` → `:9-13` | `category_nav()` 종류별 판매 상품 수 | 1 |
| 템플릿 | `templates/catalog/product_list.html:20` | `product.category.name` — 종류를 미리 가져오지 않아 상품마다 조회 | 상품당 1 |
| 템플릿 → 모델 | `product_list.html:23` → `catalog/models.py:54` | `ingredient_names`: `self.ingredients.order_by("name")` | 상품당 1 |
| 템플릿 → 모델 | `product_list.html:24` → `models.py:62` | `stock_total`: `self.stocks.filter(store__is_open=True).aggregate(...)` | 상품당 1 |
| 템플릿 → 모델 | `product_list.html:27` 두 번(`if`와 출력) → `models.py:68` | `rating_summary`: `self.reviews.filter(...).aggregate(...)` — 호출마다 실행 | 상품당 2 |

- 모델의 세 속성은 모두 `self.<관계>.filter()/order_by()/aggregate()`를 호출한다. 이 호출은 미리 가져온 값(prefetch)을 쓰지 못하고 매번 새 쿼리를 보낸다. 그래서 뷰에 `prefetch_related`만 붙여서는 줄지 않는다.
- 상품당 쿼리 = 종류 1 + 재료 1 + 재고 1 + 별점 2 = **5개**. 고정 쿼리 = 상품 목록 1 + 종류 필터 1 = **2개**(종류를 고르면 +1).

### 계산한 쿼리 수와 잰 숫자 (`harness/results/1/measure-repro.json`)

| 화면 | 상품 수 | 계산 | 계산값 | 잰 값 | 맞나 |
|---|---|---|---|---|---|
| 케이크 | 20 | 20×5 + 2 + 1(종류 선택) | 103 | 103 | 맞음 |
| 식빵·하드빵 | 120 | 120×5 + 2 + 1 | 603 | 603 | 맞음 |
| 전체 | 600 | 600×5 + 2 | 3,002 | 3,002 | 맞음 |

세 화면 모두 정확히 맞는다. 원인은 N+1(상품 수 N에 비례해 쿼리가 늘어남)이다. 시간도 쿼리 수에 비례해 늘었다(82.6 → 447.0 → 2,227.8ms).

측정은 일반(basic) 회원 기준이다. 골드 회원이면 회원가 칸(`member_price` 필터, `product_list.html:22`)이 더 나오지만 `catalog/templatetags/member.py`는 열어 보지 않았다(추측: 필터는 상품 가격만 쓰므로 쿼리를 늘리지 않을 것이다).

## 2. 어떻게 고치나 — 방법 두 가지

공통: 어느 쪽이든 파일은 2개 이상 바뀐다. 모델 속성이 쿼리를 직접 보내므로 뷰만, 템플릿만, 모델만 고쳐서는 줄지 않는다(고친다면 모델 쪽 속성도 바뀌어야 한다).

| | 방법 A: 뷰에서 미리 가져오고, 모델 속성은 가져온 값으로 계산 | 방법 B: 뷰에서 집계값을 붙이고, 목록 템플릿이 그 값을 읽음 |
|---|---|---|
| 내용 | 뷰: `select_related("category")` + `prefetch_related`(재료 이름순, 영업 매장 재고, 숨기지 않은 리뷰). 모델: `ingredient_names` · `stock_total` · `rating_summary`가 `.all()`로 가져온 값을 파이썬에서 계산 | 뷰: `annotate`(재고 합, 리뷰 합 · 개수) + `prefetch_related`(재료) + `select_related`. 템플릿: 속성 대신 붙인 값을 읽는다. 「외 N개」와 반올림 서식을 뷰나 템플릿에서 다시 만든다 |
| 바꾸는 파일 | `catalog/views.py` · `catalog/models.py` (2개) | `catalog/views.py` · `templates/catalog/product_list.html` (2개) |
| 화면 값 | 그대로. R3 · R4 · R5 계산이 모델 한 곳에 남는다 | 같은 규칙을 모델 속성과 뷰에 두 벌 둔다. 한쪽만 고치면 목록과 상세 값이 어긋난다 |
| 상세 화면 | `rating_summary`를 공유한다(`product_detail.html:21`). 값은 같고, 상세에서는 쿼리 1개가 집계 대신 리뷰 전체 조회로 바뀐다 | 영향 없음 |
| 위험 | 미리 가져오지 않고 속성을 쓰면 `.all()`이 매번 쿼리를 보낸다(그래도 값은 맞다) | 규칙 두 벌이 갈라질 수 있다. 속성은 남아 있어 쓰이지 않는 코드가 된다 |
| 예상 쿼리 | 상품 1 + 재료 1 + 재고 1 + 리뷰 1 + 종류 nav 1 = 5개(종류 선택 시 6개). 상품 수와 무관 | 비슷(3~4개) |

### 추천: 방법 A

파일 수는 같다(2개). 화면에 보이는 값은 그대로 두는 쪽이 A다. 목록과 상세가 같은 규칙 코드를 쓰므로 R3 · R4 · R5의 계산이 한 곳에 남는다. 템플릿을 건드리지 않아 표의 글자 · `data-col` 구조도 그대로다.

고칠 때 지킬 점:
- 재고 prefetch는 영업 매장만(`store__is_open=True`), 리뷰 prefetch는 숨기지 않은 것만(`is_hidden=False`) 가져온다(R4 · R5).
- 재료는 이름순으로 prefetch한다(R3). 3개까지와 「외 N개」 자르기는 그대로 둔다.
- 별점 반올림은 `ROUND_HALF_UP`을 그대로 쓴다(`round()` 금지, rules-1 용어 참고).
- 제약 1: 페이지를 나누지 않는다. 제약 2: 결과를 저장해 두지 않는다. prefetch는 요청마다 새로 가져오므로 R7을 지킨다(캐시 · 메모이제이션 금지).

## 3. 어디까지 영향이 가나

바꿀 코드: `catalog/views.py:product_list` · `catalog/models.py:Product.ingredient_names / stock_total / rating_summary`

`ingredient_names` · `stock_total`을 쓰는 곳은 `product_list.html`뿐이다(전체 검색). `rating_summary`는 `product_list.html:27`과 `product_detail.html:21`에서 쓴다. `category_nav()`는 홈(`views.py:22`)과 목록이 쓰지만 이번에 바꾸지 않는다.

| 바꿀 코드 | 영향을 받는 기능 | 근거 |
|---|---|---|
| `views.py:product_list` | 상품 목록의 행 · 순서 · 종류 필터(R1, R2) | `views.py:29-34` |
| `models.py:ingredient_names` | 목록의 주요 재료 칸(R3) | `product_list.html:23` |
| `models.py:stock_total` | 목록의 재고 칸과 「품절」(R4) | `product_list.html:24-26` |
| `models.py:rating_summary` | 목록의 별점 칸(R5) | `product_list.html:27` |
| `models.py:rating_summary` | **상품 상세의 리뷰 머리 별점**(함께 영향받는 화면) | `product_detail.html:21`, `shop_views.py:14-28` |
| 위 전부 | 재고 · 리뷰를 바꾼 뒤 다음 요청의 값(R7) | prefetch를 요청 안에서만 쓴다 |

- 목록의 상품명 링크(R6)는 `product_list.html:19`의 URL만 쓰므로 영향이 없다. 다만 목록 전체가 지금 코드와 같은 행을 내는지 보는 테스트에서 함께 확인된다.
- 체크리스트 `notes/keep-1.md`에는 예시 한 줄(품절)뿐이다. 업무 규칙 R1~R7이 모두 영향 범위에 있다. 특히 **상품 상세 화면의 별점**은 체크리스트에 없는 기능이라 ★로 더해야 한다.

## 3-1. 수정 파일을 정한 근거 — 바꿀 코드를 쓰는 곳 검색 결과

검색은 `app` 폴더의 `*.py` · `*.html` · `*.md` 전체에서 했다. 아래 줄은 검색에 나온 그대로다.

| 검색어 | 나온 곳 | 뜻 |
|---|---|---|
| `ingredient_names` | 정의 `catalog/models.py:52` · 사용 `templates/catalog/product_list.html:23` | 정의는 모델 한 곳, 쓰는 곳은 목록 템플릿뿐 |
| `stock_total` | 정의 `catalog/models.py:60` · 사용 `templates/catalog/product_list.html:24` | 위와 같다 |
| `rating_summary` | 정의 `catalog/models.py:66` · 사용 `product_list.html:27`(두 번) · `templates/catalog/product_detail.html:21` | 목록과 상세 두 화면이 쓴다 |
| `product_list` / `/products/` | 뷰 `catalog/views.py:27` · 주소 `catalog/urls.py:9` · 렌더 `catalog/views.py:40` | 이 뷰를 쓰는 주소는 한 곳이다. 나머지는 링크(`base.html:54` · `home.html:11,13` · `order_complete.html:20` · `product_detail.html:5`)와 테스트 도구(`catalog/tests/pages.py:6` · `catalog/tests/test_smoke.py:12`)뿐 |
| `.ingredients` · `.stocks` · `.reviews` | 쿼리를 보내는 곳: `catalog/models.py:54,62,68`(문제의 원인) · `catalog/shop_views.py:24-26`(상세 화면이 직접 조회) | 상세 화면은 속성을 쓰지 않고 따로 조회한다 |

이 검색으로 정해지는 것:

1. **`catalog/models.py`를 고쳐야 하는 이유** — 상품마다 보내는 쿼리 3종(재료 · 재고 · 별점)이 속성 안에 있다(`models.py:54,62,68`). 템플릿은 `{{ product.ingredient_names }}`처럼 속성 이름만 부른다(`product_list.html:23,24,27`). 뷰에서 아무리 미리 가져와도, 속성이 `order_by` · `filter` · `aggregate`로 새 쿼리를 만들면 미리 가져온 값을 쓰지 못한다. 쿼리를 보내는 코드가 모델에 있으니 모델을 고쳐야 한다.
2. **`catalog/views.py`를 고쳐야 하는 이유** — 종류(`product.category.name`, `product_list.html:20`)는 모델이 아니라 뷰가 가져오는 방식 문제다. 상품 목록 쿼리(`views.py:29`)에 `select_related`가 없다. 재료 · 재고 · 리뷰를 미리 가져오는 자리도 이 쿼리다. `product_list`를 부르는 주소는 `catalog/urls.py:9` 하나뿐이라 다른 화면에 퍼지지 않는다.
3. **템플릿을 안 고쳐도 되는 이유** — 위 속성 이름이 그대로면 `product_list.html`은 바꿀 곳이 없다. 템플릿에서 줄일 수 있는 쿼리는 없다(별점을 `{% with %}`로 한 번만 부르면 상품당 1개가 줄지만 5개 중 1개일 뿐이고, 나머지 4개는 모델과 뷰를 고쳐야 한다).
4. **건드리지 않을 파일을 정한 근거** — `shop_views.py`는 속성을 쓰지 않고 직접 조회한다(`shop_views.py:24-26`). `rating_summary`는 `product_detail.html:21`에서 읽을 뿐이다. `reservations/`는 `Product.objects.select_related("category")`를 따로 쓰고(`reservations/views.py:21`) 세 속성을 부르는 곳이 검색에 없다. `catalog/seeding.py`는 CLAUDE.md의 「폴더」 표대로 고치지 않는다.

## 4. 파일 정리

- 수정 파일: `catalog/views.py` · `catalog/models.py`
- 건드리지 않을 파일: `templates/catalog/product_list.html` · `templates/catalog/product_detail.html` · `catalog/shop_views.py` · `catalog/seeding.py` · `catalog/templatetags/` · `catalog/context_processors.py` · `reservations/` 전부(예약 화면은 `Product.objects.select_related("category")`를 따로 쓴다, `reservations/views.py:21`)
- 확인하지 못한 것(추측): `reservations/` 안에서 `rating_summary` · `stock_total` · `ingredient_names`를 쓰는지는 전체 검색에서 나오지 않았다(검색 결과에 없음). 골드 회원 화면은 실제로 열어 보지 않았다.
