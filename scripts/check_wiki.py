"""Read-only checks for GBTV multiline HuijiCollapsed articles and v6-style HTML."""
import argparse
import csv
import html
import io
import json
import re
import sys
from contextlib import nullcontext
from pathlib import Path
from statistics import median
from urllib.parse import unquote, urlsplit, parse_qs
from zipfile import BadZipFile, ZipFile

import handbook_checks as hb

BLOCK = re.compile(r"(?ms)^[^\S\r\n]*\{\{HuijiCollapsed[^\S\r\n]*\n.*?^[^\S\r\n]*\}\}[^\S\r\n]*$")
FIELD = re.compile(r"(?m)^[^\S\r\n]*\|(title|ID|style|text|text-style|title-style|body-style)[^\S\r\n]*=")
TAB = re.compile(r"(?m)^\|-\|(.+?)=[^\S\r\n]*\n")
SECTION = re.compile(r"(?m)^===(?!=)(.+?)===[ \t]*$")
PERSONAL_AXIS = re.compile(
    r"(?m)^(个人线时间轴（按(?:版本与解锁|剧情发展)顺序）)<br>[ \t]*\n(.+?)<br>[ \t]*$")
STORY_ANCHOR = re.compile(r'<span id="crew-story-([\w-]+)"></span>')
STORY_LINK = re.compile(r"\[\[#crew-story-([\w-]+)\|([^\]\n]+)\]\]")
READING_NOTE = re.compile(r"<small>((?!本节由 AI)[^\n]*?\[\[(?:#crew-story-|船员手册/)[^\n]*?)</small><br>")
MAIN_STORY = "主线参与剧情"
NOVELS = "官方番外小说"
GAMES = ("碧蓝幻想VSR", "碧蓝幻想Relink")
TAG = re.compile(r'<a class="tag" href="([^"]+)"[^>]*>([^<]*)</a>')


def need(ok, reason):
    if not ok:
        raise ValueError(reason)


def read(path):
    return path.read_text(encoding="utf-8-sig")


def raw_fields(match):
    pairs = FIELD.split(match.group().rstrip()[:-2])[1:]
    return list(zip(pairs[::2], pairs[1::2]))


def parse(wiki):
    blocks = {}
    for match in BLOCK.finditer(wiki):
        pairs = raw_fields(match)
        fields = {k: v.strip() for k, v in pairs}
        line = wiki.count("\n", 0, match.start()) + 1
        need(len(fields) == len(pairs), f"行 {line} 存在重复字段")
        for k in ("ID", "title", "text"):
            need(fields.get(k), f"行 {line} 缺少 {k} 或内容为空")
        key = fields["ID"]
        need(key not in blocks, f"重复折叠 ID {key}")
        css = fields.get("title-style", "")
        if "linear-gradient" in css and "background-color:" not in css:
            print(f"提示  ID {key} 的渐变缺少纯色回退")
        blocks[key] = fields
    need(blocks and len(blocks) == wiki.count("{{HuijiCollapsed"), "请检查折叠模板的起止行和数量")
    for left, right in [("{{", "}}"), ("[[", "]]"), ("<tabber>", "</tabber>")]:
        need(wiki.count(left) == wiki.count(right), f"标记数量不符 {left} {right}")
    need(not re.search(r"file:///|[a-zA-Z]:[\\/]Users[\\/]|data-copy=", wiki, re.I),
         "Wiki 源码中混有本地路径或预览控件")
    return blocks


def compare(old, new, blocks, *, breaks=False):
    previous = parse(old)
    ids = [k for k in blocks if k in previous]
    def report(label, items):
        if items:
            print(f"{label}  " + "、".join(items))
    report("新增", [k for k in blocks if k not in previous])
    report("移除", [k for k in previous if k not in blocks])
    if ids != [k for k in previous if k in blocks]:
        print("已有折叠栏顺序改变")
    changed = [k for k in ids if blocks[k]["text"] != previous[k]["text"]]
    def without_colors(block):
        return re.sub(r'(?i)(?<=color:)#[0-9a-f]{6}\b', "#", block["text"])
    repainted = [k for k in changed if without_colors(blocks[k]) == without_colors(previous[k])]
    report("正文仅色号变化的 ID", repainted)
    other = [k for k in changed if k not in repainted]
    if breaks:
        reflowed = [k for k in other if flow_text(previous[k]["text"]) == flow_text(blocks[k]["text"])]
        report("正文仅换行、缩进或同色台词分块变化的 ID", reflowed)
        other = [k for k in other if k not in reflowed]
    report("正文另有变化的 ID", other)
    for field in ("title", "title-style", "style", "text-style", "body-style"):
        report(f"{field} 改动的 ID", [k for k in ids if blocks[k].get(field) != previous[k].get(field)])
    # Removing a second portrait is fine if its destination survives as a text link.
    videos = re.compile(r'https?://(?:www\.)?bilibili\.com/video/[^\s|\]<>]+')
    lost = set(videos.findall(old)) - set(videos.findall(new))
    report("旧版有而新版未见的录制地址，请核对分 P", sorted(lost))
    if BLOCK.sub("", old) != BLOCK.sub("", new):
        print("折叠栏以外的源码有变化，请检查时间轴、标题、图链及附页")
    if old == new:
        print("两版相同")


def copy_parts(wiki):
    # GBTV v6: full text, each section and its folds, then each remaining tab.
    tabs = list(TAB.finditer(wiki))
    need(tabs and tabs[0][1] == "文字简版", "此预览检查适用于以文字简版为首个标签的 GBTV 格式")
    end = wiki.find("</tabber>", tabs[-1].end())
    need(end > 0, "缺少 </tabber>")
    bodies = [wiki[t.end():stop].removesuffix("\n")
              for t, stop in zip(tabs, [n.start() for n in tabs[1:]] + [end])]
    yield wiki
    for sec in re.split(r"(?m)(?=^===(?!=))", bodies[0])[1:]:
        yield sec.rstrip()
        yield from BLOCK.findall(sec)
    yield from bodies[1:]


def plain(s):
    s = TAG.sub("", s)
    s = re.sub(r"\{\{cb\|([^}]+)\}\}", r"\1", s)
    s = re.sub(r"\[\[(?:[^|\]]+\|)?([^\]]+)\]\]", r"\1", s)
    s = re.sub(r"<[^>]*>|-{4,}|'{2,3}", "", s)
    return re.sub(r"\s+", "", html.unescape(s))


BR = re.compile(r"<br\s*/?>", re.I)
CENTER = re.compile(r"<center\b[^>]*>.*?</center>", re.I | re.S)


def flow_text(text):
    """Keep punctuation, links, colours and deliberate spaces inside a line."""
    text = re.sub(r"\n(?:　　)?", "", BR.sub("", text))
    # A single same-colour dialogue block may become several centred utterances.
    return re.sub(r"""(<center><i><span style="color:#[\da-fA-F]{6};">''')[^<]*('''</span></i></center>)(?:\1[^<]*\2)+""",
                  lambda m: m[0].replace(m[2] + m[1], ""), text)


def review_breaks(label, wiki):
    """Report layout cues, without enforcing a target length or rewriting the page."""
    sizes, doubles, centers = [], {}, {}
    for match in BLOCK.finditer(wiki):
        fields = dict(raw_fields(match))
        key, body = fields["ID"].strip(), BR.sub("<br>", fields["text"])
        doubles[key] = len(re.findall(r"<br>(?:\s*<br>)+", body))
        centers[key] = sum(s.count("<br>") for s in CENTER.findall(body))
        for line in CENTER.sub("\n", body).replace("<br>", "\n").splitlines():
            if line.startswith("　　") and (content := plain(line)):
                sizes.append(len(content))
    mid = f"{median(sizes):g}" if sizes else "无"
    print(f"{label}  按两个全角空格起段统计，共 {len(sizes)} 段，去标记后段长中位数 {mid}")
    for kind, counts in (("连续 <br>", doubles), ("居中块内的 <br>", centers)):
        ids = "、".join(k for k, n in counts.items() if n)
        print(f"  {kind} {sum(counts.values())} 处" + (f"  请复看 ID {ids}" if ids else ""))


# Optional checks for the shared Nier/Caim conventions. Source notes keep original titles.
SOLOMON_COLORS = {
    "修雷": "#4700C3", "贝蕾希娅": "#595F81", "拉斯凯德": "#BC00B9",
    "莉加＝诺尔芙": "#5A5A5A", "诺尔芙": "#5A5A5A", "伊格泽基斯": "#717070",
}
OLD_NAMES = {"芙蕾": "修雷", "莉嘉＝诺尔芙": "莉加＝诺尔芙", "伊格泽奇斯": "伊格泽基斯"}
SOL_TITLES = ("间章：世界飞沫，扭曲的代价", "间章：流转吧，命运")
SOL_PARTS = ("泡沫之塞菲拉", "在飞沫核心等候之人", "扭曲的代价")


