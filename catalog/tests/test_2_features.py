"""문제 2 회원가 — 회귀 테스트(지킬 기능: 고치기 전후 모두 통과).

기준: harness/CONTRACT-2.md 「지킬 기능」 표 · notes/keep-2.md 「정답 데이터셋」.
맞다고 볼 값은 업무 규칙(docs/rules-2.md)으로 계산한 값이다. 지금 화면 값을 베끼지 않는다.
화면에 보이는 금액 · 문구로만 확인한다. 장바구니 단가 3,920원 문제(C1)는 재현 테스트가 맡으므로,
골드 4,350원의 장바구니 단가는 여기서 확인하지 않는다.
"""

from django.test import TestCase, override_settings

from catalog.tests.factories import make_category, make_product
from catalog.tests.pricing_flow import _text, screen_prices, set_tier


class PricingFeatureTests(TestCase):
    # 기능: 일반 등급에는 모든 화면에서 정가가 보인다 (P1) · F-PRICING-001 · T-PRICING-001-FUNC-001
    def test_p1_basic_sees_list_price(self):
        # 정답 데이터셋 한 줄 = subTest 한 행: (등급, 정가, 수량, 화면별 정답)
        rows = [
            ("basic", 4350, 2, {"list": "4,350원", "detail": "4,350원", "cart_unit": "4,350원", "order_unit": "4,350원"}),
            ("gold", 4350, 2, {"list": "3,910원", "detail": "3,910원", "order_unit": "3,910원"}),
            ("basic", 2995, 3, {"cart_unit": "2,995원", "cart_line": "8,985원", "banner": ""}),
        ]
        for tier, price, quantity, expected in rows:
            with self.subTest(tier=tier, price=price, quantity=quantity):
                # Given: 정가 상품 하나
                product = make_product("호두 깜빠뉴", make_category(), price=price)
                # When: 등급을 고르고 목록 · 상세 · 장바구니 · 주문 화면을 연다
                seen = screen_prices(self.client, product.slug, quantity=quantity, tier=tier)
                # Then: 화면에 보이는 금액이 정답 데이터셋과 같다
                self.assertEqual({key: seen[key] for key in expected}, expected, f"{tier} 등급 정가 {price:,}원 {quantity}개의 화면 값")

    # 기능: 골드 회원가는 정가에서 할인율만큼 깎고 10원 미만을 버린 값이다 (P2) · F-PRICING-002 · T-PRICING-002-FUNC-001
    def test_p2_gold_price_floors_to_10_won(self):
        for price, expected in [(4350, "3,910원"), (5000, "4,500원")]:  # 정답 데이터셋 한 줄 = subTest 한 행
            with self.subTest(price=price):
                # Given: 정가 상품 하나
                product = make_product("호두 깜빠뉴", make_category(), price=price)
                # When: 골드 등급으로 목록 · 상세 · 장바구니 · 주문 화면을 연다
                seen = screen_prices(self.client, product.slug, quantity=2, tier="gold")
                # Then: 목록 · 상세 · 주문 단가가 규칙으로 계산한 회원가와 같다
                for screen in ("list", "detail", "order_unit"):
                    self.assertEqual(seen[screen], expected, f"정가 {price:,}원 골드 회원가({screen} 화면)")

    # 기능: 줄 금액은 단가 × 수량이고, 합계는 줄 금액을 더한 값이다 (P3) · F-PRICING-003 · T-PRICING-003-FUNC-001
    def test_p3_line_total_and_order_total(self):
        # Given: 골드 등급으로 3,910원 상품 2개(+ 4,500원 상품 1개)
        category = make_category()
        walnut = make_product("호두 깜빠뉴", category, price=4350)
        plain = make_product("단순 식빵", category, price=5000)
        with self.subTest(case="3,910원 2개"):
            # When: 골드 등급으로 2개를 담아 주문한다
            seen = screen_prices(self.client, walnut.slug, quantity=2, tier="gold")
            # Then: 주문 금액이 3,910원 × 2다
            self.assertEqual(seen["order_total"], "7,820원", "3,910원 × 2개 = 줄 금액(한 줄 주문의 금액)")
        with self.subTest(case="3,910원 2개 + 4,500원 1개"):
            # When: 골드 등급으로 두 상품을 담아 주문한다
            set_tier(self.client, "gold")
            self.client.post("/cart/clear/")
            self.client.post(f"/cart/add/{walnut.slug}/", {"quantity": 2})
            self.client.post(f"/cart/add/{plain.slug}/", {"quantity": 1})
            page = self.client.post("/order/", follow=True).content.decode("utf-8")
            # Then: 주문 금액이 줄 금액의 합이다
            self.assertEqual(_text(page, "order-total"), "12,320원", "3,910원 × 2 + 4,500원 × 1 = 주문 금액")

    # 기능: 헤더 배너의 할인율은 실제로 적용하는 할인율과 같다 (P4) · F-PRICING-004 · T-PRICING-004-FUNC-001
    def test_p4_banner_rate_matches_applied_rate(self):
        for rate, expected in [(10, "골드 회원 10% 할인")]:  # 정답 데이터셋 한 줄 = subTest 한 행
            with self.subTest(rate=rate):
                # Given: 정가 4,350원 상품 하나, 골드 할인율 설정
                product = make_product("호두 깜빠뉴", make_category(), price=4350)
                # When: 골드 등급으로 화면을 연다
                with override_settings(MEMBER_DISCOUNT_RATES={"basic": 0, "gold": rate}):
                    seen = screen_prices(self.client, product.slug, quantity=2, tier="gold")
                # Then: 헤더 배너의 할인율이 적용한 할인율과 같다
                self.assertEqual(seen["banner"], expected, f"할인율 {rate}%인 골드 등급의 헤더 배너")
