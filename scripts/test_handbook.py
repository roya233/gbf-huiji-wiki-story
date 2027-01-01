"""Offline regression examples. Run with python -B scripts/test_handbook.py."""
import unittest

import check_wiki as ck
import check_terms as terms
import handbook_checks as hb
import render_preview as renderer


def name(word):
    return '<span style="color:#056937;"><big>' + "'''" + word + "'''</big></span>"


def fold(number, title, text):
    return "{{HuijiCollapsed\n|title="+title+"\n|ID="+str(number)+"\n|text="+text+"\n}}\n"


def game(count=1, kind="VSR", framed=True, titles=None):
    title, logo, cls = hb.GAME[kind]
    icon = f"<center>[[File:{logo}|link=https://gbf.huijiwiki.com/|140px|class=img-fit]]</center>"
    if framed:
        icon = f'<div class="{cls}" style="{hb.FRAME}">\n{icon}\n</div>'
    body = "".join(fold(i+1, t, "旁白") for i, t in enumerate(titles or ["章节"]*count))
    return f"<tabber>\n|-|文字简版=\n===<big>{title}：</big>===\n{icon}\n{body}|-|录制版=\n{icon}\n</tabber>"


class People(unittest.TestCase):
    def errors(self, text, plan=None):
        return hb.name_errors({"1": {"text": text}}, plan)

    def test_colored_dialogue_and_heading_are_not_names(self):
        speech = '<center><i><span style="color:#056937;">'+"'''“你好。”'''</span></i></center>"
        for who in ("莫妮卡", "莉夏", "伊欧"):
            with self.subTest(who=who):
                self.assertTrue(self.errors(who+"到了。"+speech))
                self.assertFalse(self.errors(name(who)+"到了。"+speech))
        self.assertTrue(self.errors("莫妮卡到了。<center>"+name("莉夏")+"</center>"))

    def test_missing_and_late(self):
        plan = {"people":["榭洛","莉夏"]}
        self.assertTrue(self.errors(name("榭洛")+"见到莉夏。",plan))
        self.assertTrue(self.errors("榭洛见到"+name("莉夏")+"。"+name("榭洛")+"走了。",plan))
        self.assertFalse(self.errors(name("榭洛")+"见到"+name("莉夏")+"。",plan))

    def test_aliases_across_folds(self):
        plan = {"people":[{"name":"榭洛科特","aliases":["榭洛"],"old":["谢洛"]}]}
        blocks = {"29":{"text":name("榭洛")+"来了。"},"1":{"text":"榭洛科特带来委托。"}}
        self.assertFalse(hb.name_errors(blocks,plan))
        blocks["1"]["text"] = name("榭洛科特")+"带来委托。"
        self.assertTrue(hb.name_errors(blocks,plan))
        self.assertTrue(self.errors(name("榭洛")+"也曾写作谢洛。",plan))

    def test_once_and_context(self):
        self.assertFalse(self.errors("替"+name("榭洛科特")+"办完事。",{"people":["榭洛科特"]}))
        plan={"people":[{"name":"榭洛","first":"直到【榭洛】捎来","id":"1","reason":"前文是店名"}]}
        self.assertFalse(self.errors("榭洛的海之家。直到"+name("榭洛")+"捎来信。",plan))
        self.assertTrue(self.errors(name("榭洛")+"的海之家。直到榭洛捎来信。",plan))

    def test_longest_match(self):
        plan={"people":["碧","碧卡拉","库碧拉"],"terms":["碧蓝幻想"]}
        text="碧蓝幻想。"+name("库碧拉")+name("碧卡拉")+name("碧")
        self.assertFalse(self.errors(text,plan))
        self.assertTrue(self.errors(text[:-len(name("碧"))],plan))


