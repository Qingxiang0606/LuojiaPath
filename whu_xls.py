# -*- coding: utf-8 -*-
"""零依赖解析武汉大学教务系统课表（.xls / .xlsx / .csv / .tsv）。"""
import csv
import io
import re
import struct
import zipfile
import xml.etree.ElementTree as ET
from collections import defaultdict

from timetable import DAYS, parse_range

CN_DAY_MAP = {
    "一": "周一", "二": "周二", "三": "周三", "四": "周四",
    "五": "周五", "六": "周六", "日": "周日", "天": "周日",
}

HEADER_ALIASES = {
    "学年": "year",
    "学期": "term",
    "教学班": "teaching_class",
    "课程号": "course_code",
    "课程名称": "course_name",
    "开课学院": "college",
    "计划学院": "plan_college",
    "学分": "credits",
    "课程性质": "nature",
    "课程类别名称": "category_label",
    "开课类型": "course_type",
    "年级": "grade",
    "专业": "major",
    "成绩录入老师": "teacher",
    "任课教师": "teacher",
    "职称": "teacher_title",
    "上课人数": "capacity",
    "选课人数": "capacity",
    "理论": "theory_hours",
    "上机": "lab_pc_hours",
    "实验": "exp_hours",
    "实践": "practice_hours",
    "选课备注": "remark",
    "其他教师": "other_teachers",
    "教材名称": "textbook",
    "出版社": "publisher",
}


def _decode_rk(rk):
    if rk & 0x02:
        val = struct.unpack("<i", struct.pack("<I", rk))[0] >> 2
    else:
        val = struct.unpack("<d", struct.pack("<II", 0, rk & 0xFFFFFFFC))[0]
    if rk & 0x01:
        val /= 100.0
    if isinstance(val, float) and val.is_integer():
        return str(int(val))
    return str(val)


def _decode_biff_unicode(raw, is_u16):
    if is_u16:
        return raw.decode("utf-16le", errors="replace")
    return raw.decode("latin1", errors="replace")


