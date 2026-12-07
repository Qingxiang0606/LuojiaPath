# -*- coding: utf-8 -*-
"""珞珈学业智能体 · 工具调用与回答层。

原则：
1. 课程、学分、类别、页码只从确定性数据层取，模型只负责理解与组织解释；
2. 每个回答都带工具轨迹和可点击来源；
3. 在线模型输出经过课程名/页码后校验，不通过则回退本地回答。
"""
import json
import os
import re
import time
import urllib.error
import urllib.request
import unicodedata

SYSTEM_PROMPT = """你是武汉大学“珈途（LuojiaPath）”内置的珞珈 AI 助手，服务武大本科生核对培养方案与选课。
你只能使用工具返回的事实，不得编造课程、学分、类别、页码或政策。
回答用中文，先给结论，再给依据。每个事实尽量写清课程名/类别/学分，并用 [PDF p.X] 标注来源页。
如果工具没有返回某项信息，明确说“方案未收录/待核实”，不要猜。
你不做刷绩点、刷分、保研承诺，也不预测给分；只做官方规则核对与学分规划。"""


def category_group(name):
    """把官方类别映射为稳定的产品分组；官方原名仍保留在主字段。"""
    n = name or ""
    if "通识" in n:
        return "通识教育"
    if "公共基础" in n:
        return "公共基础"
    if "大类平台" in n:
        return "大类平台"
    if "实践" in n:
        return "专业实践"
    if "跨学院" in n:
        return "跨学院"
    if "专业" in n:
        return "专业教育"
    return "其他"


AI_CONFIG_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "real", "ai_config.json")

AI_PRESETS = [
    {
        "id": "whu_public",
        "name": "武大马拉松公共池",
        "base_url": "https://maas.whu.edu.cn/v1",
        "model": "deepseek-flash",
        "wire_api": "responses",
        "needs_key": True,
        "hint": "校内活动免费公共池，需填写活动专属 Key。",
    },
    {
        "id": "zhipu_free",
        "name": "智谱 GLM-4-Flash（免费）",
        "base_url": "https://open.bigmodel.cn/api/paas/v4",
        "model": "glm-4-flash",
        "wire_api": "chat_completions",
        "needs_key": True,
        "hint": "智谱开放平台长期免费轻量模型，注册即可领 Key。",
    },
    {
        "id": "siliconflow",
        "name": "硅基流动 Qwen2.5-7B",
        "base_url": "https://api.siliconflow.cn/v1",
        "model": "Qwen/Qwen2.5-7B-Instruct",
        "wire_api": "chat_completions",
        "needs_key": True,
        "hint": "硅基流动免费/赠送额度模型，兼容 OpenAI 接口。",
    },
    {
        "id": "ollama_local",
        "name": "本机 Ollama（零 Key）",
        "base_url": "http://127.0.0.1:11434/v1",
        "model": "qwen2.5:7b",
        "wire_api": "chat_completions",
        "needs_key": False,
        "hint": "完全免费本地离线运行，需本机已启动 ollama serve。",
    },
]


def _is_local_url(base_url):
    low = (base_url or "").strip().lower()
    return low.startswith("http://127.0.0.1") or low.startswith("http://localhost")


