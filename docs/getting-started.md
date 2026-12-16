# 从下载到第一篇经历

可以先用现成示例了解输出，再安装 skill 和剧情库。以下命令在 PowerShell 中运行。若电脑通过 `py` 或 `python3` 启动 Python，请用对应命令替换 `python`。

## 1. 直接试用

1. [下载压缩包](https://github.com/roya233/gbf-huiji-wiki-story/archive/refs/heads/main.zip)，解压后进入包含 `SKILL.md` 的目录。
2. 打开 `examples/碧卡拉_示例.html`，点击「休假日的碧卡拉」，再从目录返回「北的守护神」。窄屏上先点「目录」展开章节列表。
3. 点「复制本栏」，粘贴到文本编辑器，确认只得到一个 `HuijiCollapsed`。点「复制本组」会带上头像和同组的所有折叠栏。「复制本节」包含三级标题，「复制整篇」还包含页首 AI 声明、时间轴及其余页签。浏览器拒绝写入剪贴板时会弹出选中的源码，手动复制即可。
4. 切换到 `examples/哈泽丽拉_示例.html`，看第一栏怎样保留两话原题，再对比两话转世外传与「录制版」的分 P。点击「核对」页里的色条可以跳回对应章节。

浏览器里打开的是生成好的 HTML。不要把 HTML 粘到 Wiki 编辑框里。模板文件本身带有占位符，需要通过生成脚本填入内容。

## 2. 安装 skill

选择一个专用写作目录，例如 `GBF-Wiki`，用 Codex 打开。两种方法任选其一。

**下载 ZIP 安装**　把刚才解压出的整个目录改名为 `gbf-huiji-wiki-story`，放入写作目录的 `.agents/skills/`。确认中间没有多套一层 `-main` 目录。

**Git 安装**　在写作目录打开终端，运行以下命令。

```powershell
git clone https://github.com/roya233/gbf-huiji-wiki-story.git .agents/skills/gbf-huiji-wiki-story
```

安装后应能看到以下文件。

```text
GBF-Wiki/
  .agents/skills/gbf-huiji-wiki-story/
    SKILL.md
    agents/openai.yaml
    scripts/
    templates/review.html
    examples/
    references/
  outputs/
```

重新打开项目或新建对话，输入 `$gbf-huiji-wiki-story`。需要更新时，Git 安装的用户先检查本地是否有修改，再运行 `git -C .agents/skills/gbf-huiji-wiki-story pull --ff-only`。ZIP 安装的用户请先备份自己的修改和稿件。

## 3. 准备汉化库

打开 [BLHXFY-Group/BLHXFY](https://github.com/BLHXFY-Group/BLHXFY)，点击 **Code → Download ZIP**，解压并找到 `data/scenario`。如果解压目录名是 `BLHXFY-master`，后面的路径也要带上 `-master`。无需把剧情库放进 skill 目录。

使用 Git 也可在写作目录下运行以下命令，已有本地库则跳过下载。

```powershell
git clone --depth 1 https://github.com/BLHXFY-Group/BLHXFY.git BLHXFY
```

下文从**写作目录**运行，先设置三个变量。如果剧情库放在其他位置，改第二行即可。

```powershell
$skill = ".agents/skills/gbf-huiji-wiki-story"
$scenes = "BLHXFY/data/scenario"
$examples = "$skill/examples"
Test-Path "$skill/SKILL.md"
Test-Path "$scenes/角色剧情"
python --version
```

前两项都应显示 `True`。脚本基础功能只需要 Python 3.10 及以上版本的标准库。可选的颜色距离分析需安装 NumPy 和 scikit-image。文档中提到的 GBTV 是原示例工作区，在自己电脑上用写作目录即可。

## 4. 先查一个场景

```powershell
python -X utf8 "$skill/scripts/scene_index.py" 哈泽丽拉 ハーゼリーラ --root "$scenes/活动剧情/阿卡姆的转世外传 THE MOON" --mentions --sample 1
```

这组外传按 `scene_arcarum_haaselia_ep1.csv` 至 `ep4.csv` 排序。若看到「无标题行」，先看梗概和正文，再对照录制目录。画笔折断对应 [P1《充满回忆的画笔》](https://www.bilibili.com/video/BV1toXcBmEUR/?p=1)，跑遍文具店修笔对应 [P2《不复返的回忆》](https://www.bilibili.com/video/BV1toXcBmEUR/?p=2)。这是录制分集题名，应在核对说明里保留来源。

也可以扩大到整个剧情库，搜索普通角色的不同译名。

```powershell
python -X utf8 "$skill/scripts/scene_index.py" 碧卡拉 ビカラ Vikala --root "$scenes" --mentions --skip-seasonal
```

检索命中包括他人提及。根据正文确认谁在场、谁说了什么，检查各个选项怎样合流。自由任务不收录，主线、活动、羁绊及其他角色共演要分别判断。

## 5. 给 Codex 的提示词

### 普通角色

> 使用 $gbf-huiji-wiki-story。我的剧情目录是 BLHXFY/data/scenario。请整理碧卡拉的船员手册经历，先找旧稿，按版本和解锁顺序安排时间轴。核对每次摘戴鼠耳后的名字、发色与台词，区分真实发生和脑内预演。查清录制分 P、译者和章名，未确认的项目放到核对说明。输出 UTF-8 Wiki TXT、带复制按钮的 HTML 及核对说明，使用 --non-evoker 和 --review 验收。仅保存在本地。

### 十贤者

> 使用 $gbf-huiji-wiki-story，按十贤者规则校对哈泽丽拉的经历。保留个人线 Episode 合题和转世外传的独立分集，核对 Moon 的台词、画笔的来历和录制起点。对照外传 CSV 和译稿，分别列出原题、显示题及依据。保留旧稿，输出新版本和修改说明，用 --layout 及 --review 复验。

## 6. 生成并验收自己的预览

沿用第 3 步的变量。以下输出写入 `outputs`，不改示例源码。第二次运行时如需覆盖自己生成的 HTML，在生成命令末尾加 `--force`。

```powershell
python -X utf8 "$skill/scripts/render_preview.py" "$examples/碧卡拉_示例.txt" --notes "$examples/碧卡拉_示例.json" -o "outputs/碧卡拉.html"
python -X utf8 "$skill/scripts/check_wiki.py" "$examples/碧卡拉_示例.txt" --non-evoker --breaks --preview "outputs/碧卡拉.html" --review

python -X utf8 "$skill/scripts/render_preview.py" "$examples/哈泽丽拉_示例.txt" --notes "$examples/哈泽丽拉_示例.json" -o "outputs/哈泽丽拉.html"
python -X utf8 "$skill/scripts/check_wiki.py" "$examples/哈泽丽拉_示例.txt" --layout --breaks --preview "outputs/哈泽丽拉.html" --review
```

将示例路径换成自己的 TXT 即可。生成器支持本站约定的多行 `HuijiCollapsed`、三级标题、色号、图组及以「文字简版」开头的 `tabber`。其他 MediaWiki 模板可能仅显示文字。源码以 UTF-8 读取，换行统一为 LF。修改正文后请从 TXT 重新生成，直接编辑 HTML 会使显示与复制内容失去同步。

| 可选参数 | 用法 |
| --- | --- |
| `--name 碧卡拉` | 设定页面人物名。默认使用文件名第一个下划线前的文字。 |
| `--notes notes.json` | 添加只在核对区显示的文字，例如 `{"1":"对照第一话录制 P1"}`。键为折叠 ID。编号调整后要同步修改 JSON。 |
| `--images images` | 从指定文件夹读取与源码同名的 JPG、PNG 或 WebP。文件名首字母按灰机规则大写。图片会写进 HTML，分享前请确认可分享范围。 |
| `-o preview.html` | 指定输出位置。默认输出在 TXT 旁边。 |

不提供配图时可点「加载灰机配图」。加载失败仍有文字入口，单击会打开源码中的图链目标。模板里的核对说明只供阅读，不自动生成 CSV 行号或比对译文。已有逐行引证、特殊插图或自定义面板的旧预览请另存，避免覆盖。脚本提示同色或未署名时，对照原文确认说话人，脚本不会根据颜色猜测身份。

## 示例来源

- **碧卡拉**　节选自普通角色稿 v13，按示例篇幅改写。初始剧情可对照 0冰熊兽0 的[第一话](https://www.bilibili.com/video/BV1gJ411G7hR/?p=1)和[第二话](https://www.bilibili.com/video/BV1gJ411G7hR/?p=2)。另选独立版本的[角色资料页](https://gbf.huijiwiki.com/wiki/Char/3020073000)示范分组。
- **哈泽丽拉**　节选自十贤者稿 v11，按示例篇幅改写。初始两话可查[灰机译稿](https://gbf.huijiwiki.com/wiki/Fate/哈泽丽拉)及 [chenbcbt 的原帖](https://bbs.nga.cn/read.php?tid=17009495)，录制投稿人为小羽哒哒。转世外传前两话的 BLHXFY 文件署名为朔夜Rei，所列 B 站录制账号已注销。
- 示例仅展示版式与工具用法，未收录的章节和分支仍需查原剧本。截图中角色图来自灰机 Wiki 相应文件，文件名与图链可在两份示例源码中查看。