def solomon_label(label, where, color=None):
    label = plain(label)
    for old, new in OLD_NAMES.items():
        if label == old or (color is None and old in label):
            raise ValueError(f"{where} 出现「{old}」，所罗门篇统一用「{new}」")
    expected = SOLOMON_COLORS.get(label)
    if expected and color:
        need(color.upper() == expected, f"{where} {label} 的颜色为 {color}，尼娅稿用 {expected}")


def check_solomon(wiki, blocks):
    # Match by section/title, never by character-specific numeric IDs.
    ids = set()
    ordered = iter(blocks)
    for section in re.split(r"(?m)(?=^===(?!=))", wiki):
        heading = plain(section.split("\n", 1)[0])
        for _ in BLOCK.finditer(section):
            ident = next(ordered)
            block = blocks[ident]
            title = plain(block["title"])
            first = any(t in title for t in ("泡沫之塞菲拉", "世界飞沫", "飞沫核心", "扭曲的代价"))
            second = re.fullmatch(r"(?:间章[：:])?(?:转动|流转|轮转)吧[，,]命运啊?", title)
            if "所罗门的贤者" not in heading + title and not first and not second:
                continue
            ids.add(ident)
            if first:
                need(title == SOL_TITLES[0], f"ID {ident} 合并标题应为「{SOL_TITLES[0]}」")
                if not all(t in plain(block["text"]) for t in SOL_PARTS):
                    print(f"提示  ID {ident} 复查栏首三段合并说明")
            if second:
                need(title == SOL_TITLES[1], f"ID {ident} 标题应为「{SOL_TITLES[1]}」")
            solomon_label(title + block["text"], f"ID {ident}")
            for color, name in re.findall(r'<span style="color:(#\w{6});"><big>(.*?)</big>', block["text"], re.S):
                solomon_label(name, f"ID {ident}", color)
    need(ids, "未识别到所罗门篇，请检查大节标题或省略 --solomon")
    for label in re.findall(r'\[https?://\S+ ([^\]\n]+)\]', wiki):
        if label.endswith(("（战前）", "（战后）")):
            need(not re.search(r"转动吧，命运|轮转吧，命运啊|守候于飞沫核心之人|等待在飞沫核心之人", label),
                 f"图文入口仍用旧题名 {label}")
    print(f"按尼娅稿复核所罗门篇 {len(ids)} 栏的已知译名、间章题和姓名配色")
    return ids


# Each file in an ordered list occupies one slot, including lists mixing both sources.
CSV_REF = re.compile(r'<li><a href="([^"]+\.csv)"')
AI_REF = re.compile(r"https://github\.com/BLHXFY-Group/AI-Translation/blob/([0-9a-f]{40})/(story/[^?#]+\.csv)")
AI_TAG = re.compile(r'<a class="tag remote" href="([^"]+)"[^>]*\bdata-label="([^"]+)"')


def reference_id(refs, url, label, key):
    mark = re.search(r"·\s*(\d+)\s*/\s*(\S+)\s*$", html.unescape(label))
    need(mark, f"ID {key} 引用格式异常 {label}")
    number = int(mark[1])
    need(0 < number <= len(refs) and refs[number-1] == url, f"ID {key} 文件序号错位 {label}")
    return mark[2]


def ai_lines(archive, url):
    match = AI_REF.fullmatch(html.unescape(url))
    need(match, f"AI-Translation 链接需固定到完整提交 {url}")
    member = f"AI-Translation-{match[1]}/{unquote(match[2])}"
    need(".." not in member.split("/") and "\\" not in member, f"异常 ZIP 路径 {member}")
    try:
        stream = archive.open(member)
    except KeyError:
        raise ValueError(f"ZIP 中找不到 {member}，请核对提交和路径") from None
    with io.TextIOWrapper(stream, encoding="utf-8-sig", newline="") as data:
        rows = csv.reader(data)
        header = next(rows, [])
        need("id" in header and "text" in header, f"缺少剧情 CSV 表头 {member}")
        column = header.index("id")
        lines = {}
        while True:
            start = rows.line_num + 1
            row = next(rows, None)
            if row is None:
                break
            if len(row) > column and row[column]:
                lines[start] = row[column]
        return lines


def check_ai_refs(chunk, key, archive, cache):
    refs = CSV_REF.findall(chunk)
    for url in refs:
        if "/AI-Translation/blob/" in url and url not in cache:
            cache[url] = ai_lines(archive, url)
    tags = AI_TAG.findall(chunk)
    for link, label in tags:
        url, _, anchor = link.partition("#")
        row = reference_id(refs, url, label, key)
        need(url in cache and re.fullmatch(r"L[1-9]\d*", anchor), f"ID {key} 公开引文地址异常 {link}")
        need(cache[url].get(int(anchor[1:])) == row, f"ID {key} GitHub 行号 {anchor} 与 CSV id 不符 {label}")
    return len(tags)


def check_refs(chunk, key, root, cache):
    refs = CSV_REF.findall(chunk)
    for url in refs:
        if not url.startswith("file:") or url in cache:
            continue
        prefix = root.as_uri().rstrip("/") + "/"
        uri = unquote(html.unescape(url))
        need(uri.startswith(unquote(prefix)), f"ID {key} 引用不在指定目录内 {uri}")
        file = (root / uri[len(unquote(prefix)):]).resolve()
        need(file.is_relative_to(root) and file.suffix.lower() == ".csv", f"范围外路径 {file}")
        with file.open(encoding="utf-8-sig", newline="") as data:
            cache[url] = {r["id"] for r in csv.DictReader(data) if r.get("id")}
    tags = TAG.findall(chunk)
    for url, label in tags:
        row = reference_id(refs, url, label, key)
        need(url in cache and row in cache[url], f"ID {key} 找不到 CSV 行 {label}")
    return len(tags)


def props(css):
    return dict(x.strip().split(":", 1) for x in css.split(";") if ":" in x)


def title_samples(key, block):
    """Sample the solid fallback and the two-stop sRGB gradient used by GBTV."""
    css = props(block.get("title-style", ""))
    base = css.get("background-color", "").strip()
    color = r"#[0-9a-fA-F]{6}"
    need(re.fullmatch(color, base), f"ID {key} 缺少可检查的六位十六进制纯色底")
    blend = css.get("background-image", "none").strip()
    left = right = base
    if blend.lower() != "none":
        pattern = rf"linear-gradient\(\s*(?:[+-]?[\d.]+deg\s*,\s*)?({color})\s*,\s*({color})\s*\)"
        match = re.fullmatch(pattern, blend, re.I)
        need(match, f"ID {key} 仅支持两色线性渐变，请核对 {blend}")
        left, right = match.groups()

    def luminance(rgb):
        def linear(x):
            x /= 255
            return x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4
        return sum(w * linear(x) for w, x in zip((.2126, .7152, .0722), rgb))

    solid, start, end = (bytes.fromhex(c[1:]) for c in (base, left, right))
    middle = [(a + b) / 2 for a, b in zip(start, end)]
    return [luminance(rgb) for rgb in (solid, start, middle, end)]


def check_progression(blocks, group):
    keys = [k.strip() for k in group.split(",")]
    need(len(keys) >= 2 and all(keys) and len(set(keys)) == len(keys),
         f"--progression 需要至少两个不同的折叠 ID，收到 {group!r}")
    missing = [k for k in keys if k not in blocks]
    need(not missing, "渐进配色组中找不到 ID " + "、".join(missing))
    selected = set(keys)
    need(keys == [k for k in blocks if k in selected], f"请按页面顺序填写折叠 ID {group}")
    samples = [title_samples(k, blocks[k]) for k in keys]
    for i, (prev, curr) in enumerate(zip(samples, samples[1:])):
        for position, a, b in zip(("纯色底", "起点", "中点", "终点"), prev, curr):
            need(a > b, f"ID {keys[i]} → {keys[i+1]} 的{position}未逐章变深，相对亮度 {a:.4f} → {b:.4f}")
    print("标题逐栏由浅到深  " + " → ".join(keys))


PARTY_COLORS = {"团长": "#8D6A3E", "露莉亚": "#4084AD", "碧": "#D56D6C"}


def check_party_label(label, color, where):
    # Only exact speaker names, including the explicitly credited illusions in Caim.
    name = plain(label).removesuffix("（幻影）")
    expected = PARTY_COLORS.get(name)
    if expected:
        need(color.upper() == expected, f"{where} {label} 应用尼娅稿的 {expected}，实际 {color}")


def check_party_names(wiki):
    """Recognize bold names and explicit speaker prefixes, not mentions in the dialogue."""
    count = 0
    for m in re.finditer(r'<(div|span)\b[^>]*?\bstyle=["\x27][^"\x27]*?(?<![\w-])color:\s*'
                         r'(#[0-9a-f]{6})\b[^>]*>\s*(?:<big>([^<]+)</big>\s*</\1>'
                         r'|([^<\n:：]{1,16})(?=\s*[:：]|</\1>))', wiki, re.I):
        label = plain(m[3] or m[4])
        if label.removesuffix("（幻影）") in PARTY_COLORS:
            line = wiki.count("\n", 0, m.start()) + 1
            check_party_label(label, m[2], f"行 {line}")
            count += 1
    return count


