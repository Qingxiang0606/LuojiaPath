import unittest
from copy import deepcopy
from datetime import date

from server import (AGENT, PERIOD_GROUPS, SLOT_TIMES, STORE, build_plan,
                    compare_course_credits, plan_to_ics, timetable_replacements)


class CourseCheckTest(unittest.TestCase):
    def setUp(self):
        self.cur = STORE.cur_by_id["sim-imis-2024"]
        self.transcript = deepcopy(STORE.transcripts["2024302111001"])

    def replacement_fixture(self, replacement_line):
        rows = [
            "sim-ele-08\t原班\t周一\t7–8\t1–10",
            "sim-ele-09\t固定班\t周二\t6–7\t1–10",
            "sim-core-13\t实验 A\t周四\t3–4\t1–10",
            "sim-core-13\t实验 B\t周四\t9–10\t1–10",
            replacement_line,
        ]
        teaching = "\n".join(rows)
        plan = build_plan(self.cur, self.transcript, "gap", 6, 24,
                          excluded_slots=[0], teaching_rows=teaching)
        plan["teachingRows"] = teaching
        return plan

    def test_replacement_keeps_all_other_meetings_and_counts_credits(self):
        plan = self.replacement_fixture("sim-ele-10\t替补 A\t周四\t3–4\t11–15")
        baseline = deepcopy(plan)
        result = timetable_replacements(self.cur, self.transcript, plan, "sim-ele-08")
        option, = result["options"]
        self.assertEqual(plan, baseline)
        self.assertEqual(option["course"]["id"], "sim-ele-10")
        self.assertEqual((option["gap_before"], option["gap_after"]), (2, 1))
        self.assertEqual(option["plan"]["local_replacement"]["unchanged"], 2)
        self.assertEqual(
            [m for m in plan["sessions"] if m["course_id"] != "sim-ele-08"],
            [m for m in option["plan"]["sessions"] if m["course_id"] != "sim-ele-10"],
        )
        self.assertEqual(option["meetings"][0]["weeks"], [11, 12, 13, 14, 15])
        self.assertEqual(len(option["plan"]["courses"]), len(plan["courses"]))

    def test_required_course_is_explained_without_suggesting_a_substitute(self):
        plan = self.replacement_fixture("sim-ele-10\t替补 A\t周四\t3–4\t11–15")
        direct = timetable_replacements(self.cur, self.transcript, plan, "sim-core-13", allow_move=True)
        self.assertTrue(direct["required_course"])
        self.assertFalse(direct["options"])
        reply = AGENT.answer({}, "《应用机器学习（理论）》没抢到，帮我找替补", self.cur["id"],
                             context={"current_plan": plan}, transcript=self.transcript, use_online=False)
        self.assertIn("其他教学班", reply["answer"])
        self.assertFalse(reply["replacement"]["result"]["options"])

    def test_relaxed_replacement_is_explicit_and_respects_locked_courses(self):
        plan = self.replacement_fixture("sim-ele-10\t替补 A\t周四\t3–4\t1–10")
        strict = timetable_replacements(self.cur, self.transcript, plan, "sim-ele-08")
        self.assertFalse(strict["options"])
        self.assertEqual(strict["reasons"]["conflict"], 1)
        relaxed = timetable_replacements(self.cur, self.transcript, plan, "sim-ele-08", allow_move=True)
        option, = relaxed["options"]
        self.assertEqual(option["move"]["id"], "sim-core-13")
        self.assertEqual(option["move"]["before"][0]["section"], "实验 A")
        self.assertEqual(option["move"]["after"][0]["section"], "实验 B")
        self.assertEqual(option["plan"]["local_replacement"]["unchanged"], 1)
        plan["locked_course_ids"] = ["sim-core-13"]
        locked = timetable_replacements(self.cur, self.transcript, plan, "sim-ele-08", allow_move=True)
        self.assertFalse(locked["options"])

    def test_replacement_obeys_hard_exclusions_and_preserves_budget(self):
        early = self.replacement_fixture("sim-ele-10\t早八班\t周三\t1–2\t1–10")
        result = timetable_replacements(self.cur, self.transcript, early, "sim-ele-08", allow_move=True)
        self.assertFalse(result["options"])
        self.assertGreaterEqual(result["reasons"]["no_time"], 1)
        budget = self.replacement_fixture("sim-ele-10\t替补 A\t周四\t3–4\t11–15")
        budget["budget"] = int(budget["selected_credits"])
        result = timetable_replacements(self.cur, self.transcript, budget, "sim-ele-08")
        self.assertFalse(result["options"])
        self.assertGreaterEqual(result["reasons"]["credits"], 1)

    def test_candidates_share_a_baseline_and_exclude_duplicates(self):
        self.transcript["entries"].append(
            {"course_id": "sim-ele-02", "status": "in_progress", "credits": 20}
        )
        result = compare_course_credits(self.cur, self.transcript, "major_elec", ["信息可视化", "知识管理"])
        upcoming, passed = result["results"]
        self.assertEqual(result["baseline"]["baseline_gap"], 6)
        self.assertEqual(result["adjusted"], 1)
        self.assertEqual((upcoming["target_after"], passed["target_after"]), (3, 6))
        self.assertEqual(passed["record_status"], "passed")
        self.assertEqual(upcoming["source"]["page"], 11)
        self.assertIn("信息可视化", upcoming["source"]["excerpt"])

    def test_in_progress_candidate_is_already_in_baseline(self):
        self.transcript["entries"].append({"course_id": "sim-ele-06", "status": "in_progress"})
        result = compare_course_credits(self.cur, self.transcript, "major_elec", ["信息可视化"])
        self.assertEqual(result["baseline"]["earned_gap"], 6)
        self.assertEqual(result["baseline"]["baseline_gap"], 3)
        self.assertEqual(result["results"][0]["target_after"], 3)

    def test_other_category_and_unconfirmed_course(self):
        result = compare_course_credits(self.cur, self.transcript, "cross_elec", ["信息可视化", "操作系统"])
        other, unconfirmed = result["results"]
        self.assertFalse(other["matches_target"])
        self.assertEqual(other["target_after"], 6)
        self.assertEqual(other["actual_after"], 3)
        self.assertEqual(unconfirmed["status"], "confirm")
        self.assertNotIn("target_after", unconfirmed)
        self.assertIn("跨学院选修", unconfirmed["question"])
        self.assertIn("其他学院的专业教育", result["category_source"]["excerpt"])

    def test_time_request_is_not_a_prerequisite_preference(self):
        result = AGENT.answer({}, "不要早八", self.cur["id"], transcript=self.transcript, use_online=False)
        self.assertEqual(result["intent"], "plan")
        plan = result["plan"]
        self.assertTrue(result["time_constraint"])
        self.assertIn("排除第 1 节", result["time_preference"])
        self.assertEqual(plan["excluded_slots"], [0])
        self.assertTrue(plan["constraint_applied"])
        self.assertIn("排除第 1 节", plan["time_preference"])
        self.assertFalse(any(s["slot"] == 0 for s in plan["sessions"]))
        self.assertNotIn("先修优先", result["answer"])
        self.assertIn("为什么按这个顺序补", result["answer"])
        self.assertIn("每门课补哪类", result["answer"])

    def test_build_plan_hard_excludes_first_slot(self):
        plan = build_plan(self.cur, self.transcript, "gap", 6, 24, excluded_slots=[0])
        self.assertTrue(plan["sessions"])
        self.assertFalse(any(s["slot"] == 0 for s in plan["sessions"]))
        self.assertFalse(any(s.get("exception") for s in plan["sessions"]))
        self.assertEqual(plan["excluded_slots"], [0])
        ics = plan_to_ics(plan, date(2026, 12, 7))
        self.assertNotIn("T080000", ics)

    def test_required_course_without_alternative_becomes_exception(self):
        all_slots = list(range(len(SLOT_TIMES)))
        plan = build_plan(self.cur, self.transcript, "gap", 6, 24, excluded_slots=all_slots)
        self.assertEqual(plan["sessions"], [])
        self.assertTrue(plan["exceptions"])
        self.assertTrue(all(not s.get("exception") for s in plan["sessions"]))
        first = plan["exceptions"][0]
        allowed = build_plan(self.cur, self.transcript, "gap", 6, 24,
                             excluded_slots=all_slots,
                             allow_exception_course_ids=[first["course_id"]])
        used = [s for s in allowed["sessions"] if s.get("exception")]
        self.assertEqual(len(used), 1)
        self.assertEqual(used[0]["course_id"], first["course_id"])

    def test_ics_round_trips_exclusion_params(self):
        plan = build_plan(self.cur, self.transcript, "gap", 6, 24, excluded_slots=[0])
        ics = plan_to_ics(plan, date(2026, 12, 7))
        self.assertTrue(ics.startswith("BEGIN:VCALENDAR"))
        self.assertNotIn("T080000", ics)

    def test_chat_revision_keeps_semester_and_returns_timetable(self):
        context = {"history": [{"role": "assistant", "intent": "plan"}],
                   "previous_plan": {"curriculum_id": self.cur["id"], "target_semester": 5,
                                     "budget": 18, "mode": "gap"}}
        result = AGENT.answer({}, "把学分上限改成 20", self.cur["id"], context, self.transcript, use_online=False)
        plan = result["plan"]
        self.assertEqual((plan["target_semester"], plan["budget"], plan["mode"]), (5, 20, "gap"))
        self.assertTrue(plan["sessions"])
        self.assertEqual(len(plan["sessions"]), len({(s["course_id"], s["day"]) for s in plan["sessions"]}))

    def test_timetable_and_ics_share_contiguous_whu_periods(self):
        plan = AGENT.answer({}, "帮我排第 6 学期，24 学分", self.cur["id"],
                            transcript=self.transcript, use_online=False)["plan"]
        self.assertEqual(len(plan["slots"]), 14)
        self.assertEqual(plan["slots"][13], "21:00")
        self.assertEqual((plan["slots"][2], plan["slots"][5], plan["slots"][12]),
                         ("09:50–10:35", "14:05–14:50", "20:10–20:55"))
        self.assertEqual(len(plan["sessions"]), len(plan["courses"]))
        occupied = set()
        ics = plan_to_ics(plan, date(2026, 12, 7))
        for session in plan["sessions"]:
            start, end = session["slot"], session["end_slot"]
            self.assertTrue(any(first <= start <= end < stop for first, stop in PERIOD_GROUPS))
            slots = {(session["day"], slot) for slot in range(start, end + 1)}
            self.assertTrue(occupied.isdisjoint(slots))
            occupied.update(slots)
            begin = SLOT_TIMES[start].split("–")[0]
            finish = SLOT_TIMES[end].split("–")[1]
            self.assertEqual(session["time"], f"{begin}–{finish}")
            day = 7 + plan["days"].index(session["day"])
            self.assertIn(f"DTSTART;TZID=Asia/Shanghai:202612{day:02}T{begin.replace(':', '')}00", ics)
            self.assertIn(f"DTEND;TZID=Asia/Shanghai:202612{day:02}T{finish.replace(':', '')}00", ics)
        self.assertNotIn("RRULE", ics)

    def test_teaching_sections_use_weeks_and_multiple_meetings(self):
        rows = "\n".join((
            "sim-core-13\tA班\t周二\t2-5\t12-13\t计102",
            "sim-core-13\tA班\t周四\t6-7\t12-13\t计102",
            "sim-core-14\tB班\t周二\t2-5\t14-15\t计103",
        ))
        plan = build_plan(self.cur, self.transcript, "gap", 6, 24, teaching_rows=rows)
        self.assertEqual(plan["schedule_source"], "teaching_sections")
        self.assertEqual(len(plan["sessions"]), 3)
        self.assertEqual(len({m["course_id"] for m in plan["sessions"]}), 2)
        self.assertEqual(plan["sessions"][0]["end_slot"] - plan["sessions"][0]["slot"], 3)
        self.assertEqual(plan_to_ics(plan, date(2026, 9, 7)).count("BEGIN:VEVENT"), 6)
        overlap = rows.replace("14-15", "13-15")
        blocked = build_plan(self.cur, self.transcript, "gap", 6, 24, teaching_rows=overlap)
        self.assertEqual(len({m["course_id"] for m in blocked["sessions"]}), 1)

    def test_required_course_conflict_can_change_the_earlier_section(self):
        rows = "\n".join((
            "sim-core-13\tA班\t周二\t2-3\t12-13",
            "sim-core-13\tB班\t周四\t2-3\t12-13",
            "sim-core-14\tA班\t周二\t2-3\t12-15",
        ))
        plan = build_plan(self.cur, self.transcript, "gap", 6, 24, teaching_rows=rows)
        self.assertEqual({m["course_id"]: m["section"] for m in plan["sessions"]},
                         {"sim-core-13": "B班", "sim-core-14": "A班"})

    def test_time_clauses_do_not_apply_negation_globally(self):
        def plan(question):
            return AGENT.answer({}, question, self.cur["id"], transcript=self.transcript,
                                use_online=False)["plan"]

        wednesday = plan("我周三下午没空，别排课")
        self.assertEqual(wednesday["day_slots"], {"周三": [5, 6, 7, 8, 9]})
        self.assertNotIn("周三", wednesday["excluded_days"])
        two_days = plan("我只能周二和周四上课，别排别的日子")
        self.assertEqual({s["day"] for s in two_days["sessions"]}, {"周二", "周四"})
        evening = plan("不要早八，尽量上晚课")
        self.assertEqual(evening["excluded_slots"], [0])
        self.assertEqual(evening["preferred_slots"], [10, 11, 12, 13])
        self.assertTrue(any(s["slot"] >= 10 for s in evening["sessions"]))
        soft_early = plan("周三下午留空，尽量别早八")
        self.assertNotIn(0, soft_early["excluded_slots"])
        self.assertEqual(soft_early["preferred_slots"], list(range(1, 14)))

    def test_extract_responses_skips_reasoning_and_strips_think(self):
        import ai_agent
        payload = {
            "output": [
                {"type": "reasoning", "content": [{"type": "reasoning_text", "text": "内部推理过程不应输出"}]},
                {"type": "message", "role": "assistant", "content": [
                    {"type": "reasoning_text", "text": "隐藏推理"},
                    {"type": "output_text", "text": "<think>草稿分析</think>你好，我是珞珈学业智能体。"},
                ]},
            ]
        }
        self.assertEqual(ai_agent._extract_responses_text(payload), "你好，我是珞珈学业智能体。")
        reasoning_only = {"output": [{"type": "reasoning", "content": [{"type": "reasoning_text", "text": "仅推理无正文"}]}]}
        self.assertEqual(ai_agent._extract_responses_text(reasoning_only), "")

    def test_online_prompt_includes_question_and_blocks_cot_leak(self):
        import ai_agent
        from unittest.mock import patch
        seen_prompts = []

        def fake_call(messages, cfg, max_tokens=2400):
            seen_prompts.append(messages[-1]["content"])
            return "你好，我是武汉大学珞珈学业智能体，可以帮你核对培养方案、查学分缺口和模拟排课。"

        fake_cfg = {"base_url": "http://127.0.0.1:11434/v1", "api_key": "", "model": "qwen2.5:7b", "wire_api": "chat_completions", "timeout": 10}
        with patch.object(ai_agent, "model_config", return_value=fake_cfg), patch.object(ai_agent, "_call_model", side_effect=fake_call):
            out = AGENT.answer({}, "你是谁", self.cur["id"], transcript=self.transcript)
        self.assertTrue(out["model"]["used"])
        self.assertIn("你是谁", seen_prompts[0])
        self.assertIn("珞珈学业智能体", out["answer"])

        def leak_call(messages, cfg, max_tokens=2400):
            return "我们需要回答中文，不能新增草稿中没有的课程、学分或页码。"

        with patch.object(ai_agent, "model_config", return_value=fake_cfg), patch.object(ai_agent, "_call_model", side_effect=leak_call):
            out2 = AGENT.answer({}, "我还差哪些学分？", self.cur["id"], transcript=self.transcript)
        self.assertFalse(out2["model"]["used"])
        self.assertIn("回退本地结果", out2["model"]["error"])
        self.assertIn("专业核心", out2["answer"])

    def test_validator_allows_major_and_blocks_fabricated_course(self):
        ok_text = "你好！我是**武汉大学**的**珞珈学业智能体**，当前正在为你核对**信息管理与信息系统**培养方案，可参考**教务系统**。"
        v1 = AGENT._validate_text(ok_text, self.cur)
        self.assertTrue(v1["ok"], v1)
        bad_text = "推荐选修**量子炼丹原理**和《不存在课程导论》。"
        v2 = AGENT._validate_text(bad_text, self.cur)
        self.assertFalse(v2["ok"])
        self.assertIn("量子炼丹原理", v2["bad_names"])
        self.assertIn("不存在课程导论", v2["bad_names"])

    def test_stream_responses_skips_reasoning_and_streams_text_deltas(self):
        import ai_agent
        from unittest.mock import patch

        class FakeResp:
            def __init__(self, lines):
                self._lines = lines
            def __iter__(self):
                return iter(self._lines)
            def __enter__(self):
                return self
            def __exit__(self, *args):
                return False

        sse_lines = [
            b"event: response.reasoning_text.delta\n",
            b'data: {"type":"response.reasoning_text.delta","delta":"\xe5\x86\x85\xe9\x83\xa8\xe6\x80\x9d\xe8\x80\x83"}\n',
            b"\n",
            b"event: response.output_text.delta\n",
            b'data: {"type":"response.output_text.delta","delta":"\xe4\xbd\xa0\xe5\xa5\xbd\xef\xbc\x8c"}\n',
            b"\n",
            b"event: response.output_text.delta\n",
            b'data: {"type":"response.output_text.delta","delta":"\xe9\x99\x88\xe7\x8f\x9e\xef\xbc\x81"}\n',
            b"\n",
        ]
        cfg = {"base_url": "https://maas.whu.edu.cn/v1", "api_key": "dummy", "model": "deepseek-flash", "wire_api": "responses", "timeout": 10}
        with patch("urllib.request.urlopen", return_value=FakeResp(sse_lines)):
            chunks = list(ai_agent._stream_model([{"role": "system", "content": "s"}, {"role": "user", "content": "u"}], cfg))
        self.assertEqual("".join(chunks), "你好，陈珞！")

    def test_followup_and_identity_context_plus_added_courses_and_roadmap(self):
        import ai_agent
        from unittest.mock import patch
        from server import student_curriculum

        prompts = []
        def fake_stream(messages, cfg, max_tokens=2400):
            prompts.append(messages[-1]["content"])
            yield "专业核心还有待修必修课如**应用机器学习（理论）** [PDF p.8]。"

        cfg = {"base_url": "http://127.0.0.1:11434/v1", "api_key": "", "model": "qwen2.5:7b", "wire_api": "chat_completions", "timeout": 10}
        ctx = {"previous_plan": {"curriculum_id": self.cur["id"], "target_semester": 6, "budget": 24, "mode": "gap"},
               "history": [{"role": "user", "content": "我是陈珞（2024302111001）"}]}
        with patch.object(ai_agent, "model_config", return_value=cfg), patch.object(ai_agent, "_stream_model", side_effect=fake_stream):
            events = list(AGENT.answer_stream({"id": "2024302111001", "name": "陈珞"}, "你确定这样我不会漏掉专业课吗", self.cur["id"], ctx, self.transcript))
        done_ev = [p for ev, p in events if ev == "done"][0]
        self.assertTrue(done_ev["model"]["used"])
        self.assertNotIn("2024302111001", prompts[0])
        self.assertNotIn("陈珞", prompts[0])
        self.assertIn("remaining_required_courses", prompts[0])
        self.assertIn("previous_plan", prompts[0])

        sc = student_curriculum(self.cur, self.transcript)
        self.assertEqual(len(sc["roadmap"]), 8)
        gap_cats = {c["id"] for c in sc["categories"] if c["remaining"] > 0}
        target_course = next(c for c in sc["courses"] if not c.get("bucket") and c["status"] == "todo" and c["category_id"] in gap_cats)
        plan = build_plan(self.cur, self.transcript, "gap", 6, 24, added_course_ids=[target_course["id"]])
        self.assertIn(target_course["id"], [c["id"] for c in plan["courses"]])

    def test_added_course_can_be_explicitly_unlocked(self):
        course_id = "sim-ele-10"
        added = build_plan(self.cur, self.transcript, "gap", 6, 24,
                           added_course_ids=[course_id])
        self.assertIn(course_id, added["locked_course_ids"])
        unlocked = build_plan(self.cur, self.transcript, "gap", 6, 24,
                              locked_course_ids=[], added_course_ids=[course_id])
        self.assertNotIn(course_id, unlocked["locked_course_ids"])
        self.assertFalse(any(m["locked"] for m in unlocked["sessions"]))
        self.assertTrue(unlocked["sessions"])

    def test_colloquial_semester_and_soft_early_negation(self):
        out = AGENT.answer({}, "我大三下学期要选什么课", self.cur["id"], transcript=self.transcript, use_online=False)
        self.assertEqual(out["intent"], "plan")
        self.assertEqual(out["plan"]["target_semester"], 6)
        self.assertNotIn("你没有指定学期", out["answer"])

        soft = AGENT.answer({}, "我大三下学期尽量不早八，优先补专业核心", self.cur["id"], transcript=self.transcript, use_online=False)
        self.assertNotIn(0, soft["plan"]["preferred_slots"])
        self.assertEqual(soft["plan"]["preferred_slots"], list(range(1, 14)))

    def test_ics_export_supports_period_14(self):
        lines = "\n".join([
            "智能信息系统\t01班\t周一\t13-14\t1-4\t信管院210",
            "信息计量学\t01班\t周二\t14\t1-2\t教五201",
        ])
        plan = build_plan(self.cur, self.transcript, "gap", 6, 24, teaching_rows=lines)
        ics = plan_to_ics(plan, date(2026, 12, 7))
        self.assertTrue(ics.startswith("BEGIN:VCALENDAR"))
        self.assertTrue(ics.strip().endswith("END:VCALENDAR"))
        self.assertIn("DTSTART;TZID=Asia/Shanghai:20261207T201000", ics)
        self.assertIn("DTEND;TZID=Asia/Shanghai:20261207T214500", ics)
        self.assertIn("DTSTART;TZID=Asia/Shanghai:20261208T210000", ics)
        self.assertIn("DTEND;TZID=Asia/Shanghai:20261208T214500", ics)
        self.assertIn("第 14 节按 45 分钟推算下课", ics)

    def test_semester_5_never_schedules_graduation_practice_as_classroom_course(self):
        from server import simulate_transcript_for
        for cur in STORE.curricula:
            for tr in (self.transcript, simulate_transcript_for(cur, self.transcript)):
                for mode in ("gap", "curriculum", "early"):
                    plan = build_plan(cur, tr, mode, 5, 24)
                    bad = [c["name"] for c in plan["courses"]
                           if any(k in c["name"] for k in ("毕业实习", "毕业论文", "毕业设计"))]
                    self.assertFalse(bad, (cur["id"], mode, bad))
        # Semester 6 puts 毕业实习 into practice_items instead of fake weekday slots
        p6 = build_plan(self.cur, self.transcript, "gap", 6, 24)
        self.assertFalse(any("毕业实习" in c["name"] for c in p6["courses"]))
        self.assertTrue(any("毕业实习" in p["name"] for p in p6.get("practice_items", [])))

    def test_ics_sunday_offset_and_method_publish_preserved(self):
        lines = "\n".join([
            "智能信息系统\t01班\t周日\t2-3\t1\t信管院210",
        ])
        plan = build_plan(self.cur, self.transcript, "gap", 6, 24, teaching_rows=lines)
        ics = plan_to_ics(plan, date(2026, 12, 7))
        self.assertIn("METHOD:PUBLISH", ics)
        self.assertEqual(ics.count("X-WR-CALNAME:"), 1)
        # Monday 2026-12-07 + 6 days = Sunday 2026-12-13 (not 2026-12-06!)
        self.assertIn("DTSTART;TZID=Asia/Shanghai:20261213T085000", ics)
        self.assertNotIn("DTSTART;TZID=Asia/Shanghai:20261206T", ics)

    def test_whu_xls_parser_parses_all_374_rows_and_integrates_with_planner(self):
        from server import official_timetable_for
        out = official_timetable_for(self.cur)
        self.assertTrue(out["available"])
        self.assertEqual(out["summary"]["total_rows"], 374)
        self.assertIn("sim-core-13", out["sections"])
        ml_meetings = next(iter(out["sections"]["sim-core-13"].values()))
        self.assertEqual(ml_meetings[0]["teacher"], "李旭晖")
        self.assertEqual(len(ml_meetings), 2)
        plan = build_plan(self.cur, self.transcript, "gap", 6, 24,
                          teaching_sections_data=out["sections"],
                          timetable_label=out["source_label"])
        self.assertEqual(plan["schedule_source"], "teaching_sections")
        self.assertTrue(any(s.get("teacher") == "李旭晖" and "1区枫-210" in s.get("room", "")
                            for s in plan["sessions"]))
        # Replacement also preserves teaching_sections_data directly without teachingRows TSV
        sections_data = {
            **out["sections"],
            "sim-ele-08": {"01 班": [{"day": "周一", "slot": 6, "end_slot": 7, "weeks": [1, 2, 3, 4], "week_label": "1-4", "section": "01 班", "room": "教五101"}]},
            "sim-ele-09": {"01 班": [{"day": "周二", "slot": 5, "end_slot": 6, "weeks": [1, 2, 3, 4], "week_label": "1-4", "section": "01 班", "room": "教五102"}]},
            "sim-ele-10": {"01 班": [{"day": "周四", "slot": 5, "end_slot": 6, "weeks": [1, 2, 3, 4], "week_label": "1-4", "section": "01 班", "room": "信管202", "teacher": "测试教授"}]},
        }
        p2 = build_plan(self.cur, self.transcript, "gap", 6, 24,
                          teaching_sections_data=sections_data,
                          timetable_label=out["source_label"])
        rep = timetable_replacements(self.cur, self.transcript, p2, "sim-ele-08")
        self.assertTrue(rep["options"])
        self.assertIn("teaching_sections_data", rep["options"][0]["plan"])

    def test_ai_backend_replacement_tool_and_multi_intent_query(self):
        plan = self.replacement_fixture("sim-ele-10\t替补 A\t周四\t3–4\t11–15")
        out = AGENT.answer({"id": "2024302111001"}, "数据伦理没抢到，帮我找替补",
                           self.cur["id"], context={"current_plan": plan},
                           transcript=self.transcript, use_online=False)
        self.assertEqual(out["intent"], "replacement")
        self.assertIn("find_replacements", out["tools"])
        self.assertTrue(out["replacement"]["result"]["options"])
        self.assertIn("数据分析与处理", out["answer"])
        self.assertTrue(out["validation"]["ok"], out["validation"])
        wrong_page = AGENT._validate_text("**数据分析与处理（R）** [PDF p.10]", self.cur)
        self.assertTrue(wrong_page["bad_page_course"])

        conflicted = self.replacement_fixture("sim-ele-10\t替补 A\t周四\t3–4\t1–10")
        strict = AGENT.answer({}, "数据伦理没抢到，帮我找替补", self.cur["id"],
                              context={"current_plan": conflicted}, transcript=self.transcript, use_online=False)
        self.assertFalse(strict["replacement"]["result"]["options"])

        multi = AGENT.answer({"id": "2024302111001"},
                             "帮我排第 6 学期课表，顺便查一下信息组织在 PDF 第几页？",
                             self.cur["id"], transcript=self.transcript, use_online=False)
        self.assertEqual(multi["intent"], "plan")
        self.assertIn("build_plan", multi["tools"])
        self.assertIn("get_course_source", multi["tools"])
        self.assertIn("p.6", multi["answer"])

    def test_official_xls_strictly_respects_target_semester_across_all_sim_majors(self):
        from server import official_timetable_for, simulate_transcript_for
        forbidden_sem4 = ("习近平新时代中国特色社会主义思想概论", "线性代数与数理统计", "大数据与文化")
        for cur in STORE.curricula:
            if not cur["id"].startswith("sim-"):
                continue
            out = official_timetable_for(cur)
            self.assertTrue(out["available"], cur["id"])
            empty_tr = {"student_id": "2024302111001", "entries": []}
            sim_tr = simulate_transcript_for(cur, self.transcript)
            for label, tr, mode in (("unbound", empty_tr, "curriculum"), ("simulated", sim_tr, "gap")):
                p6 = build_plan(cur, tr, mode, 6, 24, teaching_sections_data=out["sections"], timetable_label=out["source_label"])
                for c in p6["courses"]:
                    self.assertIn(6, c["semesters"], (cur["id"], label, c["name"], c["semesters"]))
                    self.assertNotIn(c["name"], forbidden_sem4, (cur["id"], label, c["name"]))

        lib_cur = STORE.cur_by_id["sim-lib-2024"]
        lib_out = official_timetable_for(lib_cur)
        empty_tr = {"student_id": "2024302111001", "entries": []}
        p4 = build_plan(lib_cur, empty_tr, "curriculum", 4, 24,
                        teaching_sections_data=lib_out["sections"], timetable_label=lib_out["source_label"])
        p4_names = {c["name"] for c in p4["courses"]}
        for expected in forbidden_sem4:
            self.assertIn(expected, p4_names)

        p6_lib = build_plan(lib_cur, empty_tr, "curriculum", 6, 24,
                            teaching_sections_data=lib_out["sections"], timetable_label=lib_out["source_label"])
        self.assertTrue(p6_lib["sessions"])
        for sess in p6_lib["sessions"]:
            rep = timetable_replacements(lib_cur, empty_tr, p6_lib, sess["course_id"])
            for opt in rep["options"]:
                self.assertIn(6, opt["course"]["semesters"], (sess["name"], opt["course"]["name"], opt["course"]["semesters"]))
                self.assertNotIn(opt["course"]["name"], forbidden_sem4)

    def test_replacement_intent_beats_previous_plan_and_whitelist_and_sim_ai(self):
        from server import simulate_transcript_for
        import io
        import zipfile
        from whu_xls import read_xlsx_rows

        plan = self.replacement_fixture("sim-ele-10\t替补 A\t周四\t3–4\t11–15")
        out = AGENT.answer(
            {"id": "2024302111001"},
            "把《数据伦理》换成别的课",
            self.cur["id"],
            context={"previous_plan": plan, "current_plan": plan, "history": [{"role": "assistant", "intent": "plan"}]},
            transcript=self.transcript,
            use_online=False,
        )
        self.assertEqual(out["intent"], "replacement")
        self.assertIn("find_replacements", out["tools"])

        v = AGENT._validate_text("我是「珈小狐」，建议查阅《武汉大学本科生学籍管理规定》。", self.cur)
        self.assertTrue(v["ok"], v)

        cs_cur = STORE.cur_by_id["cs-cs-2024"]
        sim_tr = simulate_transcript_for(cs_cur, self.transcript)
        cs_out = AGENT.answer({"id": "2024302111001"}, "我还差哪些学分？", cs_cur["id"], transcript=sim_tr, use_online=False)
        self.assertNotIn("没有绑定", cs_out["answer"])
        self.assertIn("学分", cs_out["answer"])

        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
            zf.writestr("xl/worksheets/sheet1.xml", "<worksheet><sheetData/></worksheet>")
        orig_read = __import__("whu_xls")._read_zip_member
        with zipfile.ZipFile(io.BytesIO(buf.getvalue())) as zf:
            self.assertRaises(ValueError, orig_read, zf, "xl/worksheets/sheet1.xml", 4)
        self.assertTrue(callable(read_xlsx_rows))
