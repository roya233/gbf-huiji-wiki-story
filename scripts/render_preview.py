"""Build a standalone review page from a GBTV-format Huiji Wiki article."""
import argparse
import base64
import hashlib
import html
import json
import re
from pathlib import Path
from urllib.parse import quote

import check_wiki as check

TEMPLATE = Path(__file__).resolve().parents[1] / "templates" / "review.html"
WIKI = "https://gbf.huijiwiki.com/wiki/"
HEADING = re.compile(r"^===(?!=)(.+?)===[ \t]*$", re.M)
FILES = re.compile(r"\[\[File:([^|\]]+)(.*?)\]\]", re.S)
TOKEN = re.compile(
    r"""<span style="color:(#[0-9a-fA-F]{6});">(<big>)?'''(.*?)'''(?:</big>)?</span>"""
    r"|\[\[([^\]]+)\]\]|\[(https?://[^\s\]]+)\s+([^\]]+)\]|<br\s*/?>"
    r"|\{\{(?:cb|news)\|([^{}]*)\}\}|</?(?:center|small|big|i|b|span)(?:\s[^>]*)?>|'{2,3}",
    re.S,
)
esc = html.escape


def target(value):
    if value.startswith(("https://", "http://")):
        return esc(value)
    local = re.fullmatch(r"#crew-story-([\w-]+)", value)
    if local:
        return "#block-" + local[1]
    return WIKI + quote(value.replace(" ", "_"), safe="/:#")


def inline(text):
    """Render only the supported markup. Never pass arbitrary source HTML through."""
    parts, pos = [], 0
    for m in TOKEN.finditer(text):
        parts.append(esc(html.unescape(text[pos:m.start()])))
        pos = m.end()
        color, big, content, internal, url, label, template = m.groups()
        if color:
            tag = "strong" if big else "blockquote"
            parts.append(f'<{tag} style="color:{color}">{inline(content)}</{tag}>')
        elif internal:
            path, _, title = internal.partition("|")
            parts.append(f'<a href="{target(path)}">{esc(title or path)}</a>')
        elif url:
            parts.append(f'<a href="{target(url)}">{esc(label)}</a>')
        elif template is not None:
            parts.append(esc(template))
        elif m[0].startswith("<br"):
            parts.append("<br>")
    parts.append(esc(html.unescape(text[pos:])))
    return "".join(parts)


# Recognize the handbook's image/fallback pair only when both lead to the
# same page. Do not inject styles or HTML from the Wiki into the preview.
MEDIA_PAIR = re.compile(
    r'^\{\{#ifexist:Media:(?P<file>[^|\n{}]+)\|\n'
    r'(?P<frame><div class="(?:vs|rl)-mark"[^>\n]*>\n)?'
    r'(?P<picture><center>\[\[File:(?P=file)\|link=(?P<url>https?://[^\s|\]]+)\|[^\]\n]*\]\]</center>)\n'
    r'(?(frame)</div>\n)'
    r'\|<center>\[(?P=url) (?P<label>[^\]\n]+)\]</center>\}\}[ \t]*$', re.M,
)


def pictures(line, images, *, framed=False, fallback="查看配图 ↗"):
    row = []
    for filename, opts in FILES.findall(line):
        name = filename[0].upper() + filename[1:].replace(" ", "_")
        check.need(re.fullmatch(r"[\w ().\-]+", name), f"不支持的文件名 {name}")
        key = hashlib.md5(name.encode(), usedforsecurity=False).hexdigest()
        src = f"https://huiji-public.huijistatic.com/gbf/uploads/{key[0]}/{key[:2]}/{quote(name)}"
        dest = re.search(r"\|link=([^|\]]+)", opts)
        href = target(dest[1] if dest else "File:" + name)
        size = re.search(r"\|(\d+)px", opts)
        width = min(int(size[1]), 960) if size else 140
        if images:
            local = images / name
            mime = {".png": "png", ".jpg": "jpeg", ".jpeg": "jpeg", ".webp": "webp"}
            ext = local.suffix.lower()
            if local.is_file() and ext in mime and local.resolve().parent == images.resolve():
                data = base64.b64encode(local.read_bytes()).decode()
                src_tag = f' src="data:image/{mime[ext]};base64,{data}"'
            else:
                src_tag = ""
        else:
            src_tag = ""
        frame = ""
        if framed:
            width = 140
            css = check.hb.FRAME.replace("display:flex;", "") + ";object-fit:contain"
            frame = f' style="{css}"'
        row.append(f'<a href="{href}" title="{esc(name)}"><img data-src="{src}"{src_tag} '
                   f'width="{width}"{frame} alt="" hidden><span>{esc(fallback)}</span></a>')
    return '<div class="pics">' + "".join(row) + "</div>"