def review_colors(key, text, prose, swatches):
    # GBTV uses bold spans for quotations and <big> for names. Omit unbolded advisories.
    wiki = re.findall(r"""<span style="color:(#[0-9a-f]{6});">((?:<big>)?'''.*?)</span>""",
                      text, re.I | re.S)
    rendered = re.findall(r'<(blockquote|strong)\b([^>]*)>(.*?)</\1>', prose, re.S)
    need(len(wiki) == len(rendered), f"ID {key} 台词或彩色强调数量不符，请核对标记")
    for i, ((color, source), (kind, attrs, content)) in enumerate(zip(wiki, rendered), 1):
        expected = "strong" if source.startswith("<big>") else "blockquote"
        actual = re.search(r'style="color:(#[0-9a-f]{6});?"', attrs, re.I)
        need(kind == expected and plain(source) == plain(content) and
             actual and actual[1].upper() == color.upper(),
             f"ID {key} 第 {i} 处彩字与源码不一致，预期 {color} {plain(source)[:24]}")
        label = re.search(r'\btitle="([^"]+)"', attrs)
        name = html.unescape(label[1]) if label else "未署名"
        if kind == "strong":
            name = plain(content)
        check_party_label(name, color, f"ID {key} 第 {i} 处彩字")
        swatches.setdefault(color.upper(), set()).add(name)
    return len(wiki)


def review_palette(page, swatches):
    # Exact labels only. A term, alias or recording is not necessarily a separate speaker.
    entries = re.findall(r'<div class="key"><i style="background:(#\w{6})"></i><b>([^<]+)</b>'
                         r'<code>(#\w{6})</code>', page)
    entries += re.findall(r'<section class="example" style="--speaker:(#\w{6})">'
                          r'.*?<b>([^<]+)</b>.*?<code>(#\w{6})</code>', page, re.S)
    grey = re.search(r'<div class="npcstrip">.*?<code>(#[0-9a-fA-F]{6})</code>', page, re.S)
    if grey:
        dot = re.search(r'\.npcstrip i\s*\{[^}]*?background:\s*(#[0-9a-fA-F]{6})', page)
        need(grey[1].upper() in swatches and (not dot or dot[1].upper() == grey[1].upper()),
             "共用灰色图例与色块或正文不符")
    for color, label, value in entries:
        name = plain(label)
        check_party_label(name, color, "图例")
        need(color.upper() == value.upper(), f"图例 {name} 色块和标示色号不符")
        used = {c for c in swatches if name in swatches[c]}
        need(not used or used == {color.upper()}, f"图例 {name} 与正文颜色不符，请复核同名或多色用法")
    labels = ["/".join(sorted(names)) for names in swatches.values()]
    for color, label in zip(swatches, labels):
        if len(swatches[color]) > 1:
            print(f"同色 {color}  {label}，请确认别名、共用色或特意强调的词")
    if len(swatches) < 2:
        return
    try:
        import numpy as np
        from skimage.color import deltaE_ciede2000, rgb2lab
    except ImportError:
        print("缺少 NumPy 或 scikit-image，请目视比较本页人物色")
        return
    rgb = np.array([list(bytes.fromhex(c[1:])) for c in swatches]) / 255
    lab = rgb2lab(rgb)
    i, j = np.triu_indices(len(lab), 1)
    distances = deltaE_ciede2000(lab[i], lab[j])
    print("同页最近的几对不同颜色（CIEDE2000，仅供目视复核）")
    for k in distances.argsort()[:3]:
        print(f"  {distances[k]:.2f}  {labels[i[k]]} / {labels[j[k]]}")


def check_version_prefixes(wiki, blocks, page=None):
    """Distinguish edition labels from proper names and recording credits."""
    edition = (r"(?:本体|季节|活动|限定|盛装|礼服|婚纱|泳装|浴衣|万圣节?|圣诞节?|情人节|新年|"
               r"正月|联动|周年|白情|夏日|冬日|正装|和服|偶像|神将|特别|庆典|XX|[火水土风光暗](?:属性)?)版")
    marker = rf"(?:[（(【\[「]{edition}[）)】\]」]|{edition})"
    prefix = re.compile(rf"^{marker}(?:\s*[：:·｜|–—／/-]\s*|\s+|(?<=[）)】\]」]))")
    suffix = re.compile(rf"(?:\s*[：:·｜|–—／/-]\s*|\s+){marker}$|[（(【\[「]{edition}[）)】\]」]$")
    outside = BLOCK.sub("", wiki.partition("</tabber>")[0])
    titles = set()

    def check_title(where, raw):
        text = html.unescape(re.sub(r"<[^>]*>|'{2,3}", "", raw)).strip()
        need(not (prefix.search(text) or suffix.search(text) or re.fullmatch(marker, text)),
             f"{where} 请去掉附加版本标签，只写章名  {text}")
        titles.add(plain(raw).removesuffix("："))

    for key, block in blocks.items():
        for line in BR.split(block["title"]):
            check_title(f"ID {key}", line)
    for item in re.findall(r"(?m)^===(?!=)(.+?)===[ \t]*$", outside):
        check_title("分节标题", item)
    for item in re.findall(r"(?m)^\*\s*'''([^'\n]+)'''", outside):
        # A recording group can have an outfit's official title rather than a story title.
        if prefix.match(item.strip()) or re.fullmatch(marker, item.strip()):
            check_title("录制或图文分组", item)

    # Compare only chapter links. Preserve version notes, provenance and recording credits.
    labels = re.findall(r"\[https?://\S+\s+([^\]\n]+)\]", outside)
    labels += re.findall(r"\[\[(?!File:|文件:|图像:)[^|\]\n]+\|([^|\]\n]+)\]\]", outside, re.I)
    if page:
        rendered = page.partition(' id="wikitext"')[0]
        labels += re.findall(r'<(?:a|summary|h3)\b[^>]*>([^<>]{1,160})</(?:a|summary|h3)>', rendered)
        labels += re.findall(r'\btitle="([^"]{1,160})"', rendered)
    for raw in labels:
        label = re.sub(r"^(?:\d{1,2}:){1,2}\d{2}\s+", "", html.unescape(raw).strip())
        rest = suffix.sub("", prefix.sub("", label, count=1), count=1)
        if rest != label and plain(rest).removesuffix("：") in titles:
            raise ValueError(f"请同步去掉链接或预览显示题的版本标签  {label}")


# Existing user confirmations, not an exhaustive list of eligible characters.
CONFIRMED_BILI = {"哈泽丽拉", "罗贝利亚", "洛贝利亚"}


def check_recording_labels(outside, owner, coverage=None):
    """Accept user-verified coverage or a manually verified count of distinct episodes."""
    intro = outside.partition("<tabber>")[0]
    tabs = [label for label in TAB.split(outside)[1::2] if "录制版" in label]
    promoted = bool(re.search(r"推荐(?:观看|阅读|使用|查看)?录制版", plain(intro)))
    eligible = owner in CONFIRMED_BILI
    if coverage is not None:
        match = re.fullmatch(r"([0-9]+)/([0-9]+)", coverage)
        need(match, "--bili-coverage 请按已核实话数/个人剧情总话数填写，如 8/10")
        covered, total = map(int, match.groups())
        need(0 <= covered <= total and total > 0, "覆盖话数须在 0 和总话数之间，总话数须为正")
        eligible = covered * 5 >= total * 4
        print(f"B 站中文翻译视频覆盖 {covered}/{total} 话，{'达到' if eligible else '未达到'} 80%")
    elif eligible:
        print("录制推荐沿用用户已核实的 B 站中文翻译视频覆盖结论")
    if promoted or any("推荐" in label for label in tabs):
        need(eligible, "推荐须核实 B 站中文翻译视频覆盖至少 80% 个人剧情。未达标或未核实时保留普通录制入口")
        need(tabs and promoted, "请核对页首推荐语和录制版页签")
    if eligible and owner in CONFIRMED_BILI and tabs:
        need(promoted, "请保留该页已确认的录制推荐语")
    lobelia = owner in {"罗贝利亚", "洛贝利亚"}
    if promoted and lobelia:
        need("{{news|推荐观看录制版，如果你就好这口的话}}" in intro,
             "洛贝利亚在页签前用 news 提示「推荐观看录制版，如果你就好这口的话」")
    expected = "录制版【推荐】" if promoted and not lobelia else "录制版"
    for label in tabs:
        need(label == expected, f"录制页签请用 |-|{expected}=")


def review_event_logos(outside):
    """Flag common event image mistakes in chapter groups, leaving exceptions for review."""
    groups = re.findall(r"(?ims)^[ \t]*<center>\s*(\[\[(?:File|文件|图像):.*?)</center>", outside)
    files = re.findall(r"(?i)\[\[(?:File|文件|图像):([^|\]]+)([^\]]*)\]\]", "\n".join(groups))

    def width(opts):
        m = re.search(r"(?i)\|\s*(\d+)px\s*(?=\||$)", opts)
        return m[1] if m else None

    portrait = next((width(opts) for name, opts in files
                     if re.match(r"(?i)m[ _]\d+", name) and width(opts)), "140")
    for name, opts in dict.fromkeys(files):
        if re.match(r"(?i)IT[ _][sml][ _]\d+\.\w+$", name) or "banner" in name.lower():
            print(f"提示  {name} 疑为道具图或宣传横幅，请改用灰机 Story 对应期次的活动 Logo")
        elif re.fullmatch(r"(?i)\d{5}\.png", name) and width(opts) != portrait:
            print(f"提示  请核对活动 Logo {name} 的宽度，应与角色头像同宽（{portrait}px）")


