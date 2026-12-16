# 碧蓝幻想灰机 Wiki · 船员手册经历

`gbf-huiji-wiki-story` 是用于编写和校对《碧蓝幻想》角色中文经历的 Codex skill。它指导编写者按剧本确认人物行动、选项和时间顺序，整理成灰机 Wiki 源码，并检查配套的本地阅读页。

## 安装

在准备编写 Wiki 稿的项目根目录运行以下命令。如果已经安装，请先检查工作区改动，再决定是否更新。

```sh
git clone https://github.com/roya233/gbf-huiji-wiki-story.git .agents/skills/gbf-huiji-wiki-story
```

重新打开项目，在 Codex 中用 `$gbf-huiji-wiki-story` 调用。也可下载仓库 ZIP，解压后将包含 `SKILL.md` 的目录命名为 `gbf-huiji-wiki-story`，放到项目的 `.agents/skills/` 下。

## 准备材料

- 剧本可使用 [BLHXFY](https://github.com/BLHXFY-Group/BLHXFY) 的 `data/scenario` 目录。检索脚本默认从用户主目录下的 `Documents/GitHub/BLHXFY/data/scenario` 读取，也可以传入 `--root`。
- 如有旧稿，把源码和预览放到项目的 `outputs/`，或在请求中指定位置。文档中的 GBTV 指示例工作区，涉及的角色稿和素材需自备。
- 两个脚本的基础功能只依赖 Python 3.10 及以上的标准库。颜色距离分析可选装 NumPy 和 scikit-image。示例中的 `python` 可改为本机相应的 Python 命令。

## 使用示例

> 请用 $gbf-huiji-wiki-story 整理莫妮卡的中文经历。对照モニカ、Monika 等别名查询剧本，核实与莉夏共演的时间顺序。保留原题和分支出处，给出可粘贴的灰机源码、阅读预览及核对说明。只生成本地稿。

普通角色按个人剧情、羁绊剧情、其他参与剧情编排。十贤者使用专属编排。自由任务不收录。剧情检索结果只提供候选线索，需回读正文确认出场、说话人和分支。

## 单独运行工具

在项目根目录查找角色署名和提及。请按实际位置修改剧本目录。

```sh
python -X utf8 .agents/skills/gbf-huiji-wiki-story/scripts/scene_index.py 莫妮卡 モニカ --root "../BLHXFY/data/scenario" --mentions --sample 1
```

检查普通角色的完整源码。检查十贤者时将 `--non-evoker` 换成 `--layout`。

```sh
python -X utf8 .agents/skills/gbf-huiji-wiki-story/scripts/check_wiki.py "outputs/莫妮卡_经历/莫妮卡_经历_灰机Wiki源码_v1.txt" --non-evoker --breaks
```

如有符合约定的阅读页，可追加 `--preview "预览文件.html" --review`。更多参数见 `--help` 和[排版与验收说明](references/huiji-layout.md)。

## 文件与范围

- [SKILL.md](SKILL.md) 说明资料取舍、写作、配图和验收要求。
- [references](references) 收录灰机排版规范与角色案例。
- [scripts](scripts) 提供 CSV 检索和源码校验工具。
- [agents/openai.yaml](agents/openai.yaml) 定义 skill 的显示信息和默认提示。

本仓库不包含游戏剧本、译稿库、角色成稿或图片。工具在本地读取资料，不会自动发布 Wiki。外部剧本、译文、图片和录制的署名及使用条件请查阅各自来源。
