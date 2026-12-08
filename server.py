# -*- coding: utf-8 -*-
"""珞珈学业智能体 · 真实培养方案 + AI Agent 服务端（Python 标准库，零第三方依赖）。

启动：python3 server.py --port 8787
演示账号：学生 2024302111001 / demo123；管理员 admin / admin123
"""
import argparse
import base64
import gzip
import hashlib
import hmac
import json
import os
import re
import secrets
import sys
import tempfile
import threading
import time
import unicodedata
from collections import defaultdict
from datetime import date, datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlparse
from timetable import DAYS, best_section_assignment, meeting_cells, section_choices, teaching_sections
from whu_xls import parse_whu_timetable_file

from ai_agent import (
    AcademicAgent,
    AI_CONFIG_FILE,
    category_group,
    load_runtime_ai_config,
    model_config,
    model_status,
    save_runtime_ai_config,
    test_model_connection,
)

ROOT = Path(__file__).resolve().parent
STATIC = ROOT / "static"
DATA = ROOT / "data" / "real"
RESEARCH = ROOT / "sources"
if not RESEARCH.is_dir():
    RESEARCH = ROOT.parent.parent / "research" / "raw"
PUBLIC_DEMO = os.environ.get("PUBLIC_DEMO") == "1"
STATE_FILE = DATA / "admin_state.json"
SESSIONS_FILE = DATA / "sessions.json"
PDF_WHITELIST = {"sim_2024_plan.pdf", "cs_2024_plan.pdf", "ems_2024_plan.pdf", "journal_2025_plan.pdf"}

LOCK = threading.RLock()
SESSION_TTL = 8 * 3600
_STATIC_LOCK = threading.Lock()
_STATIC_CACHE = {}
_GZIP_CTYPES = ("text/", "application/javascript", "application/json", "image/svg+xml")


def _load_static_asset(fp: Path, ext: str):
    """Read, ETag-tag, and gzip-precompress static files in memory for fast serving."""
    st = fp.stat()
    key = (str(fp), st.st_mtime_ns, st.st_size)
    with _STATIC_LOCK:
        cached = _STATIC_CACHE.get(key)
        if cached is not None:
            return cached
    raw = fp.read_bytes()
    etag = f'W/"{st.st_mtime_ns:x}-{st.st_size:x}"'
    gz = gzip.compress(raw, compresslevel=6) if ext in (".js", ".css", ".html", ".svg", ".json") and len(raw) >= 512 else None
    entry = (raw, gz, etag)
    with _STATIC_LOCK:
        if len(_STATIC_CACHE) > 64:
            _STATIC_CACHE.clear()
        _STATIC_CACHE[key] = entry
    return entry


def _load_sessions():
    now = time.time()
    raw = load_json(SESSIONS_FILE, {}) if SESSIONS_FILE.exists() else {}
    if not isinstance(raw, dict):
        return {}
    return {k: v for k, v in raw.items() if isinstance(v, dict) and float(v.get("exp", 0)) >= now}


def _save_sessions():
    with LOCK:
        now = time.time()
        clean = {k: v for k, v in SESSIONS.items() if float(v.get("exp", 0)) >= now}
        SESSIONS.clear()
        SESSIONS.update(clean)
        atomic_write(SESSIONS_FILE, SESSIONS)


SESSIONS = {}
LOGIN_WINDOW = 600
LOGIN_MAX_IP = 30
LOGIN_MAX_USER = 12
LOGIN_ATTEMPTS = defaultdict(list)
MODE_LABELS = {
    "curriculum": "方案优先",
    "gap": "缺口优先",
    "load": "负荷均衡",
    "early": "先修优先",
}
MODE_BUDGET = {"curriculum": 26, "gap": 22, "load": 18, "early": 24}
DAY_NAMES = DAYS
# 武大教务课表节次对照，参见 https://github.com/Ostrichbeta/WHU-class-schedule-export-ics
SLOT_TIMES = [
    "08:00–08:45", "08:50–09:35", "09:50–10:35", "10:40–11:25", "11:30–12:15",
    "14:05–14:50", "14:55–15:40", "15:45–16:30", "16:40–17:25", "17:30–18:15",
    "18:30–19:15", "19:20–20:05", "20:10–20:55", "21:00",
]
PERIOD_GROUPS = ((0, 5), (5, 10), (10, 13))


def load_json(path, default):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return default


def atomic_write(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=str(path.parent), suffix=".tmp")
    with open(fd, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=2)
    Path(tmp).replace(path)


def password_hash(password, salt=None):
    salt = salt or secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), bytes.fromhex(salt), 210_000)
    return {"salt": salt, "hash": digest.hex()}


def password_ok(user, password):
    stored = user.get("password_hash") or {}
    if stored.get("salt") and stored.get("hash"):
        test = password_hash(password, stored["salt"])["hash"]
        return hmac.compare_digest(test, stored["hash"])
    # 兼容旧版明文演示数据；首次成功登录后由 Store 迁移为哈希
    return bool(user.get("password")) and hmac.compare_digest(str(user["password"]), password)


def migrate_users(users):
    changed = False
    for pool in ("students", "admins"):
        for user in users.get(pool, []):
            if not user.get("password_hash") and user.get("password"):
                user["password_hash"] = password_hash(user["password"])
                user.pop("password", None)
                changed = True
    return changed


def rate_limit_ok(key, limit, window=LOGIN_WINDOW):
    """记录一次尝试（保留旧接口，供失败计数使用）。"""
    now = time.time()
    with LOCK:
        bucket = LOGIN_ATTEMPTS[key]
        bucket[:] = [t for t in bucket if now - t < window]
        if len(bucket) >= limit:
            return False
        bucket.append(now)
        return True


def rate_limit_check(key, limit, window=LOGIN_WINDOW):
    """只检查是否超限，不计数。成功登录不应把演示账号锁死。"""
    now = time.time()
    with LOCK:
        bucket = LOGIN_ATTEMPTS[key]
        bucket[:] = [t for t in bucket if now - t < window]
        return len(bucket) < limit


def rate_limit_hit(key, window=LOGIN_WINDOW):
    now = time.time()
    with LOCK:
        LOGIN_ATTEMPTS[key].append(now)


def page_snippet(pdf, page, needle="", width=90):
    pages = PAGE_TEXT.get(pdf) or []
    try:
        text = pages[int(page) - 1]
    except Exception:
        return ""
    text = re.sub(r"\s+", " ", text)
    if needle:
        pos = text.find(needle)
        if pos < 0:
            candidate = unicodedata.normalize("NFKC", text)
            if len(candidate) == len(text):
                pos = candidate.find(unicodedata.normalize("NFKC", needle))
        if pos >= 0:
            # 从课程名本身开始截取，避免把上一门课的数字/课名混进引用片段。
            return text[pos:pos + width]
    return text[:width]


def normalized(text):
    return re.sub(r"\s+", "", str(text or ""))


PAGE_TEXT = load_json(DATA / "page_text.json", {})


class Store:
    def __init__(self):
        self.curricula = load_json(DATA / "curricula.json", [])
        self.cur_by_id = {x["id"]: x for x in self.curricula}
        self.transcript = load_json(DATA / "transcript.json", {})
        self.transcripts = load_json(DATA / "transcripts.json", {})
        if not self.transcripts:
            sid = self.transcript.get("student_id") or "2024302111001"
            self.transcripts[sid] = json.loads(json.dumps(self.transcript))
        self.base_reviews = load_json(DATA / "reviews.json", [])
        self.base_audit = load_json(DATA / "audit.json", [])
        self.users = load_json(DATA / "users.json", {"students": [], "admins": []})
        if migrate_users(self.users):
            atomic_write(DATA / "users.json", self.users)
        self.state = load_json(STATE_FILE, {
            "curricula": {}, "course_overrides": {}, "deleted_courses": [],
            "custom_courses": [], "custom_reviews": [], "reviews": {}, "audit": [], "ai_logs": [],
            "ai_eval": None, "ai_enabled": True,
        })
        for key, val in {"curricula": {}, "course_overrides": {}, "deleted_courses": [],
                         "custom_courses": [], "custom_reviews": [], "reviews": {}, "audit": [], "ai_logs": [],
                         "ai_eval": None, "ai_enabled": True}.items():
            self.state.setdefault(key, val)

    def save(self):
        with LOCK:
            atomic_write(STATE_FILE, self.state)

    def transcript_for(self, user):
        with LOCK:
            sid = (user or {}).get("id") or self.transcript.get("student_id")
            tr = self.transcripts.get(sid)
            if not tr:
                tr = json.loads(json.dumps(self.transcript))
                tr["student_id"] = sid
                tr["student_name"] = (user or {}).get("name") or tr.get("student_name")
                tr["curriculum_id"] = (user or {}).get("curriculum_id") or tr.get("curriculum_id")
                self.transcripts[sid] = tr
            return tr

    def save_transcript(self, user, transcript):
        with LOCK:
            sid = (user or {}).get("id") or transcript.get("student_id")
            transcript["student_id"] = sid
            self.transcripts[sid] = transcript
            atomic_write(DATA / "transcripts.json", self.transcripts)
            return transcript

    def audit(self, actor, action, target, detail):
        item = {
            "id": "au-" + secrets.token_hex(4),
            "time": datetime.now().strftime("%Y-%m-%d %H:%M"),
            "actor": actor, "action": action, "target": target, "detail": detail,
        }
        self.state["audit"].insert(0, item)
        self.state["audit"] = self.state["audit"][:200]
        self.save()
        return item

    def curriculum_status(self, cur):
        ov = self.state["curricula"].get(cur["id"], {})
        return {
            "status": ov.get("status", cur["status"]),
            "status_label": ov.get("status_label", cur["status_label"]),
        }

    def catalog(self):
        out = []
        deleted = set(self.state["deleted_courses"])
        for cur in self.curricula:
            status = self.curriculum_status(cur)
            for course in cur["courses"]:
                key = f"{cur['id']}::{course['id']}"
                if key in deleted:
                    continue
                item = dict(course)
                item.update({
                    "key": key, "curriculum_id": cur["id"], "college": cur["college"],
                    "major": cur["major"], "year": cur["year"],
                    "category_name": next(c["name"] for c in cur["categories"] if c["id"] == course["category_id"]),
                    "plan_status": status["status"], "plan_status_label": status["status_label"],
                    "custom": False,
                })
                item.update(self.state["course_overrides"].get(key, {}))
                out.append(item)
        for item in self.state["custom_courses"]:
            cur = self.cur_by_id.get(item.get("curriculum_id"))
            if not cur:
                continue
            cat = next((c for c in cur["categories"] if c["id"] == item.get("category_id")), None)
            row = {
                "id": item["id"], "key": f"{cur['id']}::{item['id']}", "curriculum_id": cur["id"],
                "college": cur["college"], "major": cur["major"], "year": cur["year"],
                "name": item["name"], "category_id": item["category_id"],
                "category_name": cat["name"] if cat else item["category_id"],
                "credits": item.get("credits", 2), "hours": item.get("hours", 32),
                "semesters": item.get("semesters", [1]), "required": item.get("required", False),
                "note": item.get("note", "管理员新增课程"), "bucket": False, "choice": "",
                "source_page": None, "custom": True, "plan_status": "verified", "plan_status_label": "已核对",
            }
            out.append(row)
        return out

    def reviews(self):
        out = []
        for rv in list(self.state.get("custom_reviews", [])) + list(self.base_reviews):
            item = dict(rv)
            item["status"] = self.state["reviews"].get(rv["id"], rv.get("status", "approved"))
            out.append(item)
        return out

    def audit_log(self):
        return self.state["audit"] + self.base_audit


STORE = Store()
SESSIONS.update(_load_sessions())


def category_credit_map(cur, entries):
    """按官方类别统计已获、在修学分。"""
    by_id = {c["id"]: c for c in cur["courses"]}
    by_name = {c["name"]: c for c in cur["courses"]}
    earned, doing, records = {}, {}, []
    for e in entries:
        course = by_id.get(e.get("course_id")) if e.get("course_id") else by_name.get(e.get("name"))
        cat = e.get("category_id") or (course or {}).get("category_id")
        if not cat:
            continue
        credits = e.get("credits")
        if credits is None:
            credits = (course or {}).get("credits", 0)
        target = earned if e.get("status") == "passed" else doing
        target[cat] = round(target.get(cat, 0) + float(credits), 2)
        rec = dict(e)
        rec.update({"category_id": cat, "credits": credits, "course": course})
        records.append(rec)
    return earned, doing, records


def course_check_source(cur, page, needle=""):
    pdf = cur["source"]["pdf"]
    pages = PAGE_TEXT.get(pdf, [])
    excerpt = ""
    if isinstance(page, int) and 0 < page <= len(pages):
        line = re.sub(r"\s+", " ", pages[page - 1])
        if needle and needle in line:
            excerpt = page_snippet(pdf, page, needle)
    return {"pdf": pdf, "page": page, "title": cur["source"]["title"], "excerpt": excerpt}


