"""Article-wide name and spin-off checks. No network, no edits, no project paths."""
import html
import re
from collections import defaultdict

# Handwritten drafts also use inline div wrappers. Do not count quotes as names.
MARK = re.compile(
    r"""<(span|div)\b[^>]*?\bstyle=["'][^"']*?(?<![\w-])color\s*:\s*(#[a-f0-9]{6})\b[^>]*>"""
    r"""\s*<big>\s*'''([^<\n]+?)'''\s*</big>\s*</\1>""", re.I)
OMIT = re.compile(r"<!--.*?-->|<(center|blockquote|small|ref|nowiki)\b[^>]*>.*?</\1>"
                  r"|<(?:i|span|div)\b[^>]*>\s*'''[“「『].*?'''\s*</(?:i|span|div)>"
                  r"|\{\{(?:cb|news)\|.*?\}\}", re.I | re.S)
GAME = {"VSR": ("碧蓝幻想VSR", "GBVSRlogo.png", "vs-mark"),
        "Relink": ("碧蓝幻想Relink", "Relinklogo.png", "rl-mark")}
FRAME = ("box-sizing:border-box;display:flex;flex-direction:column;justify-content:center;"
         "width:140px;height:74px;padding:0 5px;margin:0 auto 4px;line-height:0;"
         "border:1px solid #b19055;border-top-color:#947039;border-bottom-color:#765628;"
         "background-color:#f8fbff;background-image:linear-gradient(180deg,#e6edf9 0%,"
         "#f9fcff 36%,#fff 65%,#f6f6f9 100%);box-shadow:inset 0 0 6px #c4cfe1,0 1px 1px #b3a690")


def visible(text):
    text = re.sub(r"\[\[(?:[^|\]]+\|)?([^\]]+)\]\]", r"\1", text)
    text = re.sub(r"\[https?://\S+\s+([^\]]+)\]", r"\1", text)
    return html.unescape(re.sub(r"<[^>]*>|'{2,3}", "", text))


def narrative(blocks):
    """Keep order and the visible offset of each marked word, independent of tag lengths."""
    lines, marks = [], defaultdict(list)
    for key, block in blocks.items():
        text = OMIT.sub("\n", block["text"])
        for raw in text.splitlines():
            text_line = visible(raw)
            if not text_line.strip():
                continue
            for hit in MARK.finditer(raw):
                word = visible(hit[3]).strip()
                marks[word].append((len(lines), len(visible(raw[:hit.start()])), hit[2].upper()))
            lines.append((key, text_line))
    return lines, marks


def valid_strings(values):
    return isinstance(values, list) and all(isinstance(v, str) and v.strip() for v in values)


def members(plan):
    """The independently checked cast is the source of expected names, not the existing markup."""
    if not isinstance(plan, dict) or not isinstance(plan.get("people"), list):
        raise ValueError("人物清单需要 people 数组")
    if set(plan) - {"people", "terms", "no_people"}:
        raise ValueError("未知的人物清单字段，支持 people、terms、no_people")
    if not plan["people"] and not (isinstance(plan.get("no_people"), str) and plan["no_people"].strip()):
        raise ValueError("空名单须说明正文没有有效人名的依据")
    aliases, rows, old = {}, {}, set()
    for raw in plan["people"]:
        row = {"name": raw} if isinstance(raw, str) else raw
        if not isinstance(row, dict) or set(row) - {"name", "aliases", "old", "first", "id", "color", "reason"}:
            raise ValueError("人物清单含未知字段或无效条目")
        name = row.get("name")
        forms = row.get("aliases", [])
        obsolete = row.get("old", [])
        if not valid_strings([name]) or not valid_strings(forms) or not valid_strings(obsolete):
            raise ValueError("name、aliases 和 old 需要有效的姓名")
        if "color" in row and not re.fullmatch(r"#[0-9a-fA-F]{6}", str(row["color"])):
            raise ValueError(f"{name} 色号格式不正确")
        for word in [name, *forms]:
            if word in aliases:
                raise ValueError(f"重复或有歧义的姓名 {word}，请先核对身份")
            aliases[word] = name
        old.update(obsolete)
        rows[name] = row
    if old.intersection(aliases):
        raise ValueError("异译与有效名重合，请先核对身份")
    return rows, aliases, old


# Only the subject's own handbook uses a hair change to restart the emphasis.
VIKALA_COLORS = {"碧卡拉": {"#C23662", "#651D40"}, "碧奇": {"#C23662"}}