def load_runtime_ai_config():
    try:
        with open(AI_CONFIG_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def save_runtime_ai_config(data):
    os.makedirs(os.path.dirname(AI_CONFIG_FILE), exist_ok=True)
    tmp = AI_CONFIG_FILE + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    os.replace(tmp, AI_CONFIG_FILE)


def model_config():
    rt = load_runtime_ai_config()
    base_url = (rt.get("base_url") or os.environ.get("MODEL_BASE_URL", "")).strip().rstrip("/")
    api_key = (rt.get("api_key") if rt.get("base_url") else "") or os.environ.get("MODEL_API_KEY", "")
    model = (rt.get("model") or os.environ.get("MODEL_NAME", "")).strip()
    wire_api = (rt.get("wire_api") or os.environ.get("MODEL_WIRE_API", "chat_completions")).strip()
    if wire_api not in ("chat_completions", "responses"):
        wire_api = "chat_completions"
    timeout = int(rt.get("timeout") or os.environ.get("MODEL_TIMEOUT", "30") or 30)
    return {
        "preset": rt.get("preset", ""),
        "base_url": base_url,
        "api_key": api_key,
        "model": model,
        "wire_api": wire_api,
        "timeout": max(5, min(90, timeout)),
    }


def model_status():
    cfg = model_config()
    local_no_key = _is_local_url(cfg["base_url"])
    configured = bool(cfg["base_url"] and cfg["model"] and (cfg["api_key"] or local_no_key))
    key = cfg["api_key"] or ""
    key_hint = f"***{key[-4:]}" if len(key) >= 4 else ("已设置" if key else "")
    return {
        "configured": configured,
        "mode": "online" if configured else "local",
        "model": cfg["model"] or "local-rule-agent",
        "preset": cfg["preset"],
        "base_url": cfg["base_url"],
        "wire_api": cfg["wire_api"],
        "base_url_set": bool(cfg["base_url"]),
        "key_set": bool(key),
        "key_hint": key_hint,
        "label": f"在线模型 · {cfg['model']}" if configured else "本地规则 Agent（未配置在线模型）",
        "presets": AI_PRESETS,
    }


def _strip_thinking(text):
    cleaned = re.sub(r"<think>[\s\S]*?</think>", "", str(text or ""), flags=re.I)
    cleaned = re.sub(r"<think>[\s\S]*$", "", cleaned, flags=re.I)
    return cleaned.strip()


def _extract_responses_text(data):
    """只提取最终助手回复正文，严格跳过 reasoning / thinking 块。"""
    if isinstance(data.get("output_text"), str) and data["output_text"].strip():
        return _strip_thinking(data["output_text"])
    parts = []
    for item in data.get("output") or []:
        if not isinstance(item, dict):
            continue
        item_type = str(item.get("type") or "").lower()
        if item_type in ("reasoning", "thinking", "thought", "summary"):
            continue
        if item_type and item_type != "message":
            continue
        if not item_type and item.get("role") not in (None, "assistant"):
            continue
        for c in item.get("content") or []:
            if not isinstance(c, dict):
                continue
            c_type = str(c.get("type") or "").lower()
            if c_type in ("reasoning", "reasoning_text", "thinking", "thought", "summary_text"):
                continue
            if c_type and c_type not in ("output_text", "text"):
                continue
            if isinstance(c.get("text"), str):
                parts.append(c["text"])
    return _strip_thinking("".join(parts))


def _call_model(messages, cfg, max_tokens=2400):
    wire = cfg.get("wire_api") or "chat_completions"
    headers = {"Content-Type": "application/json"}
    if cfg.get("api_key"):
        headers["Authorization"] = "Bearer " + cfg["api_key"]
    elif not _is_local_url(cfg.get("base_url")):
        raise RuntimeError("未设置 API Key")

    def post_json(url, body_obj):
        payload = json.dumps(body_obj, ensure_ascii=False).encode("utf-8")
        req = urllib.request.Request(url, data=payload, method="POST", headers=headers)
        with urllib.request.urlopen(req, timeout=cfg.get("timeout", 30)) as resp:
            return json.loads(resp.read().decode("utf-8"))

    if wire == "responses":
        url = cfg["base_url"] + "/responses"
        system_msg = "\n".join(m["content"] for m in messages if m.get("role") == "system")
        user_msg = "\n\n".join(m["content"] for m in messages if m.get("role") != "system")
        body_obj = {
            "model": cfg["model"],
            "instructions": system_msg,
            "input": user_msg,
            "max_output_tokens": max_tokens,
            "reasoning": {"effort": "none"},
            "store": False,
        }
        try:
            data = post_json(url, body_obj)
        except urllib.error.HTTPError as e:
            if e.code in (400, 422):
                body_obj.pop("reasoning", None)
                data = post_json(url, body_obj)
            else:
                raise
        content = _extract_responses_text(data)
        if not content:
            raise RuntimeError("Responses 模型返回空文本")
        return content

    url = cfg["base_url"] + "/chat/completions"
    body_obj = {
        "model": cfg["model"],
        "messages": messages,
        "temperature": 0.2,
        "max_tokens": max_tokens,
    }
    data = post_json(url, body_obj)
    choices = data.get("choices") or []
    if not choices:
        raise RuntimeError("模型返回为空")
    content = choices[0].get("message", {}).get("content", "")
    if isinstance(content, list):
        content = "".join(x.get("text", "") for x in content if isinstance(x, dict))
    content = _strip_thinking(content)
    if not content:
        raise RuntimeError("模型返回空文本")
    return content


def _iter_responses_deltas(resp_iter):
    """解析 OpenAI Responses SSE 流，只产出来自助手正文的文本增量。"""
    cur_event = ""
    for raw_line in resp_iter:
        line = raw_line.decode("utf-8", errors="ignore") if isinstance(raw_line, (bytes, bytearray)) else str(raw_line)
        line = line.rstrip("\r\n")
        if not line:
            cur_event = ""
            continue
        if line.startswith("event:"):
            cur_event = line[6:].strip()
            continue
        if not line.startswith("data:"):
            continue
        payload = line[5:].strip()
        if not payload or payload == "[DONE]":
            continue
        try:
            obj = json.loads(payload)
        except Exception:
            continue
        ev_type = str(obj.get("type") or cur_event or "")
        if ev_type == "response.output_text.delta":
            delta = obj.get("delta")
            if isinstance(delta, str) and delta:
                yield delta
        elif ev_type == "response.completed":
            resp_obj = obj.get("response")
            if isinstance(resp_obj, dict):
                fallback_text = _extract_responses_text(resp_obj)
                if fallback_text:
                    yield ("__COMPLETED__", fallback_text)


def _iter_chat_deltas(resp_iter):
    """解析 OpenAI Chat Completions SSE 流，只产出正文字段并过滤 <think>...</think>。"""
    in_think = False
    buf = ""
    for raw_line in resp_iter:
        line = raw_line.decode("utf-8", errors="ignore") if isinstance(raw_line, (bytes, bytearray)) else str(raw_line)
        line = line.strip()
        if not line.startswith("data:"):
            continue
        payload = line[5:].strip()
        if not payload or payload == "[DONE]":
            continue
        try:
            obj = json.loads(payload)
        except Exception:
            continue
        choices = obj.get("choices") or []
        if not choices:
            continue
        delta = choices[0].get("delta") or {}
        piece = delta.get("content")
        if not isinstance(piece, str) or not piece:
            continue
        buf += piece
        while buf:
            if in_think:
                end = buf.lower().find("</think>")
                if end >= 0:
                    buf = buf[end + 8:]
                    in_think = False
                else:
                    if len(buf) > 12:
                        buf = buf[-12:]
                    break
            else:
                start = buf.lower().find("<think>")
                if start >= 0:
                    if start > 0:
                        yield buf[:start]
                    buf = buf[start + 7:]
                    in_think = True
                else:
                    # 保留尾部最多 7 个字符以防截断 "<think>"
                    if len(buf) > 7:
                        yield buf[:-7]
                        buf = buf[-7:]
                    break
    if not in_think and buf:
        yield buf


def _stream_model(messages, cfg, max_tokens=2400):
    """流式调用在线模型并实时 yield 文本增量（不含思考过程）。"""
    wire = cfg.get("wire_api") or "chat_completions"
    headers = {"Content-Type": "application/json"}
    if cfg.get("api_key"):
        headers["Authorization"] = "Bearer " + cfg["api_key"]
    elif not _is_local_url(cfg.get("base_url")):
        raise RuntimeError("未设置 API Key")

    if wire == "responses":
        url = cfg["base_url"] + "/responses"
        system_msg = "\n".join(m["content"] for m in messages if m.get("role") == "system")
        user_msg = "\n\n".join(m["content"] for m in messages if m.get("role") != "system")
        body_obj = {
            "model": cfg["model"],
            "instructions": system_msg,
            "input": user_msg,
            "max_output_tokens": max_tokens,
            "reasoning": {"effort": "none"},
            "stream": True,
            "store": False,
        }
        try:
            req = urllib.request.Request(url, data=json.dumps(body_obj, ensure_ascii=False).encode("utf-8"),
                                         method="POST", headers=headers)
            resp = urllib.request.urlopen(req, timeout=cfg.get("timeout", 30))
        except urllib.error.HTTPError as e:
            if e.code in (400, 422):
                body_obj.pop("reasoning", None)
                req = urllib.request.Request(url, data=json.dumps(body_obj, ensure_ascii=False).encode("utf-8"),
                                             method="POST", headers=headers)
                resp = urllib.request.urlopen(req, timeout=cfg.get("timeout", 30))
            else:
                raise
        emitted = 0
        with resp:
            for item in _iter_responses_deltas(resp):
                if isinstance(item, tuple) and item[0] == "__COMPLETED__":
                    if emitted == 0:
                        emitted += len(item[1])
                        yield item[1]
                    continue
                emitted += len(item)
                yield item
        if emitted == 0:
            raise RuntimeError("Responses 流式响应为空")
        return

    url = cfg["base_url"] + "/chat/completions"
    body_obj = {
        "model": cfg["model"],
        "messages": messages,
        "temperature": 0.2,
        "max_tokens": max_tokens,
        "stream": True,
    }
    req = urllib.request.Request(url, data=json.dumps(body_obj, ensure_ascii=False).encode("utf-8"),
                                 method="POST", headers=headers)
    emitted = 0
    with urllib.request.urlopen(req, timeout=cfg.get("timeout", 30)) as resp:
        for chunk in _iter_chat_deltas(resp):
            if chunk:
                emitted += len(chunk)
                yield chunk
    if emitted == 0:
        raise RuntimeError("Chat 流式响应为空")


def test_model_connection(override_cfg=None):
    cfg = dict(model_config())
    if isinstance(override_cfg, dict):
        for k in ("base_url", "api_key", "model", "wire_api"):
            if override_cfg.get(k):
                cfg[k] = str(override_cfg[k]).strip()
        cfg["base_url"] = cfg["base_url"].rstrip("/")
    if not cfg["base_url"] or not cfg["model"]:
        return {"ok": False, "error": "请填写 Base URL 和模型名称"}
    if not cfg["api_key"] and not _is_local_url(cfg["base_url"]):
        return {"ok": False, "error": "云端模型需要填写 API Key"}
    t0 = time.perf_counter()
    try:
        reply = _call_model([
            {"role": "system", "content": "只回复 OK 两个字母。"},
            {"role": "user", "content": "连通性测试，请回复 OK。"},
        ], cfg, max_tokens=128)
        ms = int((time.perf_counter() - t0) * 1000)
        return {"ok": True, "latency_ms": ms, "model": cfg["model"], "reply_preview": reply[:80]}
    except urllib.error.HTTPError as e:
        ms = int((time.perf_counter() - t0) * 1000)
        return {"ok": False, "latency_ms": ms, "model": cfg["model"], "error": f"HTTP {e.code} 请求失败"}
    except Exception as e:
        ms = int((time.perf_counter() - t0) * 1000)
        return {"ok": False, "latency_ms": ms, "model": cfg["model"], "error": f"{type(e).__name__}: {str(e)[:120]}"}


class AcademicAgent:
    def __init__(self, store, student_curriculum_fn, build_plan_fn, policy_fn, mode_labels,
                 page_text=None, page_snippet_fn=None, slot_times=None, replacement_fn=None):
        self.store = store
        self.student_curriculum = student_curriculum_fn
        self.build_plan = build_plan_fn
        self.policy_fn = policy_fn
        self.mode_labels = mode_labels
        self.page_text = page_text or {}
        self.page_snippet = page_snippet_fn or (lambda pdf, page, needle="": "")
        self.slot_times = slot_times or []
        self.replacement_fn = replacement_fn

    # ------------------------------------------------------------ tools
    def _cur_from_question(self, question):
        """问题里点名了别的专业/学院时，切到对应方案，而不是硬答当前方案。"""
        q = question or ""
        best = None
        for c in self.store.curricula:
            major = c.get("major") or ""
            college = c.get("college") or ""
            if major and major in q:
                score = len(major)
            elif college and college in q:
                score = len(college)
            elif len(major) >= 3 and major[:3] in q:
                score = 3
            else:
                continue
            if best is None or score > best[0]:
                best = (score, c)
        return best[1] if best else None

    def _cur(self, curriculum_id):
        cur = self.store.cur_by_id.get(curriculum_id)
        if cur:
            return cur
        cur = self.store.cur_by_id.get(self.store.transcript.get("curriculum_id"))
        return cur or self.store.curricula[0]

    def _context(self, cur, transcript=None):
        sc = self.student_curriculum(cur, transcript or self.store.transcript)
        gaps = [c for c in sc["categories"] if c["remaining"] > 0]
        return sc, gaps

    def _citation_plan(self, cur):
        return {
            "label": f"{cur['college']} {cur['major']}培养方案 · {cur['source']['pages']}",
            "pdf": cur["source"]["pdf"],
            "page": None,
            "kind": "curriculum",
        }

    def _citation_course(self, cur, course):
        page = course.get("source_page")
        return {
            "label": f"{course['name']} · PDF p.{page or '—'}",
            "pdf": cur["source"]["pdf"],
            "page": page,
            "kind": "course",
            "course_id": course.get("id"),
            "snippet": self.page_snippet(cur["source"]["pdf"], page, course["name"]) if page else "",
        }

    def _tool_gaps(self, cur, transcript=None):
        sc, gaps = self._context(cur, transcript)
        data = [{
            "name": c["name"], "group": c.get("group") or category_group(c["name"]),
            "required": c["required"], "earned": c["earned"],
            "in_progress": c["in_progress"], "remaining": c["remaining"],
            "state": c["state"], "note": c.get("note", ""),
        } for c in sc["categories"]]
        return {
            "name": "get_category_gaps",
            "label": "读取成绩单与官方分类缺口",
            "detail": f"已核对 {len(data)} 个官方类别，{len(gaps)} 个仍有缺口",
            "data": {"categories": data, "gaps": [g for g in data if g["remaining"] > 0],
                     "totals": sc["totals"], "source": sc["source"]},
        }

    def parse_time_preference(self, question):
        """Interpret common scheduling clauses without an extra model request."""
        from timetable import DAYS

        excluded, excluded_days, per_day, preferred = set(), set(), {}, set()
        day_pattern = r"(?:周|星期)([一二三四五六日天])"
        raw_clauses = re.split(r"[，,；;。！？]|而且|并且|但是|同时|(?<=.)(?=尽量|最好|优先)",
                               re.sub(r"\s+", "", question or ""))
        merged_clauses = []
        for clause in raw_clauses:
            if not clause:
                continue
            if merged_clauses and re.match(r"^(?:尽量|最好)", clause) and not re.search(r"(?:第?\d{1,2}节|早[八8]|0?8[:：]00|八点|8点|上午|早上|早晨|下午|晚上|夜间|晚课|周|星期|周末|工作日)", clause):
                merged_clauses[-1] += clause
            else:
                merged_clauses.append(clause)
        for clause in merged_clauses:
            days = {"周" + day.replace("天", "日") for day in re.findall(day_pattern, clause)}
            if "周末" in clause:
                days.update(("周六", "周日"))
            if "工作日" in clause:
                days.update(DAYS[:5])
            slots = {int(n) - 1 for n in re.findall(r"第?(\d{1,2})节", clause) if 1 <= int(n) <= 14}
            if re.search(r"早[八8]|0?8[:：]00|八点|8点|第一节", clause):
                slots.add(0)
            if not slots:
                for pattern, series in ((r"上午|早上|早晨", range(5)), (r"下午", range(5, 10)),
                                        (r"晚上|夜间|晚课", range(10, 14))):
                    if re.search(pattern, clause):
                        slots.update(series)
            negative = re.search(r"不想|不要|不能|别|避开|避|排除|不上|拒绝|不行|不排|不选|不愿|不(?!是)|无|免|少|没空|留空|空出来", clause)
            soft = re.search(r"尽量|最好|优先|偏好", clause)
            if days and re.search(r"只能|仅能|只在|仅在|只(?:能)?安排", clause):
                excluded_days.update(set(DAYS) - days)
            elif soft and slots and not days:
                preferred.update(set(range(14)) - slots if negative else slots)
            elif negative:
                if days and slots:
                    for day in days:
                        per_day.setdefault(day, set()).update(slots)
                elif days:
                    excluded_days.update(days)
                else:
                    excluded.update(slots)
            elif soft and slots:
                preferred.update(slots)
        if not (excluded or excluded_days or per_day or preferred):
            return None
        return {"excluded_slots": sorted(excluded), "excluded_days": [day for day in DAYS if day in excluded_days],
                "day_slots": {day: sorted(per_day[day]) for day in DAYS if day in per_day},
                "preferred_slots": sorted(preferred)}

    def _tool_plan(self, cur, question, transcript=None, previous=None,
                   excluded_slots=None, excluded_days=None, allow_exception_course_ids=None,
                   day_slots=None, preferred_slots=None, teaching_rows="", teaching_semester=None,
                   teaching_sections_data=None, timetable_label=""):
        previous = previous or {}
        include_makeup = bool(re.search(r"(补修|重修|补课|补齐旧课)", question))
        target = previous.get("target_semester")
        target = target if type(target) is int and 1 <= target <= 8 else 6
        cn_sem_map = {
            "大一上": 1, "大一下": 2, "大二上": 3, "大二下": 4,
            "大三上": 5, "大三下": 6, "大四上": 7, "大四下": 8,
            "一": 1, "二": 2, "三": 3, "四": 4, "五": 5, "六": 6, "七": 7, "八": 8,
        }
        m = re.search(r"第\s*([1-8])\s*学期", question) or re.search(r"([1-8])\s*学期", question)
        m_cn = re.search(r"(大[一二三四][上下])(?:学期)?", question) or re.search(r"第\s*([一二三四五六七八])\s*学期", question)
        semester_assumed = not m and not m_cn and previous.get("target_semester") is None
        if m:
            target = int(m.group(1))
        elif m_cn:
            target = cn_sem_map[m_cn.group(1)]
        # 点名“补修/重修某门课”时，按这门课的官方建议学期出补修预览，
        # 而不是继续用默认第 6 学期把该课漏掉。
        focus_course = self._find_course(cur, question) if include_makeup else None
        if focus_course and focus_course.get("semesters"):
            target = min(focus_course["semesters"])
            semester_assumed = False
        focus = None
        if focus_course:
            rows = (transcript or self.store.transcript).get("entries", [])
            row = next((r for r in rows if r.get("course_id") == focus_course["id"]), None)
            focus = {"id": focus_course["id"], "name": focus_course["name"],
                     "status": (row or {}).get("status") or "not_taken",
                     "grade": (row or {}).get("grade"),
                     "semester": min(focus_course["semesters"]),
                     "page": focus_course.get("source_page")}
        budget = previous.get("budget")
        budget = budget if type(budget) is int and 6 <= budget <= 30 else 24
        budget_requested = None
        m = re.search(r"(?:学分上限|上限|预算)\s*(?:改成|改为|设为|为|到)?\s*(-?\d{1,2})(?!\d)", question)
        m = m or re.search(r"(?<!\d)(-?\d{1,2})\s*学分", question)
        if m:
            budget_requested = int(m.group(1))
            budget = max(6, min(30, budget_requested))
        mode = previous.get("mode")
        mode = mode if isinstance(mode, str) and mode in self.mode_labels else "gap"
        if re.search(r"先修优先|优先(?:安排|修读)?先修|优先排在较早学期", question):
            mode = "early"
        elif "负荷" in question or "轻松" in question or "少" in question:
            mode = "load"
        elif "缺口" in question or "优先补" in question:
            mode = "gap"
        elif "方案" in question and "缺口" not in question:
            mode = "curriculum"
        use_sections = teaching_sections_data if isinstance(teaching_sections_data, dict) and teaching_sections_data and (teaching_semester is None or teaching_semester == target) else None
        plan = self.build_plan(cur, transcript or self.store.transcript, mode, target, budget,
                               excluded_slots=excluded_slots or [],
                               excluded_days=excluded_days or [],
                               allow_exception_course_ids=allow_exception_course_ids or [],
                               include_makeup=include_makeup, day_slots=day_slots, preferred_slots=preferred_slots,
                               teaching_rows=teaching_rows if (not use_sections and teaching_semester == target) else "",
                               teaching_sections_data=use_sections,
                               timetable_label=timetable_label if use_sections else "")
        if budget_requested is not None:
            plan["budget_requested"] = budget_requested
            plan["budget_adjusted"] = budget_requested != plan.get("budget")
        by_id = {c["id"]: c for c in cur["courses"]}
        issues = []
        seen = set()
        total = 0
        cat_remaining = {c["category_id"]: 0 for c in plan.get("coverage", [])}
        for item in plan["courses"]:
            if item["id"] in seen:
                issues.append(f"课程重复：{item['id']}")
            seen.add(item["id"])
            src = by_id.get(item["id"])
            if not src:
                issues.append(f"课程不存在：{item['id']}")
            else:
                if abs(float(src.get("credits", 0)) - float(item.get("credits", 0))) > 1e-9:
                    issues.append(f"学分不一致：{item['name']}")
                if src.get("category_id") != item.get("category_id"):
                    issues.append(f"类别不一致：{item['name']}")
                if not src.get("source_page"):
                    issues.append(f"缺少来源页：{item['name']}")
            total += float(item.get("credits", 0))
        for item in plan.get("coverage", []):
            cap = float(item.get("gap", 0)) + 1e-9
            planned = float(item.get("planned_course", 0)) + float(item.get("planned_module", 0))
            if planned > cap:
                issues.append(f"类别超排：{item['name']} 计划 {planned:g} > 缺口 {item['gap']:g}")
        if abs(total - float(plan.get("course_credits", total))) > 1e-9:
            issues.append("真实课程学分合计不一致")
        if abs(float(plan.get("selected_credits", 0)) - total - float(plan.get("pending_credits", 0))) > 1e-9:
            issues.append("方案总学分不一致")
        if len(seen) < len(plan["courses"]):
            issues.append("方案存在重复课程")
        return {
            "name": "build_plan",
            "label": f"生成第 {target} 学期方案并校验",
            "detail": f"{len(plan['courses'])} 门 / {plan['selected_credits']} 学分，校验{'通过' if not issues else '未通过'}",
            "data": {"plan": plan, "issues": issues, "target": target, "budget": budget, "mode": mode,
                     "focus": focus, "semester_assumed": semester_assumed},
        }

    COURSE_ALIASES = {
        "习近平新时代中国特色社会主义思想概论": (),
        "习近平概论": ("习近平新时代中国特色社会主义思想概论",),
        "习概": ("习近平新时代中国特色社会主义思想概论",),
        "毛概": ("毛泽东思想和中国特色社会主义理论体系概论",),
        "马原": ("马克思主义基本原理",),
        "思修": ("思想道德与法治",),
        "史纲": ("中国近现代史纲要",),
    }

    def _find_course(self, cur, question):
        """按完整课程名匹配，不再用 3 字片段。

        旧实现把“数据库原理（理论）”里的“（理论”当成片段，命中了
        “Python 语言（理论）”；也会把“金融学”命中“货币金融学”。这里统一
        去掉空格/括号后再做包含匹配，并要求命中长度至少 4 个字符。
        """
        def norm(value):
            return re.sub(r"[\s（）()《》【】\-—·:：,，.。]", "", str(value or "")).lower()

        qn = norm(question)
        if not qn:
            return None
        # 学生常用简称；先把简称展开成官方全名再匹配，避免误报“找不到课程”。
        for short, fulls in self.COURSE_ALIASES.items():
            if short and short in qn:
                for full in fulls:
                    qn = qn.replace(short, norm(full))

        def base_name(name):
            return norm(re.sub(r"（[^）]*）|\([^)]*\)", "", str(name or "")))

        def best_match(courses, other=None):
            best, best_len = None, 0
            for c in courses:
                if c.get("bucket"):
                    continue
                for nn in {norm(c["name"]), base_name(c["name"])}:
                    if len(nn) >= 4 and nn in qn and len(nn) > best_len:
                        best, best_len = c, len(nn)
            if best is None:
                return None
            if other is not None:
                found = dict(best)
                found["_college"] = other["college"]
                found["_major"] = other["major"]
                found["_pdf"] = other["source"]["pdf"]
                found["_curriculum_id"] = other["id"]
                return found
            return best

        found = best_match(cur["courses"])
        if found:
            return found
        if "培养方案" in question:
            return None
        for other in self.store.curricula:
            if other["id"] == cur["id"]:
                continue
            found = best_match(other["courses"], other)
            if found:
                return found
        return None

    def _tool_source(self, cur, question):
        c = self._find_course(cur, question)
        if not c:
            return {
                "name": "get_course_source",
                "label": "检索课程来源",
                "detail": "没有在方案里找到对应课程，回答将标记为待核实",
                "data": {"course": None},
            }
        found_cur = self.store.cur_by_id.get(c.get("_curriculum_id"), cur)
        return {
            "name": "get_course_source",
            "label": "检索课程来源",
            "detail": f"{c['name']} · {found_cur['college']} · PDF p.{c.get('source_page')}",
            "data": {"course": {
                "id": c["id"], "name": c["name"], "credits": c["credits"], "hours": c["hours"],
                "category_name": next((x["name"] for x in found_cur["categories"] if x["id"] == c["category_id"]), c["category_id"]),
                "semesters": c["semesters"], "source_page": c.get("source_page"),
                "note": c.get("note", ""), "required": c.get("required", False),
                "college": found_cur["college"], "major": found_cur["major"],
                "pdf": found_cur["source"]["pdf"], "curriculum_id": found_cur["id"],
            }},
        }

    def _tool_search(self, cur, question):
        terms = [t for t in re.split(r"[\s，。？！,?!、]+", question) if len(t) >= 2]
        rows = []
        seen = set()
        for other in [cur] + [x for x in self.store.curricula if x["id"] != cur["id"]]:
            for c in other["courses"]:
                if c.get("bucket"):
                    continue
                if any(t in c["name"] or t in c.get("note", "") for t in terms):
                    key = (other["college"], c["name"])
                    if key in seen:
                        continue
                    seen.add(key)
                    rows.append({"id": c["id"], "name": c["name"], "credits": c["credits"],
                                 "category_name": next((x["name"] for x in other["categories"] if x["id"] == c["category_id"]), c["category_id"]),
                                 "source_page": c.get("source_page"), "college": other["college"],
                                 "major": other["major"], "pdf": other["source"]["pdf"]})
        rows = rows[:8]
        return {
            "name": "search_courses",
            "label": "检索全校已结构化课程",
            "detail": f"命中 {len(rows)} 门课程",
            "data": {"courses": rows},
        }

    def _tool_transcript(self, cur, transcript):
        bound = transcript.get("curriculum_id") == cur["id"]
        by_id = {c["id"]: c for c in cur["courses"] if not c.get("bucket")}
        rows = []
        for e in transcript.get("entries", []):
            c = by_id.get(e.get("course_id"))
            if not c:
                continue
            rows.append({"course_id": c["id"], "name": c["name"], "credits": c["credits"],
                         "category_id": c["category_id"], "semester": e.get("semester"),
                         "grade": e.get("grade"), "status": e.get("status")})
        return {
            "name": "get_transcript",
            "label": "读取并核对个人成绩记录",
            "detail": f"已读取 {len(rows)} 条与当前方案匹配的成绩记录",
            "data": {"bound": bound, "rows": rows,
                     "current_semester": transcript.get("current_semester"),
                     "student_name": transcript.get("student_name")},
        }

    def _tool_policy(self):
        p = self.policy_fn()
        return {
            "name": "get_policy",
            "label": "读取武汉大学官方成绩规则",
            "detail": "已读取重修与成绩记载原文",
            "data": p,
        }

    def _tool_replacements(self, cur, transcript, current_plan, question, allow_move=False):
        has_plan = (isinstance(current_plan, dict)
                    and current_plan.get("curriculum_id") == cur["id"]
                    and isinstance(current_plan.get("sessions"), list)
                    and len(current_plan["sessions"]) > 0)
        if not has_plan:
            return {
                "name": "find_replacements",
                "label": "核对当前课表并检索无冲突替补",
                "detail": "当前尚未生成可用周课表",
                "data": {"needs_plan": True, "choices": [], "target_course_id": None, "result": None},
            }

        scheduled = [c for c in (current_plan.get("courses") or []) if c.get("scheduled")]
        if not scheduled:
            sched_ids = {s.get("course_id") for s in current_plan["sessions"]}
            scheduled = [c for c in (current_plan.get("courses") or []) if c.get("id") in sched_ids]

        norm = lambda s: re.sub(r"[\s（）()《》「」『』“”\"\-—·:：,，.。]", "", str(s or "")).lower()
        quotes = re.findall(r"[《「『“\"]([^》」』”\"]+)[》」』”\"]", question or "")
        qn = norm(question)
        matches = []
        if quotes:
            qkeys = [norm(x) for x in quotes if norm(x)]
            matches = [c for c in scheduled if any(k in norm(c.get("name")) or norm(c.get("name")) in k for k in qkeys)]
        if not matches:
            for c in scheduled:
                full = norm(c.get("name"))
                base = norm(re.sub(r"（[^）]*）|\([^)]*\)", "", str(c.get("name") or "")))
                if (len(full) >= 2 and full in qn) or (len(base) >= 2 and base in qn):
                    matches.append(c)
        if not matches:
            # 兼容口语简称，如“数据伦理没抢到”匹配“数据伦理与治理”
            stripped_q = re.sub(r"(?:替补|没抢到|没选上|选不上|落选|试换|换掉|换一门|换成别的|替换|帮我找|帮我|请问|这门课|课程|的)", "", qn)
            scored = []
            for c in scheduled:
                fn = norm(c.get("name"))
                for span in range(min(len(fn), len(stripped_q)), 3, -1):
                    hit = any(fn[i:i + span] in stripped_q for i in range(0, len(fn) - span + 1))
                    if hit:
                        scored.append((span, c))
                        break
            if scored:
                top = max(s for s, _ in scored)
                matches = [c for s, c in scored if s == top]

        if len(matches) != 1 or not self.replacement_fn:
            choices = matches if matches else [course for course in scheduled if not course.get("required")]
            return {
                "name": "find_replacements",
                "label": "核对当前课表并检索无冲突替补",
                "detail": f"识别到 {len(choices)} 门候选课程，等待确认具体课程",
                "data": {"needs_plan": False, "choices": choices, "target_course_id": None, "result": None},
            }

        target = matches[0]
        try:
            result = self.replacement_fn(cur, transcript, current_plan, target["id"], allow_move=allow_move)
            opts = result.get("options") or []
            return {
                "name": "find_replacements",
                "label": "核对当前课表并计算最小扰动替补",
                "detail": f"替补「{target['name']}」· 找到 {len(opts)} 个可行方案",
                "data": {"needs_plan": False, "choices": scheduled, "target_course_id": target["id"], "result": result},
            }
        except ValueError as err:
            return {
                "name": "find_replacements",
                "label": "核对当前课表并检索无冲突替补",
                "detail": str(err),
                "data": {"needs_plan": False, "choices": scheduled, "target_course_id": target["id"],
                         "result": None, "error": str(err)},
            }

    def _replacement_answer(self, tool):
        data = tool["data"]
        if data.get("needs_plan"):
            return "目前还没有可替换的周课表。请先在工作台生成一份周课表，我就能帮你按冲突和时间偏好精确找替补。"
        if data.get("error"):
            return f"暂无法基于当前课表计算替补：{data['error']}。请先重新生成一份课表。"
        result = data.get("result")
        if not result:
            choices = data.get("choices") or []
            if not choices:
                return "这份课表目前排的都是必修课。没选上时，可以到教务系统看看其他教学班，或以后再修原课。"
            names = "、".join(c["name"] for c in choices[:6])
            return f"请告诉我你想换掉当前课表里的哪一门课（当前已排：{names}），或直接点击下方按钮确认。"
        if result.get("required_course"):
            return f"《{result['removed']}》是必修课。没选上时，可以到教务系统看看其他教学班，或以后再修这门课。"
        lines = [f"已核对当前课表，**「{result['removed']}」** 属于 **{result['category']}**："]
        if result.get("required_removed"):
            lines.append("- 注意：原课为必修课，替补可先补足同类学分，原必修仍需后续完成。")
        opts = result.get("options") or []
        if not opts:
            reasons = result.get("reasons") or {}
            why = []
            if reasons.get("credits"):
                why.append(f"{reasons['credits']} 门受学分上限或类别缺口限制")
            if reasons.get("no_time"):
                why.append(f"{reasons['no_time']} 门没有满足时间偏好的时段")
            if reasons.get("conflict"):
                why.append(f"{reasons['conflict']} 门与现有课表时段冲突")
            detail = "；".join(why) if why else "同类别当前没有其他可排课程"
            lines.append(f"- 当前条件下暂无无冲突替补（{detail}）。")
            return "\n".join(lines)
        for i, opt in enumerate(opts, 1):
            c = opt["course"]
            mt = opt["meetings"][0] if opt.get("meetings") else {}
            when = "；".join(
                f"{m['day']} 第 {m['slot'] + 1}–{m['end_slot'] + 1} 节"
                + (f"（第 {m['week_label']} 周）" if m.get("week_label") else "")
                for m in opt.get("meetings", [])
            )
            teacher = f" · {mt['teacher']}" if mt.get("teacher") else ""
            room = f" · {mt['room']}" if mt.get("room") else ""
            move = f"（需顺带调整「{opt['move']['before'][0]['name']}」）" if opt.get("move") else "（其余课程完全不动）"
            page = f" [PDF p.{c['source_page']}]" if c.get("source_page") else ""
            lines.append(f"{i}. **{c['name']}**（{c['credits']:g} 学分{teacher}{room}）：{when}，换完后该类还差 {opt['gap_after']:g} 学分{move}{page}")
        lines.append("\n点击下方**「采用替补」**即可一步替换并保留其余课程。")
        return "\n".join(lines)

    # ------------------------------------------------------------ answers
    def _gaps_answer(self, cur, sc, gaps, question=""):
        if question and gaps:
            named = [g for g in gaps if g["name"] in question]
            if named:
                gaps = named
        if sc.get("bound") is False:
            lines = [f"当前查看的是 **{cur['college']} {cur['major']}** 培养方案，但它没有绑定你的成绩单。",
                     "因此这里不能把方案要求说成“你还差多少”，只列出方案结构："]
            for c in cur["categories"]:
                lines.append(f"- **{c['name']}**：要求 {c['required']:g} 学分")
            lines.append("\n如果你要核对个人缺口，请先切回你绑定的方案，或在成绩页确认成绩单归属。")
            return "\n".join(lines)
        if not gaps:
            return f"{cur['major']} 的官方分类已全部满足。\n当前已获 {sc['totals']['earned']} 学分，在修 {sc['totals']['in_progress']} 学分，剩余 {sc['totals']['remaining']} 学分。\n依据：{cur['source']['pages']}。"
        lines = [f"按官方培养方案，{cur['major']} 目前还有 **{len(gaps)} 个类别** 存在学分缺口："]
        for g in gaps:
            lines.append(f"- **{g['name']}**：还差 {g['remaining']} 学分（要求 {g['required']}，已获 {g['earned']}，在修 {g['in_progress']}）")
        totals = sc["totals"]
        lines.append(f"\n整体：已获 {totals['earned']:g} / {totals['required']:g}（{round(totals['completed_ratio'] * 100)}%）；"
                     f"在修 {totals['in_progress']:g}；剩余 {totals['remaining']:g} "
                     f"= {totals['required']:g} − {totals['earned']:g} − {totals['in_progress']:g}（假设在修全部通过）。")
        lines.append(f"依据：{cur['college']} {cur['major']}培养方案 [PDF {cur['source']['pages']}]。")
        lines.append("我建议下一步用‘缺口优先’生成方案，并逐门核对 PDF 页码。")
        return "\n".join(lines)

    def _plan_answer(self, cur, tool):
        plan = tool["data"]["plan"]
        issues = tool["data"]["issues"]
        focus = tool["data"].get("focus")
        if focus and focus.get("status") in ("passed", "in_progress"):
            grade = focus.get("grade")
            grade_text = f"，成绩 {grade:g} 分" if isinstance(grade, (int, float)) else ""
            state = "已经通过" if focus["status"] == "passed" else "正在修读"
            return (f"《{focus['name']}》在你的成绩单里{state}{grade_text}，不需要再补修；"
                    "系统只统计已通过/在修/未修，不做刷分或提分。"
                    "如果你要补的是另一门课，直接说“重修 + 课程名”。")
        lines = []
        if tool["data"].get("semester_assumed"):
            lines.append(f"你没有指定学期，默认按第 {plan['target_semester']} 学期生成；可在下方方案卡切换目标学期。")
        if plan.get("constraint_applied"):
            lines.append(f"已按你的时间偏好：{plan['time_preference']}。课表中不会静默出现这些时段的课程块。")
        suffix = f"，另有 {plan['pending_credits']:g} 学分是待选模块" if plan.get("pending_credits") else ""
        if plan.get("budget_adjusted"):
            req = plan.get("budget_requested")
            if isinstance(req, int) and req > plan["budget"]:
                lines.append(f"你输入的 {req} 学分超出演示上限 30，已按 {plan['budget']} 学分生成。")
            else:
                lines.append(f"你输入的 {req} 学分低于演示下限 6，已按 {plan['budget']} 学分生成，避免生成 0 门课的空方案。")
        if not plan.get("courses"):
            if plan.get("no_target_courses"):
                lines.append(f"第 {plan['target_semester']} 学期在这份培养方案里没有计划内课程；"
                             "系统没有拿更早学期的课来填充，也没有编造课程。"
                             "如果你确实要补修旧课，请明确说“补修”，我再单独列。")
            else:
                lines.append(f"第 {plan['target_semester']} 学期在方案中没有可排的真实课程；"
                             "系统没有编造课程，请检查目标学期或改用其他策略。")
        else:
            lines.append(f"已生成第 {plan['target_semester']} 学期方案，学分上限 {plan['budget']}。"
                         f"已排入 {sum(bool(c.get('scheduled')) for c in plan['courses'])} 门课程、{plan['course_credits']:g} 学分{suffix}。")
        if focus and focus.get("status") == "not_taken":
            page = f"，PDF p.{focus['page']}" if focus.get("page") else ""
            lines.append(f"补修目标：《{focus['name']}》（官方第 {focus['semester']} 学期{page}）。")
        if plan.get("makeup_only"):
            lines.append(f"注意：第 {plan['target_semester']} 学期在方案中没有计划内课程，以下列出的是更早学期的补修课，不是该学期正常开课。")
        if plan.get("transcript_bound") is False:
            lines.append("注意：该方案未绑定你的成绩单，本方案只是方案结构预览，不代表你的个人缺口。")
        if plan.get("excluded_days"):
            lines.append(f"已排除：{'、'.join(plan['excluded_days'])}，这些天不会出现课程块。")

        coverage = plan.get("coverage") or []
        gap_rows = sorted([c for c in coverage if c.get("gap", 0) > 0],
                          key=lambda c: (-c["gap"], c["name"]))
        if gap_rows and plan.get("courses"):
            lines.append("\n为什么按这个顺序补（先看缺口大小，再看有没有可排的真实课程）：")
            for index, row in enumerate(gap_rows, 1):
                size = "缺口最大" if index == 1 else f"缺口第 {index} 大"
                if "跨学院" in row["name"]:
                    why = ("官方方案只给出模块/类别要求，没有具体课程库和开课时间；需要其他学院开课，"
                           "系统不伪造课程与时间，所以排在真实课程之后，先预留学分。")
                elif row.get("remaining_after", 0) > 0:
                    why = (f"{size}；先排入 {row.get('planned_course', 0):g} 学分真实课程，"
                           f"预算内仍差 {row['remaining_after']:g} 学分。")
                else:
                    why = (f"{size}；排入 {row.get('planned_course', 0):g} 学分真实课程、"
                           f"{row.get('planned_module', 0):g} 学分待选模块后补齐。")
                lines.append(f"{index}. **{row['name']}**（差 {row['gap']:g} 学分）：{why}")

        if plan.get("courses"):
            after_by_cat = {row["category_id"]: row.get("remaining_after", 0) for row in coverage}
            by_cid = {}
            for s in plan.get("sessions", []):
                by_cid.setdefault(s["course_id"], []).append(s)
            lines.append("\n每门课补哪类、修完后还差多少：")
            for c in plan["courses"]:
                after = after_by_cat.get(c["category_id"], 0)
                state = "已排入课表" if c.get("scheduled", True) else "未排入，等待你决定是否允许例外"
                sess_list = by_cid.get(c["id"], [])
                extra = ""
                if sess_list and sess_list[0].get("teacher"):
                    s0 = sess_list[0]
                    rm = f" · {s0['room']}" if s0.get("room") else ""
                    extra = f" · {s0['teacher']}{rm}"
                lines.append(f"- {c['name']}（{c['credits']:g} 学分）→ **{c['category_name']}**；{state}{extra}；该类修完后还差 {after:g} 学分")

        if plan.get("practice_items"):
            lines.append("\n另有集中实践/第三学期环节（不占常规周课表节次）：")
            for p_item in plan["practice_items"]:
                page = f" [PDF p.{p_item['source_page']}]" if p_item.get("source_page") else ""
                note = f"（{p_item['note']}）" if p_item.get("note") else ""
                lines.append(f"- **{p_item['name']}**（{p_item['credits']:g} 学分）→ {p_item['category_name']}{note}{page}")

        if plan.get("pending_modules"):
            lines.append("\n待选模块为什么没有具体课名：")
            for item in plan["pending_modules"]:
                lines.append(f"- **{item['category_name']}** {item['credits']:g} 学分：{item.get('deferred_reason') or item.get('reason', '')}")

        if plan.get("exceptions"):
            lines.append(f"\n有 {len(plan['exceptions'])} 门必修课只能排入被你排除的时段，已暂停排入，没有静默放回。"
                         "请在课表弹窗里逐门选择“允许这门课例外”或“这学期不排”。")
        if plan.get("exceptions_used"):
            lines.append(f"经你确认，{len(plan['exceptions_used'])} 门必修课已例外排入被排除时段。")
        if plan.get("module_gaps"):
            lines.append("\n本方案后仍有缺口：" + "；".join(
                f"{g['name']} {g['remaining']:g} 学分" for g in plan["module_gaps"]) + "。")
        if issues:
            lines.append("\n待核对：" + "、".join(issues[:5]))
        return "\n".join(lines)

    def _source_answer(self, cur, tool, question=""):
        c = tool["data"]["course"]
        if not c:
            if "培养方案" in (question or "") or "方案" in (question or ""):
                raw_pages = str(cur['source'].get('pages', '—'))
                page_ref = raw_pages if raw_pages.startswith('p.') else f"p.{raw_pages}"
                return (f"**{cur['college']} {cur['major']}培养方案**的来源是："
                        f"《{cur['source'].get('title', cur['source']['pdf'])}》，"
                        f"PDF {page_ref}。\n"
                        f"- 毕业总学分：{cur['total_credits']:g}\n"
                        f"- 来源文件：{cur['source']['pdf']}\n"
                        "如果你问的是某门课在第几页，请给出完整课程名。")
            return "我没有在这份培养方案里找到对应课程，不能编造页码。请换一个更完整的课程名，或直接在“培养方案 → 课程清单”里搜索。"
        college = c.get("college") or cur["college"]
        major = c.get("major") or cur["major"]
        return (f"**{c['name']}** 在《{college} {major}培养方案》的 **PDF p.{c.get('source_page') or '—'}**。\n"
                f"- 官方类别：{c['category_name']}\n- 学分：{c['credits']}；学时：{c['hours']}\n"
                f"- 建议学期：{'、'.join('第 %s 学期' % s for s in c['semesters'])}\n"
                f"- 属性：{'必修' if c.get('required') else '选修 / 模块'}\n"
                f"点下方来源卡可直接打开 PDF 对应页。")

    def _transcript_answer(self, cur, question, tool):
        data = tool["data"]
        if not data["bound"]:
            return ("当前查看的方案没有绑定你的成绩单，无法回答“我修过/我绩点/我挂过”这类个人问题。"
                    "请先切回你绑定的方案，或在成绩页确认成绩单归属。")
        rows = data["rows"]
        passed = [r for r in rows if r.get("status") == "passed"]
        numeric = [r for r in passed if isinstance(r.get("grade"), (int, float))]
        q = question or ""
        if re.search(r"(绩点|GPA|平均分)", q, re.I):
            if not numeric:
                return "当前成绩单没有可用于计算平均分的数值成绩。"
            credits = sum(float(r["credits"]) for r in numeric)
            avg = sum(float(r["credits"]) * float(r["grade"]) for r in numeric) / credits if credits else 0
            return (f"按已通过且有数值成绩的 {len(numeric)} 门课计算，学分加权平均分为 **{avg:.2f}**。\n"
                    "- 这是按培养方案学分加权的平均分，不是教务系统的官方 GPA 换算；系统不预测绩点、不做刷分承诺。")
        if re.search(r"(挂过|不及格|没过)", q):
            failed = [r for r in rows if r.get("status") not in ("passed", "in_progress")
                      or (isinstance(r.get("grade"), (int, float)) and r["grade"] < 60)]
            if not failed:
                return "当前成绩记录里没有不及格或挂科记录（只统计已录入且与当前方案匹配的课程）。"
            return (f"当前成绩记录里有 **{len(failed)} 门** 不及格/挂科记录："
                    + "、".join(f"{r['name']}（{r.get('grade', '—')} 分）" for r in failed[:8]) + "。")
        if re.search(r"(哪门.*(最低|最高)|最低分|最高分)", q):
            if not numeric:
                return "当前成绩单没有可用于比较的数值成绩。"
            low = min(numeric, key=lambda r: float(r["grade"]))
            high = max(numeric, key=lambda r: float(r["grade"]))
            return (f"已通过课程中，最低分是 **{low['name']}（{low['grade']:g} 分）**；"
                    f"最高分是 **{high['name']}（{high['grade']:g} 分）**。\n"
                    "只统计当前方案内、已通过且有数值成绩的课程。")
        if re.search(r"(几门|多少门)", q):
            current = data.get("current_semester")
            current_rows = [r for r in rows if r.get("semester") == current]
            doing = [r for r in current_rows if r.get("status") == "in_progress"]
            return (f"你当前是第 {current} 学期：成绩单里这一学期共有 **{len(current_rows)} 门** 记录，"
                    f"其中在修 **{len(doing)} 门**（{sum(float(r['credits']) for r in doing):g} 学分）。")
        if re.search(r"(修过|学过|上过)", q):
            course = self._find_course(cur, q)
            if not course:
                return "没有在成绩单或当前方案里找到你说的课程，请给出更完整的课程名。"
            row = next((r for r in rows if r["course_id"] == course["id"]), None)
            if not row:
                return f"成绩单里没有《{course['name']}》的记录；按当前录入数据看，你还没有修过这门课。"
            state = {"passed": "已通过", "in_progress": "在修", "failed": "未通过"}.get(row.get("status"), row.get("status"))
            grade = f"，成绩 {row['grade']:g} 分" if isinstance(row.get("grade"), (int, float)) else ""
            return f"《{course['name']}》在你的成绩单里：**{state}**{grade}，第 {row.get('semester')} 学期，{row['credits']:g} 学分。"
        return ("我可以按你已录入的成绩单回答：绩点/加权平均分、挂过几门、哪门最低、这学期几门课、"
                "某门课是否修过。请把问题说得更具体一些。")

    def _time_answer(self, question):
        q = question or ""
        m = re.search(r"第\s*(\d{1,2})\s*节", q)
        note = "\n\n开始时间按用户提供的智慧珞珈截图核对，第 14 节结束时间待确认。"
        if m:
            n = int(m.group(1))
            if 1 <= n <= len(self.slot_times):
                slot = self.slot_times[n - 1]
                return f"第 {n} 节 **{slot}**{' 开始' if '–' not in slot else ''}。" + note
            return f"课表只定义 1–{len(self.slot_times)} 节，没有第 {n} 节。"
        rows = "\n".join(f"- 第 {i + 1} 节：{t}" for i, t in enumerate(self.slot_times))
        return "珈途使用的节次时间。\n" + rows + note

    def _policy_answer(self, p):
        return (f"武汉大学本科生院的官方口径是：\n\n> {p.get('quote', '')}\n\n"
                f"对本产品的含义：{p.get('implication', '')}\n\n"
                "因此系统只统计已通过、在修与未修学分，不做刷分、提分、保研承诺，也不预测给分。")

    def _help_answer(self, cur, sc, gaps):
        if sc.get("bound") is False:
            return (f"我是 **珈途（LuojiaPath）** 内置的珞珈 AI 助手，当前查看的是 **{cur['major']}** 培养方案。\n"
                    "这份方案没有绑定你的成绩单，所以只展示方案结构，不显示个人已获/在修/剩余学分。\n"
                    "你可以问：“这个方案有哪些类别”“信息组织在 PDF 第几页”“帮我按这个方案排第 6 学期”。")
        gap_text = "；".join(f"{g['name']} {g['remaining']} 学分" for g in gaps[:5]) or "当前官方分类无缺口"
        return (f"我是 **珈途（LuojiaPath）** 内置的珞珈 AI 助手，当前正在读取 **{cur['major']}** 的培养方案。\n"
                f"你可以直接问我：\n"
                f"- “我还差哪些官方分类学分？”\n"
                f"- “帮我排第 6 学期，24 学分，优先补缺口”\n"
                f"- “信息组织在 PDF 第几页？”\n"
                f"- “重修成绩怎么记？”\n\n"
                f"当前摘要：已获 {sc['totals']['earned']} 学分，在修 {sc['totals']['in_progress']}，剩余 {sc['totals']['remaining']}；{gap_text}。")

    def _scope_answer(self, q):
        return ("这个问题超出本系统掌握的数据范围：我只有培养方案 PDF 和你的成绩单，"
                "没有保研/推免/评优的评选办法、名额和排名数据，所以不能给结论，也不会猜测。\n\n"
                "我能确定的是：系统只统计已通过 / 在修 / 未修学分，不做保研承诺、不预测给分。\n"
                "如果你在准备保研，可以问我“我还差哪些官方分类学分”“专业核心还差多少”"
                "“某门课在 PDF 第几页”，这些都有官方出处。")

    def _clarify_answer(self, sc, gaps):
        gap_text = "；".join(f"{g['name']} {g['remaining']} 学分" for g in gaps[:5]) or "当前官方分类无缺口"
        return ("系统不读取教务里的“当前学期”，所以“这学期”没法自动对应到具体学期。\n"
                "请给我目标学期和学分上限，例如：“帮我排第 6 学期，24 学分，优先补缺口”。\n\n"
                f"当前缺口：{gap_text}。")

    def _boundary_answer(self, cur, sc, gaps, q):
        # 先按完整类别名匹配；再用 2 字以上关键词匹配，取命中最长的，
        # 避免“跨学院选修”被“跨学院公共基础必修”抢先命中。
        hits = []
        for c in cur["categories"]:
            name = c["name"]
            if name and name in q:
                hits.append((len(name), c))
        if not hits:
            for c in cur["categories"]:
                for k in ("跨学院选修", "跨学院", "跨专业", "专业核心", "专业选修",
                          "通识", "公共基础", "平台"):
                    if k in q and k in c["name"]:
                        hits.append((len(k), c))
                        break
        hit = max(hits, key=lambda x: x[0])[1] if hits else None
        if hit is None:
            return ("这份培养方案里没有收录你问的这类课程（例如体育、通识选修通常由教务/开课单位单独安排），"
                    "所以系统既不能列课程名，也不会编造。\n\n"
                    "本系统只覆盖培养方案 PDF 里写明的类别与课程；这类选课请以教务系统或开课学院的通知为准。")
        req = hit.get("required", 0)
        g = next((x for x in gaps if x["name"] == hit["name"]), None)
        head = f"官方方案里 **{hit['name']}** 要求 {req:g} 学分。"
        if sc.get("bound") is False:
            head += "当前方案没有绑定你的成绩单，所以不计算个人已获与缺口。"
        elif g:
            head += (f"你还差 {g['remaining']:g} 学分（已获 {hit.get('earned', 0):g}，"
                     f"在修 {hit.get('in_progress', 0):g}）。")
        else:
            head += "你这一类已经满足要求。"
        return (head + "\n\n但官方方案对这类只给出模块/类别要求，没有具体课程名、开课学院和上课时间；"
                "系统只预留学分，不伪造课程。\n\n要找具体课程，需要到开课学院或教务系统的选课列表里挑，"
                "再把课程名和学分带回下方试选区核对。")

    def _detect(self, q, context=None, cur=None):
        context = context or {}
        hist = context.get("history") or []
        last = ""
        for item in reversed(hist):
            if item.get("role") == "assistant" and item.get("intent"):
                last = item["intent"]
                break
        previous = context.get("previous_plan")
        if re.search(r"(替补|没抢到|没选上|落选|试换|换掉|换一门|换成别的|替换.{0,3}课|把[《「\"][^》」\"]+[》」\"]换)", q) and self.replacement_fn is not None:
            return "replacement"
        # 追问修改方案：“改成 18 学分”“降到 20”本身不含“排”字，
        # 但只要上一轮有方案，就应继续修改方案而不是跳回缺口摘要。
        if isinstance(previous, dict) and re.search(r"(改成|改为|调整到|降到|提到|改到|换成|少排|多排|改一下)", q):
            return "plan"
        if last == "plan" and re.search(r"(?:改成|改为|调整到|降到|提到|改到|换成)", q) and re.search(r"\d|先修|缺口|负荷", q):
            return "plan"
        if len(q) <= 24 and re.search(r"第二门|下一门|换一个|再排|重新|这个方案|那门|它", q):
            if re.search(r"第二门|下一门|换一个|再排|重新|这个方案", q):
                return "plan"
            if re.search(r"那门|它", q):
                return "source"
        # “补修/重修某门课”是排课请求；只有问成绩规则（怎么记、60 分、保研）
        # 时才落到 policy。旧顺序会把“补修数据库原理”吞成帮助页，形成死路。
        if re.search(r"(补修|重修)", q) and not re.search(r"(成绩|怎么记|规则|影响|保研|刷分|60\s*分|补考)", q):
            return "plan"
        if re.search(r"(保研|推免|考研|评优|奖学金|入党|转专业)", q):
            return "scope"
        if re.search(r"重修|补考|60\s*分|成绩规则|刷分", q):
            return "policy"
        if re.search(r"(?:这|本)学期.{0,8}(?:该?选什么|选哪些|上什么|怎么选)", q):
            return "clarify"
        if re.search(r"(跨学院|跨专业|通识|体育|公共选修)", q) and re.search(r"(有什么|有哪些|什么课|怎么选|开课|哪门课|课程名|选什么)", q):
            return "boundary"
        if re.search(r"(绩点|GPA|平均分|挂过|不及格|多少门|几门|哪门.*(最低|最高)|最低分|最高分|修过|学过|上过)", q, re.I):
            return "transcript"
        # “推荐的课分别补哪类学分”要的是逐门课→类别的映射，直接生成方案才答得出。
        if re.search(r"(推荐|建议)的?课", q) and re.search(r"(哪类|哪个类别|补哪|对应)", q):
            return "plan"
        if re.search(r"帮我排|排第|排下?学期|排课|生成.{0,6}课表", q):
            return "plan"
        if re.search(r"第几页|哪一页|来源|出处|PDF|原文", q):
            return "source"
        if re.fullmatch(r"\s*(?:我是谁|我的学号是多少|我的名字是什么)[？?。\s]*", q):
            return "identity"
        if cur is not None:
            course = self._find_course(cur, q)
            if course and re.search(r"(必修|选修|学分|学时|第几学期|什么时候|大几|哪个学期|哪一学期)", q):
                return "source"
        if re.search(r"(第\s*\d{1,2}\s*节|节次).{0,10}(几点|时间|上下课|开始|结束)|几点(上课|下课)|每节课.{0,4}几点", q):
            return "time"
        if re.search(r"排|方案|课表|下学期|选课|学分上限|预算|早[八8]|上午|下午|晚上|(?:周|星期)[一二三四五六日天]", q):
            return "plan"
        if re.search(r"(毕业|总).{0,10}学分|总学分.{0,6}(多少|几|要求)|毕业总学分|要多少学分", q):
            return "total"
        if re.search(r"差|缺|还剩|分类|学分", q):
            return "gaps"
        return "help"

    FORBIDDEN_ECHO = ("保证保研", "必过", "给分预测", "成绩替换成功", "GPA 4.0")

    def _validate_text(self, text, cur, extra_safe=None):
        safe_non_courses = {
            "武汉大学", "教务系统", "选课系统", "本系统", "珞珈学业智能体", "学业智能体",
            "珈途", "LuojiaPath", "珈途 AI", "珞珈 AI", "珈小狐", "珈小狐 AI", "珈小狐 · AI 顾问",
            "武汉大学本科生学籍管理规定", "武汉大学本科人才培养方案",
            "培养方案", "管理学学士", "工学学士", "理学学士", "经济学学士", "文学学士",
            cur.get("major") or "", cur.get("college") or "",
            f"{cur.get('college') or ''}{cur.get('major') or ''}",
            f"{cur.get('college') or ''} {cur.get('major') or ''}",
        }
        for s in (extra_safe or ()):
            if s:
                safe_non_courses.add(str(s))
        for c in cur.get("categories") or []:
            if c.get("name"):
                safe_non_courses.add(c["name"])
        for other in getattr(self.store, "curricula", None) or []:
            safe_non_courses.add(other.get("major") or "")
            safe_non_courses.add(other.get("college") or "")
            safe_non_courses.add(f"{other.get('college') or ''}{other.get('major') or ''}")
            safe_non_courses.add(f"{other.get('college') or ''} {other.get('major') or ''}")
        safe_non_courses.discard("")

        def is_safe_non_course(name):
            return (
                name in safe_non_courses
                or any(k in name for k in ("培养方案", "教务系统", "武汉大学", "学士", "智能体"))
            )

        bad_names = []
        for name in re.findall(r"《([^》]+)》", text):
            name = name.strip()
            if is_safe_non_course(name):
                continue
            if not any(name in c["name"] or c["name"] in name for c in cur["courses"]):
                bad_names.append(name)
        # 加粗的课程名同样要核对，避免错误课程名没进《》就逃过校验。
        courseish = re.compile(r"(（理论）|（实验）|原理|概论|课程设计|导论|系统|学$)")
        for name in re.findall(r"\*\*([^*\n]{2,40})\*\*", text):
            name = name.strip()
            if is_safe_non_course(name) or not courseish.search(name):
                continue
            if name in {c["name"] for c in cur["courses"]}:
                continue
            if any(name in c["name"] or c["name"] in name for c in cur["courses"]):
                continue
            bad_names.append(name)
        max_page = max([c.get("source_page") or 0 for c in cur["courses"]] + [1])
        bad_pages = []
        empty_pages = []
        pages = self.page_text.get(cur["source"]["pdf"]) or []
        for p in re.findall(r"p\.?\s*(\d+)", text):
            n = int(p)
            if not (1 <= n <= max_page + 2):
                bad_pages.append(n)
            elif pages and (n > len(pages) or not pages[n - 1].strip()):
                empty_pages.append(n)
        bad_page_course = []
        bad_credits = []
        by_name = {c["name"]: c for c in cur["courses"] if not c.get("bucket")}
        def norm(value):
            return re.sub(r"\s+", "", unicodedata.normalize("NFKC", str(value or "")))
        # 只校验“加粗课程名 + 同行页码”，避免把 **通过** 之类的强调误判为课程
        for m in re.finditer(r"\*\*([^*\n]{2,40})\*\*[^\n]{0,80}?p\.?\s*(\d+)", text):
            name, page = m.group(1).strip(), int(m.group(2))
            if name not in by_name:
                continue
            if pages and 1 <= page <= len(pages):
                if norm(name) not in norm(pages[page - 1]):
                    bad_page_course.append({"course": name, "page": page})
        # 只校验“课程名紧邻的（类别，X 学分）”结构，避免把专业名后的示例问句当成学分
        for m in re.finditer(r"\*\*([^*\n]{2,40})\*\*\s*[（(][^\n）)]{0,40}?([0-9]+(?:\.[0-9]+)?)\s*学分", text):
            name, credit = m.group(1).strip(), float(m.group(2))
            course = by_name.get(name)
            if course and abs(credit - float(course.get("credits", 0))) > 1e-9:
                bad_credits.append({"course": name, "answer": credit, "data": course.get("credits")})
        ok = not bad_names and not bad_pages and not empty_pages and not bad_page_course and not bad_credits
        return {"ok": ok, "bad_names": bad_names, "bad_pages": bad_pages,
                "empty_pages": empty_pages, "bad_page_course": bad_page_course,
                "bad_credits": bad_credits,
                "checks": {"page_count": len(pages), "course_names": len(by_name)}}

    COT_LEAK_MARKERS = ("我们需要回答中文", "本地草稿", "工具返回", "但用户说", "这应该满足", "草稿中没有", "不能新增草稿")

    def _prepare_turn(self, user, question, curriculum_id, context=None, transcript=None):
        started = time.perf_counter()
        cur = self._cur(curriculum_id)
        transcript = transcript or self.store.transcript
        q = (question or "").strip()[:1200]
        named = self._cur_from_question(q)
        if named is not None:
            cur = named
        sc, gaps = self._context(cur, transcript)
        intent = self._detect(q, context, cur)
        time_pref = self.parse_time_preference(q) if intent == "plan" else None
        previous = (context or {}).get("previous_plan")
        if not isinstance(previous, dict) or previous.get("curriculum_id") != cur["id"]:
            previous = None
        if intent == "plan" and previous:
            time_pref = time_pref or {}
            for key in ("excluded_slots", "excluded_days", "day_slots", "preferred_slots"):
                if key not in time_pref:
                    time_pref[key] = previous.get(key)
        time_constraint = bool(time_pref and any(time_pref.values()))
        steps = []
        tools = []
        citations = [self._citation_plan(cur)]

        def run(tool):
            t0 = time.perf_counter()
            out = tool()
            out["ms"] = int((time.perf_counter() - t0) * 1000)
            steps.append({"name": out["name"], "label": out["label"], "detail": out["detail"], "ms": out["ms"]})
            tools.append(out["name"])
            return out

        gap_tool = run(lambda: self._tool_gaps(cur, transcript))
        answer = ""
        plan_tool = None
        replacement_tool = None
        source_extra_tool = None
        ctx = context or {}
        if intent == "policy":
            p = run(self._tool_policy)["data"]
            answer = self._policy_answer(p)
        elif intent == "replacement":
            replacement_tool = run(lambda: self._tool_replacements(
                cur, transcript, ctx.get("current_plan"), q
            ))
            answer = self._replacement_answer(replacement_tool)
            res_obj = (replacement_tool["data"].get("result") or {})
            for opt in res_obj.get("options") or []:
                c = opt["course"]
                if c.get("source_page"):
                    citations.append({
                        "label": f"{c['name']} · PDF p.{c['source_page']}",
                        "pdf": cur["source"]["pdf"], "page": c["source_page"],
                        "kind": "course", "course_id": c["id"],
                        "snippet": self.page_snippet(cur["source"]["pdf"], c["source_page"], c["name"]),
                    })
        elif intent == "scope":
            answer = self._scope_answer(q)
        elif intent == "identity":
            name = user.get("name") or "同学"
            sid = user.get("id")
            answer = f"当前登录的是 {name}" + (f"，学号 {sid}。" if sid else "。")
        elif intent == "clarify":
            answer = self._clarify_answer(sc, gaps)
        elif intent == "boundary":
            answer = self._boundary_answer(cur, sc, gaps, q)
        elif intent == "source":
            src = run(lambda: self._tool_source(cur, q))
            answer = self._source_answer(cur, src, q)
            found = src["data"].get("course")
            if found:
                citations.append({
                    "label": f"{found['name']} · PDF p.{found.get('source_page') or '—'}",
                    "pdf": found.get("pdf") or cur["source"]["pdf"],
                    "page": found.get("source_page"),
                    "kind": "course", "course_id": found.get("id"),
                    "snippet": self.page_snippet(found.get("pdf") or cur["source"]["pdf"],
                                                 found.get("source_page"), found["name"]) if found.get("source_page") else "",
                })
            # Compound query: also asked about personal credit gaps
            if re.search(r"(还差|缺口|差多少|分类学分)", q):
                answer += "\n\n---\n" + self._gaps_answer(cur, sc, gaps, q)
        elif intent == "transcript":
            tool = run(lambda: self._tool_transcript(cur, transcript))
            answer = self._transcript_answer(cur, q, tool)
        elif intent == "time":
            answer = self._time_answer(q)
        elif intent == "total":
            if sc.get("bound") is False:
                answer = (f"**{cur['college']} {cur['major']}** 的毕业总学分要求是 **{cur['total_credits']:g} 学分**。\n"
                          "当前方案没有绑定你的成绩单，所以这里只回答方案要求，不计算你个人还差多少。")
            else:
                t = sc["totals"]
                answer = (f"**{cur['college']} {cur['major']}** 的毕业总学分要求是 **{cur['total_credits']:g} 学分**。\n"
                          f"你当前已获 {t['earned']:g} 学分，在修 {t['in_progress']:g} 学分；"
                          f"假设在修全部通过，还差 {t['remaining']:g} 学分。")
        elif intent == "plan":
            plan_tool = run(lambda: self._tool_plan(
                cur, q, transcript, previous,
                excluded_slots=(time_pref or {}).get("excluded_slots"),
                excluded_days=(time_pref or {}).get("excluded_days"),
                day_slots=(time_pref or {}).get("day_slots"),
                preferred_slots=(time_pref or {}).get("preferred_slots"),
                teaching_rows=ctx.get("teaching_rows", "") if cur["id"] == curriculum_id else "",
                teaching_semester=ctx.get("teaching_semester"),
                teaching_sections_data=ctx.get("teaching_sections_data") if cur["id"] == curriculum_id else None,
                timetable_label=str(ctx.get("timetable_label") or ""),
            ))
            answer = self._plan_answer(cur, plan_tool)
            for c in plan_tool["data"]["plan"]["courses"]:
                if c.get("source_page"):
                    citations.append({"label": f"{c['name']} · PDF p.{c['source_page']}",
                                      "pdf": cur["source"]["pdf"], "page": c["source_page"],
                                      "kind": "course", "course_id": c["id"],
                                      "snippet": self.page_snippet(cur["source"]["pdf"], c["source_page"], c["name"])})
            # Compound query: also asked for specific course source page or gaps summary
            if re.search(r"第几页|哪一页|PDF|出处", q) and self._find_course(cur, q):
                source_extra_tool = run(lambda: self._tool_source(cur, q))
                found = source_extra_tool["data"].get("course")
                if found:
                    answer += "\n\n---\n" + self._source_answer(cur, source_extra_tool, q)
                    citations.append({
                        "label": f"{found['name']} · PDF p.{found.get('source_page') or '—'}",
                        "pdf": found.get("pdf") or cur["source"]["pdf"],
                        "page": found.get("source_page"),
                        "kind": "course", "course_id": found.get("id"),
                        "snippet": self.page_snippet(found.get("pdf") or cur["source"]["pdf"],
                                                     found.get("source_page"), found["name"]) if found.get("source_page") else "",
                    })
            if re.search(r"(还差|缺哪些|缺口有多少)", q):
                answer += "\n\n---\n" + self._gaps_answer(cur, sc, gaps, q)
        elif intent == "gaps":
            answer = self._gaps_answer(cur, sc, gaps, q)
            if re.search(r"第几页|哪一页|PDF|出处", q) and self._find_course(cur, q):
                source_extra_tool = run(lambda: self._tool_source(cur, q))
                found = source_extra_tool["data"].get("course")
                if found:
                    answer += "\n\n---\n" + self._source_answer(cur, source_extra_tool, q)
        else:
            run(lambda: self._tool_search(cur, q))
            answer = self._help_answer(cur, sc, gaps)

        seen = set()
        citations = [c for c in citations if not (c["label"] in seen or seen.add(c["label"]))]

        suggested_action = None
        if plan_tool:
            p = plan_tool["data"]["plan"]
            suggested_action = {
                "type": "sync_plan_config",
                "label": "一键将条件同步到方案卡",
                "params": {
                    "curriculum_id": cur["id"],
                    "target_semester": p.get("target_semester"),
                    "budget": p.get("budget"),
                    "mode": p.get("mode"),
                    "excluded_slots": p.get("excluded_slots") or [],
                    "excluded_days": p.get("excluded_days") or [],
                    "day_slots": p.get("day_slots") or {},
                    "preferred_slots": p.get("preferred_slots") or [],
                },
            }

        extra_safe = set()
        if plan_tool:
            for s in (plan_tool["data"]["plan"].get("sessions") or []):
                for fk in ("teacher", "room", "section"):
                    if s.get(fk):
                        extra_safe.add(s[fk])
        if replacement_tool and replacement_tool["data"].get("result"):
            res_obj = replacement_tool["data"]["result"]
            for opt in (res_obj.get("options") or []):
                for m in (opt.get("meetings") or []):
                    for fk in ("teacher", "room", "section"):
                        if m.get(fk):
                            extra_safe.add(m[fk])

        return {
            "started": started, "cur": cur, "sc": sc, "gaps": gaps, "q": q, "intent": intent,
            "transcript": transcript, "previous": previous, "user": user or {},
            "time_constraint": time_constraint, "time_pref": time_pref,
            "steps": steps, "tools": tools, "citations": citations,
            "gap_tool": gap_tool, "plan_tool": plan_tool,
            "replacement_tool": replacement_tool, "source_extra_tool": source_extra_tool,
            "extra_safe": extra_safe,
            "local_answer": answer, "suggested_action": suggested_action,
            "context": context or {},
        }

    def _build_llm_messages(self, prep):
        cur, sc, gaps, q, intent = prep["cur"], prep["sc"], prep["gaps"], prep["q"], prep["intent"]
        user = prep["user"]
        transcript = prep["transcript"]
        previous = prep["previous"]
        identifiers = {str(value) for value in (user.get("name"), user.get("id"),
                       transcript.get("student_name"), transcript.get("student_id")) if value}

        def redact(value):
            for identifier in sorted(identifiers, key=len, reverse=True):
                value = value.replace(identifier, "[已省略]")
            return value

        q = redact(q)
        history = [
            {"role": h.get("role"), "content": redact(str(h.get("content") or ""))[:400]}
            for h in (prep["context"].get("history") or [])[-6:]
            if isinstance(h, dict) and h.get("role") in ("user", "assistant")
        ]
        extra_verify = {}
        if previous or re.search(r"(漏|遗漏|必修|专业课|够不够|毕业|缺课)", q):
            taken_ids = {e.get("course_id") for e in transcript.get("entries", [])
                         if e.get("status") in ("passed", "in_progress") and e.get("course_id")}
            cat_map = {c["id"]: c["name"] for c in cur["categories"]}
            rem_req = [
                {"name": c["name"], "credits": c["credits"], "category": cat_map.get(c["category_id"], c["category_id"]),
                 "semesters": c.get("semesters"), "page": c.get("source_page")}
                for c in cur["courses"]
                if not c.get("bucket") and c.get("required") and c["id"] not in taken_ids
            ]
            extra_verify["remaining_required_courses"] = rem_req[:20]
            if previous:
                extra_verify["previous_plan"] = previous

        if intent == "help":
            summary_ctx = {
                "major": f"{cur['college']} {cur['major']}",
                "total_credits": cur["total_credits"],
                "totals": sc.get("totals"),
                "gaps": [{"name": g["name"], "remaining": g["remaining"]} for g in gaps],
                "pages": cur["source"]["pages"],
                **extra_verify,
            }
            prompt = (
                f"用户提问：{q}\n\n"
                f"最近对话：{json.dumps(history, ensure_ascii=False)[:1500]}\n"
                f"当前学生与方案背景（仅在与提问相关时引用）：{json.dumps(summary_ctx, ensure_ascii=False)[:5500]}\n\n"
                "请直接用自然、友好的中文回答用户。你是武汉大学“珈途（LuojiaPath）”内置的珞珈 AI 助手，擅长培养方案核对、学分缺口计算、课程出处查询与排课规划。"
                "如果用户在追问是否遗漏必修/专业课，请结合 remaining_required_courses 与 previous_plan 逐门核对并标注 [PDF p.X]；"
                "如果只是打招呼或问“你是谁”，只需简洁介绍自己并给出 2–3 个可提问示例。绝不要输出思考过程，也不要提及“工具”“草稿”“提示词”。"
            )
        else:
            tool_items = [{"name": prep["gap_tool"]["name"], "data": prep["gap_tool"]["data"]}]
            plan_tool = prep["plan_tool"]
            if plan_tool:
                p = plan_tool["data"]["plan"]
                tool_items.append({
                    "name": "build_plan",
                    "data": {
                        "target_semester": p.get("target_semester"),
                        "budget": p.get("budget"),
                        "mode_label": p.get("mode_label"),
                        "selected_credits": p.get("selected_credits"),
                        "course_credits": p.get("course_credits"),
                        "pending_credits": p.get("pending_credits"),
                        "time_preference": p.get("time_preference"),
                        "courses": [{"name": c["name"], "credits": c["credits"], "category_name": c["category_name"],
                                     "required": c["required"], "scheduled": c["scheduled"], "source_page": c.get("source_page")}
                                    for c in p.get("courses", [])],
                        "practice_items": p.get("practice_items", []),
                        "coverage": p.get("coverage", []),
                        "exceptions": [e["name"] for e in p.get("exceptions", [])],
                    },
                })
            if prep.get("replacement_tool"):
                rt = prep["replacement_tool"]["data"]
                res_obj = rt.get("result") or {}
                tool_items.append({
                    "name": "find_replacements",
                    "data": {
                        "needs_plan": rt.get("needs_plan"),
                        "removed": res_obj.get("removed"),
                        "category": res_obj.get("category"),
                        "options": [{"course": o["course"]["name"], "credits": o["course"]["credits"],
                                     "gap_after": o["gap_after"],
                                     "meetings": [{"day": m["day"], "time": m["time"], "teacher": m.get("teacher"), "room": m.get("room")}
                                                  for m in o.get("meetings", [])]}
                                    for o in (res_obj.get("options") or [])],
                    },
                })
            if prep.get("source_extra_tool"):
                tool_items.append({"name": "get_course_source", "data": prep["source_extra_tool"]["data"]})
            context_payload = {
                "curriculum": {"major": cur["major"], "college": cur["college"], "total_credits": cur["total_credits"]},
                "tools": tool_items,
                "reference_answer": prep["local_answer"],
                "citations": prep["citations"],
                **extra_verify,
            }
            prompt = (
                f"用户提问：{q}\n\n"
                f"最近对话：{json.dumps(history, ensure_ascii=False)[:1800]}\n"
                f"已核对的官方数据与参考要点：{redact(json.dumps(context_payload, ensure_ascii=False))[:7200]}\n\n"
                "请直接面向学生写出最终的中文答复，先给结论再给依据：\n"
                "1. 保留参考要点中的关键数字、课程名与 [PDF p.X] 引用，不得编造未出现的新课程、学分或页码；\n"
                "2. 绝不要输出思考过程、推理步骤或“草稿”“工具”“用户要求”等元话语。"
            )
        return [
            {"role": "system", "content": SYSTEM_PROMPT + "\n只输出给学生的最终答复正文，严禁输出思考过程或元评论。"},
            {"role": "user", "content": prompt},
        ]

    def _finalize_result(self, prep, answer, validation, cfg, model_used, model_error):
        plan_tool = prep["plan_tool"]
        extra_safe = prep.get("extra_safe")
        replacement_tool = prep.get("replacement_tool")
        source_extra_tool = prep.get("source_extra_tool")
        latency = int((time.perf_counter() - prep["started"]) * 1000)
        return {
            "answer": answer,
            "intent": prep["intent"],
            **({"plan": plan_tool["data"]["plan"], "time_constraint": prep["time_constraint"],
                "time_preference": plan_tool["data"]["plan"].get("time_preference", ""),
                "suggested_action": prep["suggested_action"]} if plan_tool else {}),
            **({"replacement": replacement_tool["data"]} if replacement_tool else {}),
            "steps": prep["steps"],
            "tools": prep["tools"],
            "citations": prep["citations"],
            "validation": {"ok": validation["ok"], "checks": validation.get("checks", {}),
                           **{k: validation.get(k) for k in ("bad_names", "bad_pages", "empty_pages", "bad_page_course", "bad_credits") if validation.get(k)}},
            "model": {"used": model_used, "name": cfg["model"] or "local-rule-agent", "mode": "online" if model_used else "local", "error": model_error},
            "latency_ms": latency,
            "curriculum": {"id": prep["cur"]["id"], "major": prep["cur"]["major"], "college": prep["cur"]["college"]},
            "generated_at": time.strftime("%Y-%m-%d %H:%M:%S"),
            "context": prep["context"],
        }

    def answer(self, user, question, curriculum_id, context=None, transcript=None, use_online=True):
        prep = self._prepare_turn(user, question, curriculum_id, context, transcript)
        cur = prep["cur"]
        answer = prep["local_answer"]
        cfg = model_config()
        model_used = False
        model_error = ""
        extra_safe = prep.get("extra_safe")
        validation = self._validate_text(answer, cur, extra_safe=extra_safe)
        llm_ready = bool(use_online and prep["intent"] not in ("identity", "replacement") and cfg["base_url"] and cfg["model"]
                         and (cfg["api_key"] or _is_local_url(cfg["base_url"])))
        if llm_ready:
            try:
                text = _call_model(self._build_llm_messages(prep), cfg)
                if any(m in text for m in self.COT_LEAK_MARKERS) or any(f in text for f in self.FORBIDDEN_ECHO):
                    model_error = "在线模型输出未通过安全/推理词校验，已自动回退本地结果"
                else:
                    validation = self._validate_text(text, cur, extra_safe=extra_safe)
                    if validation["ok"] and len(text) >= 12:
                        answer = text
                        model_used = True
                    else:
                        model_error = "在线模型输出未通过事实校验，已回退本地结果"
            except Exception as e:
                model_error = f"在线模型调用失败，已回退本地结果：{type(e).__name__}"
        return self._finalize_result(prep, answer, validation, cfg, model_used, model_error)

    def answer_stream(self, user, question, curriculum_id, context=None, transcript=None, use_online=True):
        """先发送工具步骤，校验模型回答后再展示。"""
        prep = self._prepare_turn(user, question, curriculum_id, context, transcript)
        cur = prep["cur"]
        cfg = model_config()
        llm_ready = bool(use_online and prep["intent"] not in ("identity", "replacement") and cfg["base_url"] and cfg["model"]
                         and (cfg["api_key"] or _is_local_url(cfg["base_url"])))
        local_answer = prep["local_answer"]
        extra_safe = prep.get("extra_safe")
        local_validation = self._validate_text(local_answer, cur, extra_safe=extra_safe)

        yield ("meta", {
            "model": {"used": llm_ready, "name": cfg["model"] or "local-rule-agent",
                      "mode": "online" if llm_ready else "local", "error": ""},
            "intent": prep["intent"],
            "curriculum": {"id": cur["id"], "major": cur["major"], "college": cur["college"]},
            "validation": local_validation,
        })
        for step in prep["steps"]:
            yield ("step", step)

        answer = local_answer
        validation = local_validation
        model_used = False
        model_error = ""

        if llm_ready:
            buf = []
            yield ("step", {"name": "llm_draft", "label": "在线模型撰写与核对", "detail": "正在生成答复并校验课程与页码", "ms": 0})
            try:
                for delta in _stream_model(self._build_llm_messages(prep), cfg):
                    buf.append(delta)
                full_text = _strip_thinking("".join(buf))
                if any(m in full_text for m in self.COT_LEAK_MARKERS) or any(f in full_text for f in self.FORBIDDEN_ECHO):
                    model_error = "在线模型输出未通过安全/推理词校验，已自动回退本地结果"
                    yield ("replace", {"text": local_answer})
                else:
                    v = self._validate_text(full_text, cur, extra_safe=extra_safe)
                    if v["ok"] and len(full_text) >= 12:
                        answer = full_text
                        validation = v
                        model_used = True
                        for chunk in re.findall(r"[^\n]{1,22}\n?|\n", answer):
                            yield ("token", {"text": chunk})
                            time.sleep(0.01)
                    else:
                        model_error = "在线模型输出未通过事实校验，已回退本地结果"
                        yield ("replace", {"text": local_answer})
            except Exception as e:
                model_error = f"在线模型流式调用失败，已回退本地结果：{type(e).__name__}"
                yield ("replace", {"text": local_answer})
        elif prep["intent"] == "replacement":
            yield ("token", {"text": local_answer})
        else:
            for chunk in re.findall(r"[^\n]{1,18}\n?|\n", local_answer):
                yield ("token", {"text": chunk})
                time.sleep(0.012)

        final_result = self._finalize_result(prep, answer, validation, cfg, model_used, model_error)
        yield ("citations", {"citations": final_result["citations"]})
        if final_result.get("replacement"):
            yield ("replacement", final_result["replacement"])
        if final_result.get("plan"):
            yield ("plan", {
                "plan": final_result["plan"],
                "time_constraint": final_result["time_constraint"],
                "suggested_action": final_result.get("suggested_action"),
            })
        yield ("done", final_result)
