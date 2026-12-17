"""문제 3 픽업 예약 — 회귀 테스트(지킬 기능: 고치기 전후 모두 통과).

기준: harness/CONTRACT-3.md 「지킬 기능」 표 · notes/keep-3.md 「정답 데이터셋」.
맞다고 볼 값은 업무 규칙(docs/rules-3.md)으로 계산한 값이다. 화면의 결과 문구와 저장된 수로만 확인한다.
지금 시각은 2026-12-01(화) 14:00 서울 시각으로 고정한다. 날짜는 월요일 · 일요일을 피한다(휴무 요일 판단은 재현 테스트가 맡는다).
"""

from django.test import TestCase

from catalog.tests.factories import make_category, make_product
from reservations.models import DailyCapacity, Notification, Reservation
from reservations.tests.flow import frozen_now, make_pickup_store, reserve, saved_counts

NOW = "2026-12-01 14:00"
SLUG = "walnut-campagne"
TIME_RANGE_MESSAGE = "픽업 시각은 08:00~19:30 사이여야 합니다."
LEAD_MESSAGE = "픽업은 지금부터 2시간 뒤부터 예약할 수 있습니다."
DAYS_MESSAGE = "픽업은 오늘부터 7일 이내로만 예약할 수 있습니다."
QUANTITY_MESSAGE = "한 번에 1~10개까지 예약할 수 있습니다."


