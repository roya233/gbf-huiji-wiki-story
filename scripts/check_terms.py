"""Read-only candidate list for GBTV handbooks. No edits or network access."""
import argparse
import csv
import re
import sys
from pathlib import Path

import check_wiki as ck
import handbook_checks as hb

# Only known variants. Identity, source quotations and unlisted names need review.
VARIANTS = {
    "亚玛兹玛": "阿玛兹玛",
    "巴鲁加": "巴尔加",
    "厄客德娜": "艾奇多娜",
    "阿波罗尼亚": "阿波罗妮亚",
    "多萝赛尔": "多洛塞尔",
    "莱茵巴哈": "莱茵巴赫",
    "卡拓库里": "卡塔库里",
    "普罗梅提亚": "普洛美缇娅",
    "维拉": "薇拉",
    "沙利叶": "萨利耶尔",
    "格兰赛法": "格兰塞法",
    "奥古斯提": "奥古斯特|奥古斯都",
    "伊德尔瓦": "伊迪尔瓦",
    "伊斯塔尔西亚": "伊斯塔鲁西亚",
    "微风港": "波特普利兹",
    "露玛茜": "露玛希",
    "阿尔比昂": "阿尔比恩",
    "阿加丝提亚": "阿加斯提亚",
    "加隆佐": "格隆佐",
    "阿玛提亚": "阿玛尔提亚",
    "克尔加岛": "克鲁加岛",
    "古洛斯岛": "古罗斯岛",
    "埃尔斯特": "艾尔斯提|艾尔斯特",
    "巴尔兹": "巴尔茨|瓦尔兹",
    "法塔·格兰德": "法塔格兰德",
    "哈鲁特": "哈露特",
    "马鲁特": "玛露特",
    "久太": "丘塔",
    "梅德维基亚": "梅德韦西亚",
    "参之舞": "叁之舞",
    "参之王": "叁之王",
    "茂丘西奥": "马奎西奥",
    "提伯吕特": "提伯尔特",
    "斑伏里奥": "班伏里奥",
    "罗瑟琳": "罗萨琳",
    "达涅拉": "达妮埃拉",
}
SCOPED = {
    "2020万圣节前夕": {"缇娜": r"(?<![斯拉])蒂娜"},
    "狐言夏语": {"奥古斯提音乐节": r"奥古斯(?:特音乐节|提的音乐节|提夏日祭)"},
    "钢之炼金术师FA 黄金乡的苍空": {"格利德": "古利德", "少校": "少佐"},
}


def compile_terms(pairs):
    keys = list(pairs)
    pattern = re.compile("|".join(f"(?P<t{i}>{pairs[k]})" for i, k in enumerate(keys)))
    return pattern, keys


GENERAL = compile_terms(VARIANTS)
SPECIAL = {title: compile_terms(pairs) for title, pairs in SCOPED.items()}


def candidates(wiki):
    """Match visible Chinese strings. Skip targets, editorial notes and other tabs."""
    tabs = ck.TAB.split(wiki.partition("</tabber>")[0])
    main = next((v for k, v in zip(tabs[1::2], tabs[2::2]) if k.startswith("文字简版")), None)
    if main is None:
        raise ValueError("缺文字简版")
    for key, block in ck.parse(main).items():
        title = hb.visible(block["title"])
        groups = [GENERAL]
        if title in SPECIAL:
            groups.insert(0, SPECIAL[title])
        text = re.sub(r"<!--.*?-->|<ref\b[^>]*>.*?</ref>|\[\[(?:File|文件|Image):.*?\]\]",
                      "", block["text"], flags=re.I | re.S)
        for part, raw in [("栏题", title), ("正文", text)]:
            for line in raw.splitlines():
                line = hb.visible(line).strip()
                claimed = []
                for pattern, keys in groups:
                    for m in pattern.finditer(line):
                        if any(start < m.end() and end > m.start() for start, end in claimed):
                            continue
                        claimed.append(m.span())
                        snippet = line[max(0, m.start()-18):m.end()+18]
                        yield key, title, part, m[0], keys[int(m.lastgroup[1:])], snippet


def main():
    parser = argparse.ArgumentParser(description="按手册列出已知译名候选，人工对照角色与原场景，不自动替换")
    parser.add_argument("files", nargs="+", type=Path, help="选定的独立手册稿，每个角色仅列一版")
    args = parser.parse_args()
    writer = csv.writer(sys.stdout, delimiter="\t", lineterminator="\n")
    writer.writerow(["文件", "折叠ID", "栏目", "位置", "现写法", "候选", "上下文"])
    count = 0
    for path in args.files:
        try:
            for row in candidates(ck.read(path)):
                writer.writerow([str(path), *row])
                count += 1
        except (OSError, ValueError) as exc:
            parser.error(f"{path}  {exc}")
    print(f"只读筛查 {len(args.files)} 篇，{count} 处候选。命中需核实，未命中不代表跨篇用名全都一致。", file=sys.stderr)


if __name__ == "__main__":
    main()