DIRECT_FRAME = re.compile(
    r'^<div class="(?:vs|rl)-mark"[^>\n]*>\n'
    r'(?P<picture><center>\[\[File:(?:GBVSR|Relink)logo\.png\|[^\]\n]*\]\]</center>)\n'
    r'</div>[ \t]*$', re.M | re.I,
)


def lines(text, images):
    # Check conditional image + fallback first. Handle plain, framed logos in the remaining text.
    def direct(chunk):
        start = 0
        for match in DIRECT_FRAME.finditer(chunk):
            yield from ordinary_lines(chunk[start:match.start()], images)
            yield pictures(match["picture"], images, framed=True)
            start = match.end()
        yield from ordinary_lines(chunk[start:], images)

    result, start = [], 0
    for match in MEDIA_PAIR.finditer(text):
        result.extend(direct(text[start:match.start()]))
        result.append(pictures(match["picture"], images, framed=bool(match["frame"]),
                               fallback=match["label"]))
        start = match.end()
    result.extend(direct(text[start:]))
    return "".join(result)


def ordinary_lines(text, images):
    for raw in text.splitlines():
        line = raw.strip()
        if not line or check.STORY_ANCHOR.fullmatch(line):
            continue
        note = check.READING_NOTE.fullmatch(line)
        if note:
            yield '<p class="reading-order">' + inline(note[1]) + '</p>'
        elif line.startswith("<center>[[File:"):
            yield pictures(line, images)
        elif line == "------":
            yield "<hr>"
        else:
            yield '<div class="line">' + inline(line.lstrip("*").removesuffix("<br>")) + "</div>"


def embed(value):
    return json.dumps(value, ensure_ascii=False).replace("<", r"\u003c").replace(">", r"\u003e")


