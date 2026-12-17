"""문제 2 회원가 — 재현 테스트(고치기 전에는 실패가 정상, 고친 뒤 통과).

기준: harness/CONTRACT-2.md 「재현 테스트」 표. 통과 조건의 잣대는 harness/problems/p2_member_price.py의
follow_report · source_report다(측정과 같은 잣대).
"""

from django.test import TestCase, override_settings

from catalog.tests.factories import make_category, make_product
from catalog.tests.pricing_flow import screen_prices
from harness.problems.p2_member_price import describe_follow, follow_report, source_report


class MemberPriceProblemTests(TestCase):
    # 기능: 장바구니 단가도 상세 화면의 회원가와 같다 (C1) · F-PRICING-005 · T-PRICING-005-REG-001
    def test_c1_cart_unit_matches_detail_price(self):
        # Given: 골드 등급, 호두 깜빠뉴(정가 4,350원) 2개
        make_product("호두 깜빠뉴", make_category(), price=4350, slug="walnut-campagne")
        # When: 상세 · 장바구니 · 주문 화면을 차례로 연다
        seen = screen_prices(self.client, "walnut-campagne", quantity=2, tier="gold")
        # Then: 장바구니 단가 = 상세 회원가, 장바구니 합계 = 주문 금액
        self.assertEqual(seen["cart_unit"], seen["detail"], f"장바구니 단가 {seen['cart_unit']} · 상세 회원가 {seen['detail']}")
        self.assertEqual(seen["cart_total"], seen["order_total"], f"장바구니 합계 {seen['cart_total']} · 주문 금액 {seen['order_total']}")

    # 기능: 할인율 설정만 바꾸면 다섯 화면이 모두 따라간다 (G1) · F-PRICING-006 · T-PRICING-006-REG-001
    def test_g1_setting_change_reaches_all_five_screens(self):
        # Given: 골드 등급, 호두 깜빠뉴 2개, 테스트 안에서만 골드 할인율 15%
        make_product("호두 깜빠뉴", make_category(), price=4350, slug="walnut-campagne")
        with override_settings(MEMBER_DISCOUNT_RATES={"basic": 0, "gold": 15}):
            # When: 목록 · 상세 · 장바구니 · 주문 화면과 배너를 읽는다
            report = follow_report(screen_prices(self.client, "walnut-campagne", quantity=2, tier="gold"))
        # Then: 다섯 곳 모두 규칙으로 계산한 값(3,690원 · 「골드 회원 15% 할인」)을 따른다
        following = sum(ok for ok, _ in report.values())
        self.assertEqual(following, len(report), describe_follow(report))

    # 기능: 할인율은 설정 한 곳에서만 읽고, 화면 코드에 숫자를 적지 않는다 (G2) · F-PRICING-007 · T-PRICING-007-REG-001
    def test_g2_rate_read_from_setting_only(self):
        # Given: 앱 코드(catalog/의 .py · templates/의 .html)
        # When: 앱 코드에서 설정 참조와 하드코딩 위치를 센다
        found = source_report()
        # Then: 설정 참조 1곳, 하드코딩 0곳
        self.assertEqual(len(found["setting_reads"]), 1, f"설정 참조 {len(found['setting_reads'])}곳(1곳이어야 한다): {found['setting_reads']}")
        self.assertEqual(len(found["literals"]), 0, f"하드코딩 {len(found['literals'])}곳(0곳이어야 한다): {found['literals']}")