def compare_course_credits(cur, transcript, category_id, queries):
    """Preview each course independently using the student's own curriculum."""
    categories = {c["id"]: c for c in cur["categories"]}
    target = categories.get(category_id)
    if not target:
        raise ValueError("请选择本培养方案中的学分类别")
    records = {c["id"]: c for c in cur["courses"]}
    courses = {cid: c for cid, c in records.items() if not c["bucket"]}
    names = defaultdict(list)
    for course in courses.values():
        names[normalized(course["name"])].append(course)

    statuses, counted, ignored, adjusted = {}, {}, 0, 0
    for entry in transcript.get("entries", []):
        course = records.get(entry.get("course_id"))
        if not course and not entry.get("course_id"):
            matches = names.get(normalized(entry.get("name")), [])
            course = matches[0] if len(matches) == 1 else None
        status = entry.get("status")
        if not course or status not in ("passed", "in_progress"):
            ignored += 1
            continue
        cid = course["id"]
        if (cid in statuses
                or entry.get("category_id") not in (None, course["category_id"])
                or entry.get("credits") not in (None, course["credits"])):
            adjusted += 1
        if statuses.get(cid) != "passed":
            statuses[cid] = status
    for cid, status in statuses.items():
        course = records[cid]
        key = (course["category_id"], status)
        counted[key] = counted.get(key, 0) + course["credits"]

    def balance(cat):
        earned = round(counted.get((cat["id"], "passed"), 0), 2)
        active = round(counted.get((cat["id"], "in_progress"), 0), 2)
        return {"earned": earned, "in_progress": active,
                "earned_gap": max(0, round(cat["required"] - earned, 2)),
                "baseline_gap": max(0, round(cat["required"] - earned - active, 2))}

    baseline = balance(target)
    results = []
    for query in queries:
        key = normalized(query)
        matches = [courses[key]] if key in courses else names.get(key, [])
        result = {"query": query, "status": "confirm", "source": None}
        if len(matches) == 1:
            course = matches[0]
            cat = categories[course["category_id"]]
            source = course_check_source(cur, course.get("source_page"), course["name"])
            result.update(name=course["name"], course_id=course["id"], credits=course["credits"],
                          category=cat["name"], source=source)
            if target.get("status") == "verified" and cat.get("status") == "verified" and source["excerpt"]:
                status = statuses.get(course["id"])
                delta = course["credits"] if not status else 0
                actual_gap = balance(cat)["baseline_gap"]
                target_delta = delta if cat["id"] == category_id else 0
                result.update(status="known", record_status=status,
                              target_after=max(0, round(baseline["baseline_gap"] - target_delta, 2)),
                              actual_before=actual_gap,
                              actual_after=max(0, round(actual_gap - delta, 2)),
                              matches_target=cat["id"] == category_id)
            else:
                result["reason"] = "培养方案或课程出处尚待核实，暂不计入试算。"
        elif matches:
            result["reason"] = "本方案有同名记录，请用具体课程编号核对。"
            result["options"] = [{"id": c["id"], "name": categories[c["category_id"]]["name"]} for c in matches]
        else:
            result["reason"] = "本培养方案未列出这门课的明确归类。即使其他专业开设，也需确认你能计入的类别和学分。"
        if result["status"] == "confirm":
            result["question"] = (
                f"我是{cur['year']}级{cur['major']}学生。请问《{query}》能否计入"
                f"我的{target['name']}？需要提供哪个课程编号或认定材料，按多少学分计入？"
            )
        results.append(result)
    bucket = next((c for c in cur["courses"] if c["bucket"] and c["category_id"] == category_id), {})
    rule = bucket.get("note", "")
    needle = target["name"]
    if "须选其他学院的专业教育必修或选修课程" in rule:
        needle = "须选其他学院的专业教育必修或选修课程"
    return {"category": target, "baseline": baseline, "results": results,
            "ignored": ignored, "adjusted": adjusted,
            "rule_excerpt": rule,
            "category_source": course_check_source(cur, bucket.get("source_page"), needle)}


def is_practice_course(course):
    if not isinstance(course, dict):
        return False
    if course.get("schedule_type") == "practice":
        return True
    return bool(re.search(r"(毕业实习|毕业论文|毕业设计|专业实习)", str(course.get("name") or "")))


def simulate_transcript_for(cur, base_transcript):
    """Synthesize a deterministic junior-year preview transcript in memory for cross-major exploration."""
    cat_req = {c["id"]: c["required"] for c in cur.get("categories") or []}
    cat_used = {}
    entries = []
    seen_names = set()
    for course in cur.get("courses") or []:
        if course.get("bucket") or is_practice_course(course):
            continue
        sems = [s for s in (course.get("semesters") or []) if 1 <= s <= 8]
        primary = min(sems) if sems else 1
        if primary > 5:
            continue
        cid = course["category_id"]
        cr = float(course.get("credits") or 0)
        if cat_used.get(cid, 0) + cr > cat_req.get(cid, 999) + 1e-6:
            continue
        if course["name"] in seen_names:
            continue
        seen_names.add(course["name"])
        cat_used[cid] = cat_used.get(cid, 0) + cr
        is_doing = primary == 5
        entries.append({
            "id": f"sim-preview-{course['id']}",
            "course_id": course["id"],
            "name": course["name"],
            "category_id": cid,
            "credits": cr,
            "semester": primary,
            "grade": None if is_doing else 86,
            "status": "in_progress" if is_doing else "passed",
        })
    return {
        **base_transcript,
        "curriculum_id": cur["id"],
        "current_semester": 5,
        "entries": entries,
    }


def student_curriculum(cur, transcript, simulated=False):
    entries = transcript.get("entries", [])
    bound = transcript.get("curriculum_id") == cur["id"]
    if bound:
        earned, doing, records = category_credit_map(cur, entries)
    else:
        earned, doing, records = {}, {}, []
    passed_ids = {e.get("course_id") for e in entries if e.get("status") == "passed" and e.get("course_id")}
    doing_ids = {e.get("course_id") for e in entries if e.get("status") == "in_progress" and e.get("course_id")}
    passed_names = {e.get("name") for e in entries if e.get("status") == "passed" and e.get("name")}
    entry_sem_by_id = {}
    for e in entries:
        cid_e = e.get("course_id")
        s_e = e.get("semester")
        if cid_e and e.get("status") in ("passed", "in_progress") and isinstance(s_e, int) and 1 <= s_e <= 8:
            entry_sem_by_id[cid_e] = s_e
    cats = []
    for c in cur["categories"]:
        e = earned.get(c["id"], 0)
        d = doing.get(c["id"], 0)
        rem = max(0, round(c["required"] - e - d, 2))
        if e >= c["required"]:
            st = "done"
        elif e + d >= c["required"]:
            st = "in_progress"
        else:
            st = "gap"
        cats.append({**c, "group": category_group(c["name"]), "earned": e, "in_progress": d,
                     "remaining": rem, "state": st,
                     "course_count": len([x for x in cur["courses"] if x["category_id"] == c["id"] and not x["bucket"]])})
    total_earned = round(sum(earned.values()), 2)
    total_doing = round(sum(doing.values()), 2)
    total_req = cur["total_credits"]
    status = STORE.curriculum_status(cur)
    courses = []
    for course in cur["courses"]:
        if course["id"] in passed_ids or course["name"] in passed_names:
            cs = "passed"
        elif course["id"] in doing_ids:
            cs = "in_progress"
        else:
            cs = "todo"
        courses.append({**course, "status": cs,
                        "category_name": next(c["name"] for c in cur["categories"] if c["id"] == course["category_id"])})
    # Assign each non-bucket course to ONE primary semester so multi-semester courses do not inflate roadmap loads
    primary_sem_by_course = {}
    for course in courses:
        if course.get("bucket"):
            continue
        sems = [s for s in (course.get("semesters") or []) if 1 <= s <= 8]
        p_sem = entry_sem_by_id.get(course["id"]) if bound else None
        if not p_sem:
            p_sem = min(sems) if sems else None
        if p_sem:
            primary_sem_by_course[course["id"]] = p_sem
    roadmap = []
    for sem in range(1, 9):
        sem_courses = [c for c in courses if primary_sem_by_course.get(c["id"]) == sem]
        passed_cr = round(sum(c["credits"] for c in sem_courses if c["status"] == "passed"), 2)
        doing_cr = round(sum(c["credits"] for c in sem_courses if c["status"] == "in_progress"), 2)
        todo_cr = round(sum(c["credits"] for c in sem_courses if c["status"] == "todo"), 2)
        roadmap.append({
            "semester": sem,
            "passed_credits": passed_cr,
            "in_progress_credits": doing_cr,
            "todo_credits": todo_cr,
            "total_credits": round(passed_cr + doing_cr + todo_cr, 2),
            "courses": [{"id": c["id"], "name": c["name"], "credits": c["credits"],
                         "required": bool(c.get("required")), "status": c["status"],
                         "category_name": c["category_name"], "source_page": c.get("source_page")}
                        for c in sem_courses],
        })
    return {
        "id": cur["id"], "college": cur["college"], "major": cur["major"], "year": cur["year"],
        "degree": cur["degree"], "total_credits": total_req, "source": cur["source"],
        "status": status["status"], "status_label": status["status_label"], "notes": cur["notes"],
        "bound": bound,
        "simulated": bool(simulated),
        "bind_notice": "" if bound else (
            f"当前查看的是{cur['college']}{cur['major']}方案；你的成绩单绑定在"
            f"{STORE.cur_by_id.get(transcript.get('curriculum_id'), {}).get('major', '其他方案')}，"
            "这里只展示方案结构，不计算个人已获/在修/缺口。"
        ),
        "categories": cats, "courses": courses, "roadmap": roadmap,
        "totals": {"required": total_req, "earned": total_earned, "in_progress": total_doing,
                   "remaining": max(0, round(total_req - total_earned - total_doing, 2)),
                   "completed_ratio": round(min(1, total_earned / total_req), 4) if total_req else 0},
        "transcript": {"student_id": transcript.get("student_id"), "student_name": transcript.get("student_name"),
                       "current_semester": transcript.get("current_semester"),
                       "bound": bound,
                       "records": [{"id": r.get("id"), "course_id": r.get("course_id"),
                                    "name": r["course"]["name"] if r.get("course") else r.get("name"),
                                    "credits": r["credits"], "category_id": r["category_id"],
                                    "semester": r.get("semester"), "grade": r.get("grade"),
                                    "status": r.get("status")} for r in records] if bound else []},
    }


def available_for_plan(cur, transcript, target, include_makeup=False):
    """目标学期只取“官方建议学期包含该学期”的未修课。

    默认绝不拿其他学期的课填充；只有调用方显式 include_makeup=True 时，
    才在目标学期没有计划课程的情况下退回更早学期的补修课，并标记 makeup_only。
    """
    entries = transcript.get("entries", [])
    passed = {e.get("course_id") for e in entries if e.get("status") == "passed" and e.get("course_id")}
    doing = {e.get("course_id") for e in entries if e.get("status") == "in_progress" and e.get("course_id")}
    base = [c for c in cur["courses"]
            if c["id"] not in passed and c["id"] not in doing and not c.get("bucket")]
    in_target = [c for c in base if target in c["semesters"]]
    if in_target or not include_makeup:
        return in_target
    return [c for c in base if max(c["semesters"]) < target]


OFFICIAL_TIMETABLE_FILE = DATA / "whu_sim_2026_2027_2.xls"


def sanitize_teaching_sections(raw, valid_course_ids, slot_times):
    """校验并规范化前端或官方课表解析器传入的结构化教学班字典。"""
    if not isinstance(raw, dict) or not raw:
        raise ValueError("结构化教学班数据不能为空")
    clean = {}
    for cid, sec_map in raw.items():
        if not isinstance(cid, str) or cid not in valid_course_ids or not isinstance(sec_map, dict):
            continue
        clean_secs = {}
        for sec_label, meetings in sec_map.items():
            if not isinstance(sec_label, str) or not sec_label.strip() or not isinstance(meetings, list):
                continue
            clean_meetings = []
            for m in meetings:
                if (not isinstance(m, dict) or m.get("day") not in DAYS
                        or type(m.get("slot")) is not int or type(m.get("end_slot")) is not int
                        or not 0 <= m["slot"] <= m["end_slot"] < len(slot_times)):
                    continue
                weeks = m.get("weeks")
                if (not isinstance(weeks, list) or not weeks or len(weeks) > 30
                        or any(type(w) is not int or not 1 <= w <= 30 for w in weeks)):
                    continue
                start = slot_times[m["slot"]].partition("–")[0]
                end = slot_times[m["end_slot"]].partition("–")[2]
                clean_meetings.append({
                    "day": m["day"],
                    "slot": m["slot"],
                    "end_slot": m["end_slot"],
                    "weeks": sorted(set(weeks)),
                    "week_label": str(m.get("week_label") or f"{min(weeks)}–{max(weeks)}")[:40],
                    "section": str(m.get("section") or sec_label)[:60],
                    "room": str(m.get("room") or "")[:120],
                    "time": f"{start}–{end}" if end else start,
                    "teacher": str(m.get("teacher") or "")[:40],
                    "teacher_title": str(m.get("teacher_title") or "")[:24],
                    "capacity": str(m.get("capacity") or "")[:30],
                    "course_code": str(m.get("course_code") or "")[:30],
                    "teaching_class": str(m.get("teaching_class") or "")[:60],
                    "remark": str(m.get("remark") or "")[:140],
                })
            if clean_meetings:
                clean_secs[sec_label.strip()[:60]] = clean_meetings
        if clean_secs:
            clean[cid] = clean_secs
    if not clean:
        raise ValueError("结构化教学班中未包含有效课程或时段")
    return clean


def official_timetable_for(cur):
    if not cur or not cur.get("id", "").startswith("sim-") or not OFFICIAL_TIMETABLE_FILE.is_file():
        return {"available": False, "message": "暂未内置该学院的教务总表，请点击下方上传本学院 .xls / .xlsx 课表。"}
    parsed = parse_whu_timetable_file(OFFICIAL_TIMETABLE_FILE.read_bytes(), OFFICIAL_TIMETABLE_FILE.name, cur, SLOT_TIMES)
    return {
        "available": True,
        "source_label": "信息管理学院 2026-2027 学年第 2 学期官方课表",
        **parsed,
    }


