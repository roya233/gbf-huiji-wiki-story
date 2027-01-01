# 碧蓝幻想灰机 Wiki · 船员手册经历

这个 Agent Skill 用于整理《碧蓝幻想》角色的中文经历，按剧本核对剧情、台词与分支，生成可以粘贴到灰机 Wiki 的源码。已有源码也可以直接生成本地阅读页。

**[下载 ZIP](https://github.com/roya233/gbf-huiji-wiki-story/archive/refs/heads/main.zip)**　·　[新手教程](docs/getting-started.md)　·　[写作规则](SKILL.md)　·　[排版与验收](references/huiji-layout.md)

[兼容性与安装](#兼容性与安装)　·　[通用提示词](#通用提示词)　·　[从 TXT 生成阅读页](#从-txt-生成阅读页)

## 新稿检查

按[2026 年情人节返礼汇总](https://gbf.huijiwiki.com/wiki/2026年情人节返礼汇总)核对角色身份和译名。一般在旁白首次有效提及时给同一角色标色一次。碧卡拉本人篇照常统一专名，保留发色图例、换发色后的首次姓名强调和台词配色。用独立的 `--cast` 人物清单查漏标、迟标和别名重复。GBVS 与 GBVSR 合为一栏，Relink 另用一栏，主线和个人线均重要时可分两栏。两作 Logo 使用 140 × 74 px 金框。详见[人物清单、例外与金框示例](references/names-and-games.md)。

安苏莉娅的示例沿用早期文件路径以保留旧链接，正文和预览使用返礼汇总的译名。可对照[普通角色人物清单](examples/安苏莉娅_人物.json)和[十贤者人物清单](examples/哈泽丽拉_人物.json)。

## 先看效果

下载 ZIP 并解压，双击 `examples` 下任一 HTML 就能试用目录、折叠、源码对照和复制。看示例无需安装 Python 或下载剧情库。示例只节选部分情节，含剧透。

| 普通角色 · 安苏莉娅 | 十贤者 · 哈泽丽拉 |
| --- | --- |
| [![安苏莉娅桌面阅读页](docs/images/anthuria-desktop.png)](docs/images/anthuria-desktop.png) | [![哈泽丽拉窄屏阅读页](docs/images/haaselia-mobile.png)](docs/images/haaselia-mobile.png) |
| 个人线时间轴、双头像、同版本多话、分组复制 | Episode 合题、转世外传分栏、分 P 录制 |
| [Wiki 源码](examples/安苏莉亚_示例.txt) · [核对说明](examples/安苏莉亚_示例.json) | [Wiki 源码](examples/哈泽丽拉_示例.txt) · [核对说明](examples/哈泽丽拉_示例.json) |

截图来自模板生成的真实页面，使用了本地配图。仓库内的 HTML 默认显示配图入口，点击「加载灰机配图」才会向灰机图床请求图片。正文、核对说明和复制功能可离线使用。

## 兼容性与安装

| 工具与官方文档 | 项目内的安装目录 | 验证情况 |
| --- | --- | --- |
| [Codex](https://developers.openai.com/codex/skills/) | `.agents/skills/gbf-huiji-wiki-story/` | 已实测本地写稿、预览和校验 |
| [Claude Code](https://code.claude.com/docs/en/skills) | `.claude/skills/gbf-huiji-wiki-story/` | 已核对官方格式，未在客户端跑完整流程 |
| [Google Antigravity（反重力）](https://antigravity.google/docs/skills/) | `.agents/skills/gbf-huiji-wiki-story/` | 已核对官方格式，未在客户端跑完整流程 |
| [DeepSeek Harness](https://github.com/deepseek-ai/deepseek-harness/blob/master/docs/subsystems/skills.md) | `.agents/skills/gbf-huiji-wiki-story/` 或 `.dsh/skills/gbf-huiji-wiki-story/` | 已核对官方格式，未在客户端跑完整流程 |

三种安装目录均已在本地运行剧情检索、HTML 生成及校验脚本。客户端能否自动发现技能、读写项目或调用终端，还取决于版本和权限设置。

在**写作项目根目录**按所用工具选择一条命令。Codex、Antigravity 和 DeepSeek Harness 可以共用同一份安装。

**Codex、Antigravity、DeepSeek Harness**

```sh
git clone https://github.com/roya233/gbf-huiji-wiki-story.git .agents/skills/gbf-huiji-wiki-story
```

**Claude Code**

```sh
git clone https://github.com/roya233/gbf-huiji-wiki-story.git .claude/skills/gbf-huiji-wiki-story
```

在对应工具中重新打开写作项目，确保它能读取 [BLHXFY 剧情库](https://github.com/BLHXFY-Group/BLHXFY) 并运行 Python。使用 ZIP、DeepSeek Harness 专用目录或已有安装时，见[安装与调用说明](docs/getting-started.md#安装与调用)。

## 通用提示词

> 请使用 gbf-huiji-wiki-story 整理安苏莉娅的船员手册经历。先读取该技能目录中的 SKILL.md，按需查看 references 并从该目录的 scripts 运行工具。用安苏莉亚、安苏利雅、安苏莉娅、アンスリア和 Anthuria 查找剧本，核对王都祭典和月下独舞的先后及台词归属，区分角色剧情与活动。生成 UTF-8 灰机源码、可复制的 HTML 和逐栏核对说明。列出尚未核实的内容，只生成本地稿。

## 从 TXT 生成阅读页

在**本仓库根目录**运行以下命令，使用 Python 3.10 或更高版本。生成器读取 [HTML 模板](templates/review.html)，自动计算复制范围并校对源码与预览。修改 TXT 后重新运行即可。

```sh
python -X utf8 scripts/render_preview.py "examples/安苏莉亚_示例.txt" --name 安苏莉娅 --cast "examples/安苏莉娅_人物.json" --notes "examples/安苏莉亚_示例.json" -o "build/安苏莉娅.html" --force
python -X utf8 scripts/check_wiki.py "examples/安苏莉亚_示例.txt" --cast "examples/安苏莉娅_人物.json" --non-evoker --breaks --preview "build/安苏莉娅.html" --review
```

- [scene_index.py](scripts/scene_index.py) 按目录名、角色署名和正文提及查找 CSV。
- [render_preview.py](scripts/render_preview.py) 生成单文件 HTML，可选嵌入本地图片及逐栏核对说明。
- [check_terms.py](scripts/check_terms.py) 按折叠栏列出已知异译及上下文。按[单栏阅读和跨篇译名](references/reading-and-terms.md)核对指代、题名和同一场景中的专名。
- [check_wiki.py](scripts/check_wiki.py) 检查折叠、标题色、图组和复制范围。十贤者使用 `--layout`，其他角色使用 `--non-evoker`。
- [官方番外小说](references/huiji-layout.md#官方番外小说) 说明场刊、纪念册及官网短篇的收录、选图和署名。该节放在手游剧情末尾、衍生游戏之前。
- [排版与验收](references/huiji-layout.md#衍生游戏剧情) 说明《GBVS》《GBVSR》共通剧情如何合并、《Relink》如何单列。自由任务默认不收录。

本仓库不含完整游戏剧本、汉化库和独立游戏图片。示例由 AI 根据现有稿件节选改写，原作、译稿和录制出处见[示例说明](docs/getting-started.md#示例来源)。脚本不向 Wiki 投稿，发布前请人工复核原文和署名。
