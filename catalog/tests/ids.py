"""기능 · 테스트 ID 검사의 공통 로직(CLAUDE.md 「이름 규칙」 — 기능 · 테스트 ID).

`notes/FEATURE_MAP.md`의 기능 표와 테스트 파일의 주석을 맞춰 보고, 어긋난 곳을 글자로 돌려준다.
- 형식: 기능 ID `F-{DOMAIN}-{NNN}` · 테스트 ID `T-{DOMAIN}-{NNN}-{TYPE}-{NNN}`
- 중복: 기능 ID · 테스트 ID는 저장소 안에서 하나뿐이다.
- 어긋남: 매핑의 테스트가 실제로 있는지, 테스트 주석의 ID가 매핑과 같은지.
- 테스트 칸이 빈 행(아직 테스트를 만들기 전인 기능)은 건너뛴다.
- 주석에 T- ID가 없는 테스트(베이스라인에서 고정한 문제 1)는 이름으로만 맞춰 본다.
"""

import re
from pathlib import Path

APP = Path(__file__).resolve().parents[2]
MAP_PATH = APP / "notes" / "FEATURE_MAP.md"

DOMAINS = ("CATALOG", "PRICING", "PICKUP", "COMMON")
TYPES = ("FUNC", "REG", "INT", "PERF")
# 테스트 폴더마다 맡는 업무 영역(그 영역의 기능은 그 폴더의 테스트로 지킨다)
DOMAINS_BY_DIR = {
    "catalog": ("CATALOG", "PRICING", "COMMON"),
    "reservations": ("PICKUP",),
}

FEATURE_ID = re.compile(r"F-(?P<domain>[A-Z]+)-(?P<num>\d{3})")
TEST_ID = re.compile(r"T-(?P<domain>[A-Z]+)-(?P<num>\d{3})-(?P<type>[A-Z]+)-(?P<seq>\d{3})")
TEST_ENTRY = re.compile(r"(?P<id>T-\S+)\s*→\s*(?P<name>\w+)")
DEF_LINE = re.compile(r"^\s*def (test_\w+)\(")


def load_mapping(path=MAP_PATH):
    """기능 표의 행을 [{id, tests: [(테스트 ID, 이름)], bad_entries: [글자]}]로 읽는다."""
    rows = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.startswith("|"):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) < 5 or not cells[0].startswith("F-"):
            continue
        tests, bad = [], []
        for entry in re.split(r"<br\s*/?>", cells[3]):
            entry = entry.strip()
            if not entry or entry == "—":
                continue
            m = TEST_ENTRY.fullmatch(entry)
            if m:
                tests.append((m["id"], m["name"]))
            else:
                bad.append(entry)
        rows.append({"id": cells[0], "feature": cells[1], "tests": tests, "bad_entries": bad})
    return rows


def scan_tests(tests_dir):
    """테스트 폴더의 `def test_…`를 {이름: 바로 위 주석에 적힌 T- ID(없으면 None)}로 읽는다."""
    found = {}
    for path in sorted(Path(tests_dir).glob("test_*.py")):
        lines = path.read_text(encoding="utf-8").splitlines()
        for i, line in enumerate(lines):
            m = DEF_LINE.match(line)
            if not m:
                continue
            above = lines[i - 1].strip() if i else ""
            ids = re.findall(r"T-[A-Z]+-\d{3}-[A-Z]+-\d{3}", above)
            found[m[1]] = ids[0] if ids else None
    return found


def check_format(rows):
    problems = []
    for row in rows:
        m = FEATURE_ID.fullmatch(row["id"])
        if not m or m["domain"] not in DOMAINS:
            problems.append(f"기능 ID 형식: {row['id']} (F-{{{'|'.join(DOMAINS)}}}-NNN)")
        for entry in row["bad_entries"]:
            problems.append(f"{row['id']} 테스트 칸 형식: 「{entry}」 (T-… → 테스트 이름)")
        for test_id, _ in row["tests"]:
            t = TEST_ID.fullmatch(test_id)
            if not t or t["domain"] not in DOMAINS or t["type"] not in TYPES:
                problems.append(f"테스트 ID 형식: {test_id} (T-{{DOMAIN}}-NNN-{{{'|'.join(TYPES)}}}-NNN)")
            elif f"F-{t['domain']}-{t['num']}" != row["id"]:
                problems.append(f"테스트 ID {test_id}는 기능 {row['id']}의 행에 있는데 앞 번호가 다르다")
    return problems


def check_duplicates(rows):
    problems = []
    seen_f, seen_t = set(), set()
    for row in rows:
        if row["id"] in seen_f:
            problems.append(f"기능 ID 중복: {row['id']}")
        seen_f.add(row["id"])
        for test_id, _ in row["tests"]:
            if test_id in seen_t:
                problems.append(f"테스트 ID 중복: {test_id}")
            seen_t.add(test_id)
    return problems


def check_sync(rows, tests_dir, domains):
    """이 폴더가 맡는 업무 영역의 행과 테스트 주석이 서로 맞는지."""
    found = scan_tests(tests_dir)
    problems, mapped_ids, mapped_names = [], set(), set()
    for row in rows:
        m = FEATURE_ID.fullmatch(row["id"])
        if not m or m["domain"] not in domains:
            continue
        for test_id, name in row["tests"]:  # 테스트 칸이 빈 행은 여기서 저절로 건너뛴다
            mapped_ids.add(test_id)
            mapped_names.add(name)
            if name not in found:
                problems.append(f"{row['id']}: 매핑의 테스트 {name}이(가) {Path(tests_dir).name} 폴더에 없다")
            elif found[name] and found[name] != test_id:
                problems.append(f"{name}: 주석의 ID {found[name]} ≠ 매핑의 ID {test_id}")
    for name, comment_id in found.items():
        if not comment_id:
            continue
        t = TEST_ID.fullmatch(comment_id)
        if t and t["domain"] in domains and comment_id not in mapped_ids:
            problems.append(f"{name}: 주석의 ID {comment_id}이(가) 매핑에 없다")
    return problems


def all_problems(tests_dir, app_label):
    rows = load_mapping()
    return {
        "형식": check_format(rows),
        "중복": check_duplicates(rows),
        "매핑과 테스트 주석": check_sync(rows, tests_dir, DOMAINS_BY_DIR[app_label]),
    }