def build_plan(cur, transcript, mode, target, budget_override=None,
               excluded_slots=None, allow_exception_course_ids=None, excluded_days=None,
               include_makeup=False, locked_course_ids=None, excluded_course_ids=None,
               added_course_ids=None, teaching_rows="", day_slots=None, preferred_slots=None,
               teaching_sections_data=None, timetable_label=""):
    """按官方类别缺口生成方案。

    关键约束：每个类别最多补到“要求 - 已获 - 在修”，不再用选修课把预算堆满；
    通识/跨学院等只有 bucket 行的类别，预留为“待选模块”，不伪造具体课程。
    excluded_slots 是硬约束：排课时不会把课程放回这些节次；必修课无替代时进入
    exceptions，等待学生逐门确认是否例外，绝不静默排入被排除时段。
    """
    budget = int(budget_override) if budget_override else MODE_BUDGET.get(mode, 21)
    budget = max(6, min(30, budget))
    def slot_list(value):
        if value is None:
            return []
        if isinstance(value, (int, str)):
            value = [value]
        return list(value) if isinstance(value, (list, tuple, set)) else []

    excluded_course_set = {str(x) for x in slot_list(excluded_course_ids)}
    source_courses = [c for c in cur["courses"] if not c.get("bucket")]
    valid_ids = {c["id"] for c in source_courses}
    if teaching_sections_data:
        sections = sanitize_teaching_sections(teaching_sections_data, valid_ids, SLOT_TIMES)
    elif teaching_rows:
        sections = teaching_sections(teaching_rows, source_courses, SLOT_TIMES)
    else:
        sections = None
    day_slots = day_slots if isinstance(day_slots, dict) else {}
    day_slots = {day: sorted({s for s in slots if type(s) is int and 0 <= s < len(SLOT_TIMES)})
                 for day, slots in day_slots.items() if day in DAYS and isinstance(slots, list)}
    preferred_slots = {s for s in slot_list(preferred_slots) if type(s) is int and 0 <= s < len(SLOT_TIMES)}
    added_course_set = {str(x) for x in slot_list(added_course_ids)} - excluded_course_set
    locked_course_set = {str(x) for x in slot_list(locked_course_ids)} - excluded_course_set
    # Older callers omitted the lock list when asking to add a course.
    # An explicit list, including [], controls locks independently of additions.
    if locked_course_ids is None:
        locked_course_set.update(added_course_set)
    explicit_candidates = locked_course_set | added_course_set

    raw_candidates = [c for c in available_for_plan(cur, transcript, target, include_makeup=include_makeup)
                      if c["id"] not in excluded_course_set]
    practice_candidates = [c for c in raw_candidates
                           if is_practice_course(c) and (sections is None or c["id"] not in sections)]
    practice_ids = {c["id"] for c in practice_candidates}
    candidates = [c for c in raw_candidates if c["id"] not in practice_ids]
    missing_sections = []
    if sections is not None:
        missing_sections = [c["name"] for c in candidates if c["required"] and c["id"] not in sections]
        candidates = [c for c in candidates if c["id"] in sections]
    cats = cur["categories"]
    cat_order = {c["id"]: i for i, c in enumerate(cats)}
    cat_by_id = {c["id"]: c for c in cats}
    earned_map, doing_map, _ = category_credit_map(cur, transcript.get("entries", []))
    remaining = {c["id"]: max(0, round(c["required"] - earned_map.get(c["id"], 0) - doing_map.get(c["id"], 0), 2))
                 for c in cats}
    bucket_cats = {c["category_id"] for c in cur["courses"] if c.get("bucket")}

    excluded = set()
    for raw in slot_list(excluded_slots):
        try:
            slot = int(raw)
        except (TypeError, ValueError):
            continue
        if 0 <= slot < len(SLOT_TIMES):
            excluded.add(slot)

    day_aliases = {}
    for i, name in enumerate(DAY_NAMES):
        day_aliases[name] = name
        day_aliases["星期" + name[1:]] = name
        day_aliases[str(i + 1)] = name
        day_aliases["周" + "一二三四五六日"[i]] = name
    excluded_day_set = set()
    for raw in slot_list(excluded_days):
        key = str(raw).strip()
        if key in day_aliases:
            excluded_day_set.add(day_aliases[key])
    allowed_exceptions = {str(x) for x in slot_list(allow_exception_course_ids)}

    def dist(c):
        sems = c["semesters"]
        return 0 if target in sems else min(abs(target - s) for s in sems)

    pool = source_courses
    no_target_courses = bool(pool) and not any(target in c["semesters"] for c in pool)
    makeup_only = no_target_courses and include_makeup
    transcript_bound = transcript.get("curriculum_id") == cur["id"]

    # 手动加入或锁定的未修课可跨出建议学期。
    entries = transcript.get("entries", [])
    taken_ids = {e.get("course_id") for e in entries if e.get("status") in ("passed", "in_progress") and e.get("course_id")}
    cand_ids = {c["id"] for c in candidates}
    if explicit_candidates:
        for c in pool:
            if (c["id"] in explicit_candidates
                    and c["id"] not in excluded_course_set and c["id"] not in taken_ids and c["id"] not in cand_ids
                    and (sections is None or c["id"] in sections)):
                candidates.append(c)
                cand_ids.add(c["id"])

    def course_key(c):
        cid = c["category_id"]
        if mode == "load":
            return (c["hours"] / max(c["credits"], 0.5), dist(c), cat_order[cid])
        if mode == "early":
            return (min(c["semesters"]), dist(c), cat_order[cid])
        if mode == "gap":
            return (-remaining.get(cid, 0), dist(c), cat_order[cid])
        return (cat_order[cid], dist(c))

    practice_items = [{
        "id": c["id"],
        "name": c["name"],
        "credits": c["credits"],
        "category_id": c["category_id"],
        "category_name": cat_by_id[c["category_id"]]["name"],
        "semesters": c["semesters"],
        "required": bool(c.get("required")),
        "source_page": c.get("source_page"),
        "note": c.get("note", ""),
        "practice_notice": "集中实践/第三学期环节，不占常规周课表节次",
    } for c in practice_candidates]

    locked_courses = sorted([c for c in candidates if c["id"] in locked_course_set], key=course_key)
    required = sorted([c for c in candidates if c.get("required") and c["id"] not in locked_course_set], key=course_key)
    electives = sorted([c for c in candidates if not c.get("required") and c["id"] not in locked_course_set], key=course_key)
    picked, pending = [], []
    used = {c["id"]: 0.0 for c in cats}
    total = 0.0

    def add_course(c):
        nonlocal total
        cid = c["category_id"]
        cap = remaining.get(cid, 0) - used.get(cid, 0)
        if c["credits"] > cap + 1e-9:
            return False
        if total + c["credits"] > budget + 1e-9:
            return False
        picked.append(c)
        used[cid] = round(used.get(cid, 0) + c["credits"], 2)
        total = round(total + c["credits"], 2)
        return True

    # 0) 显式锁定的课程优先排入（受缺口上限与预算约束）
    for c in locked_courses:
        add_course(c)
    # 1) 必修/专业核心优先，且受类别缺口上限约束
    for c in required:
        add_course(c)
    # 2) 为只有模块行的类别预留缺口（跨学院、通识选修等）
    for cat in cats:
        cid = cat["id"]
        if cid not in bucket_cats:
            continue
        need = round(remaining.get(cid, 0) - used.get(cid, 0), 2)
        if need <= 0:
            continue
        alloc = round(min(need, max(0, budget - total)), 2)
        if alloc <= 0:
            continue
        bucket = next((c for c in cur["courses"] if c["category_id"] == cid and c.get("bucket")), None)
        options = []
        note = (bucket or {}).get("note") or cat.get("note") or ""
        if "通识" in cat["name"]:
            options = ["中华文化与世界文明模块", "科学精神与生命关怀模块", "数字思维与数字素养模块",
                       "社会科学与现代社会模块", "艺术体验与审美鉴赏模块"]
        pending.append({
            "category_id": cid, "category_name": cat["name"],
            "name": (bucket or {}).get("name") or f"{cat['name']}（待选模块）",
            "credits": alloc, "kind": "module", "status": "needs_selection",
            "source_page": (bucket or {}).get("source_page"),
            "options": options, "note": note,
            "reason": "官方方案只给出模块/类别要求，未列出可唯一确定的课程，需在教务系统选定后确认。",
            "deferred_reason": "跨学院课程依赖其他学院开课与教学班时间，官方方案未列出课程库，系统不伪造。"
            if "跨学院" in cat["name"] else "官方方案只给出模块要求，需在教务系统选定具体课程。",
        })
        used[cid] = round(used.get(cid, 0) + alloc, 2)
        total = round(total + alloc, 2)
    # 3) 剩余预算补充选修，仍受类别缺口上限约束
    for c in electives:
        add_course(c)

    # 演示方案把每门课放进一段连续节次，避免跨午休或撞课。
    sessions = []
    busy = {day: set() for day in DAY_NAMES}
    unplaced = []
    exceptions = []
    exceptions_used = []
    weekdays = [d for d in DAY_NAMES[:5] if d not in excluded_day_set]
    allowed_days = [d for d in DAY_NAMES if d not in excluded_day_set]

    def find_placement(index, c, avoid):
        count = 3 if c["credits"] >= 3 else 2
        base_days = weekdays or [d for d in allowed_days if d == "周六"]
        if not base_days:
            return None
        offset = index % len(base_days)
        ordered_days = base_days[offset:] + base_days[:offset]
        if "周六" in allowed_days and "周六" not in ordered_days:
            ordered_days.append("周六")
        groups = PERIOD_GROUPS if index % 2 == 0 else (PERIOD_GROUPS[1], PERIOD_GROUPS[0], PERIOD_GROUPS[2])
        if preferred_slots:
            groups = sorted(groups, key=lambda group: -len(preferred_slots.intersection(range(*group))))
        for day in ordered_days:
            for first, stop in groups:
                for start in range(first, stop - count + 1):
                    span = set(range(start, start + count))
                    if span & avoid or (avoid is excluded and span.intersection(day_slots.get(day, []))):
                        continue
                    if busy[day].isdisjoint(span):
                        return day, start, count
        return None

    def add_session(c, day, slot, count, exception=False):
        end_slot = slot + count - 1
        busy[day].update(range(slot, end_slot + 1))
        start_time = SLOT_TIMES[slot].split("–")[0]
        end_time = SLOT_TIMES[end_slot].split("–")[1]
        sessions.append({"course_id": c["id"], "name": c["name"], "day": day,
                         "slot": slot, "end_slot": end_slot, "time": f"{start_time}–{end_time}",
                         "credits": c["credits"], "category_id": c["category_id"],
                         "category_name": cat_by_id[c["category_id"]]["name"],
                         "required": bool(c.get("required")),
                         "source_page": c.get("source_page"),
                         "locked": c["id"] in locked_course_set,
                         "exception": bool(exception)})

    preferences = {(day, slot) for day in DAYS for slot in preferred_slots}
    options = {}
    assignment = {}
    if sections is not None:
        def blocked(day, slot):
            return day in excluded_day_set or slot in excluded or slot in day_slots.get(day, [])

        options = {c["id"]: section_choices(sections[c["id"]], set(), blocked, preferences)
                   for c in picked}
        assignment = best_section_assignment(picked, options, locked_course_set, allowed_exceptions)
    for index, c in enumerate(picked):
        if sections is not None:
            choice = assignment.get(c["id"])
            if choice is None:
                available = options[c["id"]]
                if c["required"] and available and all(option[2] for option in available) and c["id"] not in allowed_exceptions:
                    exceptions.append({"course_id": c["id"], "name": c["name"],
                                       "category_name": cat_by_id[c["category_id"]]["name"], "credits": c["credits"],
                                       "reason": "已有教学班的上课安排与时间条件冲突。", "fallback": available[0][2][0]})
                else:
                    unplaced.append(c["name"])
                continue
            meetings, _, violations, _ = choice
            if violations:
                exceptions_used.append({"course_id": c["id"], "name": c["name"], **violations[0]})
            sessions.extend({**m, "course_id": c["id"], "name": c["name"], "credits": c["credits"],
                             "category_id": c["category_id"], "category_name": cat_by_id[c["category_id"]]["name"],
                             "required": bool(c["required"]), "locked": c["id"] in locked_course_set,
                             "exception": m in violations} for m in meetings)
            continue
        placement = find_placement(index, c, excluded)
        used_exception = False
        if placement is None and (excluded or day_slots) and c.get("required"):
            fallback = find_placement(index, c, set())
            if fallback is not None:
                day, slot, count = fallback
                if c["id"] in allowed_exceptions:
                    placement = fallback
                    used_exception = True
                    exceptions_used.append({
                        "course_id": c["id"], "name": c["name"],
                        "day": day, "slot": slot, "end_slot": slot + count - 1,
                        "time": f"{SLOT_TIMES[slot].split('–')[0]}–{SLOT_TIMES[slot + count - 1].split('–')[1]}",
                    })
                else:
                    exceptions.append({
                        "course_id": c["id"], "name": c["name"],
                        "category_id": c["category_id"],
                        "category_name": cat_by_id[c["category_id"]]["name"],
                        "credits": c["credits"],
                        "reason": f"这门必修课在剩余空位中只能排入被你排除的时段（{day} {SLOT_TIMES[slot]} 起），已暂停排入，等待你决定是否例外。",
                        "fallback": {
                            "day": day, "slot": slot, "end_slot": slot + count - 1,
                            "time": f"{SLOT_TIMES[slot].split('–')[0]}–{SLOT_TIMES[slot + count - 1].split('–')[1]}",
                        },
                    })
                    continue
        if placement is None:
            unplaced.append(c["name"])
            continue
        day, slot, count = placement
        add_session(c, day, slot, count, used_exception)

    scheduled_ids = {s["course_id"] for s in sessions}
    scheduled_credits = {cid: round(sum(c["credits"] for c in picked
                                        if c["category_id"] == cid and c["id"] in scheduled_ids), 2)
                         for cid in cat_by_id}
    coverage = []
    module_gaps = []
    for cat in cats:
        cid = cat["id"]
        gap = remaining.get(cid, 0)
        planned_course = scheduled_credits.get(cid, 0)
        planned_module = round(sum(p["credits"] for p in pending if p["category_id"] == cid), 2)
        after = round(max(0, gap - planned_course - planned_module), 2)
        item = {
            "category_id": cid, "name": cat["name"], "required": cat["required"],
            "earned": earned_map.get(cid, 0), "in_progress": doing_map.get(cid, 0),
            "gap": gap, "planned_course": planned_course, "planned_module": planned_module,
            "remaining_after": after,
            "state": "done" if gap <= 0 else ("covered" if after <= 0 else "partial"),
        }
        coverage.append(item)
        if after > 0:
            module_gaps.append({"category_id": cid, "name": cat["name"], "remaining": after,
                                "note": cat.get("note", ""), "status": cat.get("status", "verified")})

    pending_credits = round(sum(p["credits"] for p in pending), 2)
    course_credits = round(sum(c["credits"] for c in picked if c["id"] in scheduled_ids), 2)
    selected_credits = round(course_credits + pending_credits, 2)
    excluded_names = [d for d in DAY_NAMES if d in excluded_day_set]
    if 0 in excluded:
        excluded_names.append("第 1 节（08:00 开始）")
    for slot in sorted(excluded):
        if slot:
            excluded_names.append(f"第 {slot + 1} 节（{SLOT_TIMES[slot]}）")
    excluded_names.extend(day + "第 " + "、".join(str(s + 1) for s in slots) + " 节"
                          for day, slots in day_slots.items() if slots)
    time_preference = "排除" + "、".join(excluded_names) if excluded_names else ""

    warnings = []
    if cur["status"] != "verified":
        warnings.append("该培养方案状态为“部分待核实”，页面进度按当前录入口径计算，不能替代学院毕业审核。")
    if pending:
        warnings.append(f"方案中有 {pending_credits:g} 学分属于通识/跨学院待选模块，系统没有具体课程库，未伪造课程与上课时间。")
    if module_gaps:
        warnings.append("仍有类别缺口未被预算覆盖：" + "；".join(f"{g['name']} {g['remaining']:g} 学分" for g in module_gaps) + "。")
    if excluded or excluded_day_set or day_slots:
        if exceptions:
            warnings.append(f"已排除 {time_preference.replace('排除', '')}；{len(exceptions)} 门必修课没有可行替代，已暂停排入，等待你逐门决定是否允许例外。")
        else:
            warnings.append(f"已应用时间偏好：{time_preference}；课表中不会出现被排除时段或日期的课程块。")
    if excluded_day_set and not weekdays:
        warnings.append("你排除了所有工作日，当前没有可用的上课日，方案中的课程都无法排入。")
    if not transcript_bound:
        warnings.append("当前查看的方案未绑定你的成绩单，课程与缺口只作方案结构预览，不代表个人进度。")
    if makeup_only:
        warnings.append(f"第 {target} 学期在方案中没有计划内新开课程；以下只列建议学期更早的补修课程。")
    elif no_target_courses:
        warnings.append(f"第 {target} 学期在方案中没有计划内课程，系统没有用其他学期的课填充。")
    if exceptions_used:
        warnings.append(f"经你确认，{len(exceptions_used)} 门必修课例外排入被排除时段。")
    if unplaced:
        warnings.append("有课程在时间偏好或现有空位下无法排入：" + "、".join(unplaced) + "。")
    if mode == "early" and cur["id"].startswith("cs-"):
        warnings.append("计算机学院方案原文：A 类平台课程须全部修习，先修优先模式据此把 A 类课程排在前面。")
    picked_names = {c["name"] for c in picked if c["id"] in scheduled_ids}
    all_names = {c["name"] for c in source_courses}
    for pname in sorted(picked_names):
        if pname.endswith("（理论）"):
            mate = pname[:-4] + "（实验）"
            if mate in all_names and mate not in picked_names and mate not in taken_ids:
                warnings.append(f"课程联动提醒：《{pname}》已排入，请确认配套的《{mate}》是否需要同学期选修。")
    if target not in range(1, 9):
        warnings.append("目标学期超出常规 1–8 学期范围。")

    explanation = [
        f"目标学期为第 {target} 学期：优先选官方建议学期包含第 {target} 学期的未修课程；该学期无计划课程时才退回更早学期的补修课。",
        f"学分上限 {budget} 学分；本次真实课程 {course_credits:g} 学分，待选模块 {pending_credits:g} 学分，合计 {total:g} 学分。",
        "每个官方类别最多补到“要求 - 已获 - 在修”，不再用选修课堆满预算上限。",
        "缺口优先先安排必修，再为跨学院/通识模块预留学分，最后补充选修。",
        "已接入录入教学班的真实节次、周次与任课信息进行冲突求解。" if sections is not None
        else "未导入教务教学班前使用模拟时段试算；导入学院课表后自动切换真实教师与教室。",
        "按教学班录入的星期、起止节次和周次检查冲突。" if sections is not None
        else "模拟课表按学分安排连续 2–3 节。",
    ]
    if excluded or excluded_day_set:
        explanation.append(f"已应用时间偏好：{time_preference}；被排除的节次或日期不会被静默放回。")
    if mode == "early":
        explanation.append("先修优先模式按官方建议学期排序，优先安排开课学期更早的课程。")
    if mode == "load":
        explanation.append("负荷均衡模式按“学时/学分”从低到高补充选修，控制每周课堂负担。")
    if mode == "gap":
        explanation.append("缺口优先模式优先补齐官方类别中缺口最大的学分要求。")

    return {
        "curriculum_id": cur["id"], "college": cur["college"], "major": cur["major"],
        "mode": mode, "mode_label": MODE_LABELS.get(mode, mode), "target_semester": target,
        "budget": budget, "makeup_only": makeup_only, "no_target_courses": no_target_courses,
        "transcript_bound": transcript_bound,
        "selected_credits": selected_credits,
        "course_credits": course_credits, "pending_credits": pending_credits,
        "courses": [{"id": c["id"], "name": c["name"], "credits": c["credits"], "hours": c["hours"],
                     "category_id": c["category_id"], "category_name": cat_by_id[c["category_id"]]["name"],
                     "semesters": c["semesters"], "required": c.get("required", False),
                     "source_page": c.get("source_page"), "note": c.get("note", ""),
                     "scheduled": c["id"] in scheduled_ids} for c in picked],
        "practice_items": practice_items,
        "pending_modules": pending,
        "coverage": coverage,
        "sessions": sessions, "days": DAY_NAMES, "slots": SLOT_TIMES, "unplaced_courses": unplaced,
        "schedule_source": "teaching_sections" if sections is not None else "simulation",
        "timetable_label": timetable_label or ("官方教务课表" if teaching_sections_data else ("录入教学班" if sections is not None else "")),
        "teaching_sections_data": sections if teaching_sections_data else None,
        "missing_sections": missing_sections, "section_course_ids": list(sections or {}),
        "day_slots": day_slots, "preferred_slots": sorted(preferred_slots),
        "module_gaps": module_gaps, "warnings": warnings, "explanation": explanation,
        "time_preference": time_preference, "excluded_slots": sorted(excluded),
        "excluded_days": [d for d in DAY_NAMES if d in excluded_day_set],
        "locked_course_ids": [c["id"] for c in picked if c["id"] in locked_course_set],
        "added_course_ids": [c["id"] for c in picked if c["id"] in added_course_set],
        "excluded_course_ids": sorted(excluded_course_set),
        "constraint_applied": bool(excluded or excluded_day_set or day_slots), "exceptions": exceptions,
        "exceptions_used": exceptions_used,
        "demo_notice": ("按录入教学班的节次与周次安排。" if sections is not None
                        else "模拟排课使用示例时段。实际开课安排以教务为准。"),
        "generated_at": datetime.now().strftime("%Y-%m-%d %H:%M"),
    }

