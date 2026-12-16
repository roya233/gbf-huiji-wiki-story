# 碧蓝幻想灰机 Wiki · 船员手册经历

用 Codex 整理《碧蓝幻想》角色的中文经历，按剧本核对剧情、台词与分支，生成可以粘贴到灰机 Wiki 的源码。已有源码也可以直接生成本地阅读页。

**[下载 ZIP](https://github.com/roya233/gbf-huiji-wiki-story/archive/refs/heads/main.zip)**　·　[新手教程](docs/getting-started.md)　·　[写作规则](SKILL.md)　·　[排版与验收](references/huiji-layout.md)

## 先看效果

下载 ZIP 并解压，双击 `examples` 下任一 HTML 就能试用目录、折叠、源码对照和复制。看示例无需安装 Python 或下载剧情库。示例只节选部分情节，含剧透。

| 普通角色 · 碧卡拉 | 十贤者 · 哈泽丽拉 |
| --- | --- |
| [![碧卡拉桌面阅读页](docs/images/vikala-desktop.png)](docs/images/vikala-desktop.png) | [![哈泽丽拉窄屏阅读页](docs/images/haaselia-mobile.png)](docs/images/haaselia-mobile.png) |
| 个人线时间轴、双头像、两种人物色、分组复制 | Episode 合题、转世外传分栏、分 P 录制 |
| [Wiki 源码](examples/碧卡拉_示例.txt) · [核对说明](examples/碧卡拉_示例.json) | [Wiki 源码](examples/哈泽丽拉_示例.txt) · [核对说明](examples/哈泽丽拉_示例.json) |

截图来自模板生成的真实页面，使用了本地配图。仓库内的 HTML 默认显示配图入口，点击「加载灰机配图」才会向灰机图床请求图片。正文、核对说明和复制功能可离线使用。

## 安装到 Codex 项目

在你的写作项目根目录运行以下命令。已有安装的更新方法见[新手教程](docs/getting-started.md)。

```sh
git clone https://github.com/roya233/gbf-huiji-wiki-story.git .agents/skills/gbf-huiji-wiki-story
```

重新打开项目，准备好 [BLHXFY 剧情库](https://github.com/BLHXFY-Group/BLHXFY) 后，可把下面一段发给 Codex。

> 请使用 $gbf-huiji-wiki-story，整理碧卡拉的船员手册经历。用碧卡拉、ビカラ和 Vikala 查找剧本，核对鼠耳摘戴前后的说话人和台词，区分角色剧情与活动。生成 UTF-8 灰机源码、可复制的 HTML 和逐栏核对说明。列出尚未核实的内容，只生成本地稿。

## 从 TXT 生成阅读页

在**本仓库根目录**运行以下命令，使用 Python 3.10 或更高版本。生成器读取 [HTML 模板](templates/review.html)，自动计算复制范围并校对源码与预览。修改 TXT 后重新运行即可。

```sh
python -X utf8 scripts/render_preview.py "examples/碧卡拉_示例.txt" --notes "examples/碧卡拉_示例.json" -o "build/碧卡拉.html" --force
python -X utf8 scripts/check_wiki.py "examples/碧卡拉_示例.txt" --non-evoker --breaks --preview "build/碧卡拉.html" --review
```

- [scene_index.py](scripts/scene_index.py) 按目录名、角色署名和正文提及查找 CSV。
- [render_preview.py](scripts/render_preview.py) 生成单文件 HTML，可选嵌入本地图片及逐栏核对说明。
- [check_wiki.py](scripts/check_wiki.py) 检查折叠、标题色、图组和复制范围。十贤者使用 `--layout`，其他角色使用 `--non-evoker`。
- [参考资料](references) 收录版式及个案处理方法。自由任务不收录。

本仓库不含完整游戏剧本、汉化库和独立游戏图片。示例由 AI 根据现有稿件节选改写，原作、译稿和录制出处见[示例说明](docs/getting-started.md#示例来源)。脚本不向 Wiki 投稿，发布前请人工复核原文和署名。