def read_xls_rows(raw_bytes):
    """纯标准库解析 OLE2 BIFF8 (.xls) 首张工作表为二维字符串数组。"""
    if len(raw_bytes) < 512 or raw_bytes[:8] != b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1":
        raise ValueError("不是有效的 .xls 二进制文件")
    sector_shift = struct.unpack_from("<H", raw_bytes, 30)[0]
    sec_size = 1 << sector_shift
    mini_shift = struct.unpack_from("<H", raw_bytes, 32)[0]
    mini_size = 1 << mini_shift
    mini_cutoff = struct.unpack_from("<I", raw_bytes, 56)[0]
    difat_first = struct.unpack_from("<I", raw_bytes, 68)[0]

    fat_sectors = [x for x in struct.unpack_from("<109I", raw_bytes, 76) if x < 0xFFFFFFFC]
    difat_sec = difat_first
    seen_difat = set()
    while difat_sec < 0xFFFFFFFC and difat_sec not in seen_difat:
        seen_difat.add(difat_sec)
        off = (difat_sec + 1) * sec_size
        if off + sec_size > len(raw_bytes):
            break
        entries = struct.unpack_from(f"<{sec_size // 4}I", raw_bytes, off)
        for s in entries[:-1]:
            if s < 0xFFFFFFFC:
                fat_sectors.append(s)
        difat_sec = entries[-1]

    fat = []
    for s in fat_sectors:
        off = (s + 1) * sec_size
        if off + sec_size <= len(raw_bytes):
            fat.extend(struct.unpack_from(f"<{sec_size // 4}I", raw_bytes, off))

    def read_chain(start):
        out = bytearray()
        cur = start
        seen = set()
        while 0 <= cur < len(fat) and cur < 0xFFFFFFFC and cur not in seen:
            seen.add(cur)
            off = (cur + 1) * sec_size
            out.extend(raw_bytes[off:off + sec_size])
            cur = fat[cur]
        return bytes(out)

    dir_start = struct.unpack_from("<I", raw_bytes, 48)[0]
    dir_bytes = read_chain(dir_start)

    minifat_start = struct.unpack_from("<I", raw_bytes, 60)[0]
    minifat = []
    if minifat_start < 0xFFFFFFFC:
        mf_bytes = read_chain(minifat_start)
        minifat = list(struct.unpack_from(f"<{len(mf_bytes) // 4}I", mf_bytes, 0))

    root_mini_stream = b""
    wb_bytes = None
    for i in range(0, len(dir_bytes), 128):
        ent = dir_bytes[i:i + 128]
        if len(ent) < 128:
            break
        etype = ent[66]
        nlen = struct.unpack_from("<H", ent, 64)[0]
        name = ent[:max(0, nlen - 2)].decode("utf-16le", errors="ignore")
        start = struct.unpack_from("<I", ent, 116)[0]
        size = struct.unpack_from("<I", ent, 120)[0]
        if etype == 5 and start < 0xFFFFFFFC:
            root_mini_stream = read_chain(start)[:size]
        if name in ("Workbook", "Book") and start < 0xFFFFFFFC:
            if size < mini_cutoff and root_mini_stream and minifat:
                out = bytearray()
                cur = start
                seen = set()
                while 0 <= cur < len(minifat) and cur < 0xFFFFFFFC and cur not in seen:
                    seen.add(cur)
                    out.extend(root_mini_stream[cur * mini_size:(cur + 1) * mini_size])
                    cur = minifat[cur]
                wb_bytes = bytes(out[:size])
            else:
                wb_bytes = read_chain(start)[:size]
            break

    if not wb_bytes:
        raise ValueError(".xls 文件缺少 Workbook 数据流")

    pos = 0
    sst_strings = []
    cells = {}
    sheet_bofs = 0
    last_formula_rc = None

    while pos + 4 <= len(wb_bytes):
        rec_id, rec_len = struct.unpack_from("<HH", wb_bytes, pos)
        rec_data = wb_bytes[pos + 4:pos + 4 + rec_len]
        pos += 4 + rec_len
        if rec_id == 0x0809:  # BOF
            sheet_bofs += 1
            if sheet_bofs > 2:
                break
        elif rec_id == 0x00FC:  # SST
            chunks = [rec_data]
            while pos + 4 <= len(wb_bytes):
                nid, nlen = struct.unpack_from("<HH", wb_bytes, pos)
                if nid != 0x003C:
                    break
                chunks.append(wb_bytes[pos + 4:pos + 4 + nlen])
                pos += 4 + nlen
            ci, cp = 0, 8
            unique = struct.unpack_from("<I", chunks[0], 4)[0]
            for _ in range(unique):
                while ci < len(chunks) and cp >= len(chunks[ci]):
                    ci += 1
                    cp = 0
                if ci >= len(chunks):
                    break
                cch = struct.unpack_from("<H", chunks[ci], cp)[0]
                cp += 2
                flags = chunks[ci][cp]
                cp += 1
                rt_runs = struct.unpack_from("<H", chunks[ci], cp)[0] if (flags & 0x08) else 0
                if flags & 0x08:
                    cp += 2
                ext_len = struct.unpack_from("<I", chunks[ci], cp)[0] if (flags & 0x04) else 0
                if flags & 0x04:
                    cp += 4
                is_u16 = bool(flags & 0x01)
                parts = []
                rem = cch
                while rem > 0 and ci < len(chunks):
                    if cp >= len(chunks[ci]):
                        ci += 1
                        if ci >= len(chunks):
                            break
                        is_u16 = bool(chunks[ci][0] & 0x01)
                        cp = 1
                    bpc = 2 if is_u16 else 1
                    avail = (len(chunks[ci]) - cp) // bpc
                    take = min(rem, avail)
                    raw = chunks[ci][cp:cp + take * bpc]
                    parts.append(_decode_biff_unicode(raw, is_u16))
                    cp += take * bpc
                    rem -= take
                skip = rt_runs * 4 + ext_len
                while skip > 0 and ci < len(chunks):
                    avail = len(chunks[ci]) - cp
                    if skip <= avail:
                        cp += skip
                        skip = 0
                    else:
                        skip -= avail
                        ci += 1
                        cp = 0
                sst_strings.append("".join(parts))
        elif rec_id == 0x00FD and len(rec_data) >= 10:  # LABELSST
            r, c, _, idx = struct.unpack_from("<HHHI", rec_data, 0)
            cells[(r, c)] = sst_strings[idx] if idx < len(sst_strings) else ""
        elif rec_id == 0x0204 and len(rec_data) >= 8:  # LABEL
            r, c, _, slen = struct.unpack_from("<HHHH", rec_data, 0)
            if len(rec_data) >= 9:
                is_u16 = bool(rec_data[8] & 0x01)
                raw = rec_data[9:]
                cells[(r, c)] = _decode_biff_unicode(raw[:slen * (2 if is_u16 else 1)], is_u16)
        elif rec_id == 0x0203 and len(rec_data) >= 14:  # NUMBER
            r, c, _, val = struct.unpack_from("<HHHd", rec_data, 0)
            cells[(r, c)] = str(int(val) if val.is_integer() else val)
        elif rec_id == 0x027E and len(rec_data) >= 10:  # RK
            r, c, _, rk = struct.unpack_from("<HHHI", rec_data, 0)
            cells[(r, c)] = _decode_rk(rk)
        elif rec_id == 0x00BD and len(rec_data) >= 6:  # MULRK
            r, c_first = struct.unpack_from("<HH", rec_data, 0)
            n_rk = (len(rec_data) - 6) // 6
            for k in range(n_rk):
                _, rk = struct.unpack_from("<HI", rec_data, 4 + k * 6)
                cells[(r, c_first + k)] = _decode_rk(rk)
        elif rec_id == 0x0006 and len(rec_data) >= 14:  # FORMULA
            r, c = struct.unpack_from("<HH", rec_data, 0)
            last_formula_rc = (r, c)
            if rec_data[12:14] != b"\xff\xff":
                val = struct.unpack_from("<d", rec_data, 6)[0]
                cells[(r, c)] = str(int(val) if val.is_integer() else val)
        elif rec_id == 0x0207 and last_formula_rc and len(rec_data) >= 3:  # STRING (formula result)
            slen = struct.unpack_from("<H", rec_data, 0)[0]
            is_u16 = bool(rec_data[2] & 0x01)
            raw = rec_data[3:3 + slen * (2 if is_u16 else 1)]
            cells[last_formula_rc] = _decode_biff_unicode(raw, is_u16)
            last_formula_rc = None

    if not cells:
        raise ValueError(".xls 工作表中没有读取到有效单元格")
    max_r = max(r for r, _ in cells) + 1
    max_c = max(c for _, c in cells) + 1
    return [[str(cells.get((r, c), "")).strip() for c in range(max_c)] for r in range(max_r)]