def section_titles(text):
    # Preserve offsets while ignoring headings quoted inside a story.
    masked = BLOCK.sub(lambda m: " " * len(m[0]), text)
    return [(plain(m[1]).removesuffix("："), m.start(), m.end()) for m in SECTION.finditer(masked)]


def check_known_order(blocks, order):
    """Verify a previously established sequence. Unrelated sections can intervene."""
    keys = [k.strip() for k in order.split(",")]
    need(len(keys) >= 2 and all(keys) and len(set(keys)) == len(keys),
         "--story-order 至少填写两个不同的折叠 ID，用半角逗号分隔")
    selected = set(keys)
    missing = [k for k in keys if k not in blocks]
    need(not missing, "待核对的剧情缺少 ID " + "、".join(missing))
    actual = [k for k in blocks if k in selected]

    def titles(seq):
        return " → ".join(f"《{plain(blocks[k]['title'])}》({k})" for k in seq)

    need(keys == actual, f"剧情先后与已核顺序不同。预期 {titles(keys)}，实际 {titles(actual)}")
    print("已核对剧情先后  " + titles(keys))


def review_story_order(wiki, blocks, page=None, *, report=False):
    """Read in display order, never by ID. Only the author can establish chronology."""
    if not report and "crew-story-" not in wiki:
        return
    tabs = TAB.split(wiki.partition("</tabber>")[0])
    text = tabs[2] if len(tabs) >= 3 and tabs[1] == "文字简版" else tabs[0]
    anchors, notes = set(), []
    section, previous, pos = "", None, 0
    if report:
        print("按文字简版逐栏对读。跨节或换组不代表时间连续，请回查剧本中的前情、回忆和分支。")
    for fold in BLOCK.finditer(text):
        key = dict(raw_fields(fold))["ID"].strip()
        gap = text[pos:fold.start()]
        pos = fold.end()
        headings = section_titles(gap)
        if headings:
            section = headings[-1][0]
        for anchor in STORY_ANCHOR.finditer(gap):
            dest = anchor[1]
            need(dest not in anchors, f"重复的阅读顺序锚点 crew-story-{dest}")
            need(dest == key and not re.search(r"(?m)^(?:===|------)", gap[anchor.end():]),
                 f"crew-story-{dest} 应放在对应图组或折叠栏前，当前指向 ID {key}")
            anchors.add(dest)
        cues = READING_NOTE.findall(gap)
        for cue in cues:
            notes.append((key, plain(cue), [(k, plain(t)) for k, t in STORY_LINK.findall(cue)]))
        if report:
            title = f"{section} / {plain(blocks[key]['title'])} (ID {key})"
            body = plain(blocks[key]["text"])
            if previous:
                old, end = previous
                boundary = "跨节" if headings else "换组" if "------" in gap else "同组"
                print(f"\n【{boundary}】{old} → {title}\n  前栏末尾  {end}")
            for cue in cues:
                print("  阅读提示  " + plain(cue))
            print(("  后栏开头  " if previous else f"首栏  {title}\n  开头  ") + body[:110])
            previous = title, body[-110:]
    need(len(anchors) == wiki.count('id="crew-story-'), "有锚点未放在文字简版对应栏前，或格式错误")
    links = STORY_LINK.findall(text)
    need(len(links) == text.count("[[#crew-story-"), "阅读提示应写成 [[#crew-story-ID|《章名》]]")
    for dest, label in links:
        need(dest in anchors, f"阅读提示缺少目标锚点 crew-story-{dest}")
        title = plain(blocks[dest]["title"])
        need(plain(label) in (title, f"《{title}》"), f"crew-story-{dest} 应链接到《{title}》，请核对章名")
    if links and report:
        print(f"阅读顺序  {len(notes)} 条提示，{len(links)} 处同页链接，{len(anchors)} 个锚点")
    if page is not None and notes:
        shown = []
        for cue in re.finditer(r'<p class="reading-order">(.*?)</p>', page, re.S):
            nxt = re.search(r'<details class="story" id="block-([^"]+)"', page[cue.end():])
            targets = re.findall(r'<a href="#block-([^"]+)"[^>]*>(.*?)</a>', cue[1], re.S)
            shown.append((nxt and nxt[1], plain(cue[1]), [(k, plain(t)) for k, t in targets]))
        need(shown == notes, "预览阅读提示的位置、文字或跳转目标与源码不一致")


def check_novels(text):
    """Check the prose tab for either handbook layout, without inferring cast from file IDs."""
    sections = section_titles(text)
    titles = [s[0] for s in sections]
    if NOVELS not in titles:
        return
    i = titles.index(NOVELS)
    need(titles[i:] == [NOVELS] + [g for g in GAMES if g in titles],
         "官方番外小说应单列一次，排在全部手游剧情之后、碧蓝幻想VSR 和碧蓝幻想Relink 之前")
    _, heading, start_body = sections[i]
    stop = sections[i + 1][1] if i + 1 < len(sections) else len(text)
    body = text[start_body:stop]
    # A moved story keeps its old text and may receive a different fold ID.
    def identity(fold):
        fields = dict(raw_fields(fold))
        return plain(fields["title"]), plain(fields["text"])

    earlier = {identity(fold) for fold in BLOCK.finditer(text, 0, heading)}
    seen = set()
    start = 0
    for fold in BLOCK.finditer(body):
        name, prose = identity(fold)
        need((name, prose) not in earlier, f"请移入原栏，勿在前文重复保留同一篇小说  {name}")
        need(name not in seen, f"官方番外小说重复收录  {name}")
        seen.add(name)
        images = re.findall(r"(?i)\[\[(?:File|文件|图像):[^\]\n]+\]\]", body[start:fold.start()])
        need(len(images) == 1, f"官方番外小说每篇配一张主角或次主角头像  {name}")
        need(re.search(r"(?i)\|\s*link\s*=\s*[^|\]\s]", images[0]),
             f"官方番外小说头像应链接到该篇中译  {name}")
        start = fold.end()
    need(seen, "官方番外小说为空，无相关短篇时省略该节")
    need(not re.search(r"(?i)\[\[(?:File|文件|图像):", body[start:]), "官方番外小说末尾有未配正文的图片")
    print(f"官方番外小说  {len(seen)} 篇，已检查单图和链接字段")


# The publication checker consumes this same inventory. Count occurrences, not just files.
ART = re.compile(r"\[\[\s*(?:File|Image|文件|图像|檔案|圖像):\s*([^|\]\n]+)([^\]]*)\]\]", re.I)
WIKILINK = re.compile(r"\[\[\s*([^\]|\n]+)(?:\|[^\]]*)?\]\]")
HYPERLINK = re.compile(r"(?<!\[)\[((?:https?:)?//[^\s\]]+)(?:\s+[^\]]*)?\]", re.I)
FILE_TEST = re.compile(r"\{\{\s*#ifexist\s*:\s*(?:Media|File|Image|媒体|媒體|文件|图像|檔案):\s*([^|\n}]+)", re.I)
DIVIDER = re.compile(r"(?m)^[ \t]*------[ \t]*$")
MAIN_ARCS = ("苍之少女", "晓之空", "星之旅人", "空与地之契")


def mask_source(text):
    return re.sub(r"<!--.*?-->|<nowiki\b[^>]*>.*?</nowiki>", blank, text, flags=re.S | re.I)


def blank(match):
    return re.sub(r"[^\n]", " ", match[0])


def file_key(name):
    name = re.sub(r"[ _]+", "_", html.unescape(name.strip()))
    return name[:1].upper() + name[1:]