def build(wiki, name, images=None, notes=None):
    blocks = check.parse(wiki)
    tabs = list(check.TAB.finditer(wiki))
    check.need(tabs and tabs[0][1] == "文字简版", "首个页签应为文字简版")
    end = wiki.index("</tabber>", tabs[-1].end())
    bodies = [wiki[t.end():stop].removesuffix("\n")
              for t, stop in zip(tabs, [n.start() for n in tabs[1:]] + [end])]
    intro = wiki.partition("<tabber>")[0]
    personal = check.PERSONAL_AXIS.search(intro)
    check.need(personal or "个人线时间轴" not in intro, "请核对个人线时间轴标题和小标题格式")
    route_titles = [check.plain(part) for part in personal[2].split("→")] if personal else []
    if personal:
        intro = intro.replace(personal[0], "")
    intro = intro.replace("==经历==", "")
    sections = list(HEADING.finditer(bodies[0]))
    check.need(sections, "文字简版缺少三级标题")
    notes = {} if notes is None else notes
    check.need(isinstance(notes, dict) and set(notes) <= set(blocks)
               and all(isinstance(s, str) for s in notes.values()), "核对说明应为从折叠 ID 到文字的 JSON 对象")
    parts = iter(check.copy_parts(wiki))
    offsets = [0]
    for c in wiki:
        offsets.append(offsets[-1] + (2 if ord(c) > 65535 else 1))

    def button(label, group=None):
        part = next(parts) if group is None else group
        start = wiki.index(part)
        attr = "data-copy" if group is None else "data-group-copy"
        return f'<button {attr}="{offsets[start]}:{offsets[start + len(part)]}">{label}</button>'

    whole = button("复制整篇")
    route, menu, main, palette, views, nav = [], [], [], [], [], []
    main.append(lines(bodies[0][:sections[0].start()], images))
    for n, heading in enumerate(sections, 1):
        stop = sections[n].start() if n < len(sections) else len(bodies[0])
        section = bodies[0][heading.end():stop]
        label = re.sub("<[^>]*>|'{2,3}", "", heading[1]).strip().removesuffix("：")
        label = esc(label)
        if n <= len(route_titles):
            check.need(check.plain(label) == route_titles[n-1], f"时间轴第 {n} 项与个人线小标题不一致")
            route.append(f'<a href="#sec-{n}">{label}</a>')
        menu.append(f"<h3>{label}</h3>")
        main.append(f'<div class="secname" id="sec-{n}"><h2>{label}</h2>{button("复制本节")}</div>')
        for chunk in re.split(r"(?m)^------$", section):
            if not chunk.strip():
                continue
            match = re.search(r"(?im)^<center>\s*\[\[File:m[ _]", chunk)
            group = chunk[match.start():].rstrip() if match else None
            pos = 0
            for fold in check.BLOCK.finditer(chunk):
                main.append(lines(chunk[pos:fold.start()], images))
                pos = fold.end()
                key = dict(check.raw_fields(fold))["ID"].strip()
                check.need(re.fullmatch(r"[\w-]+", key), "ID 仅支持文字、数字、下划线和短横线")
                b = blocks[key]
                title = inline(b["title"])
                color = check.props(b["title-style"]).get("background-color", "")
                check.need(re.fullmatch(r"#[0-9a-fA-F]{6}", color), f"ID {key} 需要六位纯色标题")
                anchor = f'href="#block-{key}"'
                menu.append(f'<a {anchor}>{title}</a>')
                palette.append(f'<a {anchor} style="background-color:{color}">{title}</a>')
                tools = button("复制本栏")
                if group:
                    tools += button("复制本组", group)
                    group = None
                raw = esc(fold[0])
                # Preserve ideographic paragraph indents removed by parse().strip().
                original = dict(check.raw_fields(fold))["text"].strip(" \t\n\r")
                prose = inline(original.replace("\n", ""))
                note = f'<p class="note">{esc(notes[key])}</p>' if key in notes else ""
                main.append(f'<details class="story" id="block-{key}" style="--tint:{color}">'
                            f'<summary>{title}</summary><div class="inside">'
                            f'<div class="prose">{prose}</div><div class="tools">{tools}</div>'
                            f'{note}<details class="audit"><summary>对照本栏源码</summary><pre>{raw}</pre>'
                            '</details>\n</div></details>')
            main.append(lines(chunk[pos:], images))
    check.need(len(route) == len(route_titles), "时间轴比文字简版的个人线小标题多")
    if route:
        main.insert(0, f'<strong>{esc(personal[1])}</strong><div class="route">' + '<i>→</i>'.join(route) + '</div>')
    for i, (tab, body) in enumerate(zip(tabs, bodies)):
        label = tab[1]
        tag = ("prose" if i == 0 else "movie" if label.startswith("录制版")
               else "docs" if label.startswith("图文详版") else f"tab{i}")
        nav.append(f'<button data-tab="{tag}">{esc(label)}</button>')
        content = "".join(main) if not i else button("复制此页") + lines(body, images)
        views.append(f'<section data-panel="{tag}">{content}</section>')
    values = dict(NAME=esc(name), COUNT=str(len(blocks)), WHOLE=whole, MENU="".join(menu),
                  INTRO=lines(intro, images), NAV="".join(nav), VIEWS="".join(views),
                  COLORS="".join(palette), SOURCE=embed(wiki))
    return re.sub(r"@@([A-Z]+)@@", lambda m: values[m[1]], TEMPLATE.read_text("utf8"))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, help="UTF-8 灰机源码 TXT")
    parser.add_argument("-o", "--output", type=Path, help="输出 HTML，默认与 TXT 同名")
    parser.add_argument("--name", help="人物名，默认取文件名中第一个下划线前的文字")
    parser.add_argument("--images", type=Path, help="可选，按灰机文件名存放的本地配图目录")
    parser.add_argument("--notes", type=Path, help="可选，按折叠 ID 列出核对说明的 JSON 文件")
    parser.add_argument("--force", action="store_true", help="允许覆盖已有 HTML")
    parser.add_argument("--cast", type=Path, help="本篇已核对的人物清单 JSON")
    parser.add_argument("--game-pair", action="append", default=[], help="核定双线折叠，例如 Relink=31,32")
    args = parser.parse_args()
    dest = args.output or args.source.with_suffix(".html")
    if dest.suffix.lower() != ".html" or dest.resolve() == args.source.resolve() or dest.is_symlink():
        parser.error("输出必须是独立的 .html 文件")
    if args.images and not args.images.is_dir():
        parser.error("配图目录不存在")
    if args.cast and dest.resolve() == args.cast.resolve():
        parser.error("输出不能覆盖人物清单")
    if args.notes and dest.resolve() == args.notes.resolve():
        parser.error("输出不能覆盖核对说明")
    if dest.exists() and not args.force:
        parser.error("输出已存在，请改名或用 --force 重新生成")
    try:
        wiki = check.read(args.source)
        notes = json.loads(check.read(args.notes)) if args.notes else None
        page = build(wiki, args.name or args.source.stem.split("_")[0], args.images, notes)
        cast = json.loads(check.read(args.cast)) if args.cast else None
        if args.cast and not isinstance(cast, dict):
            parser.error("人物清单必须是 JSON 对象")
        check.preview(wiki, check.parse(wiki), page, None, review=True, cast=cast, game_pairs=args.game_pair)
        dest.parent.mkdir(parents=True, exist_ok=True)
        with dest.open("w" if args.force else "x", encoding="utf8", newline="\n") as output:
            output.write(page)
        print(dest)
    except (OSError, ValueError, KeyError, StopIteration) as e:
        parser.error(f"无法生成预览，请检查输入与模板格式。{e}")


if __name__ == "__main__":
    main()