def _col_index_from_ref(ref):
    letters = "".join(ch for ch in (ref or "") if ch.isalpha()).upper()
    idx = 0
    for ch in letters:
        idx = idx * 26 + (ord(ch) - ord("A") + 1)
    return max(0, idx - 1)


def _read_zip_member(zf, name, max_bytes=25_000_000):
    info = zf.getinfo(name)
    if info.file_size > max_bytes:
        raise ValueError("表格文件解压后过大")
    data = zf.read(info)
    if len(data) > max_bytes:
        raise ValueError("表格文件解压后过大")
    return data


def read_xlsx_rows(raw_bytes):
    """纯标准库解析 .xlsx 首张工作表。"""
    try:
        zf = zipfile.ZipFile(io.BytesIO(raw_bytes))
    except zipfile.BadZipFile as e:
        raise ValueError("不是有效的 .xlsx 文件") from e

    with zf:
        shared = []
        if "xl/sharedStrings.xml" in zf.namelist():
            root = ET.fromstring(_read_zip_member(zf, "xl/sharedStrings.xml"))
            for si in root.iter():
                if si.tag.endswith("}si") or si.tag == "si":
                    shared.append("".join(t.text or "" for t in si.iter() if t.tag.endswith("}t") or t.tag == "t"))
        sheet_names = sorted(n for n in zf.namelist() if re.match(r"xl/worksheets/sheet\d+\.xml$", n))
        if not sheet_names:
            raise ValueError(".xlsx 中找不到工作表")
        sroot = ET.fromstring(_read_zip_member(zf, sheet_names[0]))
        rows = []
        for row_el in sroot.iter():
            if not (row_el.tag.endswith("}row") or row_el.tag == "row"):
                continue
            row_map = {}
            for c_el in row_el:
                if not (c_el.tag.endswith("}c") or c_el.tag == "c"):
                    continue
                col_idx = _col_index_from_ref(c_el.attrib.get("r", "")) if c_el.attrib.get("r") else len(row_map)
                ctype = c_el.attrib.get("t", "")
                val = ""
                if ctype == "inlineStr":
                    val = "".join(t.text or "" for t in c_el.iter() if t.tag.endswith("}t") or t.tag == "t")
                else:
                    v_el = next((ch for ch in c_el if ch.tag.endswith("}v") or ch.tag == "v"), None)
                    if v_el is not None and v_el.text is not None:
                        if ctype == "s":
                            idx = int(v_el.text)
                            val = shared[idx] if 0 <= idx < len(shared) else ""
                        else:
                            val = v_el.text
                row_map[col_idx] = str(val).strip()
            if row_map:
                max_c = max(row_map) + 1
                rows.append([row_map.get(i, "") for i in range(max_c)])
        if not rows:
            raise ValueError(".xlsx 工作表中没有读取到有效数据")
        return rows