def check_groups(wiki, starts=()):
    """Check independent visual groups without requiring an image for every fold."""
    text = mask_source(wiki).partition("</tabber>")[0]
    tabs = TAB.split(text)
    problems, notes, first_blocks = [], [], set()
    for label, body in zip(tabs[1::2], tabs[2::2]):
        movie = label.startswith("录制版")
        if not movie and label != "文字简版":
            continue
        # Never split on a line of dashes inside a story. An inline icon is not a cover.
        outside = BLOCK.sub(blank, body)
        rules = list(DIVIDER.finditer(outside))
        begins = [0] + [m.end() for m in rules]
        ends = [m.start() for m in rules] + [len(body)]
        for number, (lo, hi) in enumerate(zip(begins, ends), 1):
            chunk = body[lo:hi]
            groups = list(BLOCK.finditer(chunk))
            free = outside[lo:hi]
            pics = [m for m in ART.finditer(free) if not re.search(r"\|\s*[1-4]?\dpx\s*(?=\||$)", m[2], re.I)]
            where = f"{label}第 {number} 组"
            if movie:
                if not pics:
                    problems.append(where + " 缺少录制配图。按对应版本、主线篇章或活动配图，保留文字入口、分 P 与署名")
                continue
            if not groups:
                if pics:
                    problems.append(where + " 有图但没有对应折叠栏")
                continue
            fields = [dict(raw_fields(m)) for m in groups]
            key = fields[0]["ID"].strip()
            name = plain(fields[0]["title"])
            if not pics or pics[0].start() > groups[0].start():
                problems.append(f"{where} ID {key}《{name}》前缺少独立配图")
                continue
            first_blocks.add(key)
            for heading in SECTION.finditer(free):
                if not any(heading.end() <= pic.start() < groups[0].start() for pic in pics):
                    problems.append(f"{where} 小标题《{plain(heading[1])}》应在本组图和首栏之前")
            cover = file_key(pics[0][1])
            if cover == "FreeQuestRadioJP.png":
                notes.append(f"{where} 请逐项确认属于广播联动任务，普通自由任务不能套用广播标志")
            if len(fields) > 1 and re.match(r"Main[-_]\d", cover, re.I):
                rest = [(v["ID"].strip(), plain(v["title"])) for v in fields[1:]]
                # A fold already representing a complete arc can mask a later unrelated work.
                if name in MAIN_ARCS:
                    for other, title in rest:
                        if not title.startswith(name) and not re.match(r"^(?:第.+[话章]|Episode|EP\d)", title, re.I):
                            problems.append(f"{where} ID {other}《{title}》紧跟完整主线《{name}》共用主线图，请核实归属并拆开独立剧情")
                else:
                    notes.append(f"{where} 多栏共用主线图，请核对是否同篇分章")
    for key in starts:
        if key not in first_blocks:
            problems.append(f"已指定的独立剧情 ID {key} 应在文字简版单独起组，配图后紧跟该栏")
    return problems, notes


def recording_entries(wiki):
    tabs = TAB.split(mask_source(wiki).partition("</tabber>")[0])
    values = []
    for label, body in zip(tabs[1::2], tabs[2::2]):
        if label.startswith("录制版"):
            text = ART.sub("", body)
            entries = list(HYPERLINK.finditer(text)) + list(WIKILINK.finditer(text))
            values.extend(m[0] for m in sorted(entries, key=lambda x: x.start()))
    return values


def resources(wiki, starts=()):
    """Describe literal MediaWiki links, including rendered-blue links that may still return 404."""
    src = mask_source(wiki)
    tabs = list(TAB.finditer(src))
    ends = [t.start() for t in tabs] + [src.find("</tabber>", tabs[-1].end()) if tabs else len(src)]
    art, links, tests, manual = [], [], [], []
    problems, notes = check_groups(src, starts)
    folds = list(BLOCK.finditer(src))
    if tabs:
        from contextlib import redirect_stdout
        try:
            with redirect_stdout(io.StringIO()):
                parse(src)
                check_separators(src, require_groups=False)
            if "</tabber>" not in src:
                problems.append("缺少页签结束标记")
        except ValueError as exc:
            problems.append(str(exc))

    def location(pos):
        tab = next((t[1] for t, stop in zip(tabs, ends[1:]) if t.end() <= pos < stop), "")
        return {"tab": tab, "line": 1 + src.count("\n", 0, pos)}

    def add(raw, kind, point):
        target = html.unescape(raw.strip())
        if not target:
            return
        if any(ch in target for ch in "{}"):
            manual.append(dict(point, kind=kind, reason="模板生成的目标须核对渲染结果"))
            return
        if target.startswith("#"):
            return  # in-page reading guides use review_story_order
        if target.startswith("//"):
            target = "https:" + target
        if re.match(r"(?i)^https?://", target):
            try:
                u = urlsplit(target)
                if u.hostname != "gbf.huijiwiki.com":
                    links.append(dict(point, kind=kind, scope="external", target=target))
                    return
                query = parse_qs(u.query, keep_blank_values=True)
                if u.username or u.password or u.port not in (None, 80, 443) or set(query) - {"title"}:
                    raise ValueError
                if u.path.startswith("/wiki/") and not query:
                    title = unquote(u.path[6:])
                elif u.path == "/index.php" and len(query.get("title", [])) == 1:
                    title = query["title"][0]
                else:
                    raise ValueError
                anchor = unquote(u.fragment)
            except ValueError:
                manual.append(dict(point, kind=kind, reason="非常规站内 URL，请手动检查参数和落点"))
                return
        else:
            title, _, anchor = target.lstrip(":").partition("#")
            title, anchor = unquote(title), unquote(anchor)
        title = re.sub(r"[ _]+", "_", title.strip())
        if not title or re.search(r"[\[\]{}\\?#|\x00-\x1f]", title) or re.match(r"^(特殊|Special|特別):", title, re.I):
            manual.append(dict(point, kind=kind, reason="特殊页或非常规标题"))
            return
        links.append(dict(point, kind=kind, scope="huiji", target=title, anchor=anchor))

    for test in FILE_TEST.finditer(src):
        tests.append(dict(location(test.start()), name=file_key(test[1])))
    for m in ART.finditer(src):
        point = location(m.start())
        if any(ch in m[1] for ch in "{}"):
            manual.append(dict(point, kind="配图", reason="动态文件名"))
            continue
        image = file_key(m[1])
        size = re.search(r"\|\s*(\d+)px\s*(?=\||$)", m[2], re.I)
        link = re.search(r"\|\s*link\s*=\s*([^|]*)", m[2], re.I)
        raw = html.unescape(link[1].strip()) if link else None
        prior = None
        if point["tab"] == "文字简版" and not any(f.start() <= m.start() < f.end() for f in folds):
            prior = sum(f.end() <= m.start() for f in folds)
        art.append(dict(point, name=image, width=int(size[1]) if size else None, link=raw, afterFolds=prior,
                        conditional=any(t["name"] == image and t["tab"] == point["tab"] for t in tests)))
        if raw:
            add(raw, "配图", point)
    outside = ART.sub(blank, src)
    for m in WIKILINK.finditer(outside):
        add(m[1], "站内文字", location(m.start()))
    for m in HYPERLINK.finditer(outside):
        add(m[1], "网址文字", location(m.start()))
    return {"schema": 1, "tabs": [t[1] for t in tabs], "folds": len(folds), "refs": art, "conditions": tests,
            "links": sorted(links, key=lambda x: x["line"]), "errors": problems, "review": notes, "manual": manual}


def require_groups(wiki, starts=()):
    problems, notes = check_groups(wiki, starts)
    for note in notes:
        print("提示  " + note)
    need(not problems, "\n".join(problems))


def check_handbook(wiki, blocks, cast=None, game_pairs=(), *, owner=""):
    main = ""
    tabs = TAB.split(wiki.partition("</tabber>")[0])[1:]
    if tabs:
        main = next((text for name, text in zip(tabs[::2], tabs[1::2]) if name.startswith("文字简版")), None)
        need(main is not None, "没有可核对姓名的文字简版")
        ids = [dict(raw_fields(m))["ID"].strip() for m in BLOCK.finditer(main)]
        blocks = {key: blocks[key] for key in ids}
    problems = hb.name_errors(blocks, cast, owner=owner, intro=main.partition("{{HuijiCollapsed")[0])
    problems.extend(hb.game_errors(sys.modules[__name__], wiki, game_pairs))
    need(not problems, "\n".join(problems))


def check_layout(wiki, blocks, *, review_labels=True, owner="", coverage=None, cast=None, game_pairs=()):
    """Check current title and recording conventions without rewriting archived drafts."""
    check_handbook(wiki, blocks, cast, game_pairs, owner=owner)
    review_story_order(wiki, blocks)
    require_groups(wiki)
    for key, block in blocks.items():
        css = props(block.get("title-style", "").lower())
        need(re.fullmatch(r"#[0-9a-f]{6}", css.get("background-color", ""))
             and css.get("background-image", "none") == "none" and "background" not in css,
             f"ID {key} 标题须用单一纯色 background-color，去掉渐变或其他背景图")
    article = wiki.partition("</tabber>")[0]
    outside = BLOCK.sub("{{HuijiCollapsed}}", article)
    check_recording_labels(outside, owner, coverage)
    tabs = TAB.split(outside)[1:] or ["正文", outside]
    for name, text in zip(tabs[::2], tabs[1::2]):
        if review_labels:
            review_portrait_labels(text, "", name)
    review_event_logos(outside)
    if NOVELS in outside:
        raw_tabs = TAB.split(article)
        if len(raw_tabs) >= 3 and raw_tabs[1] == "文字简版":
            check_novels(raw_tabs[2])
    print(f"已核对 {len(blocks)} 栏纯色标题及录制版标注")