def vikala_errors(marks, intro):
    legend = {visible(m[3]): m[2].upper() for m in MARK.finditer(intro)}
    errors = []
    if (legend.get("白发的碧卡拉（碧奇）") != "#C23662"
            or legend.get("黑发的碧卡拉") != "#651D40"
            or "每次切换发色后" not in visible(intro)):
        errors.append("碧卡拉本人篇须保留白发、黑发图例和换发色后的首次称名说明")
    for word, allowed in VIKALA_COLORS.items():
        actual = {c for _, _, c in marks.get(word, ())}
        if actual - allowed:
            errors.append(f"「{word}」姓名颜色与发色图例不符")
        if word == "碧卡拉" and not allowed.issubset(actual):
            errors.append("碧卡拉本人篇缺少白发或黑发的首次姓名标色，不能整篇去重")
    return errors


def name_errors(blocks, plan=None, *, owner="", intro=""):
    lines, marks = narrative(blocks)
    vikala = owner == "碧卡拉"
    errors = vikala_errors(marks, intro) if vikala else []
    if plan is None:
        if lines and not marks:
            errors.append("旁白姓名整篇零标色。单独核对正文，彩色台词、标题和图例不计入姓名")
        for word, places in marks.items():
            if len(places) > 1 and not (vikala and word in VIKALA_COLORS):
                errors.append(f"「{word}」重复标色 {len(places)} 次，请核对同名、称号与非人名强调")
        return errors
    rows, aliases, obsolete = members(plan)
    terms = plan.get("terms", [])
    if not valid_strings(terms) or set(terms) & (set(aliases) | obsolete):
        raise ValueError("terms 只应列出独立的非人名词条")
    if not rows and lines and any(w in text for _, text in lines for w in ("团长", "露莉亚")):
        errors.append("空人物清单与旁白中的主角团称名不符")
    for w in sorted(marks.keys() - aliases.keys() - set(terms)):
        errors.append(f"「{w}」已强调但未列入人物清单，请核对身份或非人名用途")
    # Longest match wins: 碧卡拉, 库碧拉, 碧蓝幻想 and 碧 must not share one hit.
    choices = set(aliases) | obsolete | set(terms)
    if not choices:
        return errors
    pattern = re.compile("|".join(map(re.escape, sorted(choices, key=lambda v: (-len(v), v)))))
    seen = defaultdict(list)
    for i, (key, line) in enumerate(lines):
        for hit in pattern.finditer(line):
            word = hit[0]
            if word in obsolete:
                errors.append(f"ID {key} 旁白仍用异译「{word}」")
            elif word in aliases:
                seen[aliases[word]].append((i, hit.start(), word))
    for name, row in rows.items():
        hits = seen[name]
        wanted = row.get("first")
        if wanted is not None:
            # Quoted context is allowed to skip e.g. a shop name. It must select one actual occurrence.
            if not isinstance(wanted, str) or not re.fullmatch(r"[^【】]*【[^【】]+】[^【】]*", wanted):
                raise ValueError(f"{name} 的 first 应以【】圈出原句中的一个姓名")
            a, _, tail = wanted.partition("【")
            word, _, b = tail.partition("】")
            hits = [(i, at, w) for i, at, w in hits if w == word
                    and ("id" not in row or str(row["id"]) == lines[i][0])
                    and lines[i][1][:at].endswith(a) and lines[i][1][at+len(w):].startswith(b)]
            if len(hits) != 1:
                errors.append(f"「{name}」核定原句匹配到 {len(hits)} 处，需重新定位")
                continue
            if hits[0] != seen[name][0] and not str(row.get("reason", "")).strip():
                errors.append(f"「{name}」越过更早的称名，须记录跳过店名等用法的原因")
        elif "id" in row:
            raise ValueError(f"{name} 的 id 需要与 first 原句一起使用")
        found = [(i, at, w, c) for w in [name, *row.get("aliases", [])] for i, at, c in marks.get(w, ())]
        if not hits:
            errors.append(f"未定位「{name}」，请检查译名、别称和人物清单")
            continue
        key = lines[hits[0][0]][0]
        if not found:
            errors.append(f"ID {key}「{name}」漏标")
        elif vikala and name == "碧卡拉" and set(row.get("aliases", [])) <= {"碧奇"}:
            first = min(found)
            if first[:3] != hits[0]:
                errors.append(f"ID {key}「碧卡拉」首次姓名标色位置错误")
            if "color" in row and row["color"].upper() != first[3]:
                errors.append("碧卡拉首次标色色号与人物清单不符")
        elif len(found) != 1:
            errors.append(f"「{name}」及其别称重复标色 {len(found)} 次")
        elif found[0][:3] != hits[0]:
            errors.append(f"「{name}」标色位置错误，首次有效提及在 ID {key}")
        elif "color" in row and row["color"].upper() != found[0][3]:
            errors.append(f"「{name}」与指定颜色不一致")
    return errors