def read_delimited_rows(raw_bytes):
    text = None
    for enc in ("utf-8-sig", "utf-8", "gb18030"):
        try:
            text = raw_bytes.decode(enc)
            break
        except UnicodeDecodeError:
            continue
    if text is None:
        text = raw_bytes.decode("utf-8", errors="replace")
    lines = [ln for ln in text.splitlines() if ln.strip()]
    if not lines:
        raise ValueError("表格内容为空")
    delim = "\t" if "\t" in lines[0] else ","
    return [[cell.strip() for cell in row] for row in csv.reader(lines, delimiter=delim)]


def _clean_room(raw_room):
    room = str(raw_room or "").strip()
    if not room or room in ("/", "(,)", "（,）", "()"):
        return ""
    # Strip trailing capacity/equipment paren when room already has building code like "1区枫-210(81,多媒体)"
    room = re.sub(r"\(\s*,\s*\)$", "", room).strip()
    m = re.match(r"^(.+?)\((\d+),([^)]*)\)$", room)
    if m:
        place, _cap, kind = m.group(1).strip(), m.group(2), m.group(3).strip()
        if "不排场地" in kind:
            return place
        return f"{place}（{kind}）" if kind else place
    return room


def _norm_course_name(name):
    txt = str(name or "").strip()
    txt = txt.replace("(", "（").replace(")", "）")
    txt = re.sub(r"（创）$", "", txt)
    return re.sub(r"\s+", "", txt)


def _match_course_id(course_name, courses):
    exact = {c["name"]: c["id"] for c in courses if not c.get("bucket")}
    if course_name in exact:
        return exact[course_name]
    normed = _norm_course_name(course_name)
    by_norm = {}
    for c in courses:
        if c.get("bucket"):
            continue
        by_norm.setdefault(_norm_course_name(c["name"]), []).append(c["id"])
    hits = by_norm.get(normed, [])
    if len(hits) == 1:
        return hits[0]
    # Try stripping parenthetical suffixes only if unique
    base = re.sub(r"（[^）]*）", "", normed)
    if len(base) >= 3:
        base_hits = [c["id"] for c in courses if not c.get("bucket") and re.sub(r"（[^）]*）", "", _norm_course_name(c["name"])) == base]
        if len(base_hits) == 1:
            return base_hits[0]
    return None