def check_non_evoker(wiki, blocks, page=None, *, extra_sections=(), cast=None, game_pairs=(), owner=""):
    """Read the full article in Vikala v6 order. The caller selects the protagonist's format."""
    tabs = TAB.split(wiki.partition("</tabber>")[0])
    need(len(tabs) >= 3 and tabs[1] == "文字简版", "--non-evoker 适用于以文字简版开头的完整稿")
    check_handbook(wiki, blocks, cast, game_pairs, owner=owner)
    intro, text = tabs[0].partition("<tabber>")[0], tabs[2]
    headings = [t for t, _, _ in section_titles(text)]
    standard = ("羁绊剧情", "其他参与剧情")
    extras = tuple(plain(t).removesuffix("：") for t in extra_sections)
    for title in extras:
        need(title and title not in ("个人剧情", *standard, *GAMES),
             f"--extra-section 只填写额外的手游章节，常规分节和衍生游戏无需指定  {title}")
        need(title in headings, f"文字简版未找到指定的附加章节  {title}")
    need(len(set(extras)) == len(extras), "--extra-section 不要重复指定同一章节")
    # Accept older commands that explicitly listed the novel section last.
    need(NOVELS not in extras[:-1], "官方番外小说应在所有手游附加章节之后")
    extras = tuple(t for t in extras if t not in (MAIN_STORY, NOVELS))
    need("自由任务" not in headings or "自由任务" in extras,
         "默认不收录自由任务。仅当用户明确指定该页收录时，加 --extra-section 自由任务")
    special = (MAIN_STORY,) + standard + extras + (NOVELS,) + GAMES
    personal = [t for t in headings if t not in special]
    tail = [s for s in special if s in headings]
    need(headings and headings == personal + tail,
         "个人线后按顺序各列一次已收录的章节（" + "、".join(special) + "）")
    need("个人剧情" not in personal, "请将个人剧情按故事小标题分节")
    if personal:
        axis = PERSONAL_AXIS.search(intro)
        need(axis and intro.count("个人线时间轴") == 1,
             "个人线时间轴应只有一条，注明「按剧情发展顺序」或「按版本与解锁顺序」，下一行列小标题")
        entries = [re.fullmatch(r"\{\{cb\|([^{}]+)\}\}", t.strip()) for t in axis[2].split("→")]
        need(all(entries), "时间轴只用 {{cb|小标题}} 和 → 连接，去掉额外的版本或编号")
        need([plain(t[1]) for t in entries] == personal, "时间轴应与个人线小标题同名同序，排除主线参与、羁绊、其他参与剧情、附加章节、官方番外小说和衍生游戏")
    else:
        need("个人线时间轴" not in intro, "无个人剧情时不列个人线时间轴")

    # Check display labels only. An event's official number, source ID or video part may be significant.
    number = re.compile(r"(?:Episode|EP\.?)\d+(?:[：:·、.\-]|$)|^第[一二三四五六七八九十百\d]+[章话][：:·、]", re.I)
    label = re.compile(
        r"^(?:本体版?|活动版|泳装版|浴衣版|万圣节?版|圣诞版|情人节版|限定版|最终上限解放|终解|"
        r"[火水土风光暗]属性|[火水土风光暗]?(?:SSR|SR|R)|羁绊剧情)[：:·]"
        r"|[（(【]Lv\.?\d+[）)】]|^Lv\.?\d+(?:[：:·]|$)", re.I)

    def title_ok(where, title):
        for part in BR.split(title):
            clean = plain(part)
            need(not (number.search(clean) or label.search(clean)),
                 f"{where} 请只写题名，移除附加编号、版本或等级  {title}")

    for name in personal:
        title_ok("个人线小标题", name)
    for key, block in blocks.items():
        title_ok(f"ID {key}", block["title"])
    for name, body in zip(tabs[1::2], tabs[2::2]):
        if name == "录制版":
            for item in re.findall(r"\[https?://\S+\s+([^\]\n]+)\]", body):
                need(not re.match(r"^(?:Episode|EP\.?)\d+[：:]", plain(item), re.I),
                     f"录制显示题请直接写章名，保留分 P、时间点和署名  {item}")
    print(f"非十贤者版式  个人线 {len(personal)} 节，主线参与剧情 {headings.count(MAIN_STORY)} 节，羁绊剧情 {headings.count(standard[0])} 节，"
          f"其他参与剧情 {headings.count(standard[1])} 节，附加章节 {len(extras)} 节，"
          f"官方番外小说 {headings.count(NOVELS)} 节，衍生游戏 {sum(s in headings for s in GAMES)} 节")
    if page is None:
        return

    visible = re.findall(r'<div class="secname"[^>]*>\s*<h2>(.*?)</h2>', page, re.S)
    if visible:
        need([plain(n).removesuffix("：") for n in visible] == headings, "预览小标题与源码不一致")
    route = re.search(r'<div class="route">(.*?)</div>', page, re.S)
    if route:
        names = [plain(n) for n in re.findall(r"<a\b[^>]*>(.*?)</a>", route[1], re.S)]
        need(names == personal, "预览个人线时间轴与源码不一致")
    sidebar = re.search(r"<aside\b[^>]*>(.*?)</aside>", page, re.S)
    if sidebar:
        links = re.findall(r'<a\b[^>]*href="#block-([^"]+)"[^>]*>(.*?)</a>', sidebar[1], re.S)
        need([(k, plain(t)) for k, t in links] == [(k, plain(b["title"])) for k, b in blocks.items()],
             "目录请按正文顺序只写章名，核对编号、题名与锚点")
    ranges = re.findall(r'data-group-copy="(\d+):(\d+)"', page)
    if ranges:
        data = wiki.encode("utf-16-le")
        images = []
        for group in re.split(r"(?m)^------$", text):
            portrait = re.search(r"(?im)^<center>\s*\[\[(?:File|文件|图像):m[ _]", group)
            if portrait:
                images.append(group[portrait.start():].rstrip().encode("utf-16-le"))
        need(len(ranges) == len(images), "「复制本组」数量与角色头像组数不一致")
        for i, ((a, b), expected) in enumerate(zip(ranges, images), 1):
            lo, hi = int(a)*2, int(b)*2
            need(0 <= lo < hi <= len(data) and data[lo:hi] == expected, f"第 {i} 个头像组复制范围错位")
        print(f"已核对 {len(images)} 处头像组复制范围")


def check_separators(wiki, *, require_groups=True):
    """Check image-led chapters, excluding scene breaks inside HuijiCollapsed."""
    outside = BLOCK.sub("{{HuijiCollapsed}}", wiki.partition("</tabber>")[0])
    tabs = TAB.split(outside)[1:] or ["正文", outside]
    groups = 0
    for label, text in zip(tabs[::2], tabs[1::2]):
        pics = list(re.finditer(r"(?im)^[ \t]*<center>\s*\[\[(?:File|文件|图像):", text))
        if not pics:
            continue
        rules = list(re.finditer(r"(?m)^[ \t]*-{4,}[ \t]*$", text))
        need(len(rules) == len(pics) - 1,
             f"{label} 有 {len(pics)} 个图组，应有 {len(pics)-1} 条章间线，实际 {len(rules)} 条")
        for i, (prev, rule, nxt) in enumerate(zip(pics, rules, pics[1:]), 1):
            where = f"{label} 第 {i}、{i + 1} 个图组之间"
            need(prev.end() < rule.start() < nxt.start() and rule[0] == "------",
                 f"{where} 应独占一行写 ------")
            need("{{HuijiCollapsed}}" not in text[rule.end():nxt.start()]
                 and not re.search(r"(?m)^===", text[prev.end():rule.start()]),
                 f"{where} 的分隔线应在上一组末栏之后、下一组标题之前")
        groups += len(pics)
        print(f"{label}  {len(pics)} 个图组，{len(rules)} 条六横线")
    need(groups or not require_groups, "未找到以 <center>[[File: 开始的章节图组，请人工核对页面格式")


