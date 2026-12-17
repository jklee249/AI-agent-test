"""catalog 앱 테스트의 기능 · 테스트 ID 검사(CATALOG · PRICING · COMMON 영역). 로직은 ids.py."""

from django.test import SimpleTestCase

from . import ids

TESTS_DIR = ids.APP / "catalog" / "tests"


class FeatureIdTests(SimpleTestCase):
    def check(self, kind):
        problems = ids.all_problems(TESTS_DIR, "catalog")[kind]
        self.assertEqual(problems, [], f"ID 검사({kind}) 어긋남 {len(problems)}곳: " + " / ".join(problems))

    def test_id_format(self):
        self.check("형식")

    def test_id_unique(self):
        self.check("중복")

    def test_map_matches_test_comments(self):
        self.check("매핑과 테스트 주석")
