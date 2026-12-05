"""假模型服务:演播室不通外网,真模型到位前先用写死回复顶着。

接口与将来的真服务保持一致:generate(brief: dict) -> str。
brief 由助手整理好(意图 + 推演事实),假服务按意图套写死的模板。
将来换真模型时,只需把这个类换成离线推理客户端,助手不用改。
"""
from __future__ import annotations


class FakeLLMService:
    """写死回复的"模型"。所有口吻模板都写死在这里。"""

    def generate(self, brief: dict) -> str:
        intent = brief.get("intent", "summary")
        handler = getattr(self, f"_say_{intent}", self._say_summary)
        return handler(brief)

    @staticmethod
    def _line(m: dict) -> str:
        note = m["note"].rstrip("。")
        end = "" if note.endswith(("!", "?", "!", "?")) else "。"
        return f"{m['name']}:{m['old']}·{m['record']},推演下来是{m['new']}。{note}{end}"

    # ---- 各意图的写死模板 ----

    def _say_summary(self, brief: dict) -> str:
        lines = ["哎——千秋乐一散场,弹幕全在问下一场番付!别急,"
                 "推演结果就在我手里,咱们一条条说。"]
        lines.append("先说大局:" + ";".join(brief["global_notes"]) + "。")
        sanyaku = "、".join(
            f"{m['new']}{m['name']}({m['record']})" for m in brief["sanyaku"])
        lines.append(f"三役新班底:{sanyaku}。")
        lines.append(
            f"幕内和十两换人:{'、'.join(brief['up'])}升上来,"
            f"{'、'.join(brief['down'])}降下去——一换一,一个不多一个不少。")
        lines.append("具体东西顺序等番付发表,咱们下一场见分晓!")
        return "\n".join(lines)

    def _say_rikishi(self, brief: dict) -> str:
        lines = ["问到点子上了!"]
        for m in brief["focus"]:
            lines.append(self._line(m))
        lines.append("这就是按规矩机械排出来的,没掺人情。")
        return "\n".join(lines)

    def _say_yokozuna(self, brief: dict) -> str:
        lines = ["横纲这一行最没悬念——"]
        for m in brief["focus"]:
            lines.append(self._line(m))
        lines.append("横纲没有降位,只有引退,这是老祖宗的规矩。")
        return "\n".join(lines)

    def _say_ozeki(self, brief: dict) -> str:
        lines = ["大关的事儿最有看头!"]
        for m in brief["focus"]:
            lines.append(self._line(m))
        lines.append("规矩是死的:负越即角番,连续两场负越必须让位,"
                     "谁也讲不了情面。")
        return "\n".join(lines)

    def _say_sanyaku(self, brief: dict) -> str:
        lines = ["三役这块儿,下一场热闹了!"]
        for m in brief["sanyaku"]:
            lines.append(self._line(m))
        for g in brief["global_notes"]:
            if "扩充" in g:
                lines.append(f"注意:{g}——名额是临时扩的,成绩说话。")
        return "\n".join(lines)

    def _say_juryo(self, brief: dict) -> str:
        lines = ["幕内和十两之间,铁律一换一!"]
        lines.append(f"升幕内:{'、'.join(brief['up'])}。")
        lines.append(f"降十两:{'、'.join(brief['down'])}。")
        for m in brief.get("unlucky", []):
            lines.append(f"最可惜的是{m['name']}:{m['note']}。")
        lines.append("名额就这么多,成绩再好,前面没坑也上不去。")
        return "\n".join(lines)