def schedule_snapshot(plan, catalog):
    """Validate a browser's draft timetable against its curriculum and known slots."""
    if not isinstance(plan, dict) or not isinstance(plan.get("sessions"), list):
        raise ValueError("请先打开一份已有课表")
    meetings = plan["sessions"]
    if len(meetings) > 240:
        raise ValueError("课表记录过多，请重新生成课表")
    indexed = defaultdict(list)
    actual = plan.get("schedule_source") == "teaching_sections"
    occupied = set()
    for item in meetings:
        if (not isinstance(item, dict) or not isinstance(item.get("course_id"), str)
                or item["course_id"] not in catalog or item.get("day") not in DAYS
                or type(item.get("slot")) is not int or type(item.get("end_slot")) is not int
                or not 0 <= item["slot"] <= item["end_slot"] < len(SLOT_TIMES)):
            raise ValueError("原课表含有无法识别的课程或时段，请重新生成")
        if actual:
            weeks = item.get("weeks")
            if (not isinstance(weeks, list) or not weeks or len(weeks) > 30
                    or any(type(week) is not int or not 1 <= week <= 30 for week in weeks)
                    or not isinstance(item.get("section"), str)):
                raise ValueError("原课表的教学班或周次不完整，请重新生成")
        normalized = {**item}
        if not actual:
            normalized.pop("weeks", None)
        cells = meeting_cells(normalized)
        if not occupied.isdisjoint(cells):
            raise ValueError("原课表已有时间冲突，请先处理冲突")
        occupied.update(cells)
        indexed[item["course_id"]].append(normalized)
    return indexed


def timetable_replacements(cur, transcript, plan, removed_id, allow_move=False):
    """Compare replacements against exact meetings from the current draft."""
    catalog = {c["id"]: c for c in cur["courses"] if not c.get("bucket")}
    known = schedule_snapshot(plan, catalog)
    if not isinstance(removed_id, str) or removed_id not in known:
        raise ValueError("请选择一门已排入课表的课程")
    target = plan.get("target_semester")
    budget = plan.get("budget")
    if type(target) is not int or not 1 <= target <= 8 or type(budget) is not int or not 6 <= budget <= 30:
        raise ValueError("原课表的学期或学分上限无效，请重新生成")
    removed = catalog[removed_id]
    category_id = removed["category_id"]
    cat = next(c for c in cur["categories"] if c["id"] == category_id)
    actual = plan.get("schedule_source") == "teaching_sections"
    if removed.get("required"):
        return {"removed": removed["name"], "category": cat["name"], "actual": actual,
                "required_course": True, "options": [], "reasons": {}, "conflicts": []}
    if actual:
        if plan.get("teaching_sections_data"):
            sections = sanitize_teaching_sections(plan["teaching_sections_data"], set(catalog), SLOT_TIMES)
        else:
            sections = teaching_sections(plan.get("teachingRows", ""), list(catalog.values()), SLOT_TIMES)
    else:
        sections = {}
    taken = {e.get("course_id") for e in transcript.get("entries", [])
             if e.get("status") in ("passed", "in_progress")}
    skipped = set(plan.get("excluded_course_ids") or [])
    protected = set(plan.get("locked_course_ids") or [])
    # The active draft is already valid. The new course and any actively moved
    # section must obey hard time constraints without inheriting old exceptions.
    excluded = set(plan.get("excluded_slots") or [])
    excluded_days = set(plan.get("excluded_days") or [])
    day_slots = plan.get("day_slots") or {}
    preferred = set(plan.get("preferred_slots") or [])
    fixed = {cid: meetings for cid, meetings in known.items() if cid != removed_id}
    cells_by_course = {cid: set().union(*(meeting_cells(m) for m in meetings))
                       for cid, meetings in fixed.items()}
    occupied = set().union(*cells_by_course.values())
    pending = plan.get("pending_modules") or []
    credits_fixed = sum(catalog[cid]["credits"] for cid in fixed)
    pending_credits = sum(m["credits"] for m in pending)
    earned_map, doing_map, _ = category_credit_map(cur, transcript.get("entries", []))
    original_gap = max(0, cat["required"] - earned_map.get(category_id, 0) - doing_map.get(category_id, 0))
    category_fixed = sum(catalog[cid]["credits"] for cid in fixed if catalog[cid]["category_id"] == category_id)
    category_pending = sum(m["credits"] for m in pending if m["category_id"] == category_id)
    gap_without = round(max(0, original_gap - category_fixed - category_pending), 2)
    gap_before = round(max(0, gap_without - removed["credits"]), 2)

    def blocked(day, slot):
        return day in excluded_days or slot in excluded or slot in day_slots.get(day, [])

    def choices(course):
        if actual:
            groups = sections.get(course["id"], {})
        else:
            count = 3 if course["credits"] >= 3 else 2
            groups = {}
            for day in DAYS[:6]:
                for first, stop in PERIOD_GROUPS:
                    for slot in range(first, stop - count + 1):
                        end_slot = slot + count - 1
                        start, end = SLOT_TIMES[slot].partition("–")[0], SLOT_TIMES[end_slot].partition("–")[2]
                        groups[(day, slot)] = [{"day": day, "slot": slot, "end_slot": end_slot,
                                                "time": f"{start}–{end}"}]
        return [(meetings, cells, score) for meetings, cells, violations, score
                in section_choices(groups, set(), blocked, preferred) if not violations]

    def decorate(course, meetings, locked=False):
        category = next(c["name"] for c in cur["categories"] if c["id"] == course["category_id"])
        return [{**m, "course_id": course["id"], "name": course["name"],
                 "credits": course["credits"], "category_id": course["category_id"],
                 "category_name": category, "required": bool(course.get("required")),
                 "source_page": course.get("source_page"), "locked": locked, "exception": False} for m in meetings]

    reasons = dict(credits=0, no_section=0, no_time=0, conflict=0)
    conflicts = []
    choices_to_move = {}
    ranked = []
    for course in catalog.values():
        cid = course["id"]
        if (course["category_id"] != category_id or cid in known or cid in taken or cid in skipped
                or target not in course["semesters"] or is_practice_course(course)):
            continue
        if credits_fixed + pending_credits + course["credits"] > budget + 1e-9 or course["credits"] > gap_without + 1e-9:
            reasons["credits"] += 1
            continue
        if actual and cid not in sections:
            reasons["no_section"] += 1
            continue
        options = choices(course)
        if not options:
            reasons["no_time"] += 1
            continue
        feasible = []
        for meetings, cells, preference in options:
            early = sum(m["slot"] == 0 for m in meetings)
            if occupied.isdisjoint(cells):
                feasible.append(((0, early, -preference), meetings, None))
                continue
            if not allow_move:
                continue
            blockers = [cid2 for cid2, cells2 in cells_by_course.items() if not cells.isdisjoint(cells2)]
            if len(blockers) != 1 or blockers[0] in protected:
                continue
            other = blockers[0]
            if other not in choices_to_move:
                choices_to_move[other] = choices(catalog[other])
            keep = occupied - cells_by_course[other]
            for alternatives, alt_cells, alt_preference in choices_to_move[other]:
                if (keep | cells).isdisjoint(alt_cells):
                    feasible.append(((1, early + sum(m["slot"] == 0 for m in alternatives),
                                      -preference - alt_preference), meetings,
                                     {"id": other, "before": fixed[other], "after": decorate(catalog[other], alternatives)}))
        if not feasible:
            reasons["conflict"] += 1
            if len(conflicts) < 3:
                first_cells = options[0][1]
                blockers = [catalog[other]["name"] for other, occupied_by_other in cells_by_course.items()
                            if not first_cells.isdisjoint(occupied_by_other)]
                if blockers:
                    conflicts.append({"course": course["name"], "blocks": blockers})
            continue
        score, meetings, move = min(feasible, key=lambda item: item[0])
        gap_after = round(max(0, gap_without - course["credits"]), 2)
        ranked.append(((score[0], gap_after, *score[1:], course["name"], cid), course, meetings, move))

    results = []
    for _, course, meetings, move in sorted(ranked, key=lambda item: item[0])[:3]:
        new_sessions = decorate(course, meetings, locked=True)
        revised = [m for m in plan["sessions"]
                   if m["course_id"] != removed_id and (not move or m["course_id"] != move["id"])]
        if move:
            revised.extend(move["after"])
        revised.extend(new_sessions)
        row = {k: course.get(k) for k in ("id", "name", "credits", "hours", "category_id", "semesters", "source_page", "note")}
        row.update(category_name=cat["name"], required=bool(course.get("required")), scheduled=True)
        course_rows = [row if c["id"] == removed_id else c for c in plan["courses"] if c["id"] != course["id"]]
        if row not in course_rows:
            course_rows.append(row)
        gap_after = round(max(0, gap_without - course["credits"]), 2)
        coverage = [{**entry, "gap": round(original_gap, 2), "planned_course": round(category_fixed + course["credits"], 2),
                     "planned_module": round(category_pending, 2), "remaining_after": gap_after,
                     "state": "done" if not original_gap else ("covered" if not gap_after else "partial")}
                    if entry["category_id"] == category_id else entry for entry in plan["coverage"]]
        gaps = [g for g in plan["module_gaps"] if g["category_id"] != category_id]
        if gap_after:
            gaps.append({"category_id": category_id, "name": cat["name"], "remaining": gap_after,
                         "note": cat.get("note", ""), "status": cat.get("status", "verified")})
        changed_ids = {removed_id, course["id"]}
        revision = {"removed": removed["name"], "added": course["name"],
                    "required_removed": bool(removed.get("required")),
                    "unchanged": len(fixed) - int(bool(move)), "moved": bool(move)}
        next_plan = {
            **plan, "courses": course_rows, "sessions": revised, "coverage": coverage, "module_gaps": gaps,
            "course_credits": round(credits_fixed + course["credits"], 2),
            "selected_credits": round(credits_fixed + course["credits"] + pending_credits, 2),
            "locked_course_ids": sorted((protected - changed_ids) | {course["id"]}),
            "added_course_ids": sorted((set(plan.get("added_course_ids") or []) - changed_ids) | {course["id"]}),
            "excluded_course_ids": sorted((skipped - {course["id"]}) | {removed_id}),
            "exceptions": [e for e in plan.get("exceptions", []) if e["course_id"] not in changed_ids],
            "exceptions_used": [e for e in plan.get("exceptions_used", []) if e["course_id"] not in changed_ids],
            "unplaced_courses": [n for n in plan.get("unplaced_courses", []) if n != course["name"]],
            "warnings": [w for w in plan.get("warnings", [])
                         if not w.startswith(("仍有类别缺口", "有课程在时间偏好"))],
            "local_replacement": revision,
            "generated_at": datetime.now().strftime("%Y-%m-%d %H:%M"),
        }
        results.append({"course": row, "meetings": new_sessions, "move": move,
                        "gap_before": gap_before, "gap_after": gap_after, "plan": next_plan})
    return {"removed": removed["name"], "required_removed": bool(removed.get("required")),
            "category": cat["name"], "actual": actual, "reasons": reasons, "conflicts": conflicts, "options": results}


