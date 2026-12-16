"""Find BLHXFY scene files and preserve the distinction between titles and mentions."""
import argparse
import csv
import io
import re
import sys
from pathlib import Path

SCENARIO = Path.home() / "Documents/GitHub/BLHXFY/data/scenario"
SEASON = re.compile(r"^scene_s\d+_(birthday|christmas|halloween|newyear|valentine|white)_", re.I)


def clean(value):
    return " ".join(re.sub(r"<[^>]*>", "", value or "").replace(r"\n", " ").split())


def inspect(path, terms, mentions, sample):
    by_path = any(term in path.as_posix() for term in terms)
    data = path.read_text(encoding="utf-8-sig")
    if not by_path and not any(term in data for term in terms):
        return
    rows = csv.DictReader(io.StringIO(data, newline=""))
    if not {"id", "text"}.issubset(rows.fieldnames or []):
        print(f"跳过非剧情表 {path}", file=sys.stderr)
        return
    titles, evidence, examples = [], [], []
    speakers = mentioned = 0
    for row in rows:
        key = (row.get("id") or "").strip()
        name, jp, zh = (row.get(k) or "" for k in ("name", "text", "trans"))
        if key == "0-chapter_name":
            titles.append(clean(zh) or f"未译〔{clean(jp) or '空行'}〕")
            continue
        if any(term in name for term in terms):
            speakers += 1
        elif mentions and any(term in jp or term in zh for term in terms):
            mentioned += 1
        else:
            continue
        if len(examples) < sample:
            examples.append(f"   id={key} {name or '无署名'}  {clean(zh) or clean(jp)}")
    if by_path:
        evidence.append("路径")
    if speakers:
        evidence.append(f"署名 {speakers}")
    if mentioned:
        evidence.append(f"提及 {mentioned}")
    if evidence:
        return " / ".join(titles) or "无标题行", "、".join(evidence), examples


def main():
    p = argparse.ArgumentParser(description="按角色别名或目录名查找 BLHXFY 剧情，列出候选文件和原始标题。")
    p.add_argument("terms", nargs="+", help="匹配路径或 name 列的任一字符串，可并列中日文名")
    p.add_argument("--root", type=Path, default=SCENARIO, help="data/scenario 或其子目录")
    p.add_argument("--mentions", action="store_true", help="也查 text/trans 中的提及，含剧情梗概")
    p.add_argument("--skip-seasonal", action="store_true", help="跳过常见 scene_s数字_节日_ 文件")
    p.add_argument("--sample", type=int, default=0, help="每个命中文件显示几条署名或提及记录")
    opts = p.parse_args()
    if not opts.root.is_dir():
        p.error(f"找不到剧情目录 {opts.root}，请用 --root 指定本机路径")
    if any(not t.strip() for t in opts.terms) or opts.sample < 0:
        p.error("请使用非空检索词及非负样本数")
    found = failed = 0
    def natural(path):
        return [int(s) if s.isdecimal() else s.casefold() for s in re.split(r"(\d+)", str(path))]
    for path in sorted(opts.root.rglob("*.csv"), key=natural):
        if path.name.lower() == "voice.csv" or (opts.skip_seasonal and SEASON.match(path.name)):
            continue
        try:
            item = inspect(path, opts.terms, opts.mentions, opts.sample)
        except (OSError, UnicodeError, csv.Error) as exc:
            print(f"未能读取 {path}  {exc}", file=sys.stderr)
            failed += 1
            continue
        if item:
            title, why, samples = item
            print(f"{path.relative_to(opts.root).as_posix()}\t{title}\t{why}")
            for sample in samples:
                print(sample)
            found += 1
    print(f"候选 {found} 份，读取失败 {failed} 份。路径按自然顺序排列，剧情顺序需核对。", file=sys.stderr)
    return int(bool(failed))


if __name__ == "__main__":
    sys.exit(main())
