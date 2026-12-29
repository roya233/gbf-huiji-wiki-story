# 从下载到第一篇经历

可以先用现成示例了解输出，再安装 skill 和剧情库。以下命令在 PowerShell 中运行。若电脑通过 `py` 或 `python3` 启动 Python，请用对应命令替换 `python`。

## 1. 直接试用

1. [下载压缩包](https://github.com/roya233/gbf-huiji-wiki-story/archive/refs/heads/main.zip)，解压后进入包含 `SKILL.md` 的目录。
2. 打开 `examples/安苏莉亚_示例.html`，点击「月下的独舞」，再从目录返回「妖娆女子亦有纯情一面」。窄屏上先点「目录」展开章节列表。
3. 点「复制本栏」，粘贴到文本编辑器，确认只得到一个 `HuijiCollapsed`。点「复制本组」会带上头像和同组的所有折叠栏。「复制本节」包含三级标题，「复制整篇」还包含页首 AI 声明、时间轴及其余页签。浏览器拒绝写入剪贴板时会弹出选中的源码，手动复制即可。
4. 切换到 `examples/哈泽丽拉_示例.html`，看第一栏怎样保留两话原题，再对比两话转世外传与「录制版」的分 P。点击「核对」页里的色条可以跳回对应章节。

浏览器里打开的是生成好的 HTML。不要把 HTML 粘到 Wiki 编辑框里。模板文件本身带有占位符，需要通过生成脚本填入内容。

## 2. 安装 skill

### 安装与调用

先用你的工具打开写作项目根目录，例如 `GBF-Wiki`。本教程按本地项目编写。云端会话还需单独提供项目文件、剧情库和 Python 环境。

| 工具与官方文档 | 项目内的安装目录 | 验证情况 |
| --- | --- | --- |
| [Codex](https://developers.openai.com/codex/skills/) | `.agents/skills/gbf-huiji-wiki-story/` | 已实测本地写稿、预览和校验 |
| [Claude Code](https://code.claude.com/docs/en/skills) | `.claude/skills/gbf-huiji-wiki-story/` | 已核对官方格式，未在客户端跑完整流程 |
| [Google Antigravity（反重力）](https://antigravity.google/docs/skills/) | `.agents/skills/gbf-huiji-wiki-story/` | 已核对官方格式，未在客户端跑完整流程 |
| [DeepSeek Harness](https://github.com/deepseek-ai/deepseek-harness/blob/master/docs/subsystems/skills.md) | `.agents/skills/gbf-huiji-wiki-story/` 或 `.dsh/skills/gbf-huiji-wiki-story/` | 已核对官方格式，未在客户端跑完整流程 |

三种安装目录均已在本地运行剧情检索、HTML 生成及校验脚本。客户端能否自动发现技能、读写项目或调用终端，还取决于版本和权限设置。

**先选路径**　在写作项目根目录打开 PowerShell，按所用工具只运行下面的一个代码块。后文都用 `$skill` 指代这次安装的文件夹。换终端后需要再设置一次。

```powershell
# Codex、Antigravity、DeepSeek Harness 共用
$skill = ".agents/skills/gbf-huiji-wiki-story"
```

```powershell
# Claude Code
$skill = ".claude/skills/gbf-huiji-wiki-story"
```

```powershell
# 仅为 DeepSeek Harness 安装时也可以选这一行
$skill = ".dsh/skills/gbf-huiji-wiki-story"
```

**用 Git 安装**　选好路径后，运行一次下面的命令。若目录里已有一份安装，请先看本节末尾的更新方法。

```powershell
git clone https://github.com/roya233/gbf-huiji-wiki-story.git "$skill"
```

**用 ZIP 安装**　也可以将解压后含有 `SKILL.md` 的文件夹改名为 `gbf-huiji-wiki-story`，放到表中对应位置。保留 `references`、`scripts`、`templates` 和 `examples` 等子目录。检查文件层级时，下面两行都应显示 `True`。

```powershell
Test-Path "$skill/SKILL.md"
Test-Path "$skill/scripts/render_preview.py"
```

### 在工具中使用

安装后重新打开写作项目，或新建会话。不同工具的快捷调用写法如下。

- **Codex**　在输入框选择 `$gbf-huiji-wiki-story`，随后描述任务。
- **Claude Code**　输入 `/gbf-huiji-wiki-story`，随后描述任务。若只装在 `.agents/skills/`，请按表中 Claude Code 的路径另装一份。
- **Google Antigravity**　可在 Customizations 中查看技能，输入 `/gbf-huiji-wiki-story` 调用。
- **DeepSeek Harness**　从项目根目录启动，在提示词中直接写出技能名即可尝试调用。若项目有 Git 仓库，技能应位于项目的 Git 根目录下。建议在 `.agents` 与 `.dsh` 中任选一处安装，同名时项目的 `.dsh/skills/` 优先。

也可以给能读写项目文件、运行命令的智能体发送第 5 节的自然语言提示词。若工具没有自动找到技能，在消息中附上表中对应目录下的 `SKILL.md` 路径。仅使用聊天模型而无法访问本地文件时，可自行运行第 6 节的脚本。

**更新**　Git 用户先运行 `git -C "$skill" status --short` 检查自己的修改。确认工作区干净后，可运行 `git -C "$skill" pull --ff-only`。ZIP 用户请先备份自己的修改和稿件。建议将成稿放在写作目录的 `outputs/`，与技能文件分开。

## 3. 准备汉化库

打开 [BLHXFY-Group/BLHXFY](https://github.com/BLHXFY-Group/BLHXFY)，点击 **Code → Download ZIP**，解压并找到 `data/scenario`。如果解压目录名是 `BLHXFY-master`，后面的路径也要带上 `-master`。无需把剧情库放进 skill 目录。

使用 Git 也可在写作目录下运行以下命令，已有本地库则跳过下载。

```powershell
git clone --depth 1 https://github.com/BLHXFY-Group/BLHXFY.git BLHXFY
```

下文从**写作目录**运行，沿用第 2 步选定的 `$skill`，另设置剧情库和示例目录。如果剧情库放在其他位置，改第一行即可。

```powershell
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

也可以扩大到整个剧情库，搜索普通角色的不同译名。以安苏莉娅为例，汉化库中火属性目录用「安苏利雅」，浴衣目录用「安苏莉娅」。

```powershell
python -X utf8 "$skill/scripts/scene_index.py" 安苏莉亚 安苏利雅 安苏莉娅 アンスリア Anthuria --root "$scenes" --mentions --skip-seasonal
```

检索命中包括他人提及。根据正文确认谁在场、谁说了什么，检查各个选项怎样合流。角色短暂出场时，补读前因及后续，只保留理解这段经历所需的背景。自由任务默认不收录，主线、活动、羁绊及其他角色共演要分别判断。

## 5. 通用提示词

### 普通角色

> 请读取 gbf-huiji-wiki-story 目录中的 SKILL.md，按其中的规则工作。我的剧情目录是 BLHXFY/data/scenario。请整理安苏莉娅的船员手册经历，先找旧稿，先查各版本开头和结尾的人物状态，再按剧情依据安排时间轴，对跨篇前情添加必要的导读。核对初遇、王都祭典和浴衣篇的情节顺序，分清温泉街上回忆的牵手与当下的牵手。查清录制分 P、译者和章名，未确认的项目放到核对说明。输出 UTF-8 Wiki TXT、带复制按钮的 HTML 及核对说明，使用 --non-evoker 和 --review 验收。仅保存在本地。

### 十贤者

> 请读取 gbf-huiji-wiki-story 目录中的 SKILL.md，按其中的规则校对十贤者哈泽丽拉的经历。保留个人线 Episode 合题和转世外传的独立分集，核对 Moon 的台词、画笔的来历和录制起点。对照外传 CSV 和译稿，分别列出原题、显示题及依据。保留旧稿，输出新版本和修改说明，用 --layout 及 --review 复验。

## 6. 生成并验收自己的预览

先核对[人物清单和衍生游戏规则](../references/names-and-games.md)。按原文列出姓名和别称，不能仅从已经上色的文字生成名单。安苏莉娅的旧文件路径保留“安苏莉亚”，请按示例传 `--name 安苏莉娅`。脚本不联网拉取返礼名单。


个人线时间轴只列手游个人线。按[剧情先后与跨篇导读](../references/huiji-layout.md#剧情先后与跨篇导读)选择「按剧情发展顺序」或「按版本与解锁顺序」。用 `--timeline` 对读各栏衔接，先后关系回到原剧本确认。主角团的「主线参与剧情」紧接个人线，由检查器自动识别。另查场刊、纪念册和官网短篇，按[官方番外小说](../references/huiji-layout.md#官方番外小说)的规则选用主角或次主角头像。手游剧情之后依次放「官方番外小说」「碧蓝幻想VSR」「碧蓝幻想Relink」，只列实际收录的部分。检查器自动识别这三节。用户另行指定的手游附加章节放在番外之前，按顺序逐个传入 `--extra-section "标题"`。

沿用第 2、3 步的变量。以下输出写入 `outputs`，不改示例源码。第二次运行时如需覆盖自己生成的 HTML，在生成命令末尾加 `--force`。

```powershell
python -X utf8 "$skill/scripts/render_preview.py" "$examples/安苏莉亚_示例.txt" --name 安苏莉娅 --cast "$examples/安苏莉娅_人物.json" --notes "$examples/安苏莉亚_示例.json" -o "outputs/安苏莉娅.html"
python -X utf8 "$skill/scripts/check_wiki.py" "$examples/安苏莉亚_示例.txt" --cast "$examples/安苏莉娅_人物.json" --non-evoker --timeline --breaks --preview "outputs/安苏莉娅.html" --review

python -X utf8 "$skill/scripts/render_preview.py" "$examples/哈泽丽拉_示例.txt" --name 哈泽丽拉 --cast "$examples/哈泽丽拉_人物.json" --notes "$examples/哈泽丽拉_示例.json" -o "outputs/哈泽丽拉.html"
python -X utf8 "$skill/scripts/check_wiki.py" "$examples/哈泽丽拉_示例.txt" --cast "$examples/哈泽丽拉_人物.json" --layout --breaks --preview "outputs/哈泽丽拉.html" --review
```

两份示例均按剧情分组展示录制配图。补图时保留原有分 P 与署名。先用 `--links` 列出站内入口，再逐个核对真实落点。若安装了配套上传工具，按[资料链接核对](../references/huiji-layout.md#资料链接核对)区分本地检查、发布前检查和站内回读。

将示例路径换成自己的 TXT 即可。生成器支持本站约定的多行 `HuijiCollapsed`、三级标题、色号、图组及以「文字简版」开头的 `tabber`。其他 MediaWiki 模板可能仅显示文字。源码以 UTF-8 读取，换行统一为 LF。修改正文后请从 TXT 重新生成，直接编辑 HTML 会使显示与复制内容失去同步。

| 可选参数 | 用法 |
| --- | --- |
| `--name 安苏莉娅` | 设定页面人物名。默认使用文件名第一个下划线前的文字。 |
| `--notes notes.json` | 添加只在核对区显示的文字，例如 `{"1":"对照第一话录制 P1"}`。键为折叠 ID。编号调整后要同步修改 JSON。 |
| `--images images` | 从指定文件夹读取与源码同名的 JPG、PNG 或 WebP。文件名首字母按灰机规则大写。图片会写进 HTML，分享前请确认可分享范围。 |
| `-o preview.html` | 指定输出位置。默认输出在 TXT 旁边。 |

不提供配图时可点「加载灰机配图」。加载失败仍有文字入口，单击会打开源码中的图链目标。模板里的核对说明只供阅读，不自动生成 CSV 行号或比对译文。已有逐行引证、特殊插图或自定义面板的旧预览请另存，避免覆盖。脚本提示同色或未署名时，对照原文确认说话人，脚本不会根据颜色猜测身份。

## 示例来源

- **安苏莉娅**　节选自普通角色稿 v10，依据 BLHXFY 的火属性与浴衣剧情改写。初遇可对照 0冰熊兽0 的[加入篇录制（机翻）](https://www.bilibili.com/video/BV1ft411B716/?p=1)，祭典见[《情为孰舞》英文剧本](https://gbf.wiki/Scenario:Anthuria_-_I_Dance_Only_for_You)。浴衣篇由エミル翻译、0冰熊兽0 录制，分为 [P1《舞主的辛苦》](https://www.bilibili.com/video/BV1Di4y1M7dn/?p=1)和 [P2《舞主的真心》](https://www.bilibili.com/video/BV1Di4y1M7dn/?p=2)。
- **哈泽丽拉**　节选自十贤者稿 v11，按示例篇幅改写。初始两话可查[灰机译稿](https://gbf.huijiwiki.com/wiki/Fate/哈泽丽拉)及 [chenbcbt 的原帖](https://bbs.nga.cn/read.php?tid=17009495)，录制投稿人为小羽哒哒。转世外传前两话的 BLHXFY 文件署名为朔夜Rei，所列 B 站录制账号已注销。
- 示例仅展示版式与工具用法，未收录的章节和分支仍需查原剧本。截图中角色图来自灰机 Wiki 相应文件，文件名与图链可在两份示例源码中查看。
