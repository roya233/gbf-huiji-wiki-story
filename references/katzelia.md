# 卡兹里拉篇的核对实例

对应 GBTV 的 `outputs/卡兹里拉_经历/` 中 v3、v4 源码及“阅读与核对”预览。此处的色号、分 P 和模板 ID 只适用于这篇稿。

## 大章节看头像分组

v4 的文字简版与录制版各有 9 组，各用 8 行 `------`。个人线 4 组，贤者共通线 3 组，哈泽丽拉本体与泳装版各 1 组。转世外传四话共用一组头像，四栏连排。共通线的三张活动图之间各加一条线。哈泽丽拉本体三栏连排，再加一条线，直接接泳装版头像和两栏。与 v3 对照时，21 栏内容、分集与图链都应相同。

在 GBTV 根目录单独检查两页的图组分隔可用以下命令。

从写作项目根目录运行，先按[安装与调用](../docs/getting-started.md#安装与调用)设置 `$skill`，按[准备汉化库](../docs/getting-started.md#3-准备汉化库)设置 `$scenes`。

```powershell
& 'python' -X utf8 -B "$skill/scripts/check_wiki.py" 'outputs/卡兹里拉_经历/卡兹里拉_经历_灰机Wiki源码_v4.txt' --separators
```

## 先对题名和视角

- **羁绊篇**用 `羁绊剧情：皇国前行之路`，用户指定沿用哈泽丽拉篇的中文译名。日文「皇国の歩む道」及英文 [Conducting an Empire](https://gbf.wiki/Scenario:Haaselia_and_Katzelia_-_Conducting_an_Empire) 留在核对区。沿用译名不代表已查到官方中文题。与[录制](https://www.bilibili.com/video/BV1Gi4y1z7ex/)核对时，区分视频标题与稿内显示题。
- **塔楼重逢**对读兄妹两篇。哈泽丽拉 `scene_ult_chr493_ep2_q2_s10.csv` 的 213～216 概述兄长的烦恼。皇位顺序和试毒之争回到卡兹里拉[《判决》第二幕](https://gbf.wiki/Scenario:Katzelia_-_Verdict#Verdict:_Scene_2)核对。223～225 及 `s10a` 的 5～8 补足告别与几天后的信件，别把后来的结果提前写进这次谈话。
- **姓名与牌名**分别检索 `卡兹里拉 / カッツェリーラ / Katzelia`，以及 `Judgement / Judgment`。本篇星晶兽作人物用 [Judgement](https://gbf.huijiwiki.com/wiki/Judgement)。牌名、篇名《与『审判』的邂逅》、链接目标各按原义。鲁维拉保留专色，World 与胎动中的世界按十贤者共用约定用 `#7B7F3A`。

## 补缺时记录实际读到的版本

1. 初始七话参照[灰机收录的 chenbcbt 译稿](https://gbf.huijiwiki.com/wiki/Fate/卡兹里拉)。[NGA 原帖](https://bbs.nga.cn/read.php?tid=16920707)可能需要登录，核对说明分清转载与原帖。
2. 哈泽丽拉 EP10 本地 CSV 有日文但缺译。对照 AI-Translation 的[塔楼对话](https://github.com/BLHXFY-Group/AI-Translation/blob/3144a9960d68465502f9fcadf49aa2d470e91db2/story/角色剧情/SSR/哈泽丽拉/scene_ult_chr493_ep2_q2_s10.csv)和[信件](https://github.com/BLHXFY-Group/AI-Translation/blob/3144a9960d68465502f9fcadf49aa2d470e91db2/story/角色剧情/SSR/哈泽丽拉/scene_ult_chr493_ep2_q2_s10a.csv)。两个文件的译者栏均为 Claude 3 Opus。按场景对齐原文，记录所用提交和机译身份。
3. [转世外传录制](https://www.bilibili.com/video/BV1i7411A77J/?p=16)的 P16～19 依次为《代演者》《青年的纠结》《重要的东西是……》《各自的舞台》。P20 是第四话选项差分，保留文字入口。该录制 P12 标为“跨越试炼之前”，核对「試練を超えた先に」与 [Beyond the Trial](https://gbf.wiki/Scenario:Katzelia_-_Beyond_the_Trial) 后，稿内用《跨越试炼之后》，另注录制题名差异。

## 共演分章与标题配色

“其他参与剧情”中，按下表第一列核对所属角色与版本。新稿只展示对应头像，省去旧版头像上的姓名行。下表每个章名单独折叠。v2 拆栏时保留原组的 ID 17、18 给各自首章，后加的 ID 按剧情插入。

| 角色与版本（仅供核对） | 栏题（按显示顺序） | ID |
|---|---|---|
| 哈泽丽拉 | 遥远之日的日常、欺瞒与真实、血染社交界 | 17、19、20 |
| 哈泽丽拉（泳装） | 假情侣诞生、这种感情是假的吗？ | 18、21 |

终解只参考示意截图的明暗顺序。按卡兹里拉的 `Profile_3040166000_03.png` 和 `Profile_3040166000_81.png` 取铜管、王座金边、肩章和礼服暗部，间章至 EP10 的纯色底依次为 `#9A6A32` → `#815126` → `#684123` → `#462D1F`。v2 的紫色也能通过明暗检查，只有对照立绘才能发现取色偏差。v3 与 v2 的 Wiki 差异应仅有 ID 8～11 的 `title-style`。

在 GBTV 根目录复核五组。ID 12 为独立的红色 Bad End，13 是单栏羁绊篇，14～16 各用对应共通事件的固定色。

```powershell
$d = 'outputs/卡兹里拉_经历'
& 'python' -X utf8 -B "$skill/scripts/check_wiki.py" "$d/卡兹里拉_经历_灰机Wiki源码_v5.txt" --before "$d/卡兹里拉_经历_灰机Wiki源码_v4.txt" --preview "$d/卡兹里拉_经历_阅读与核对_v5.html" --csv-root "$scenes" --review --progression 1,2,3 --progression 4,5,6,7 --progression 8,9,10,11 --progression 17,19,20 --progression 18,21
```