def review_pictures(label, text, panel, flagged, styles=""):
    groups = re.findall(r'<center>\s*(\[\[File:.*?)</center>', text, re.S)
    rows = re.findall(r'<div class="pics"([^>]*)>(.*?)</div>', panel, re.S)
    need(len(groups) == len(rows), f"{label} 居中图组数与预览不符")
    count = 0
    for index, (group, (group_attrs, row)) in enumerate(zip(groups, rows), 1):
        files = re.findall(r'\[\[File:([^|\]]+)(.*?)\]\]', group, re.S)
        images = re.findall(r'<a href="([^"]+)"([^>]*)>\s*<img ([^>]*)>', row)
        need(len(files) == len(images), f"{label} 第 {index} 组图片数与预览不符")
        variants = {}
        for (filename, opts), (href, anchor, attrs) in zip(files, images):
            if filename.lower() in {"gbvsrlogo.png", "relinklogo.png"}:
                def attr(source, key):
                    m = re.search(r'\b' + key + r'="([^"]*)"', source)
                    return m[1] if m else ""
                need(hb.preview_frame(styles, attr(anchor, "style"), attr(attrs, "style"),
                                      group_attrs, attr(attrs, "width")),
                     f"{label} 第 {index} 组 {filename} 的预览缺少 140 × 74 px 金框")
            # Embedded portrait pairs keep the original filename separately from the thumbnail.
            sources = re.findall(r'(?:^|\s)(?:data-)?src="([^"]+)"', attrs)
            need(sources, f"{label} 第 {index} 组图片缺少来源")
            src = next((s for s in sources if not s.startswith("data:")), "")
            basename = unquote(src.split("?")[0].rsplit("/", 1)[-1])
            if "/thumb/" in src:
                basename = re.sub(r"^\d+px-", "", basename)
            stored = re.search(r'\bdata-file="([^"]+)"', attrs)
            if stored:
                need(stored[1][:1].upper()+stored[1][1:] == filename[:1].upper()+filename[1:],
                     f"{label} 第 {index} 组 data-file 与源码不符，预期 {filename}")
                if not src:
                    basename = stored[1]
            need(filename[:1].upper()+filename[1:] == basename[:1].upper()+basename[1:],
                 f"{label} 第 {index} 组图片不符，源码 {filename}，预览 {basename}")
            link = re.search(r'\|link=(https?://[^|]+)', opts)
            if link:
                need(unquote(html.unescape(link[1])) == unquote(html.unescape(href)),
                     f"{label} 第 {index} 组 {filename} 的外链与源码不符")
            stem = re.sub(r'(?i)(_\d{2})_\d+(?=\.\w+$)', r'\1', filename)
            variants.setdefault(stem, []).append(filename)
            count += 1
        for names in variants.values():
            if len(names) > 1 and tuple(names) not in flagged:
                print("请在显示尺寸下比较同组图片  " + "、".join(names))
                flagged.add(tuple(names))
    return count


def review_recordings(episodes, text, panel):
    def normalized(items):
        return [(html.unescape(url), plain(title)) for url, title in items]

    links = re.findall(r'\[(https?://\S+)\s+(转世外传\s*\d+[^\]]*)\]', text)
    visible = re.findall(r'<a href="([^"]+)"[^>]*>(转世外传\s*\d+[^<]*)</a>', panel)
    need(normalized(links) == normalized(visible), "转世外传分集标题或录制链接与预览不符")
    if links:
        titles = {plain(t) for _, t in links}
        need(episodes == titles, "外传折叠与录制分集不一致，请查 " +
             "、".join(sorted(episodes ^ titles)))
        print(f"已核对 {len(links)} 条外传分集链接及题名")
    elif episodes:
        print("提示  录制版未按转世外传编号列出分集，请确认有无单话入口")


def review_portrait_labels(text, panel, label="文字简版"):
    """Flag possible name captions near portraits, not event banners or alt text."""
    # Keep a placeholder so removing a whole scene cannot create a false adjacency.
    source = BLOCK.sub("{{HuijiCollapsed}}", text)
    captions = re.findall(
        r"(?im)^[ \t]*<center>\s*([^<\n]+?)\s*</center>\s*<center>\s*\[\[(?:File|文件|图像):m[ _]", source)
    headings = re.findall(
        r'(?i)<(h[34]|div|p)\b[^>]*>([^<\n]+)</\1>\s*<div class="pics"[^>]*>\s*'
        r'(?:<a\b[^>]*>\s*)?<img\b[^>]*?\bsrc="(?:[^"]*/)?m[ _]', panel)
    for field, names in (("源码", captions), ("预览", [s for _, s in headings])):
        labels = [html.unescape(s.strip().strip("'").strip()) for s in names]
        if labels:
            print(f"提示  {label}{field}图组上方有独立文字，请核对是否为多余的姓名或版本标签，保留正式标题、录制信息和署名  "
                  + "、".join(dict.fromkeys(labels)))


def review_media(wiki, blocks, page):
    episodes = {plain(b["title"]) for b in blocks.values() if re.match(r"转世外传\s*\d+", b["title"])}
    for title in sorted(episodes):
        if re.fullmatch(r"转世外传\d+[：:]?", title):
            print(f"提示  {title} 仅有编号，查同话译稿或录屏目录补题")
    parts = TAB.split(wiki)[1:]
    panels = re.split(r'<(?:div|section)\b[^>]* data-panel="([^"]+)"[^>]*>', page)[1:]
    views = dict(zip(panels[::2], panels[1::2]))
    flagged, count = set(), 0
    for label, text in zip(parts[::2], parts[1::2]):
        if label.startswith("图文详版"):
            review_portrait_labels(text, views.get("docs", ""), label)
            continue
        if not label.startswith(("文字简版", "录制版")):
            continue
        tab = "movie" if label.startswith("录制版") else "prose"
        need(tab in views, f"找不到 {label} 对应的预览面板")
        review_portrait_labels(text, views[tab], label)
        count += review_pictures(label, text, views[tab], flagged, page.partition("</head>")[0])
        if tab == "movie":
            review_recordings(episodes, text, views[tab])
    print(f"已核对简版及录制版中 {count} 张成组图片的文件名和已填写的外链")


def preview(wiki, blocks, page, root, review=False, ai_zip=None, solomon_ids=None, *, cast=None, game_pairs=(), owner=""):
    source = re.search(r'<script[^>]* id="wikitext"[^>]*>(.*?)</script>', page, re.S)
    need(source and json.loads(source[1]) == wiki, "预览内嵌的 Wiki 源码与文本稿不一致")
    review_story_order(wiki, blocks, page)
    if review:
        check_handbook(wiki, blocks, cast, game_pairs, owner=owner)
        require_groups(wiki)
    ranges = re.findall(r'data-copy="(\d+):(\d+)"', page)
    parts = list(copy_parts(wiki))
    need(len(ranges) == len(parts), f"复制范围数量不符，应为 {len(parts)}，实际 {len(ranges)}")
    # JS String.slice uses UTF-16 code units, including for astral CJK characters.
    data = wiki.encode("utf-16-le")
    for i, ((a, b), part) in enumerate(zip(ranges, parts), 1):
        lo, hi = int(a)*2, int(b)*2
        need(0 <= lo < hi <= len(data) and data[lo:hi] == part.encode("utf-16-le"),
             f"第 {i} 个复制范围错位")
    stories = re.findall(r'<details class="story" id="block-([^"]+)" style="([^"]+)">(.*?)\n</div></details>', page, re.S)
    need([s[0] for s in stories] == list(blocks), "预览折叠 ID 或顺序与源码不一致")
    cache, citations = {}, 0
    ai_cache, ai_citations = {}, 0
    swatches, colored = {}, 0
    for key, style, chunk in stories:
        block = blocks[key]
        title = re.search(r"<summary>(.*?)</summary>", chunk, re.S)
        swatch = re.search(r'<a href="#block-'+re.escape(key)+r'" style="([^"]+)"[^>]*>(.*?)</a>', page, re.S)
        need(title and swatch and plain(title[1]) == plain(swatch[2]) == plain(block["title"]),
             f"ID {key} 标题与源码或配色一览不一致")
        prose = re.search(r'<div class="prose">(.*?)<div class="tools">', chunk, re.S)
        need(prose and plain(prose[1]) == plain(block["text"]), f"ID {key} 正文与源码不一致")
        wiki_css, bar, grid = map(props, (block.get("title-style", ""), style, swatch[1]))
        for name, var, default in [("background-color", "--tint", ""), ("background-image", "--blend", "none")]:
            need(wiki_css.get(name, default) == bar.get(var, default) == grid.get(name, default),
                 f"ID {key} 的 {name} 在源码、折叠栏和配色一览间不一致")
        if review:
            colored += review_colors(key, block["text"], prose[1], swatches)
        if solomon_ids and key in solomon_ids:
            for attrs in re.findall(r'<blockquote\b([^>]*)>', prose[1]):
                speaker = re.search(r'\btitle="([^"]+)"', attrs)
                color = re.search(r'style="color:(#\w{6})', attrs)
                if speaker and color:
                    solomon_label(speaker[1], f"ID {key} 台词", color[1])
        if root:
            citations += check_refs(chunk, key, root, cache)
        if ai_zip:
            ai_citations += check_ai_refs(chunk, key, ai_zip, ai_cache)
    if solomon_ids:
        for color, label in re.findall(r'<div class="key"><i style="background:(#\w{6})"></i><b>([^<]+)</b>', page):
            solomon_label(label, "人物色表", color)
        for color, label in re.findall(r'<div class="sol-person" style="--actor:(#\w{6})"><div>([^<]+)</div>', page):
            solomon_label(label, "所罗门人物色表", color)
        for key, title in re.findall(r'<a class="sol-caption" href="#block-([^"]+)"[^>]*>(.*?)</a>', page):
            need(key in blocks and plain(title) == plain(blocks[key]["title"]), f"所罗门预览标题与第 {key} 栏不同步")
    if review:
        print(f"已核对 {colored} 处台词和强调色")
        review_palette(page, swatches)
        review_media(wiki, blocks, page)
    print(f"已核对内嵌源码、标题、正文、标题色和 {len(parts)} 处复制范围")
    if root:
        need(cache and citations == page.count('<a class="tag"'), "未能完整读取 CSV 链接或标注")
        print(f"已核对 {len(cache)} 份 CSV 和 {citations} 处引用的文件序号及行 ID。台词语义需回看原文。")
    remote_count = page.count('<a class="tag remote"')
    if ai_zip:
        need(ai_cache and ai_citations == remote_count, "未能完整读取 AI-Translation 清单或标注")
        print(f"已核对 AI-Translation {len(ai_cache)} 份 CSV、{ai_citations} 处引用的文件序号、行号和 id。")
    elif remote_count:
        print(f"另有 {remote_count} 处公开仓库标注未核对，可用 --ai-zip 提供同一提交的源码 ZIP。")