def transcript_entry(cur, data, existing=None):
    """校验并生成一条成绩单记录；课程优先由官方课程 ID 反查。"""
    course = None
    cid = str(data.get("course_id") or "").strip()
    if cid:
        course = next((c for c in cur["courses"] if c["id"] == cid and not c.get("bucket")), None)
        if not course:
            raise ValueError("课程 ID 不属于当前培养方案")
    name = str(data.get("name") or (course or {}).get("name") or "").strip()
    if not name:
        raise ValueError("课程名称不能为空")
    if not course:
        course = next((c for c in cur["courses"] if c["name"] == name and not c.get("bucket")), None)
    if not course:
        raise ValueError("课程不在当前培养方案中，不能直接计入；请使用方案内课程或先由管理员登记")
    # 课程名、类别、学分一律以官方培养方案为准，不信任前端提交值，
    # 防止“官方课程 ID + 自填 10 学分/错误类别”把成绩单刷高。
    # 如果前端显式提交的学分与官方不一致，直接拒绝，而不是静默改成官方值，
    # 让调用方知道自己的数据有问题。
    if data.get("credits") not in (None, ""):
        try:
            given_credits = float(data["credits"])
        except (TypeError, ValueError):
            raise ValueError("学分格式不正确")
        if abs(given_credits - float(course["credits"])) > 1e-9:
            raise ValueError(f"学分与官方课程数据不一致：{course['name']} 官方为 {course['credits']:g} 学分")
    name = course["name"]
    category_id = course["category_id"]
    try:
        credits = float(course["credits"])
        semester = int(data.get("semester", 1))
    except (TypeError, ValueError):
        raise ValueError("学分或学期格式不正确")
    if not 0.5 <= credits <= 10:
        raise ValueError("学分需在 0.5–10 之间")
    if semester not in range(1, 9):
        raise ValueError("学期需在 1–8 之间")
    status = str(data.get("status") or "passed")
    if status not in ("passed", "in_progress"):
        raise ValueError("状态只能是 passed 或 in_progress")
    grade = data.get("grade")
    if grade not in (None, ""):
        try:
            grade = float(grade)
        except (TypeError, ValueError):
            raise ValueError("成绩必须是数字或留空")
        if not 0 <= grade <= 100:
            raise ValueError("成绩需在 0–100 之间")
    else:
        grade = None
    item = dict(existing or {})
    item.update({
        "id": item.get("id") or "tr-" + secrets.token_hex(5),
        "course_id": course["id"],
        "name": name, "category_id": category_id, "credits": credits,
        "semester": semester, "grade": grade, "status": status,
    })
    return item


def policy_payload():
    return {
        "title": "武汉大学本科生院 · 重修与成绩记载",
        "url": "https://uc.whu.edu.cn/xs/xkytk/zx.htm",
        "quote": "学生考试不及格，如该门课程于下学期初开设重考课头，学生可申请参加重考，重考合格成绩一律以60分计；如未开设相应重考课头，则必修课程考核不及格者应当重修，选修课考核不及格者可以再次选修，也可改选其它课程。",
        "implication": "武汉大学官方规则是不及格重考或重修，重考合格成绩按 60 分计。本系统只统计已通过、在修与未修学分，不预测成绩。",
    }


AGENT = AcademicAgent(STORE, student_curriculum, build_plan, policy_payload, MODE_LABELS,
                      PAGE_TEXT, page_snippet, SLOT_TIMES, replacement_fn=timetable_replacements)


def ai_public_status():
    st = model_status()
    logs = STORE.state.get("ai_logs", [])
    ok = sum(1 for x in logs if x.get("ok"))
    return {
        **st,
        "enabled": bool(STORE.state.get("ai_enabled", True)),
        "total_calls": len(logs),
        "success_rate": round(ok / len(logs), 3) if logs else 1.0,
        "last_call": logs[0] if logs else None,
        "last_eval": STORE.state.get("ai_eval"),
        "tools": ["get_category_gaps", "build_plan", "find_replacements", "get_course_source", "search_courses", "get_policy"],
    }


def ai_log(user, question, result):
    item = {
        "id": "ai-" + secrets.token_hex(4),
        "time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "actor": user.get("id", "demo"),
        "question": "" if PUBLIC_DEMO else question[:300],
        "intent": result.get("intent"),
        "tools": result.get("tools", []),
        "model": result.get("model", {}),
        "latency_ms": result.get("latency_ms", 0),
        "citations": len(result.get("citations", [])),
        "ok": result.get("validation", {}).get("ok", True),
        "validation": result.get("validation", {}),
        "curriculum": result.get("curriculum", {}).get("id"),
    }
    with LOCK:
        STORE.state.setdefault("ai_logs", []).insert(0, item)
        STORE.state["ai_logs"] = STORE.state["ai_logs"][:100]
        STORE.save()
    return item


def run_ai_eval():
    """本地 10 题回归：验证意图、事实、页码和方案边界，不调用在线模型。

    旧版只比较 intent + validation.ok + 长度，导致“金融学→货币金融学”
    这类错误答案也能 10/10 通过。现在每题都带必须出现/不得出现的文本。
    """
    cases = [
        ("我还差哪些学分？", "sim-imis-2024", "gaps", ["专业核心", "专业选修"], []),
        ("专业核心还差多少？", "sim-imis-2024", "gaps", ["专业核心", "14"], []),
        ("帮我排第 6 学期，24 学分，优先补缺口", "sim-imis-2024", "plan", ["第 6 学期", "24"], ["第 5 学期方案"]),
        ("信息组织在 PDF 第几页？", "sim-imis-2024", "source", ["信息组织", "p.6"], []),
        ("重修成绩怎么记？", "sim-imis-2024", "policy", ["60 分"], []),
        ("图书馆学还差什么？", "sim-lib-2024", "gaps", ["没有绑定", "要求"], ["已获 0"]),
        ("计算机科学与技术怎么排第 5 学期？", "cs-cs-2024", "plan", ["第 5 学期"], []),
        ("软件工程有哪些专业核心课？", "cs-se-2024", "help", ["软件工程"], []),
        ("金融学培养方案来源是什么？", "ems-fin-2024", "source", ["金融学培养方案", "PDF"], ["货币金融学"]),
        ("国际传播试验班有什么待核实？", "jou-intl-2025", "help", ["国际传播试验班"], []),
    ]
    results = []
    for q, cid, expect, must, forbid in cases:
        try:
            out = AGENT.answer({"id": "eval"}, q, cid, use_online=False)
            answer = out.get("answer", "")
            ok = out["intent"] == expect or (expect == "help" and out["intent"] in ("help", "gaps", "source"))
            ok = ok and out["validation"]["ok"] and len(answer) > 20
            missing = [x for x in must if x not in answer]
            leaked = [x for x in forbid if x in answer]
            ok = ok and not missing and not leaked
            results.append({"question": q, "expected": expect, "got": out["intent"], "ok": bool(ok),
                            "missing": missing, "leaked": leaked,
                            "tools": out["tools"], "ms": out["latency_ms"],
                            "validation": out.get("validation", {}), "answer": answer[:220]})
        except Exception as e:
            results.append({"question": q, "expected": expect, "got": "error", "ok": False,
                            "tools": [], "error": type(e).__name__})
    passed = sum(1 for x in results if x["ok"])
    report = {"total": len(results), "passed": passed, "rate": round(passed / len(results), 3),
              "results": results, "time": datetime.now().strftime("%Y-%m-%d %H:%M:%S")}
    with LOCK:
        STORE.state["ai_eval"] = report
        STORE.save()
    return report


def ics_escape(text):
    return str(text).replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,").replace("\n", "\\n")


def plan_to_ics(plan, first, weeks=1):
    sem = plan["target_semester"]
    lines = [
        "BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//Luojia Course Pilot//CN",
        "CALSCALE:GREGORIAN", "METHOD:PUBLISH", "X-WR-CALNAME:珈途 LuojiaPath 演示课表",
        "X-WR-TIMEZONE:Asia/Shanghai",
        "BEGIN:VTIMEZONE", "TZID:Asia/Shanghai", "BEGIN:STANDARD", "DTSTART:19700101T000000",
        "TZOFFSETFROM:+0800", "TZOFFSETTO:+0800", "TZNAME:CST", "END:STANDARD", "END:VTIMEZONE",
    ]
    actual = plan.get("schedule_source") == "teaching_sections"
    if actual:
        lines[5] = "X-WR-CALNAME:珈途 教学班课表"
    for idx, session in enumerate(plan["sessions"]):
        start_raw, _, end_raw = session["time"].partition("–")
        start = start_raw.replace(":", "")
        inferred_end = False
        if end_raw:
            end = end_raw.replace(":", "")
        else:
            end_slot = session.get("end_slot", session["slot"])
            end_start = SLOT_TIMES[end_slot].partition("–")[0]
            end = (datetime.strptime(end_start, "%H:%M") + timedelta(minutes=45)).strftime("%H%M")
            inferred_end = True
        offset = DAYS.index(session["day"])
        for week in session.get("weeks", [1]):
            day = first + timedelta(days=offset + (week - 1) * 7)
            title = session["name"] + ("" if actual else "（试算）")
            desc_parts = [f"{'真实教学班' if actual else '模拟排课'} · {session['category_name']}"]
            if session.get("teacher"):
                t_label = f"{session['teacher']}（{session['teacher_title']}）" if session.get("teacher_title") else session["teacher"]
                desc_parts.append(t_label)
            if session.get("section"):
                desc_parts.append(session["section"])
            if session.get("remark"):
                desc_parts.append(str(session["remark"]))
            desc = " · ".join(desc_parts)
            if inferred_end:
                desc += "（第 14 节按 45 分钟推算下课）"
            lines += [
                "BEGIN:VEVENT", f"UID:luojia-{plan['curriculum_id']}-{sem}-{first:%Y%m%d}-{idx}-{week}@luojia.local",
                f"DTSTAMP:{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')}",
                f"DTSTART;TZID=Asia/Shanghai:{day:%Y%m%d}T{start}00", f"DTEND;TZID=Asia/Shanghai:{day:%Y%m%d}T{end}00",
                f"SUMMARY:{ics_escape(title)}",
                f"DESCRIPTION:{ics_escape(desc)}",
            ]
            if session.get("room"):
                lines.append(f"LOCATION:{ics_escape(session['room'])}")
            if not actual and weeks > 1:
                lines.append(f"RRULE:FREQ=WEEKLY;COUNT={weeks}")
            lines.append("END:VEVENT")
    lines.append("END:VCALENDAR")
    return "\r\n".join(lines) + "\r\n"


