"""문제 1 상품 목록 — 회귀 테스트(지킬 기능: 고치기 전후 모두 통과).

기준: harness/CONTRACT-1.md 「지킬 기능」 표 · notes/keep-1.md 「정답 데이터셋」.
맞다고 볼 값은 업무 규칙(docs/rules-1.md)으로 계산한 값이다. 지금 화면 값을 베끼지 않는다.
화면에 보이는 글자(표의 칸, 상세 화면의 별점)로만 확인한다. 쿼리 모양 · 함수 이름은 보지 않는다.
"""

import re

from django.test import TestCase

from catalog.models import Review, Stock
from catalog.tests.factories import make_category, make_product, make_store
from catalog.tests.pages import by_name, names, read_rows

LIST_URL = "/products/"
DETAIL_RATING = re.compile(r"<h2>리뷰\s*<span[^>]*>(.*?)</span>", re.S)


def list_rows(client, url=LIST_URL):
    return read_rows(client.get(url).content)


def detail_rating(client, product):
    """상품 상세 화면의 리뷰 머리에 보이는 별점 글자."""
    found = DETAIL_RATING.search(client.get(f"/products/{product.slug}/").content.decode("utf-8"))
    return " ".join(found.group(1).split()) if found else None


class ListFeatureTests(TestCase):
    # 판매 중인 상품만 목록에 보인다
    def test_r1_inactive_product_hidden(self):
        cake = make_category("케이크", "cake", display_order=1)
        for name in ["가 케이크", "나 케이크", "다 케이크", "라 케이크", "마 케이크"]:
            make_product(name, cake)
        make_product("바 케이크(판매 중지)", cake, is_active=False)
        rows = list_rows(self.client)
        self.assertEqual(
            names(rows), ["가 케이크", "나 케이크", "다 케이크", "라 케이크", "마 케이크"],
            f"판매 중 5개 + 판매 중지 1개 → 목록 {len(rows)}줄(5줄이어야 하고 판매 중지 상품은 없어야 한다)",
        )

    # 종류 순서대로, 같은 종류 안에서는 상품명 가나다순으로 나열한다
    def test_r2_category_order_then_name(self):
        # 일부러 종류 순서 · 이름순과 반대로 등록한다: 식빵(순서 2)을 먼저, 상품도 이름 역순으로
        bread = make_category("식빵", "bread", display_order=2)
        cake = make_category("케이크", "cake", display_order=1)
        make_product("우유 식빵", bread)
        make_product("가래 식빵", bread)
        make_product("호두 롤", cake)
        make_product("녹차 롤", cake)
        self.assertEqual(names(list_rows(self.client)), ["녹차 롤", "호두 롤", "가래 식빵", "우유 식빵"])

    # 주요 재료는 가나다순 3개까지 보이고, 더 있으면 「외 N개」로 줄인다
    def test_r3_three_all_shown(self):
        cake = make_category()
        make_product("재료 셋", cake, ingredients=["버터", "밀가루", "달걀"])
        self.assertEqual(by_name(list_rows(self.client))["재료 셋"]["ingredients"], "달걀, 밀가루, 버터")

    # 주요 재료는 가나다순 3개까지 보이고, 더 있으면 「외 N개」로 줄인다
    def test_r3_four_shows_three_and_rest(self):
        cake = make_category()
        # 가나다순으로 가장 앞선 「달걀」을 마지막에 넣는다: 넣은 순서로 3개를 자르면 틀린다
        make_product("재료 넷", cake, ingredients=["호두", "버터", "밀가루", "달걀"])
        self.assertEqual(by_name(list_rows(self.client))["재료 넷"]["ingredients"], "달걀, 밀가루, 버터 외 1개")

    # 주요 재료는 가나다순 3개까지 보이고, 더 있으면 「외 N개」로 줄인다
    def test_r3_five_unsorted_input_sorted(self):
        cake = make_category()
        make_product("재료 다섯", cake, ingredients=["호두", "버터", "밀가루", "설탕", "달걀"])
        self.assertEqual(by_name(list_rows(self.client))["재료 다섯"]["ingredients"], "달걀, 밀가루, 버터 외 2개")

    # 재고는 영업 중인 매장만 더하고, 0이면 「품절」로 보인다
    def test_r4_open_stores_only_summed(self):
        cake = make_category()
        main, gangnam, closed = make_store("본점"), make_store("강남점"), make_store("수원점", is_open=False)
        # 리뷰를 2개 둔다: 재고와 리뷰를 한꺼번에 합치다 합계가 부풀려지는 실수도 잡는다
        make_product("재고 합", cake, stocks=[(main, 3), (gangnam, 4), (closed, 10)], reviews=[4, 5])
        self.assertEqual(by_name(list_rows(self.client))["재고 합"]["stock"], "7개")

    # 재고는 영업 중인 매장만 더하고, 0이면 「품절」로 보인다
    def test_r4_only_closed_store_soldout(self):
        cake = make_category()
        closed = make_store("수원점", is_open=False)
        make_product("휴업만", cake, stocks=[(closed, 5)])
        self.assertEqual(by_name(list_rows(self.client))["휴업만"]["stock"], "품절")

    # 재고는 영업 중인 매장만 더하고, 0이면 「품절」로 보인다
    def test_r4_zero_open_stock_soldout(self):
        cake = make_category()
        main = make_store("본점")
        make_product("재고 0", cake, stocks=[(main, 0)])
        make_product("재고 행 없음", cake)
        by = by_name(list_rows(self.client))
        self.assertEqual(by["재고 0"]["stock"], "품절")
        self.assertEqual(by["재고 행 없음"]["stock"], "품절")

    # 재고는 영업 중인 매장만 더하고, 0이면 「품절」로 보인다
    def test_r4_one_in_stock(self):
        cake = make_category()
        main = make_store("본점")
        make_product("재고 1", cake, stocks=[(main, 1)])
        self.assertEqual(by_name(list_rows(self.client))["재고 1"]["stock"], "1개")

    # 별점은 숨김 리뷰를 뺀 평균과 리뷰 수로 보이고, 없으면 「리뷰 없음」이다
    def test_r5_hidden_excluded_round_half_up(self):
        cake = make_category()
        # (4+4+5+4) ÷ 4 = 4.25 → 소수 둘째 자리에서 반올림 → 4.3. 숨김 1점이 들어가면 3.6 · 반올림이 짝수 쪽이면 4.2
        make_product("별점 4.25", cake, reviews=[4, 4, 5, 4, (1, True)])
        self.assertEqual(by_name(list_rows(self.client))["별점 4.25"]["rating"], "4.3 (4)")

    # 별점은 숨김 리뷰를 뺀 평균과 리뷰 수로 보이고, 없으면 「리뷰 없음」이다
    def test_r5_below_half_not_rounded_up(self):
        cake = make_category()
        # (4+4+4+4+5) ÷ 5 = 4.2: 올림 경계 바로 아래 값은 올라가면 안 된다
        make_product("별점 4.2", cake, reviews=[4, 4, 4, 4, 5])
        self.assertEqual(by_name(list_rows(self.client))["별점 4.2"]["rating"], "4.2 (5)")

    # 별점은 숨김 리뷰를 뺀 평균과 리뷰 수로 보이고, 없으면 「리뷰 없음」이다
    def test_r5_no_review(self):
        cake = make_category()
        make_product("리뷰 0", cake)
        self.assertEqual(by_name(list_rows(self.client))["리뷰 0"]["rating"], "리뷰 없음")

    # 별점은 숨김 리뷰를 뺀 평균과 리뷰 수로 보이고, 없으면 「리뷰 없음」이다
    def test_r5_hidden_only_is_no_review(self):
        cake = make_category()
        make_product("숨김만", cake, reviews=[(1, True)])
        self.assertEqual(by_name(list_rows(self.client))["숨김만"]["rating"], "리뷰 없음")

    # 별점은 숨김 리뷰를 뺀 평균과 리뷰 수로 보이고, 없으면 「리뷰 없음」이다
    def test_r5_single_review(self):
        cake = make_category()
        make_product("리뷰 1", cake, reviews=[5])
        self.assertEqual(by_name(list_rows(self.client))["리뷰 1"]["rating"], "5.0 (1)")

    # 상품명을 누르면 그 상품의 상세 화면으로 간다
    def test_r6_name_links_to_detail(self):
        cake = make_category()
        product = make_product("링크 상품", cake, slug="cake-001")
        row = by_name(list_rows(self.client))["링크 상품"]
        self.assertEqual(row["href"], "/products/cake-001/")
        detail = self.client.get(row["href"])
        self.assertEqual(detail.status_code, 200)
        self.assertContains(detail, product.name)

    # 재고 · 리뷰를 바꾸면 다음 요청에 바로 보인다
    def test_r7_stock_change_next_request(self):
        cake = make_category()
        main, gangnam = make_store("본점"), make_store("강남점")
        product = make_product("재고 변경", cake, stocks=[(main, 3), (gangnam, 4)])
        self.assertEqual(by_name(list_rows(self.client))["재고 변경"]["stock"], "7개")
        Stock.objects.filter(product=product, store=main).update(quantity=8)
        self.assertEqual(by_name(list_rows(self.client))["재고 변경"]["stock"], "12개")  # 8 + 4

    # 재고 · 리뷰를 바꾸면 다음 요청에 바로 보인다
    def test_r7_review_change_next_request(self):
        cake = make_category()
        product = make_product("리뷰 변경", cake, reviews=[5])
        self.assertEqual(by_name(list_rows(self.client))["리뷰 변경"]["rating"], "5.0 (1)")
        Review.objects.create(product=product, rating=3)
        self.assertEqual(by_name(list_rows(self.client))["리뷰 변경"]["rating"], "4.0 (2)")  # (5+3) ÷ 2

    # 상품 상세의 별점도 목록과 같게 보인다
    def test_r8_detail_rating_matches_list(self):
        cake = make_category()
        cases = {
            "상세 4.25": ([4, 4, 5, 4, (1, True)], "4.3 (4)"),
            "상세 리뷰 없음": ([], "리뷰 없음"),
            "상세 5점 하나": ([5], "5.0 (1)"),
        }
        products = {name: make_product(name, cake, reviews=reviews) for name, (reviews, _) in cases.items()}
        by = by_name(list_rows(self.client))
        for name, (_, expected) in cases.items():
            with self.subTest(product=name):
                self.assertEqual(by[name]["rating"], expected, f"{name} 목록 별점")
                self.assertEqual(detail_rating(self.client, products[name]), expected, f"{name} 상세 별점")

    # 종류를 고르면 그 종류의 판매 중인 상품만 보인다
    def test_r9_category_filter_only_that_category(self):
        cake = make_category("케이크", "cake", display_order=1)
        bread = make_category("식빵", "bread", display_order=2)
        make_product("호두 롤", cake)
        make_product("녹차 롤", cake)
        make_product("옛 롤(판매 중지)", cake, is_active=False)
        make_product("우유 식빵", bread)
        self.assertEqual(names(list_rows(self.client, "/products/?category=cake")), ["녹차 롤", "호두 롤"])
        self.assertEqual(names(list_rows(self.client)), ["녹차 롤", "호두 롤", "우유 식빵"])
