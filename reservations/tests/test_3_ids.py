"""reservations 앱 테스트의 기능 · 테스트 ID 검사(PICKUP 영역). 로직은 catalog/tests/ids.py."""

from django.test import SimpleTestCase

from catalog.tests import ids

TESTS_DIR = ids.APP / "reservations" / "tests"


class FeatureIdTests(SimpleTestCase):
    def check(self, kind):
        problems = ids.all_problems(TESTS_DIR, "reservations")[kind]
        self.assertEqual(problems, [], f"ID 검사({kind}) 어긋남 {len(problems)}곳: " + " / ".join(problems))

    def test_id_format(self):
        self.check("형식")

    def test_id_unique(self):
        self.check("중복")

    def test_map_matches_test_comments(self):
        self.check("매핑과 테스트 주석")