class PickupFeatureTests(TestCase):
    def setUp(self):
        self.product = make_product("호두 깜빠뉴", make_category("빵", "bread"), slug=SLUG)
        self.store = make_pickup_store("본점", opens=8, closes=20, closed_weekday=0)

    # 기능: 규칙을 모두 지킨 예약은 받고, 예약 1건과 매장 알림 1건을 저장한다 (OK) · F-PICKUP-001 · T-PICKUP-001-FUNC-001
    def test_ok_valid_reservation_saved_once(self):
        for pickup_date, pickup_time, quantity in [("2026-12-02", "11:00", 2)]:  # 정답 데이터셋 한 줄 = subTest 한 행
            with self.subTest(pickup_date=pickup_date, pickup_time=pickup_time, quantity=quantity):
                # Given: 본점(08:00~20:00, 월요일 휴무), 지금 12-01(화) 14:00, 아직 예약 없음
                with frozen_now(NOW):
                    # When: 수요일 11:00에 2개를 예약한다
                    result = reserve(self.client, self.store, SLUG, quantity, pickup_date, pickup_time)
                # Then: 「예약 완료」 문구, 예약 1건 · 알림 1건
                self.assertEqual(result["message"], "예약 완료: 확인 번호 P00001", f"화면 문구 {result['message']!r}")
                self.assertEqual(saved_counts(), {"reservations": 1, "notifications": 1}, "예약 1건 · 알림 1건이어야 한다")

    # 기능: 픽업 시각은 영업시간 안, 마감 30분 전까지만 받는다 (RP2) · F-PICKUP-002 · T-PICKUP-002-FUNC-001
    def test_rp2_pickup_time_window_edges(self):
        rows = [  # 정답 데이터셋 한 줄 = subTest 한 행: (시각, 받나)
            ("19:30", True),
            ("19:31", False),
            ("08:00", True),
            ("07:59", False),
        ]
        for pickup_time, accepted in rows:
            with self.subTest(pickup_time=pickup_time):
                # Given: 본점 08:00~20:00(마감 30분 전 = 19:30), 지금 12-01(화) 14:00, 이 시각 직전의 저장 수
                before = saved_counts()
                with frozen_now(NOW):
                    # When: 수요일(12-02) 이 시각에 2개를 예약한다
                    result = reserve(self.client, self.store, SLUG, 2, "2026-12-02", pickup_time)
                after = saved_counts()
                # Then: 받는 값은 예약 완료 + 1건 늘고, 한 칸 넘은 값은 안내 문구 + 저장 수 그대로
                if accepted:
                    self.assertTrue(result["ok"], f"{pickup_time} 화면 문구 {result['message']!r}(예약 완료여야 한다)")
                    self.assertEqual(after["reservations"], before["reservations"] + 1, f"{pickup_time} 예약 저장 수 {after['reservations']}건")
                else:
                    self.assertEqual(result["message"], TIME_RANGE_MESSAGE, f"{pickup_time} 화면 문구 {result['message']!r}")
                    self.assertEqual(after, before, f"{pickup_time} 거절인데 저장 수가 {before}에서 {after}로 달라졌다")

    # 기능: 하루 한도를 넘는 예약은 남은 수량을 안내하고 거절한다 (RP6) · F-PICKUP-006 · T-PICKUP-006-FUNC-001
    def test_rp6_over_daily_limit_rejected_with_remaining(self):
        rows = [  # 정답 데이터셋 한 줄 = subTest 한 행: (한도, 11:00에 이미 있는 수량들, 이번 수량, 받나, 남은 수량 안내)
            (12, [10], 3, False, 2),
            (12, [10], 2, True, None),
            (None, [10, 10], 1, False, 0),  # 한도 설정 없음 = 기본 한도 20
        ]
        for limit, existing, quantity, accepted, remaining in rows:
            with self.subTest(limit=limit, existing=existing, quantity=quantity):
                # Given: 한도(없으면 기본 20), 12-02(수) 11:00에 이미 있는 예약
                Notification.objects.all().delete()
                Reservation.objects.all().delete()
                DailyCapacity.objects.all().delete()
                if limit is not None:
                    DailyCapacity.objects.create(store=self.store, product=self.product, daily_limit=limit)
                with frozen_now(NOW):
                    for n in existing:
                        prepared = reserve(self.client, self.store, SLUG, n, "2026-12-02", "11:00")
                        self.assertTrue(prepared["ok"], f"준비한 11:00 {n}개 예약이 받아지지 않았다: {prepared['message']!r}")
                before = saved_counts()
                with frozen_now(NOW):
                    # When: 같은 11:00에 이번 수량을 예약한다
                    result = reserve(self.client, self.store, SLUG, quantity, "2026-12-02", "11:00")
                after = saved_counts()
                # Then: 넘으면 「남은 수량 N개」 안내 + 저장 수 그대로, 딱 채우면 예약 완료 + 1건 늘어남
                if accepted:
                    self.assertTrue(result["ok"], f"이미 {sum(existing)}개 + {quantity}개 화면 문구 {result['message']!r}(예약 완료여야 한다)")
                    self.assertEqual(after["reservations"], before["reservations"] + 1, f"예약 저장 수 {after['reservations']}건")
                else:
                    expected = f"선택한 날의 예약 가능 수량을 넘었습니다(남은 수량 {remaining}개)."
                    self.assertEqual(result["message"], expected, f"이미 {sum(existing)}개 + {quantity}개 화면 문구 {result['message']!r}")
                    self.assertEqual(after, before, f"거절인데 저장 수가 {before}에서 {after}로 달라졌다")

    # 기능: 픽업 날짜는 오늘부터 7일 이내만 받는다 (RP4) · F-PICKUP-004 · T-PICKUP-004-FUNC-001
    def test_rp4_within_seven_days_edges(self):
        rows = [  # 정답 데이터셋 한 줄 = subTest 한 행: (날짜, 받나)
            ("2026-12-08", True),  # 7일째(화) 포함
            ("2026-12-09", False),  # 8일째(수)
        ]
        for pickup_date, accepted in rows:
            with self.subTest(pickup_date=pickup_date):
                # Given: 지금 12-01(화) 14:00, 이 날짜 직전의 저장 수
                before = saved_counts()
                with frozen_now(NOW):
                    # When: 이 날짜 11:00에 2개를 예약한다
                    result = reserve(self.client, self.store, SLUG, 2, pickup_date, "11:00")
                after = saved_counts()
                # Then: 7일째는 예약 완료 + 1건 늘어남, 8일째는 7일 안내 + 저장 수 그대로
                if accepted:
                    self.assertTrue(result["ok"], f"{pickup_date} 화면 문구 {result['message']!r}(예약 완료여야 한다)")
                    self.assertEqual(after["reservations"], before["reservations"] + 1, f"{pickup_date} 예약 저장 수 {after['reservations']}건")
                else:
                    self.assertEqual(result["message"], DAYS_MESSAGE, f"{pickup_date} 화면 문구 {result['message']!r}")
                    self.assertEqual(after, before, f"{pickup_date} 거절인데 저장 수가 {before}에서 {after}로 달라졌다")

    # 기능: 한 번에 1~10개만 받는다 (RP5) · F-PICKUP-005 · T-PICKUP-005-FUNC-001
    def test_rp5_quantity_one_to_ten_edges(self):
        rows = [  # 정답 데이터셋 한 줄 = subTest 한 행: (수량, 받나)
            (10, True),
            (11, False),
            (0, False),
        ]
        for quantity, accepted in rows:
            with self.subTest(quantity=quantity):
                # Given: 지금 12-01(화) 14:00, 이 수량 직전의 저장 수
                before = saved_counts()
                with frozen_now(NOW):
                    # When: 12-02(수) 11:00에 이 수량을 예약한다
                    result = reserve(self.client, self.store, SLUG, quantity, "2026-12-02", "11:00")
                after = saved_counts()
                # Then: 10개는 예약 완료 + 1건 늘어남, 11개 · 0개는 수량 안내 + 저장 수 그대로
                if accepted:
                    self.assertTrue(result["ok"], f"{quantity}개 화면 문구 {result['message']!r}(예약 완료여야 한다)")
                    self.assertEqual(after["reservations"], before["reservations"] + 1, f"{quantity}개 예약 저장 수 {after['reservations']}건")
                else:
                    self.assertEqual(result["message"], QUANTITY_MESSAGE, f"{quantity}개 화면 문구 {result['message']!r}")
                    self.assertEqual(after, before, f"{quantity}개 거절인데 저장 수가 {before}에서 {after}로 달라졌다")

    # 기능: 여러 규칙을 함께 어기면 우선순위가 가장 높은 안내 하나만 보인다 (PRIO) · F-PICKUP-007 · T-PICKUP-007-FUNC-001
    def test_prio_highest_priority_message_only(self):
        rows = [  # 정답 데이터셋 한 줄 = subTest 한 행: (수량, 날짜, 시각, 보여야 할 안내)
            (11, "2026-12-09", "11:00", QUANTITY_MESSAGE),  # 수량 + 날짜 → 수량
            (2, "2026-12-09", "07:00", DAYS_MESSAGE),  # 날짜 + 시각 → 날짜
            (2, "2026-12-01", "07:00", TIME_RANGE_MESSAGE),  # 영업시간 + 2시간 → 영업시간
        ]
        for quantity, pickup_date, pickup_time, expected in rows:
            with self.subTest(quantity=quantity, pickup_date=pickup_date, pickup_time=pickup_time):
                # Given: 지금 12-01(화) 14:00, 이 예약 직전의 저장 수
                before = saved_counts()
                with frozen_now(NOW):
                    # When: 규칙을 둘 이상 어기는 예약을 한다
                    result = reserve(self.client, self.store, SLUG, quantity, pickup_date, pickup_time)
                after = saved_counts()
                # Then: 우선순위가 가장 높은 안내 하나만 보이고 저장 수는 그대로
                self.assertEqual(result["message"], expected, f"{quantity}개 {pickup_date} {pickup_time} 화면 문구 {result['message']!r}")
                self.assertEqual(after, before, f"거절인데 저장 수가 {before}에서 {after}로 달라졌다")

    # 기능: 픽업은 지금부터 2시간 뒤부터 받는다 (RP3) · F-PICKUP-003 · T-PICKUP-003-FUNC-001
    def test_rp3_two_hours_ahead_edges(self):
        rows = [  # 정답 데이터셋 한 줄 = subTest 한 행: (시각, 받나)
            ("16:00", True),
            ("15:59", False),
        ]
        for pickup_time, accepted in rows:
            with self.subTest(pickup_time=pickup_time):
                # Given: 지금 12-01(화) 14:00, 같은 날 픽업
                before = saved_counts()
                with frozen_now(NOW):
                    # When: 같은 날(12-01) 이 시각에 2개를 예약한다
                    result = reserve(self.client, self.store, SLUG, 2, "2026-12-01", pickup_time)
                after = saved_counts()
                # Then: 16:00은 예약 완료, 15:59는 2시간 안내 + 저장 수 그대로
                if accepted:
                    self.assertTrue(result["ok"], f"{pickup_time} 화면 문구 {result['message']!r}(예약 완료여야 한다)")
                    self.assertEqual(after["reservations"], before["reservations"] + 1, f"{pickup_time} 예약 저장 수 {after['reservations']}건")
                else:
                    self.assertEqual(result["message"], LEAD_MESSAGE, f"{pickup_time} 화면 문구 {result['message']!r}")
                    self.assertEqual(after, before, f"{pickup_time} 거절인데 저장 수가 {before}에서 {after}로 달라졌다")