def parse_whu_schedule_cell(default_day, cell_text, slot_times):
    """解析武大官方课表单个星期单元格，支持多段周次与两种语法格式。"""
    text = str(cell_text or "").strip()
    if not text:
        return []
    segments = [s.strip() for s in re.split(r",(?=\s*(?:\d|星期))", text) if s.strip()]
    meetings = []
    p1 = re.compile(r"^(?:星期([一二三四五六日天])\s*)?(\d+(?:-\d+)?)(?:\((单|双)\)|（(单|双)）)?周\s*(\d+(?:-\d+)?)节\s*(.*)$")
    p2 = re.compile(r"^星期([一二三四五六日天])第(\d+(?:-\d+)?)节第(\d+(?:-\d+)?)周(?:\((单|双)\)|（(单|双)）)?(?:/(.*))?$")

    for seg in segments:
        day = default_day
        m2 = p2.match(seg)
        m1 = p1.match(seg) if not m2 else None
        if m2:
            day = CN_DAY_MAP.get(m2.group(1), default_day)
            period_str = m2.group(2)
            week_str = m2.group(3)
            parity = m2.group(4) or m2.group(5) or ""
            raw_room = m2.group(6) or ""
        elif m1:
            if m1.group(1):
                day = CN_DAY_MAP.get(m1.group(1), default_day)
            week_str = m1.group(2)
            parity = m1.group(3) or m1.group(4) or ""
            period_str = m1.group(5)
            raw_room = m1.group(6) or ""
        else:
            continue

        if day not in DAYS:
            continue
        week_expr = f"{week_str}({parity})" if parity else week_str
        weeks = parse_range(week_expr, 30)
        slots = parse_range(period_str, len(slot_times))
        if not slots or slots != list(range(slots[0], slots[-1] + 1)):
            continue
        start = slot_times[slots[0] - 1].partition("–")[0]
        end = slot_times[slots[-1] - 1].partition("–")[2]
        meetings.append({
            "day": day,
            "slot": slots[0] - 1,
            "end_slot": slots[-1] - 1,
            "weeks": weeks,
            "week_label": week_expr,
            "room": _clean_room(raw_room),
            "time": f"{start}–{end}" if end else start,
        })
    return meetings


def _clean_capacity(raw):
    txt = str(raw or "").strip()
    if "\\" in txt:
        cap = txt.split("\\", 1)[0].strip()
        return f"容量 {cap}" if cap.isdigit() else txt
    return f"容量 {txt}" if txt.isdigit() else txt


def _short_section_name(teaching_class, fallback_idx):
    tcls = str(teaching_class or "").strip()
    if "-" in tcls:
        tail = tcls.rsplit("-", 1)[-1].strip()
        if tail:
            return f"{tail} 班"
    return tcls or f"{fallback_idx:02d} 班"


def _row_priority(row_major, row_grade, cur):
    target_major = (cur.get("major") or "").split("（")[0]
    target_year = str(cur.get("year") or "")
    score = 0
    if target_major and target_major in row_major:
        score += 2
        if row_major == cur.get("major"):
            score += 2
    if target_year and row_grade == target_year:
        score += 2
    return score


