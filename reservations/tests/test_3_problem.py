"""문제 3 픽업 예약 — 재현 테스트(고치기 전에는 실패가 정상, 고친 뒤 통과).

기준: harness/CONTRACT-3.md 「재현 테스트」 표 · docs/rules-3.md(RP1 · RP6, 결정 테이블 E2 · E3 · E8 · E9).
지금 시각은 2026-12-01(화) 14:00 서울 시각으로 고정한다. 화면의 결과 문구와 저장된 수로만 확인한다.
"""

import re

from django.test import TestCase

from catalog.tests.factories import make_category, make_product
from reservations.models import DailyCapacity, Notification, Reservation
from reservations.tests.flow import frozen_now, make_pickup_store, reserve, saved_counts

NOW = "2026-12-01 14:00"
SLUG = "walnut-campagne"


class PickupProblemTests(TestCase):
    def setUp(self):
        self.product = make_product("호두 깜빠뉴", make_category("빵", "bread"), slug=SLUG)
        self.store = make_pickup_store("본점", opens=8, closes=20, closed_weekday=0)

    # 기능: 휴무 요일에는 거절하고, 휴무가 아닌 요일에는 받는다 (C1) · F-PICKUP-008 · T-PICKUP-008-REG-001
    def test_c1_closed_weekday_monday_rejected_sunday_accepted(self):
        rows = [  # 정답 데이터셋(E2 · E3) 한 줄 = subTest 한 행: (날짜, 요일, 받나)
            ("2026-12-07", "월요일(휴무)", False),
            ("2026-12-06", "일요일(휴무 아님)", True),
        ]
        for pickup_date, label, accepted in rows:
            with self.subTest(pickup_date=pickup_date, weekday=label):
                # Given: 본점(월요일 휴무), 지금 12-01(화) 14:00, 이 날짜 직전의 저장 수
                before = saved_counts()
                with frozen_now(NOW):
                    # When: 이 날짜 11:00에 2개를 예약한다
                    result = reserve(self.client, self.store, SLUG, 2, pickup_date, "11:00")
                after = saved_counts()
                # Then: 월요일은 휴무 안내 + 저장 수 그대로, 일요일은 예약 완료 + 1건 늘어남
                if accepted:
                    self.assertTrue(result["ok"], f"{label} {pickup_date} 화면 문구 {result['message']!r}(예약 완료여야 한다)")
                    self.assertEqual(after["reservations"], before["reservations"] + 1, f"{label} 예약 저장 수 {after['reservations']}건")
                else:
                    self.assertEqual(
                        result["message"], "선택한 날(월요일)은 본점 휴무일입니다.", f"{label} {pickup_date} 화면 문구 {result['message']!r}"
                    )
                    self.assertEqual(after, before, f"{label} 거절인데 저장 수가 {before}에서 {after}로 달라졌다")

    # 기능: 하루 한도는 시각이 달라도 그날 합계로 센다 (C2) · F-PICKUP-009 · T-PICKUP-009-REG-001
    def test_c2_daily_total_counts_other_times(self):
        rows = [  # 정답 데이터셋(E8 · E9 · 다른 날) 한 줄 = subTest 한 행: (먼저 있는 예약 날짜, 12-02 12:00 수량, 받나)
            ("2026-12-02", 3, False),
            ("2026-12-02", 2, True),
            ("2026-12-03", 10, True),  # 다른 날(12-03 목)의 예약은 세지 않는다
        ]
        for prior_date, quantity, accepted in rows:
            with self.subTest(prior_date=prior_date, quantity=quantity):
                # Given: 한도 12개, prior_date 11:00에 10개가 이미 있다(행마다 앞 행의 예약을 지우고 시작)
                Notification.objects.all().delete()
                Reservation.objects.all().delete()
                DailyCapacity.objects.update_or_create(store=self.store, product=self.product, defaults={"daily_limit": 12})
                with frozen_now(NOW):
                    first = reserve(self.client, self.store, SLUG, 10, prior_date, "11:00")
                self.assertTrue(first["ok"], f"준비한 {prior_date} 11:00 10개 예약이 받아지지 않았다: {first['message']!r}")
                before = saved_counts()
                with frozen_now(NOW):
                    # When: 12-02(수) 12:00에 이 수량을 예약한다
                    result = reserve(self.client, self.store, SLUG, quantity, "2026-12-02", "12:00")
                after = saved_counts()
                # Then: 같은 날 합계 13개는 「남은 수량 2개」 안내 + 저장 수 그대로, 합계 12개 · 다른 날 예약은 예약 완료
                if accepted:
                    self.assertTrue(result["ok"], f"먼저 있는 예약 {prior_date} 10개 + 12-02 12:00 {quantity}개(한도 12개) 화면 문구 {result['message']!r}(예약 완료여야 한다)")
                else:
                    self.assertEqual(
                        result["message"],
                        "선택한 날의 예약 가능 수량을 넘었습니다(남은 수량 2개).",
                        f"12:00 {quantity}개(합계 {10 + quantity}개, 한도 12개) 화면 문구 {result['message']!r}",
                    )
                    self.assertEqual(after, before, f"거절인데 저장 수가 {before}에서 {after}로 달라졌다")

    # 기능: 「예약 현황」 표의 그날 합계와 한도 비교 (C3) · F-PICKUP-010 · T-PICKUP-010-REG-001
    def test_c3_status_table_total_follows_daily_rule(self):
        rows = [(3, "10개", "12개")]  # 정답 데이터셋 한 줄 = subTest 한 행: (12:00 수량, 표의 합계, 표의 한도)
        for quantity, total_text, limit_text in rows:
            with self.subTest(quantity=quantity):
                # Given: 한도 12개, 12-02(수) 11:00에 10개가 이미 있다
                DailyCapacity.objects.create(store=self.store, product=self.product, daily_limit=12)
                with frozen_now(NOW):
                    first = reserve(self.client, self.store, SLUG, 10, "2026-12-02", "11:00")
                self.assertTrue(first["ok"], f"준비한 11:00 10개 예약이 받아지지 않았다: {first['message']!r}")
                with frozen_now(NOW):
                    # When: 12:00에 3개를 예약해 보고, 「예약 현황」 표를 연다
                    reserve(self.client, self.store, SLUG, quantity, "2026-12-02", "12:00")
                    html = self.client.get("/reservations/new/").content.decode("utf-8")
                # Then: 표에 그날 합계 10개 · 한도 12개가 보이고 「한도 초과」는 보이지 않는다
                totals = re.findall(r'data-col="total">(.*?)</td>', html)
                limits = re.findall(r'data-col="limit">(.*?)</td>', html)
                self.assertEqual(totals, [total_text], f"표의 예약 합계 칸 {totals}(규칙대로면 12:00 {quantity}개는 거절되어 합계 {total_text}여야 한다)")
                self.assertEqual(limits, [limit_text], f"표의 하루 한도 칸 {limits}")
                self.assertNotIn("한도 초과", html, "표에 「한도 초과」가 보인다(한도 12개를 넘는 예약은 받으면 안 된다)")