class Handler(BaseHTTPRequestHandler):
    server_version = "LuojiaPilot/2.0"

    def log_message(self, *args):
        pass

    def do_HEAD(self):
        """HEAD 与 GET 同头，但不发送响应体。"""
        self._head_only = True
        try:
            self.do_GET()
        finally:
            self._head_only = False

    def _send(self, code, body, ctype="application/json; charset=utf-8", extra=None):
        data = body if isinstance(body, bytes) else body.encode("utf-8")
        extra_headers = dict(extra or {})
        if (
            code == 200
            and len(data) >= 512
            and "Content-Encoding" not in extra_headers
            and ctype.startswith(_GZIP_CTYPES)
            and "gzip" in (self.headers.get("Accept-Encoding") or "").lower()
        ):
            data = gzip.compress(data, compresslevel=5)
            extra_headers["Content-Encoding"] = "gzip"
            extra_headers.setdefault("Vary", "Accept-Encoding")
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        if "Cache-Control" not in extra_headers:
            self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Referrer-Policy", "strict-origin-when-cross-origin")
        self.send_header("Content-Security-Policy", "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; font-src 'self'; connect-src 'self'; frame-ancestors 'none'; base-uri 'self'")
        for k, v in extra_headers.items():
            self.send_header(k, v)
        self.end_headers()
        if getattr(self, "_head_only", False) or code == 304:
            return
        try:
            self.wfile.write(data)
        except BrokenPipeError:
            pass

    def _json(self, code, obj, extra=None):
        self._send(code, json.dumps(obj, ensure_ascii=False), extra=extra)

    def _err(self, code, msg):
        self._json(code, {"error": msg})

    def _body(self, max_bytes=524_288):
        try:
            n = int(self.headers.get("Content-Length", 0))
        except (TypeError, ValueError):
            self._err(400, "请求头 Content-Length 无效")
            return None
        if n < 0:
            self._err(400, "请求体长度无效")
            return None
        if n > max_bytes:
            self._err(413, "请求体过大，请精简后重试")
            return None
        try:
            raw = self.rfile.read(n).decode("utf-8") if n else "{}"
            data = json.loads(raw)
            if not isinstance(data, dict):
                raise ValueError
            return data
        except Exception:
            self._err(400, "请求体必须是 JSON 对象")
            return None

    def _stream_ai_events(self, user, question, cid, context, transcript):
        """真流式 SSE：先发工具步骤，再实时透传在线模型增量（或回退本地）。"""
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream; charset=utf-8")
        self.send_header("Cache-Control", "no-cache")
        self.send_header("Connection", "close")
        self.send_header("X-Accel-Buffering", "no")
        self.end_headers()
        self.close_connection = True

        def emit(event, obj):
            chunk = f"event: {event}\ndata: {json.dumps(obj, ensure_ascii=False)}\n\n".encode("utf-8")
            self.wfile.write(chunk)
            self.wfile.flush()

        final_result = None
        try:
            for ev, payload in AGENT.answer_stream(user, question, cid, context, transcript):
                if ev == "meta":
                    emit("meta", {"id": "pending", **payload})
                elif ev == "done":
                    final_result = payload
                else:
                    emit(ev, payload)
            if final_result is not None:
                item = ai_log(user, question, final_result)
                emit("done", {
                    "id": item["id"],
                    "latency_ms": final_result["latency_ms"],
                    "model": final_result["model"],
                    "validation": final_result["validation"],
                    "tools": final_result.get("tools", []),
                    "steps": final_result.get("steps", []),
                })
        except (BrokenPipeError, ConnectionResetError):
            if final_result is not None:
                ai_log(user, question, final_result)

    def _auth(self, role=None, check_csrf=False):
        token = ""
        auth = self.headers.get("Authorization", "")
        if auth.startswith("Bearer "):
            token = auth[7:]
        with LOCK:
            entry = SESSIONS.get(token)
            if not entry:
                self._err(401, "未登录或登录已过期")
                return None
            if float(entry.get("exp", 0)) < time.time():
                SESSIONS.pop(token, None)
                self._err(401, "登录已过期，请重新登录")
                return None
            user = dict(entry.get("user") or {})
            entry["last_seen"] = time.time()
            entry_snap = dict(entry)
        if PUBLIC_DEMO and user.get("role") == "admin":
            self._err(403, "公开演示关闭了管理员入口")
            return None
        if role and user.get("role") != role:
            self._err(403, "当前账号无权访问该功能")
            return None
        if check_csrf and not self._check_csrf(entry_snap):
            return None
        group = "admins" if user.get("role") == "admin" else "students"
        account = next((item for item in STORE.users.get(group, []) if item.get("id") == user.get("id")), None)
        if account and account.get("name"):
            user["name"] = account["name"]
        return user

    def _check_csrf(self, entry):
        provided = self.headers.get("X-CSRF-Token")
        expected = entry.get("csrf") or ""
        if provided is None or provided == "":
            if os.environ.get("STRICT_CSRF") == "1":
                self._err(403, "缺少 CSRF 令牌")
                return False
            return True
        if not expected or not hmac.compare_digest(str(provided), str(expected)):
            self._err(403, "CSRF 校验失败，请刷新页面重试")
            return False
        return True

    def _session_csrf(self):
        auth = self.headers.get("Authorization", "")
        if auth.startswith("Bearer "):
            with LOCK:
                entry = SESSIONS.get(auth[7:])
                if entry:
                    return entry.get("csrf", "")
        return ""

    def _same_origin(self):
        origin = self.headers.get("Origin") or ""
        if not origin:
            return True
        host = self.headers.get("Host") or ""
        return origin in (f"http://{host}", f"https://{host}")

    def do_GET(self):
        u = urlparse(self.path)
        path = u.path
        q = parse_qs(u.query)
        if path in ("/", "/index.html"):
            raw, gz, _ = _load_static_asset(STATIC / "index.html", ".html")
            accept_gz = "gzip" in (self.headers.get("Accept-Encoding") or "").lower()
            extra = {"Cache-Control": "no-cache"}
            if accept_gz and gz is not None:
                extra["Content-Encoding"] = "gzip"
                extra["Vary"] = "Accept-Encoding"
                return self._send(200, gz, "text/html; charset=utf-8", extra=extra)
            return self._send(200, raw, "text/html; charset=utf-8", extra=extra)
        if path.startswith("/static/"):
            fp = (STATIC / path[len("/static/"):]).resolve()
            if not fp.is_file() or STATIC not in fp.parents:
                return self._send(404, "not found", "text/plain; charset=utf-8")
            ext = fp.suffix.lower()
            ctype = {
                ".js": "application/javascript; charset=utf-8",
                ".css": "text/css; charset=utf-8",
                ".svg": "image/svg+xml",
                ".png": "image/png",
                ".jpg": "image/jpeg",
                ".jpeg": "image/jpeg",
                ".webp": "image/webp",
                ".woff2": "font/woff2",
            }.get(ext, "application/octet-stream")
            raw, gz, etag = _load_static_asset(fp, ext)
            if ext in (".jpg", ".jpeg", ".png", ".svg", ".webp", ".woff2"):
                cache_ctl = "public, max-age=86400"
            elif ext in (".js", ".css"):
                cache_ctl = "public, max-age=300, stale-while-revalidate=86400"
            else:
                cache_ctl = "no-store"
            inm = (self.headers.get("If-None-Match") or "").strip()
            if inm and etag in [t.strip() for t in inm.split(",")]:
                self.send_response(304)
                self.send_header("ETag", etag)
                self.send_header("Cache-Control", cache_ctl)
                self.end_headers()
                return
            extra = {"Cache-Control": cache_ctl, "ETag": etag}
            accept_gz = "gzip" in (self.headers.get("Accept-Encoding") or "").lower()
            if accept_gz and gz is not None:
                extra["Content-Encoding"] = "gzip"
                extra["Vary"] = "Accept-Encoding"
                return self._send(200, gz, ctype, extra=extra)
            return self._send(200, raw, ctype, extra=extra)
        if path == "/api/health":
            return self._json(200, {"ok": True, "time": datetime.now().isoformat(timespec="seconds")})
        if path == "/api/meta":
            return self._json(200, {
                "public_demo": PUBLIC_DEMO,
                "app": "珈途 · LuojiaPath", "version": "3.0 AI Agent 版",
                "ai": {k: v for k, v in ai_public_status().items() if k not in ("last_call", "last_eval")},
                "curricula": [{"id": c["id"], "college": c["college"], "major": c["major"],
                               "year": c["year"], "total_credits": c["total_credits"],
                               "degree": c["degree"], "pages": c["source"]["pages"],
                               "pdf": c["source"]["pdf"],
                               "status": STORE.curriculum_status(c)["status"],
                               "status_label": STORE.curriculum_status(c)["status_label"]} for c in STORE.curricula],
                "modes": MODE_LABELS,
                "course_count": len(STORE.catalog()),
                "program_count": len(STORE.curricula),
                "pdf_major_count": 23,
                "structured_count": len(STORE.curricula),
                "catalog": [
                    {"college": "信息管理学院", "pdf": "sim_2024_plan.pdf", "pages": "p.2, p.5–p.12",
                     "degree": "管理学 / 文学学士", "total": "140 学分",
                     "majors": ["图书馆学", "档案学", "编辑出版学（数字出版方向）", "信息管理与信息系统", "电子商务", "大数据管理与应用"],
                     "structured": [c["major"] for c in STORE.curricula if c["college"] == "信息管理学院"],
                     "note": "PDF 另含数字文化本硕博试验班 5 个方向"},
                    {"college": "计算机学院", "pdf": "cs_2024_plan.pdf", "pages": "p.2–p.10",
                     "degree": "工学学士", "total": "157 学分",
                     "majors": ["计算机科学与技术", "软件工程", "人工智能"],
                     "structured": [c["major"] for c in STORE.curricula if c["college"] == "计算机学院"],
                     "note": "三个专业共用大类平台课，专业核心与模块选修不同"},
                    {"college": "经济与管理学院", "pdf": "ems_2024_plan.pdf", "pages": "p.2–p.7",
                     "degree": "经济学 / 管理学学士", "total": "146 学分（金融工程 150）",
                     "majors": ["经济学（基地班）", "国际经济与贸易", "金融学", "金融工程", "市场营销", "工商管理", "人力资源管理", "会计学", "财政学", "保险学", "财务管理", "物流管理"],
                     "structured": [c["major"] for c in STORE.curricula if c["college"] == "经济与管理学院"],
                     "note": "经济学类与管理学类分设，金融学含国际金融试验班"},
                    {"college": "新闻与传播学院", "pdf": "journal_2025_plan.pdf", "pages": "p.1–p.3",
                     "degree": "文学学士", "total": "150 学分",
                     "majors": ["国际传播试验班", "智能传播试验班"],
                     "structured": [c["major"] for c in STORE.curricula if c["college"] == "新闻与传播学院"],
                     "note": "智能传播试验班存在 93/91 学分口径矛盾，首版未结构化"},
                ],
                "conflicts": [
                    {"college": "信息管理学院", "where": "p.6 与 p.5", "issue": "p.6 写“专业教育 81 学分”，p.5 分类合计为 70", "handling": "保留原文，标记“部分待核实”"},
                    {"college": "计算机学院", "where": "p.2 与 p.3 / p.10", "issue": "p.2 写“公共基础 80 学分”，p.3 与 p.10 为 64", "handling": "采用 64，并在方案页注明"},
                    {"college": "新闻与传播学院", "where": "p.2 学科基础选修", "issue": "“8 选 6”要求 12 学分，但表内 4 门合计 8 学分", "handling": "保留原文，标记“部分待核实”"},
                ],
                "data_notice": "培养方案来自学院官网 PDF；课表、口碑、成绩单均为演示数据。",
            })
        if path == "/api/auth/me":
            user = self._auth()
            return self._json(200, {"user": user, "csrf": self._session_csrf()}) if user else None
        if path == "/api/source/policy":
            return self._json(200, policy_payload())
        if path.startswith("/api/source/pdf/"):
            name = path.rsplit("/", 1)[-1]
            if name not in PDF_WHITELIST:
                return self._err(404, "未知来源文件")
            fp = RESEARCH / name
            if not fp.is_file():
                return self._err(404, "来源 PDF 不存在")
            return self._send(200, fp.read_bytes(), "application/pdf", {
                "Content-Disposition": f'inline; filename="{name}"'})
        if path == "/api/student/curricula":
            user = self._auth("student")
            if not user:
                return
            return self._json(200, {"curricula": [{
                "id": c["id"], "college": c["college"], "major": c["major"], "year": c["year"],
                "degree": c["degree"], "total_credits": c["total_credits"], "source": c["source"],
                **STORE.curriculum_status(c)} for c in STORE.curricula]})
        if path.startswith("/api/student/curriculum/"):
            user = self._auth("student")
            if not user:
                return
            cid = path.rsplit("/", 1)[-1]
            cur = STORE.cur_by_id.get(cid)
            if not cur:
                return self._err(404, "培养方案不存在")
            transcript = STORE.transcript_for(user)
            sim = (q.get("simulate") or [""])[0] in ("1", "true") and transcript.get("curriculum_id") != cur["id"]
            if sim:
                transcript = simulate_transcript_for(cur, transcript)
            return self._json(200, student_curriculum(cur, transcript, simulated=sim))
        if path == "/api/student/official-timetable":
            user = self._auth("student")
            if not user:
                return
            cid = (q.get("curriculum_id") or [None])[0] or STORE.transcript_for(user).get("curriculum_id")
            cur = STORE.cur_by_id.get(cid)
            if not cur:
                return self._err(404, "培养方案不存在")
            return self._json(200, official_timetable_for(cur))
        if path == "/api/student/transcript":
            user = self._auth("student")
            if not user:
                return
            transcript = STORE.transcript_for(user)
            cur = STORE.cur_by_id.get(transcript.get("curriculum_id")) or STORE.curricula[0]
            return self._json(200, student_curriculum(cur, transcript)["transcript"])
        if path == "/api/student/reviews":
            user = self._auth("student")
            if not user:
                return
            return self._json(200, {"reviews": [r for r in STORE.reviews() if r["status"] == "approved"],
                                     "notice": "演示用模拟口碑，不是真实学生评价；管理员审核通过后才展示。"})
        if path == "/api/ai/status":
            user = self._auth()
            return self._json(200, ai_public_status()) if user else None
        # ------------------------------ admin
        if path == "/api/admin/ai/status":
            user = self._auth("admin")
            if not user:
                return
            return self._json(200, ai_public_status())
        if path == "/api/admin/ai/logs":
            user = self._auth("admin")
            if not user:
                return
            return self._json(200, {"logs": STORE.state.get("ai_logs", [])[:50]})
        if path == "/api/admin/overview":
            user = self._auth("admin")
            if not user:
                return
            catalog = STORE.catalog()
            reviews = STORE.reviews()
            by_college = {}
            for c in STORE.curricula:
                by_college.setdefault(c["college"], {"college": c["college"], "curricula": 0, "courses": 0})
                by_college[c["college"]]["curricula"] += 1
                by_college[c["college"]]["courses"] += len(c["courses"])
            curricula_summary = [
                {
                    "id": c["id"], "college": c["college"], "major": c["major"], "year": c["year"],
                    "total_credits": c["total_credits"], "course_count": len(c["courses"]),
                    "status": STORE.curriculum_status(c)["status"],
                    "status_label": STORE.curriculum_status(c)["status_label"],
                    "note_count": len(c.get("notes") or []),
                }
                for c in STORE.curricula
            ]
            return self._json(200, {
                "stats": {"curricula": len(STORE.curricula), "courses": len(catalog),
                          "verified": sum(1 for c in STORE.curricula if STORE.curriculum_status(c)["status"] == "verified"),
                          "needs_review": sum(1 for c in STORE.curricula if STORE.curriculum_status(c)["status"] != "verified"),
                          "pending_reviews": sum(1 for r in reviews if r["status"] == "pending"),
                          "students": len(STORE.users.get("students", []))},
                "by_college": list(by_college.values()),
                "curricula_summary": curricula_summary,
                "ai": ai_public_status(),
                "recent_audit": STORE.audit_log()[:6],
                "reviews": reviews[:5],
            })
        if path == "/api/admin/courses":
            user = self._auth("admin")
            if not user:
                return
            rows = STORE.catalog()
            kw = (q.get("q") or [""])[0].strip()
            college = (q.get("college") or [""])[0]
            cid = (q.get("curriculum_id") or [""])[0]
            if kw:
                rows = [r for r in rows if kw in r["name"] or kw in r["major"] or kw in r["category_name"]]
            if college:
                rows = [r for r in rows if r["college"] == college]
            if cid:
                rows = [r for r in rows if r["curriculum_id"] == cid]
            return self._json(200, {"courses": rows, "total": len(rows)})
        if path == "/api/admin/curricula":
            user = self._auth("admin")
            if not user:
                return
            out = []
            for c in STORE.curricula:
                st = STORE.curriculum_status(c)
                out.append({"id": c["id"], "college": c["college"], "major": c["major"], "year": c["year"],
                            "degree": c["degree"], "total_credits": c["total_credits"],
                            "course_count": len(c["courses"]), "categories": c["categories"],
                            "source": c["source"], "notes": c["notes"], **st})
            return self._json(200, {"curricula": out})
        if path == "/api/admin/users":
            user = self._auth("admin")
            if not user:
                return
            students = [{k: v for k, v in u.items() if k != "password"} for u in STORE.users.get("students", [])]
            admins = [{k: v for k, v in u.items() if k != "password"} for u in STORE.users.get("admins", [])]
            return self._json(200, {"students": students, "admins": admins,
                                    "notice": "演示账号，不接入武汉大学统一身份认证；此处不展示密码。"})
        if path == "/api/admin/reviews":
            user = self._auth("admin")
            if not user:
                return
            return self._json(200, {"reviews": STORE.reviews()})
        if path == "/api/admin/audit":
            user = self._auth("admin")
            if not user:
                return
            return self._json(200, {"audit": STORE.audit_log()})
        return self._err(404, "接口不存在")

    def do_POST(self):
        if not self._same_origin():
            return self._err(403, "跨站请求被拒绝")
        path = urlparse(self.path).path
        if PUBLIC_DEMO and path in ("/api/student/transcript/entry", "/api/student/transcript/import",
                                    "/api/student/reviews"):
            return self._err(403, "公开演示中的样例数据只读")
        if path == "/api/student/teaching-sections/preview":
            if not self._auth("student", check_csrf=True):
                return
            data = self._body()
            if data is None:
                return
            cur = STORE.cur_by_id.get(str(data.get("curriculum_id")))
            if not cur:
                return self._err(404, "当前培养方案不存在")
            try:
                sections = teaching_sections(data.get("text"), [c for c in cur["courses"] if not c["bucket"]],
                                             SLOT_TIMES)
            except ValueError as error:
                return self._err(400, str(error))
            meetings = [m for course in sections.values() for group in course.values() for m in group]
            return self._json(200, {"courses": len(sections), "sections": sum(map(len, sections.values())),
                                    "meetings": len(meetings),
                                    "weeks": sorted({w for meeting in meetings for w in meeting["weeks"]})})
        if path == "/api/student/teaching-sections/import-xls":
            if not self._auth("student", check_csrf=True):
                return
            data = self._body(max_bytes=6_800_000)
            if data is None:
                return
            cur = STORE.cur_by_id.get(str(data.get("curriculum_id")))
            if not cur:
                return self._err(404, "当前培养方案不存在")
            b64 = str(data.get("content_base64") or "").strip()
            if not b64:
                return self._err(400, "请选择要导入的课表文件")
            if len(b64) > 6_000_000:
                return self._err(400, "课表文件过大，请控制在 4MB 以内")
            try:
                raw_bytes = base64.b64decode(b64, validate=True)
                if len(raw_bytes) > 4_200_000:
                    raise ValueError("课表文件过大，请控制在 4MB 以内")
                parsed = parse_whu_timetable_file(raw_bytes, str(data.get("filename") or "timetable.xls"), cur, SLOT_TIMES)
            except ValueError as error:
                return self._err(400, str(error))
            except Exception as error:
                return self._err(400, f"课表文件解析失败：{type(error).__name__}")
            return self._json(200, {
                "ok": True,
                "source_label": f"{cur['college']} · {parsed['summary']['term']}",
                **parsed,
            })
        if path == "/api/student/plan/preferences":
            if not self._auth("student", check_csrf=True):
                return
            data = self._body()
            if data is None:
                return
            text = str(data.get("text") or "").strip()
            if not 1 <= len(text) <= 280:
                return self._err(400, "请输入 1–280 字的时间要求")
            conditions = AGENT.parse_time_preference(text)
            if not conditions:
                return self._err(400, "请写明星期或节次，例如「周三下午留空」")
            return self._json(200, conditions)
        if path == "/api/ai/chat":
            user = self._auth("student", check_csrf=True)
            if not user:
                return
            data = self._body()
            if data is None:
                return
            if not STORE.state.get("ai_enabled", True):
                return self._err(503, "AI 助手已被管理员暂停，请使用确定性方案工具")
            question = str(data.get("message", "")).strip()
            if not question:
                return self._err(400, "问题不能为空")
            transcript = STORE.transcript_for(user)
            cid = data.get("curriculum_id") or transcript.get("curriculum_id")
            cur = STORE.cur_by_id.get(cid)
            if data.get("simulate") and cur and transcript.get("curriculum_id") != cur["id"]:
                transcript = simulate_transcript_for(cur, transcript)
            context = data.get("context") or {}
            if not isinstance(context, dict):
                return self._err(400, "对话上下文格式无效")
            if context.get("teaching_rows"):
                cur = STORE.cur_by_id.get(cid)
                if not cur:
                    return self._err(400, "当前培养方案不存在")
                try:
                    teaching_sections(context["teaching_rows"], [c for c in cur["courses"] if not c["bucket"]], SLOT_TIMES)
                except ValueError as error:
                    return self._err(400, str(error))
            if data.get("stream"):
                try:
                    return self._stream_ai_events(user, question, cid, context, transcript)
                except Exception as e:
                    import traceback
                    traceback.print_exc()
                    return self._err(500, f"Agent 流式执行失败：{type(e).__name__}")
            try:
                result = AGENT.answer(user, question, cid, context, transcript)
            except Exception as e:
                import traceback
                traceback.print_exc()
                return self._err(500, f"Agent 执行失败：{type(e).__name__}。可先用确定性的“去生成方案”入口，或重试。")
            item = ai_log(user, question, result)
            return self._json(200, {**result, "log_id": item["id"]})
        if path == "/api/student/reviews":
            user = self._auth("student", check_csrf=True)
            if not user:
                return
            data = self._body()
            if data is None:
                return
            course = str(data.get("course") or "").strip()[:60]
            content = str(data.get("content") or "").strip()[:300]
            try:
                rating = int(data.get("rating", 5))
            except (TypeError, ValueError):
                return self._err(400, "评分必须是 1–5 的整数")
            if not course:
                return self._err(400, "请填写课程名称")
            if not 1 <= rating <= 5:
                return self._err(400, "评分需在 1–5 星之间")
            if len(content) < 4:
                return self._err(400, "评价内容至少填写 4 个字")
            item = {
                "id": "rv-" + secrets.token_hex(4),
                "course": course,
                "rating": rating,
                "content": content,
                "author": f"{user.get('name') or '学生'}（演示）",
                "created": datetime.now().strftime("%Y-%m-%d"),
                "status": "pending",
            }
            with LOCK:
                STORE.state.setdefault("custom_reviews", []).insert(0, item)
                STORE.save()
                STORE.audit(user["id"], "发布课程口碑", item["id"], f"{course} · {rating}★")
            return self._json(201, {"review": item})
        if path == "/api/auth/login":
            data = self._body()
            if data is None:
                return
            uid = str(data.get("username", "")).strip()[:64]
            pwd = str(data.get("password", ""))[:256]
            role = data.get("role", "student")
            if PUBLIC_DEMO and role == "admin":
                return self._err(403, "公开演示关闭了管理员入口")
            ip = self.client_address[0] if self.client_address else "unknown"
            if not rate_limit_check("ip:" + ip, LOGIN_MAX_IP) or not rate_limit_check("user:" + uid, LOGIN_MAX_USER):
                return self._err(429, "登录尝试过多，请 10 分钟后再试")
            pool = STORE.users.get("admins" if role == "admin" else "students", [])
            user = next((u for u in pool if u.get("id") == uid and password_ok(u, pwd)), None)
            if not user:
                rate_limit_hit("ip:" + ip)
                rate_limit_hit("user:" + uid)
                return self._err(401, "账号或密码错误（演示账号见登录页）")
            token = secrets.token_hex(24)
            public = {k: v for k, v in user.items() if k not in ("password", "password_hash")}
            with LOCK:
                SESSIONS[token] = {"user": public, "exp": time.time() + SESSION_TTL,
                                   "created": time.time(), "csrf": secrets.token_hex(18)}
                _save_sessions()
            return self._json(200, {"token": token, "user": public,
                                    "expires_in": SESSION_TTL, "csrf": SESSIONS[token]["csrf"]})
        if path == "/api/auth/logout":
            auth = self.headers.get("Authorization", "")
            if auth.startswith("Bearer "):
                with LOCK:
                    SESSIONS.pop(auth[7:], None)
                    _save_sessions()
            return self._json(200, {"ok": True})
        if path == "/api/student/course-check":
            user = self._auth("student", check_csrf=True)
            if not user:
                return
            data = self._body()
            if data is None:
                return
            category_id = data.get("category_id")
            queries = data.get("candidates")
            if (not isinstance(category_id, str) or not isinstance(queries, list)
                    or not 1 <= len(queries) <= 2
                    or any(not isinstance(q, str) or not 1 <= len(q.strip()) <= 80 for q in queries)):
                return self._err(400, "请选择一个学分类别，并填写一至两门课程名称或编号")
            transcript = STORE.transcript_for(user)
            req_cid = data.get("curriculum_id") or transcript.get("curriculum_id")
            cur = STORE.cur_by_id.get(req_cid)
            if not cur:
                return self._err(404, "培养方案不存在")
            if data.get("simulate") and transcript.get("curriculum_id") != cur["id"]:
                transcript = simulate_transcript_for(cur, transcript)
            try:
                result = compare_course_credits(cur, transcript, category_id, [q.strip() for q in queries])
            except ValueError as e:
                return self._err(400, str(e))
            return self._json(200, result)
        if path == "/api/student/plan/replacements":
            user = self._auth("student", check_csrf=True)
            if not user:
                return
            data = self._body()
            if data is None:
                return
            plan = data.get("plan")
            cid = plan.get("curriculum_id") if isinstance(plan, dict) else None
            cur = STORE.cur_by_id.get(cid) if isinstance(cid, str) else None
            if not cur:
                return self._err(400, "请先打开有效的培养方案课表")
            transcript = STORE.transcript_for(user)
            if data.get("simulate") and transcript.get("curriculum_id") != cid:
                transcript = simulate_transcript_for(cur, transcript)
            try:
                return self._json(200, timetable_replacements(
                    cur, transcript, plan, data.get("course_id"), data.get("allow_move") is True))
            except (ValueError, KeyError, TypeError, AttributeError) as error:
                return self._err(400, str(error) if isinstance(error, ValueError) else "原课表数据不完整，请重新生成")
        if path in ("/api/student/plan", "/api/student/plan/ics"):
            user = self._auth("student", check_csrf=True)
            if not user:
                return
            data = self._body()
            if data is None:
                return
            transcript = STORE.transcript_for(user)
            cur = STORE.cur_by_id.get(data.get("curriculum_id") or transcript.get("curriculum_id"))
            if not cur:
                return self._err(404, "培养方案不存在")
            if data.get("simulate") and transcript.get("curriculum_id") != cur["id"]:
                transcript = simulate_transcript_for(cur, transcript)
            mode = data.get("mode", "curriculum")
            if mode not in MODE_LABELS:
                return self._err(400, "未知选课模式")
            try:
                target = int(data.get("target_semester", 6))
            except (TypeError, ValueError):
                return self._err(400, "目标学期必须是整数")
            try:
                budget = int(data.get("budget"))
            except (TypeError, ValueError):
                budget = None
            exact = data.get("exact_plan") if path.endswith("/ics") else None
            if exact is not None:
                catalog = {c["id"]: c for c in cur["courses"] if not c.get("bucket")}
                try:
                    meetings = schedule_snapshot(exact, catalog)
                    categories = {c["id"]: c["name"] for c in cur["categories"]}
                    sessions = []
                    for cid, group in meetings.items():
                        for item in group:
                            start = SLOT_TIMES[item["slot"]].partition("–")[0]
                            end = SLOT_TIMES[item["end_slot"]].partition("–")[2]
                            sessions.append({**item, "time": f"{start}–{end}" if end else start,
                                             "name": catalog[cid]["name"],
                                             "category_name": categories[catalog[cid]["category_id"]],
                                             "room": str(item.get("room") or "")[:200]})
                    plan = {"curriculum_id": cur["id"], "target_semester": target,
                            "schedule_source": exact.get("schedule_source"), "sessions": sessions}
                except ValueError as error:
                    return self._err(400, str(error))
            else:
                try:
                    plan = build_plan(
                        cur, transcript, mode, target, budget,
                        excluded_slots=data.get("excluded_slots"), excluded_days=data.get("excluded_days"),
                        allow_exception_course_ids=data.get("allow_exception_course_ids"),
                        include_makeup=bool(data.get("include_makeup")), locked_course_ids=data.get("locked_course_ids"),
                        excluded_course_ids=data.get("excluded_course_ids"), added_course_ids=data.get("added_course_ids"),
                        teaching_rows=data.get("teaching_rows", ""), day_slots=data.get("day_slots"),
                        preferred_slots=data.get("preferred_slots"),
                        teaching_sections_data=data.get("teaching_sections_data"),
                        timetable_label=str(data.get("timetable_label") or "")[:80],
                    )
                except ValueError as error:
                    return self._err(400, str(error))
            if path == "/api/student/plan":
                return self._json(200, plan)
            try:
                first = date.fromisoformat(data.get("week_start", ""))
                weeks = int(data.get("weeks", 1))
                if first.weekday() != 0 or not 1 <= weeks <= 30:
                    raise ValueError
                first - timedelta(days=1)
                first + timedelta(days=210)
            except (TypeError, ValueError, OverflowError):
                return self._err(400, "请选择起始周的周一，周数填 1–30")
            return self._send(200, plan_to_ics(plan, first, weeks), "text/calendar; charset=utf-8", {
                "Content-Disposition": 'attachment; filename="luojia-plan.ics"'})
        if path in ("/api/student/transcript/entry", "/api/student/transcript/import"):
            user = self._auth("student", check_csrf=True)
            if not user:
                return
            data = self._body()
            if data is None:
                return
            transcript = STORE.transcript_for(user)
            cur = STORE.cur_by_id.get(transcript.get("curriculum_id")) or STORE.curricula[0]
            incoming = data.get("entries") if path.endswith("/import") else [data]
            if not isinstance(incoming, list) or not incoming or len(incoming) > 200:
                return self._err(400, "一次需导入 1–200 条记录")
            entries = list(transcript.get("entries", []))
            if path.endswith("/import") and data.get("replace"):
                entries = []
            added = 0
            for row in incoming:
                if not isinstance(row, dict):
                    return self._err(400, "每条记录必须是对象")
                try:
                    item = transcript_entry(cur, row)
                except ValueError as e:
                    return self._err(400, str(e))
                # 同一课程 + 同一学期视为更新，避免重复累计
                pos = next((i for i, e in enumerate(entries)
                            if e.get("course_id") and e.get("course_id") == item.get("course_id")
                            and e.get("semester") == item.get("semester")), None)
                if pos is None:
                    entries.append(item)
                else:
                    item["id"] = entries[pos].get("id") or item["id"]
                    entries[pos] = item
                added += 1
            transcript["entries"] = entries
            STORE.save_transcript(user, transcript)
            STORE.audit(user["id"], "更新成绩单", user["id"], f"{added} 条记录")
            return self._json(200, {"ok": True, "added": added, "entries": entries,
                                    "summary": student_curriculum(cur, transcript)["totals"]})
        if path == "/api/admin/courses":
            user = self._auth("admin", check_csrf=True)
            if not user:
                return
            data = self._body()
            if data is None:
                return
            cur = STORE.cur_by_id.get(data.get("curriculum_id"))
            if not cur:
                return self._err(400, "请选择有效的培养方案")
            if data.get("category_id") not in {c["id"] for c in cur["categories"]}:
                return self._err(400, "课程类别不属于该培养方案")
            name = str(data.get("name", "")).strip()
            if not name:
                return self._err(400, "课程名称不能为空")
            try:
                credits = float(data.get("credits", 2))
                hours = int(data.get("hours", 32))
                semester = int(data.get("semester", 1))
            except (TypeError, ValueError):
                return self._err(400, "学分、学时或学期格式不正确")
            if not 0.5 <= credits <= 10 or not 8 <= hours <= 400:
                return self._err(400, "学分需在 0.5–10，学时需在 8–400")
            if semester not in range(1, 9):
                return self._err(400, "学期需在 1–8 之间")
            raw_required = data.get("required", False)
            if isinstance(raw_required, str):
                required = raw_required.strip().lower() in ("1", "true", "yes", "on")
            else:
                required = bool(raw_required)
            item = {"id": "custom-" + secrets.token_hex(4), "curriculum_id": cur["id"],
                    "name": name, "category_id": data["category_id"], "credits": credits,
                    "hours": hours, "semesters": [semester],
                    "required": required,
                    "note": str(data.get("note", "管理员新增课程")).strip() or "管理员新增课程"}
            with LOCK:
                STORE.state["custom_courses"].append(item)
                STORE.audit(user["id"], "新增课程", item["id"], f"{cur['major']} / {name} / {credits} 学分")
            return self._json(201, {"course": item})
        if path == "/api/admin/ai/eval":
            user = self._auth("admin", check_csrf=True)
            if not user:
                return
            report = run_ai_eval()
            STORE.audit(user["id"], "运行 AI 评测", "ai-eval", f"{report['passed']}/{report['total']} 通过")
            return self._json(200, report)
        if path == "/api/admin/ai/config":
            user = self._auth("admin", check_csrf=True)
            if not user:
                return
            data = self._body()
            if data is None:
                return
            if data.get("reset_local"):
                with LOCK:
                    if os.path.exists(AI_CONFIG_FILE):
                        os.remove(AI_CONFIG_FILE)
                    STORE.audit(user["id"], "切换 AI 运行模式", "ai-config", "恢复本地规则 Agent 模式")
                return self._json(200, ai_public_status())
            base_url = str(data.get("base_url") or "").strip().rstrip("/")
            model = str(data.get("model") or "").strip()
            wire_api = str(data.get("wire_api") or "chat_completions").strip()
            preset = str(data.get("preset") or "").strip()
            if not base_url or not model:
                return self._err(400, "Base URL 和模型名称不能为空")
            parsed = urlparse(base_url)
            if parsed.scheme not in ("http", "https") or not parsed.netloc:
                return self._err(400, "Base URL 必须是合法的 http:// 或 https:// 地址")
            if wire_api not in ("chat_completions", "responses"):
                return self._err(400, "接口协议仅支持 chat_completions 或 responses")
            prev = load_runtime_ai_config()
            if data.get("clear_key"):
                api_key = ""
            elif str(data.get("api_key") or "").strip():
                api_key = str(data["api_key"]).strip()
            else:
                api_key = prev.get("api_key", "")
            with LOCK:
                save_runtime_ai_config({
                    "preset": preset,
                    "base_url": base_url,
                    "model": model,
                    "wire_api": wire_api,
                    "api_key": api_key,
                    "updated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                })
                STORE.audit(user["id"], "更新 AI 模型配置", "ai-config",
                            f"{preset or 'custom'} / {model} ({wire_api})")
            return self._json(200, ai_public_status())
        if path == "/api/admin/ai/test":
            user = self._auth("admin", check_csrf=True)
            if not user:
                return
            data = self._body()
            if data is None:
                return
            override = {
                "base_url": data.get("base_url"),
                "model": data.get("model"),
                "wire_api": data.get("wire_api"),
                "api_key": data.get("api_key"),
            }
            res = test_model_connection(override)
            STORE.audit(user["id"], "测试 AI 模型连接", "ai-test",
                        f"{res.get('model') or '-'} · {'成功' if res.get('ok') else '失败'}")
            return self._json(200, res)
        if path == "/api/admin/ai/toggle":
            user = self._auth("admin", check_csrf=True)
            if not user:
                return
            data = self._body()
            if data is None:
                return
            enabled = bool(data.get("enabled", True))
            with LOCK:
                STORE.state["ai_enabled"] = enabled
                STORE.save()
                STORE.audit(user["id"], "切换 AI 助手", "ai", "启用" if enabled else "暂停")
            return self._json(200, {"ok": True, "enabled": enabled})
        if path.startswith("/api/admin/reviews/") and path.endswith("/status"):
            user = self._auth("admin", check_csrf=True)
            if not user:
                return
            rid = path[len("/api/admin/reviews/"):-len("/status")]
            data = self._body()
            if data is None:
                return
            status = data.get("status")
            if status not in ("approved", "pending", "rejected"):
                return self._err(400, "审核状态不合法")
            if not any(r["id"] == rid for r in STORE.reviews()):
                return self._err(404, "口碑不存在")
            with LOCK:
                STORE.state["reviews"][rid] = status
                STORE.audit(user["id"], "审核口碑", rid, f"状态改为 {status}")
            return self._json(200, {"ok": True, "status": status})
        return self._err(404, "接口不存在")

    def do_PUT(self):
        if not self._same_origin():
            return self._err(403, "跨站请求被拒绝")
        path = urlparse(self.path).path
        user = self._auth("admin", check_csrf=True)
        if not user:
            return
        data = self._body()
        if data is None:
            return
        if path.startswith("/api/admin/curricula/"):
            cid = path.rsplit("/", 1)[-1]
            cur = STORE.cur_by_id.get(cid)
            if not cur:
                return self._err(404, "培养方案不存在")
            status = data.get("status")
            if status not in ("verified", "needs_review"):
                return self._err(400, "状态只能是 verified 或 needs_review")
            label = "已核对" if status == "verified" else "部分待核实"
            with LOCK:
                STORE.state["curricula"][cid] = {"status": status, "status_label": label}
                STORE.audit(user["id"], "更新方案状态", cid, f"状态改为 {label}")
            return self._json(200, {"ok": True, "status": status, "status_label": label})
        if path.startswith("/api/admin/courses/"):
            key = unquote(path[len("/api/admin/courses/"):])
            rows = {r["key"]: r for r in STORE.catalog()}
            row = rows.get(key)
            if not row:
                return self._err(404, "课程不存在")
            allowed = {}
            if "name" in data:
                name = str(data["name"]).strip()
                if not name:
                    return self._err(400, "课程名称不能为空")
                allowed["name"] = name
            if "credits" in data:
                try:
                    v = float(data["credits"])
                except (TypeError, ValueError):
                    return self._err(400, "学分格式不正确")
                if not 0.5 <= v <= 10:
                    return self._err(400, "学分需在 0.5–10")
                allowed["credits"] = v
            if "hours" in data:
                try:
                    v = int(data["hours"])
                except (TypeError, ValueError):
                    return self._err(400, "学时格式不正确")
                allowed["hours"] = v
            if "note" in data:
                allowed["note"] = str(data["note"])
            if "semesters" in data and isinstance(data["semesters"], list) and data["semesters"]:
                allowed["semesters"] = [int(x) for x in data["semesters"]]
            with LOCK:
                if row.get("custom"):
                    for item in STORE.state["custom_courses"]:
                        if f"{item['curriculum_id']}::{item['id']}" == key:
                            item.update(allowed)
                else:
                    ov = STORE.state["course_overrides"].setdefault(key, {})
                    ov.update(allowed)
                STORE.audit(user["id"], "修改课程", key, f"字段：{', '.join(allowed)}")
            return self._json(200, {"ok": True})
        return self._err(404, "接口不存在")

    def do_DELETE(self):
        if not self._same_origin():
            return self._err(403, "跨站请求被拒绝")
        path = urlparse(self.path).path
        if path.startswith("/api/student/transcript/entry/"):
            if PUBLIC_DEMO:
                return self._err(403, "公开演示中的样例数据只读")
            user = self._auth("student", check_csrf=True)
            if not user:
                return
            rid = unquote(path[len("/api/student/transcript/entry/"):])
            transcript = STORE.transcript_for(user)
            before = len(transcript.get("entries", []))
            transcript["entries"] = [e for e in transcript.get("entries", []) if e.get("id") != rid]
            if len(transcript["entries"]) == before:
                return self._err(404, "成绩记录不存在")
            STORE.save_transcript(user, transcript)
            STORE.audit(user["id"], "删除成绩记录", rid, "学生手动删除")
            return self._json(200, {"ok": True})
        user = self._auth("admin", check_csrf=True)
        if not user:
            return
        if not path.startswith("/api/admin/courses/"):
            return self._err(404, "接口不存在")
        key = unquote(path[len("/api/admin/courses/"):])
        rows = {r["key"]: r for r in STORE.catalog()}
        row = rows.get(key)
        if not row:
            return self._err(404, "课程不存在")
        with LOCK:
            if row.get("custom"):
                STORE.state["custom_courses"] = [x for x in STORE.state["custom_courses"]
                                                 if f"{x['curriculum_id']}::{x['id']}" != key]
            else:
                if key not in STORE.state["deleted_courses"]:
                    STORE.state["deleted_courses"].append(key)
            STORE.audit(user["id"], "删除课程", key, row["name"])
        return self._json(200, {"ok": True})


def main():
    default_port = int(os.environ.get("PORT", "8787") or 8787)
    default_host = os.environ.get("HOST", "0.0.0.0" if os.environ.get("PORT") else "127.0.0.1")
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=default_port)
    ap.add_argument("--host", default=default_host)
    args = ap.parse_args()
    srv = ThreadingHTTPServer((args.host, args.port), Handler)
    print(f"珈途 (LuojiaPath) 已启动: http://{args.host}:{args.port}")
    print("公开演示模式（只读样例）" if PUBLIC_DEMO else "本机开发模式")
    srv.serve_forever()


if __name__ == "__main__":
    main()
