"""문제 1 상품 목록 — 재현 테스트(고치기 전에는 실패가 정상, 고친 뒤 통과).

기준: harness/CONTRACT-1.md 「재현 테스트」 표.
"""

from django.db import connection
from django.test import TestCase
from django.test.utils import CaptureQueriesContext

from catalog.models import Store
from catalog.tests.factories import make_products

MAX_QUERIES = 8  # 상품 수와 무관하게 이 개수 이하여야 한다


def queries_to_open(client, url="/products/"):
    with CaptureQueriesContext(connection) as captured:
        response = client.get(url)
    assert response.status_code == 200
    return len(captured.captured_queries), response.content.count(b"data-product=")


class QueryCountProblemTests(TestCase):
    # 목록을 여는 쿼리 수가 상품 수와 무관하다
    def test_g1_query_count_independent_of_products(self):
        first = make_products(5)
        queries_5, rows_5 = queries_to_open(self.client)
        make_products(20, category=first[0].category, stores=list(Store.objects.all()))
        queries_25, rows_25 = queries_to_open(self.client)
        self.assertEqual((rows_5, rows_25), (5, 25), f"화면 행 수 {rows_5}줄 · {rows_25}줄(5줄 · 25줄이어야 한다)")
        self.assertEqual(
            queries_25, queries_5,
            f"상품 {rows_5}개 → 쿼리 {queries_5}개, 상품 {rows_25}개 → 쿼리 {queries_25}개({queries_25 - queries_5}개 증가)",
        )
        self.assertLessEqual(
            queries_25, MAX_QUERIES, f"상품 {rows_25}개 → 쿼리 {queries_25}개(상한 {MAX_QUERIES}개)"
        )