def parse_whu_timetable_file(raw_bytes, filename, cur, slot_times):
    """解析武大官方教务课表文件，返回结构化 sections 与核对摘要。"""
    ext = (filename or "").rsplit(".", 1)[-1].lower()
    if ext == "xls":
        rows = read_xls_rows(raw_bytes)
    elif ext == "xlsx":
        rows = read_xlsx_rows(raw_bytes)
    else:
        rows = read_delimited_rows(raw_bytes)

    if len(rows) < 2:
        raise ValueError("课表至少需要表头行与 1 行开课记录")

    header = [str(x).strip() for x in rows[0]]
    col_map = {}
    day_cols = []
    for idx, h in enumerate(header):
        if h in DAYS:
            day_cols.append((idx, h))
        elif h in HEADER_ALIASES:
            col_map[HEADER_ALIASES[h]] = idx

    if "course_name" not in col_map or not day_cols:
        raise ValueError("未识别到「课程名称」或「周一..周日」列，请上传武大教务系统导出的完整开课课表")

    courses = [c for c in cur.get("courses", []) if not c.get("bucket")]
    # Collect deduplicated rows per (course_id, teaching_class_or_section) preferring target major/grade
    raw_sections = {}
    matched_names = set()
    unmatched_names = []
    seen_unmatched = set()
    teachers = set()
    total_rows = 0

    for row_idx, row in enumerate(rows[1:], 1):
        if not any(str(x).strip() for x in row):
            continue
        total_rows += 1
        def val(key):
            i = col_map.get(key)
            return str(row[i]).strip() if i is not None and i < len(row) else ""

        cname = val("course_name")
        if not cname:
            continue
        cid = _match_course_id(cname, courses)
        if not cid:
            if cname not in seen_unmatched:
                seen_unmatched.add(cname)
                unmatched_names.append(cname)
            continue

        row_meetings = []
        for c_idx, day_name in day_cols:
            cell = row[c_idx].strip() if c_idx < len(row) else ""
            if cell:
                row_meetings.extend(parse_whu_schedule_cell(day_name, cell, slot_times))
        if not row_meetings:
            continue

        tcls = val("teaching_class")
        sec_label = _short_section_name(tcls, row_idx)
        teacher = val("teacher")
        title = val("teacher_title")
        cap = _clean_capacity(val("capacity"))
        code = val("course_code")
        remark = val("remark")
        row_major = val("major")
        row_grade = val("grade")
        prio = _row_priority(row_major, row_grade, cur)

        sec_key = tcls or f"{cid}::{sec_label}::{row_idx}"
        decorated = [{
            **m,
            "section": sec_label,
            "teaching_class": tcls,
            "course_code": code,
            "teacher": teacher,
            "teacher_title": title,
            "capacity": cap,
            "remark": remark,
            "target_grade": row_grade,
            "target_major": row_major,
        } for m in row_meetings]

        prev = raw_sections.get((cid, sec_key))
        if prev is None or prio > prev[0]:
            raw_sections[(cid, sec_key)] = (prio, sec_label, decorated)
        matched_names.add(cname)
        if teacher and teacher != "待定":
            teachers.add(teacher)

    sections = defaultdict(dict)
    # Sort so sections matching current major/grade stay first when tied
    for (cid, sec_key), (prio, sec_label, meetings) in sorted(raw_sections.items(), key=lambda x: (-x[1][0], x[1][1], x[0][1])):
        key = sec_label
        if key in sections[cid]:
            teacher = meetings[0].get("teacher") or ""
            tail = teacher if teacher and teacher != "待定" else (sec_key.split("-")[-1] if "-" in sec_key else str(len(sections[cid]) + 1))
            key = f"{sec_label} · {tail}"
            if key in sections[cid]:
                key = f"{sec_label} · {len(sections[cid]) + 1}"
            for m in meetings:
                m["section"] = key
        sections[cid][key] = meetings

    if not sections:
        raise ValueError(f"已读取 {total_rows} 行课表，但没有课程匹配到当前培养方案「{cur.get('major')}」")

    all_meetings = [m for grp in sections.values() for ms in grp.values() for m in ms]
    all_weeks = sorted({w for m in all_meetings for w in m.get("weeks", [])})
    term_label = ""
    if "year" in col_map and len(rows) > 1 and col_map["year"] < len(rows[1]):
        yr = str(rows[1][col_map["year"]]).strip()
        tm = str(rows[1][col_map["term"]]).strip() if "term" in col_map and col_map["term"] < len(rows[1]) else ""
        if yr:
            term_label = f"{yr} 学年第 {tm} 学期" if tm else yr

    return {
        "sections": dict(sections),
        "summary": {
            "filename": filename or "官方课表",
            "term": term_label or "官方课表",
            "total_rows": total_rows,
            "matched_courses": len(sections),
            "matched_sections": sum(len(grp) for grp in sections.values()),
            "matched_meetings": len(all_meetings),
            "teachers": len(teachers),
            "weeks": all_weeks,
            "matched_names": sorted(matched_names),
            "unmatched_count": len(unmatched_names),
            "unmatched_preview": unmatched_names[:12],
        },
    }