def framed(style, width=None, wiki=False):
    css = {}
    for part in style.lower().replace("!important", "").split(";"):
        k, _, v = part.partition(":")
        css[k.strip()] = " ".join(v.split())
    if width:
        css.setdefault("width", str(width)+"px")
    expected = {"width": "140px", "height": "74px", "box-sizing": "border-box", "border": "1px solid #b19055"}
    if wiki:
        expected.update({"border-top-color": "#947039", "border-bottom-color": "#765628"})
    return all(css.get(k) == v for k, v in expected.items())


def game_errors(ck, wiki, pairs=()):
    parts = ck.TAB.split(wiki.partition("</tabber>")[0])[1:]
    tabs = dict(zip(parts[::2], parts[1::2]))
    main = tabs.get("文字简版", wiki if not parts else "")
    headings = ck.section_titles(main)
    errors, allowed = [], {}
    for entry in pairs:
        m = re.fullmatch(r"(Relink|VSR)=(\d+),(\d+)", entry)
        if not m or m[1] in allowed or m[2] == m[3]:
            raise ValueError("--game-pair 应为 Relink=主线ID,个人线ID 或 VSR=主线ID,个人线ID")
        allowed[m[1]] = [m[2], m[3]]
    for game, (title, file, cls) in GAME.items():
        labels = {title, "碧蓝幻想GBVSR", "GBVS", "GBVSR", "VSR"} if game == "VSR" else {title, "Relink"}
        sections = [main[end:headings[i+1][1] if i+1 < len(headings) else len(main)]
                    for i, (h, _, end) in enumerate(headings) if h in labels]
        image = re.compile(r"\[\[(?:File|文件|图像):"+re.escape(file)+r"(?:\|[^\]]*)?\]\]", re.I)
        if not sections and not image.search(wiki) and game not in allowed:
            continue
        if len(sections) != 1:
            errors.append(f"{game} 应有一个独立三级标题，实际 {len(sections)} 个")
        blocks = [dict(ck.raw_fields(m)) for section in sections for m in ck.BLOCK.finditer(section)]
        ids = [b.get("ID", "").strip() for b in blocks]
        titles = [ck.plain(b.get("title", "")) for b in blocks]
        known = game == "Relink" and titles == ["《无尽黄昏》剧情", "《无尽黄昏》命运篇章"]
        if game in allowed and ids != allowed[game]:
            errors.append(f"{game} 折叠顺序与核定的主线、个人线 ID 不符")
        if len(ids) != 1 and not (len(ids) == 2 and (known or ids == allowed.get(game))):
            errors.append(f"{game} 实有 {len(ids)} 个折叠，应合为一栏。只有重要主线与个人线可核定为两栏")
        if tabs and not any(label.startswith("录制版") for label in tabs):
            errors.append(f"{game} 缺少可核对 Logo 的录制版")
        for label, body in (tabs or {"文字简版": main}).items():
            outside = ck.BLOCK.sub("", body)
            if label == "文字简版" and len(sections) == 1:
                section = ck.BLOCK.sub("", sections[0])
                if len(image.findall(section)) != len(image.findall(outside)):
                    errors.append(f"{game} 文字简版 Logo 须放在本作标题下")
                outside = section
            logos = list(image.finditer(outside))
            if label.startswith(("文字简版", "录制版")) and not logos:
                errors.append(f"{label} 缺少 {file}")
            for match in logos:
                frame = re.search(r'<div\b([^>]*)>\s*<center>\s*$', outside[:match.start()], re.I)
                attrs = dict(re.findall(r'([\w-]+)="([^"]*)"',frame[1])) if frame else {}
                if (cls not in attrs.get("class", "").split() or not framed(attrs.get("style", ""), wiki=True)
                        or not re.match(r"\s*</center>\s*</div>", outside[match.end():], re.I)):
                    errors.append(f"{label} 的 {file} 必须单独套用 140 × 74 px 金框")
    return errors


def preview_frame(panel, tag, attrs, group, width):
    """Check the wrapper, a legacy framed img, or the existing scoped preview CSS."""
    if framed(tag) or framed(attrs, width):
        return True
    for flag in ("data-vs", "data-rl"):
        if re.search(r"\b"+flag+r"\b", group):
            rule = re.search(r"\.pics\["+flag+r"\]\s+a\s*\{([^}]+)\}",panel)
            if rule and framed(rule[1]):
                return True
    return False