def main():
    ap = argparse.ArgumentParser(description="检查多行 HuijiCollapsed 源码，可选比较旧版或校验 GBTV v6 格式的预览。")
    ap.add_argument("wiki", type=Path, help="UTF-8 Wiki 源码")
    ap.add_argument("--before", type=Path, help="旧版 Wiki 文本，按 ID 列出差异")
    ap.add_argument("--preview", type=Path, help="GBTV v6 格式的 HTML 预览")
    ap.add_argument("--csv-root", type=Path, help="再按预览引用核对本机 data/scenario 中的文件和记录 ID")
    ap.add_argument("--ai-zip", type=Path, help="对照指定提交的 AI-Translation 源码 ZIP，核对凯姆 v3 式 GitHub 引文")
    ap.add_argument("--solomon", action="store_true", help="按尼娅稿检查所罗门前篇的 NPC 译名、颜色和间章题")
    ap.add_argument("--party", action="store_true", help="按尼娅篇检查主角团的姓名和直接署名，预览台词和图例另用 --review")
    ap.add_argument("--review", action="store_true", help="按 GBTV 预览复核同页彩字、图组、外传分集并提示近似色")
    ap.add_argument("--breaks", action="store_true", help="查看正文分段与硬换行，配合 --before 区分换行和其他改动")
    ap.add_argument("--bili-coverage", metavar="M/N", help="已核实有 B 站中文翻译视频的个人剧情话数/总话数，按至少 80%% 检查推荐")
    ap.add_argument("--layout", action="store_true", help="检查纯色标题、录制版标注和有图页签的章节分隔，提示头像上方的文字、独立道具图、宣传横幅和活动 Logo 宽度问题")
    ap.add_argument("--group-start", action="append", default=[], metavar="ID",
                    help="指定必须配图并独立起组的折叠 ID，可重复传入")
    ap.add_argument("--keep-recordings", action="store_true", help="与 --before 合用，核对录制文字链接、分 P 及顺序不变")
    ap.add_argument("--links", action="store_true", help="列出拟核对的站内文字、完整网址与配图跳转，离线不判断网页是否可用")
    ap.add_argument("--audit-json", action="store_true", help="仅输出配图、条件、链接和分组问题的 JSON，用于发布前后核对")
    ap.add_argument("--non-evoker", action="store_true", help="按碧卡拉 v6 检查非十贤者完整稿的时间轴、分节和无编号标题，包含 --layout")
    ap.add_argument("--timeline", action="store_true", help="按正文顺序对读前栏末尾、后栏开头和阅读提示，剧情先后须查剧本")
    ap.add_argument("--story-order", action="append", default=[], metavar="ID,ID,...",
                    help="按已查证的阅读顺序核对指定折叠 ID，允许中间有其他栏，可重复指定")
    ap.add_argument("--extra-section", action="append", default=[], metavar="标题",
                    help="与 --non-evoker 合用，按顺序指定额外的手游三级标题，每节一次。主线参与剧情、官方番外小说、碧蓝幻想VSR 和 碧蓝幻想Relink 自动识别")
    ap.add_argument("--separators", action="store_true", help="检查各页签相邻的头像或活动图组之间是否独占一行写 ------")
    ap.add_argument("--progression", action="append", default=[], metavar="ID,ID,...",
                    help="按页面顺序检查同组标题逐栏由浅到深，可重复指定多组")
    ap.add_argument("--cast", type=Path, help="本篇人物清单 JSON。核对首提位置、简称、旧译、颜色和遗漏")
    ap.add_argument("--game-pair", action="append", default=[], metavar="作品=主线ID,个人线ID",
                    help="只为已核实的双线指定两个折叠，例如 Relink=31,32。每部作品限一次")
    args = ap.parse_args()
    if args.keep_recordings and not args.before:
        ap.error("--keep-recordings 需要 --before")
    if args.audit_json and any(v for k, v in vars(args).items() if k not in {"wiki", "audit_json", "group_start"}):
        ap.error("--audit-json 单独运行，可带 --group-start")
    if args.extra_section and not args.non_evoker:
        ap.error("--extra-section 需要同时指定 --non-evoker")
    if args.review and not args.preview:
        ap.error("--review 需要同时指定 --preview")
    if args.csv_root and not args.preview:
        ap.error("--csv-root 需要同时指定 --preview")
    if args.ai_zip and not args.preview:
        ap.error("--ai-zip 需要同时指定 --preview")
    try:
        wiki = read(args.wiki)
        if args.audit_json or args.links:
            inventory = resources(wiki, args.group_start)
            if args.audit_json:
                print(json.dumps(inventory, ensure_ascii=False))
                return int(bool(inventory["errors"]))
            internal = [v for v in inventory["links"] if v["scope"] == "huiji"]
            for item in internal:
                dest = item["target"] + ("#" + item["anchor"] if item["anchor"] else "")
                print(f'行 {item["line"]}  {item["tab"] or "页首"}  {item["kind"]}  {dest}')
            for item in inventory["manual"]:
                print(f'待人工核对  行 {item["line"]}  {item["reason"]}')
            print(f'离线清单  {len(internal)} 处站内跳转，{len(inventory["refs"])} 处图片，均未联网验证')
        if args.group_start:
            require_groups(wiki, args.group_start)
        if args.party or args.review:
            count = check_party_names(wiki)
            print(f"主角团姓名或直接署名 {count} 处，其余台词需对照预览或原文核对")
            if args.party and not any((args.cast, args.game_pair, args.before, args.preview, args.layout, args.non_evoker, args.timeline, args.story_order, args.links, args.group_start,
                                      args.separators, args.progression, args.breaks, args.solomon, args.bili_coverage)):
                return 0
        blocks = parse(wiki)
        page = read(args.preview) if args.preview else None
        cast = json.loads(read(args.cast)) if args.cast else None
        if args.cast and not isinstance(cast, dict):
            raise ValueError("人物清单必须是 JSON 对象")
        owner = re.split(r"_经历(?:_|$)", args.wiki.stem, maxsplit=1)[0]
        rules = dict(cast=cast, game_pairs=args.game_pair, owner=owner)
        if owner == "碧卡拉" and (args.layout or args.non_evoker or args.review or args.cast):
            print("碧卡拉本人篇按发色图例检查。每次换色后的首次称名与台词归属需对照剧本复核，不自动去重。")
        if (args.cast or args.game_pair) and not (args.layout or args.non_evoker or args.review):
            check_handbook(wiki, blocks, **rules)
        if args.layout or args.non_evoker or args.review or args.cast or args.game_pair:
            if cast is None:
                print("未提供 --cast，姓名只查整篇未标与重复强调。漏人、别称和首次有效位置须另核")
            else:
                print("按独立人物清单核对首次有效提及、别称与标色")
        if args.timeline:
            review_story_order(wiki, blocks, report=True)
        for order in args.story_order:
            check_known_order(blocks, order)
        if args.layout or args.non_evoker or args.review:
            check_version_prefixes(wiki, blocks, page)
        print(f"折叠栏 {len(blocks)} 个，图片代码 {wiki.count('[[File:')} 处")
        if args.before:
            old = read(args.before)
            if args.keep_recordings:
                previous, current = recording_entries(old), recording_entries(wiki)
                need(previous == current, "录制版的文字链接、显示题、分 P、时间点或顺序有变化")
                print(f"录制版保留 {len(current)} 个文字入口及原顺序，署名另与旧稿对读")
            compare(old, wiki, blocks, breaks=args.breaks)
            if args.breaks:
                review_breaks("旧稿", old)
        if args.breaks:
            review_breaks("现稿", wiki)
        if args.layout or args.non_evoker:
            check_layout(wiki, blocks, review_labels=not args.review,
                         coverage=args.bili_coverage, **rules)
        elif args.bili_coverage is not None:
            check_recording_labels(BLOCK.sub("", wiki), owner, args.bili_coverage)
        if args.layout or args.non_evoker or args.separators:
            check_separators(wiki, require_groups=args.separators)
        for group in args.progression:
            check_progression(blocks, group)
        solomon_ids = check_solomon(wiki, blocks) if args.solomon else None
        if args.non_evoker:
            check_non_evoker(wiki, blocks, page, extra_sections=args.extra_section, **rules)
        if args.preview:
            with ZipFile(args.ai_zip) if args.ai_zip else nullcontext() as archive:
                preview(wiki, blocks, page, args.csv_root.resolve() if args.csv_root else None,
                        review=args.review, ai_zip=archive, solomon_ids=solomon_ids, **rules)
    except (OSError, ValueError, csv.Error, BadZipFile) as exc:
        print(f"检查失败  {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
