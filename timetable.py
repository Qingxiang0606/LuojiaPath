"""Teaching sections and week-aware scheduling for the student planner."""
import re
from collections import defaultdict


DAYS = ["周一", "周二", "周三", "周四", "周五", "周六", "周日"]


def parse_range(value, limit):
    raw = (value or "").strip()
    parity = None
    m_parity = re.match(r"^(.*?)\s*[（(]?(单|双)[周）)]?$", raw)
    if m_parity and m_parity.group(1).strip():
        raw = m_parity.group(1).strip()
        parity = m_parity.group(2)
    numbers = set()
    for part in re.split(r"[,，、]", raw):
        match = re.fullmatch(r"\s*(\d+)(?:\s*[-–—至]\s*(\d+))?\s*", part)
        if not match:
            raise ValueError("请用数字或区间，例如 2–5 或 6–17（可加单/双周）")
        first = int(match[1])
        last = int(match[2] or match[1])
        if not 1 <= first <= last <= limit:
            raise ValueError(f"范围必须在 1–{limit} 内")
        for num in range(first, last + 1):
            if parity == "单" and num % 2 == 0:
                continue
            if parity == "双" and num % 2 == 1:
                continue
            numbers.add(num)
    if not numbers:
        raise ValueError("单双周范围内没有有效周次")
    return sorted(numbers)


def teaching_sections(text, courses, times):
    """Read one tab-separated (or multi-space-separated) meeting per line."""
    if not isinstance(text, str) or len(text) > 24000:
        raise ValueError("教学班文本最多 24000 字符")
    by_name = defaultdict(list)
    for course in courses:
        by_name[course["name"]].append(course["id"])
    ids = {c["id"] for c in courses}
    sections = defaultdict(dict)
    for row, line in enumerate(text.splitlines(), 1):
        if not line.strip():
            continue
        try:
            fields = [part.strip() for part in (line.split("\t") if "\t" in line else re.split(r"\s{2,}", line.strip()))]
            if fields[:2] == ["课程", "教学班"]:
                continue
            if len(fields) not in (5, 6):
                raise ValueError("每行需有课程、教学班、星期、节次、周次，可再填教室")
            name, section, day, periods, weeks = fields[:5]
            if name not in ids and len(by_name[name]) != 1:
                raise ValueError("课程名无法唯一识别，请填当前培养方案中的课程名或编号")
            cid = name if name in ids else by_name[name][0]
            if day not in DAYS or not section:
                raise ValueError("请填写教学班和周一至周日中的一天")
            slots = parse_range(periods, len(times))
            if slots != list(range(slots[0], slots[-1] + 1)):
                raise ValueError("一行只能填写一段连续节次")
            start, end = times[slots[0]-1].partition("–")[0], times[slots[-1]-1].partition("–")[2]
            meeting = {"day": day, "slot": slots[0]-1, "end_slot": slots[-1]-1,
                       "weeks": parse_range(weeks, 30), "week_label": weeks, "section": section,
                       "room": fields[5] if len(fields) == 6 else "",
                       "time": f"{start}–{end}" if end else start}
            meetings = sections[cid].setdefault(section, [])
            if meeting not in meetings:
                meetings.append(meeting)
        except ValueError as error:
            raise ValueError(f"第 {row} 行：{error}") from error
    if not sections:
        raise ValueError("请至少填一行教学班")
    return sections


def meeting_cells(meeting):
    return {(meeting["day"], week, slot) for week in meeting.get("weeks", [1])
            for slot in range(meeting["slot"], meeting["end_slot"] + 1)}


def section_choices(sections, busy, blocked, preferred):
    """Return conflict-free options, with any time-preference violations attached."""
    choices = []
    for meetings in sections.values():
        occupied = set()
        for meeting in meetings:
            cells = meeting_cells(meeting)
            if not occupied.isdisjoint(cells) or not busy.isdisjoint(cells):
                break
            occupied.update(cells)
        else:
            violations = [m for m in meetings if any(blocked(m["day"], s)
                          for s in range(m["slot"], m["end_slot"] + 1))]
            score = sum((day, slot) in preferred for day, _, slot in occupied)
            choices.append((meetings, occupied, violations, score))
    return sorted(choices, key=lambda choice: (bool(choice[2]), -choice[3]))


def best_section_assignment(courses, options, locked_ids, exception_ids):
    """Search alternative combinations while favoring pinned and required courses."""
    viable = {
        course["id"]: [choice for choice in options[course["id"]]
                       if not choice[2] or course["id"] in exception_ids]
        for course in courses
    }
    ordered = sorted(courses, key=lambda course: (
        course["id"] not in locked_ids, not course["required"], len(viable[course["id"]]),
    ))
    # Retain alternative partial schedules at each step so a later conflict can change an earlier choice.
    states = [(set(), {}, (0, 0, 0, 0, 0))]
    for course in ordered:
        cid = course["id"]
        expanded = states[:]
        for occupied, selected, score in states:
            for choice in viable[cid]:
                _, cells, violations, preference = choice
                if occupied.isdisjoint(cells):
                    addition = (int(cid in locked_ids), int(course["required"]), 1,
                                -len(violations), preference)
                    expanded.append((occupied | cells, {**selected, cid: choice},
                                     tuple(a + b for a, b in zip(score, addition))))
        states = sorted(expanded, key=lambda item: item[2], reverse=True)[:96]
    return states[0][1]