class VikalaColors(unittest.TestCase):
    def setUp(self):
        self.white = name("碧卡拉").replace("#056937", "#C23662")
        self.black = name("碧卡拉").replace("#056937", "#651D40")
        self.nickname = self.white.replace("碧卡拉", "碧奇")
        self.legend = (self.white.replace("碧卡拉", "白发的碧卡拉（碧奇）") + "和"
                       + self.black.replace("碧卡拉", "黑发的碧卡拉")
                       + "是同一个人。台词与姓名同色。每次切换发色后，首次出现的名字会放大加粗。")
        self.body = self.white + "摘下鼠耳。" + self.black + "又戴上鼠耳。" + self.nickname + "笑了。"

    def check(self, text, owner="碧卡拉", cast=None, intro=None):
        legend = self.legend if intro is None else intro
        wiki = "<tabber>\n|-|文字简版=\n" + legend + "\n" + fold(1, "切换", text) + "</tabber>"
        ck.check_handbook(wiki, ck.parse(wiki), cast=cast, owner=owner)

    def test_only_subject_can_restart(self):
        self.check(self.body)
        self.check(self.body, cast={"people":[{"name":"碧卡拉", "aliases":["碧奇"]}]})
        for owner in ("", "碧", "库碧拉", "碧卡拉的搭档"):
            with self.subTest(owner=owner), self.assertRaisesRegex(ValueError, "重复标色"):
                self.check(self.body, owner=owner)
        with self.assertRaisesRegex(ValueError, "重复标色"):
            self.check(self.body + name("露莉亚") * 2)

    def test_missing_legend_dedup_and_wrong_color(self):
        with self.assertRaisesRegex(ValueError, "图例"):
            self.check(self.body, intro="")
        with self.assertRaisesRegex(ValueError, "缺少"):
            self.check(self.white + "摘下鼠耳。碧卡拉又戴上鼠耳。")
        with self.assertRaisesRegex(ValueError, "颜色"):
            self.check(self.body + name("碧卡拉"))
        with self.assertRaisesRegex(ValueError, "颜色"):
            self.check(self.body.replace(self.nickname, self.black.replace("碧卡拉","碧奇")))
        with self.assertRaisesRegex(ValueError, "位置"):
            self.check("碧卡拉来了。" + self.body, cast={"people":[{"name":"碧卡拉","aliases":["碧奇"]}]})


class DisplayTerms(unittest.TestCase):
    def check_text(self, title, text):
        wiki = ("<tabber>\n|-|文字简版=\n" + fold("A",title,text)
                + "|-|录制版=\n格兰塞法\n</tabber>")
        return [(x[3],x[4]) for x in terms.candidates(wiki)]

    def test_display_only(self):
        self.assertEqual(self.check_text("梅德韦西亚烟火节",
                         "[[旧名/梅德韦西亚|梅德维基亚]]。<center>“格兰塞法号。”</center>"),
                         [("梅德韦西亚","梅德维基亚"), ("格兰塞法","格兰赛法")])
        self.assertFalse(self.check_text("亲子日常","欧姬丝和欧尔姬丝在微风港，阿波罗在船上。"))

    def test_scene_scope(self):
        self.assertEqual(self.check_text("2020万圣节前夕", "克里斯蒂娜、赫拉蒂娜和蒂娜。"),
                         [("蒂娜","缇娜")])
        self.assertFalse(self.check_text("其他活动","少佐去了夏日祭。"))
        self.assertEqual(self.check_text("狐言夏语","奥古斯特音乐节"),
                         [("奥古斯特音乐节","奥古斯提音乐节")])


class Games(unittest.TestCase):
    def test_fold_count_and_both_frames_are_independent(self):
        self.assertEqual(len(hb.game_errors(ck,game(6,framed=False))),3)
        self.assertEqual(len(hb.game_errors(ck,game(4))),1)
        self.assertFalse(hb.game_errors(ck,game()))
        self.assertFalse(hb.game_errors(ck,game(kind="Relink")))
        self.assertEqual(len(hb.game_errors(ck,game(kind="Relink",framed=False))),2)
        self.assertEqual(len(hb.game_errors(ck,game().replace("height:74px","height:80px",1))),1)

    def test_two_lines_need_evidence(self):
        self.assertFalse(hb.game_errors(ck,game(kind="Relink", titles=["《无尽黄昏》剧情","《无尽黄昏》命运篇章"])))
        self.assertTrue(hb.game_errors(ck,game(2)))
        self.assertFalse(hb.game_errors(ck,game(2),["VSR=1,2"]))
        self.assertTrue(hb.game_errors(ck,game(3),["VSR=1,2"]))
        self.assertTrue(hb.game_errors(ck,game(2),["VSR=2,1"]))

    def test_generated_html_and_damaged_frame(self):
        for kind in ("Relink","VSR"):
            body=game(kind=kind).split("|-|录制版=\n")[1].split("</tabber>")[0]
            rendered=renderer.lines(body,None)
            self.assertNotIn("&lt;div",rendered)
            self.assertEqual(ck.review_pictures("录制版",body,rendered,set()),1)
            with self.assertRaises(ValueError):
                ck.review_pictures("录制版",body,rendered.replace("height:74px","height:14px"),set())


if __name__ == "__main__":
    unittest.main()
