# -*- coding: utf-8 -*-
"""真实培养方案数据的可追溯性校验（不依赖服务端）。"""
import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT.parents[1] / "research" / "raw"
DATA = ROOT / "data" / "real"
TXT = {
    "sim_2024_plan.pdf": RAW / "sim_2024_plan.txt",
    "cs_2024_plan.pdf": RAW / "cs_2024_plan.txt",
    "ems_2024_plan.pdf": RAW / "ems_2024_plan.txt",
    "journal_2025_plan.pdf": RAW / "journal_2025_plan.txt",
}


_PAGE_TEXT_CACHE = None


def _load_pages(pdf_name):
    """Load 1-indexed page texts from local raw txt if present, else data/real/page_text.json."""
    txt_path = TXT.get(pdf_name)
    if txt_path and txt_path.is_file():
        raw = txt_path.read_text(encoding="utf-8")
        parts = re.split(r"===== PAGE (\d+) =====", raw)
        return {int(parts[i]): parts[i + 1] for i in range(1, len(parts), 2)}
    global _PAGE_TEXT_CACHE
    if _PAGE_TEXT_CACHE is None:
        _PAGE_TEXT_CACHE = json.loads((DATA / "page_text.json").read_text(encoding="utf-8"))
    return {i + 1: text for i, text in enumerate(_PAGE_TEXT_CACHE[pdf_name])}


def norm(text):
    return re.sub(r"[\s（）()“”\"·\-—、，,。；;：:○]+", "", text)


def pdf_pages(pdf_name):
    pages = _load_pages(pdf_name)
    assert pages, pdf_name
    return max(pages.keys())


class RealCurriculumAudit(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.curricula = json.loads((DATA / "curricula.json").read_text(encoding="utf-8"))

    def test_eleven_programs_across_four_colleges(self):
        self.assertEqual(len(self.curricula), 11)
        counts = {}
        for c in self.curricula:
            counts[c["college"]] = counts.get(c["college"], 0) + 1
        self.assertEqual(counts, {"信息管理学院": 6, "计算机学院": 3,
                                  "经济与管理学院": 1, "新闻与传播学院": 1})
        self.assertGreater(sum(len(c["courses"]) for c in self.curricula), 500)

    def test_category_sums_equal_total_credits(self):
        for cur in self.curricula:
            self.assertEqual(sum(x["required"] for x in cur["categories"]), cur["total_credits"], cur["id"])

    def test_course_names_exist_in_source_text(self):
        for cur in self.curricula:
            text = norm("\n".join(_load_pages(cur["source"]["pdf"]).values()))
            for course in cur["courses"]:
                if course.get("bucket"):
                    continue
                self.assertIn(norm(course["name"]), text, (cur["id"], course["name"]))

    def test_source_pages_are_inside_actual_pdf(self):
        for cur in self.curricula:
            pages = pdf_pages(cur["source"]["pdf"])
            for course in cur["courses"]:
                self.assertIsInstance(course["source_page"], int, (cur["id"], course["name"]))
                self.assertGreaterEqual(course["source_page"], 1)
                self.assertLessEqual(course["source_page"], pages, (cur["id"], course["name"], pages))

    def test_each_course_is_named_on_its_stated_page(self):
        for cur in self.curricula:
            pages = {p: norm(t) for p, t in _load_pages(cur["source"]["pdf"]).items()}
            for course in cur["courses"]:
                if course.get("bucket"):
                    continue
                self.assertIn(norm(course["name"]), pages[course["source_page"]],
                              (cur["id"], course["name"], course["source_page"]))

    def test_course_ids_are_unique_within_curriculum(self):
        for cur in self.curricula:
            ids = [c["id"] for c in cur["courses"]]
            self.assertEqual(len(ids), len(set(ids)), cur["id"])

    def test_official_category_names_not_invented(self):
        sim_expected = {"公共基础必修", "通识教育必修", "跨学院公共基础必修", "公共基础选修",
                        "通识教育选修", "大类平台课程（专业必修）", "专业核心", "专业选修", "跨学院选修"}
        cs_expected = {"公共基础必修", "通识教育必修", "跨学院公共基础必修", "公共基础选修",
                       "通识教育选修", "大类平台课程", "专业核心", "专业模块选修", "专业实践",
                       "专业任选", "跨学院选修"}
        for cur in self.curricula:
            got = {x["name"] for x in cur["categories"]}
            if cur["college"] == "信息管理学院":
                self.assertEqual(got, sim_expected, cur["id"])
            elif cur["college"] == "计算机学院":
                self.assertEqual(got, cs_expected, cur["id"])

    def test_journal_contradiction_is_preserved(self):
        cur = next(c for c in self.curricula if c["id"] == "jou-intl-2025")
        self.assertEqual(cur["status"], "needs_review")
        found = next(c for c in cur["categories"] if c["name"] == "学科基础选修（8选6）")
        self.assertEqual(found["required"], 12)
        self.assertEqual(sum(c["credits"] for c in cur["courses"] if c["category_id"] == found["id"]), 8)

    def test_transcript_has_no_duplicate_courses_and_respects_caps(self):
        transcript = json.loads((DATA / "transcript.json").read_text(encoding="utf-8"))
        ids = [e["course_id"] for e in transcript["entries"]]
        self.assertEqual(len(ids), len(set(ids)), "演示成绩单存在重复课程")
        sim = next(c for c in self.curricula if c["id"] == "sim-imis-2024")
        by_id = {c["id"]: c for c in sim["courses"]}
        earned = {}
        for e in transcript["entries"]:
            if e["status"] != "passed":
                continue
            course = by_id[e["course_id"]]
            earned[course["category_id"]] = earned.get(course["category_id"], 0) + course["credits"]
        for cat in sim["categories"]:
            self.assertLessEqual(earned.get(cat["id"], 0), cat["required"], (cat["name"], earned.get(cat["id"]), cat["required"]))

    def test_gpa_mode_removed(self):
        import sys
        sys.path.insert(0, str(ROOT))
        import server
        labels = " ".join(server.MODE_LABELS.values())
        self.assertNotIn("绩点", labels)
        self.assertNotIn("刷分", labels)


if __name__ == "__main__":
    unittest.main(verbosity=2)
