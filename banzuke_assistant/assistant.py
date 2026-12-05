"""问答助手:听懂弹幕问题,查推演结果,交给模型服务组织解说词。"""
from __future__ import annotations

from .data import CURRENT_BANZUKE
from .engine import Simulation, simulate
from .fake_llm import FakeLLMService

# 意图关键词(按优先级从上到下匹配)
KEYWORD_INTENTS = [
    ("yokozuna", ["横纲"]),
    ("ozeki", ["大关", "角番"]),
    ("sanyaku", ["三役", "关胁", "小结"]),
    ("juryo", ["十两", "幕内", "升降"]),
]


class BanzukeAssistant:
    def __init__(self, llm=None):
        self.sim: Simulation = simulate(CURRENT_BANZUKE)
        self.llm = llm or FakeLLMService()

    def answer(self, question: str) -> str:
        """观众弹幕进,解说词出。"""
        brief = self._build_brief(question)
        return self.llm.generate(brief)

    # ---- 内部:理解问题、整理事实 ----

    def _build_brief(self, question: str) -> dict:
        mentioned = [name for name in self.sim.movements if name in question]
        brief = {
            "question": question,
            "global_notes": self.sim.global_notes,
            "up": self.sim.up_from_juryo,
            "down": self.sim.down_to_juryo,
            "sanyaku": self._sanyaku_facts(),
        }
        if mentioned:
            brief["intent"] = "rikishi"
            brief["focus"] = [self._fact(name) for name in mentioned]
            return brief
        for intent, keywords in KEYWORD_INTENTS:
            if any(k in question for k in keywords):
                brief["intent"] = intent
                break
        else:
            brief["intent"] = "summary"

        if brief["intent"] == "yokozuna":
            brief["focus"] = [self._fact(n) for n, mv in self.sim.movements.items()
                              if mv.rikishi.rank == "Y"]
        elif brief["intent"] == "ozeki":
            brief["focus"] = [self._fact(n) for n, mv in self.sim.movements.items()
                              if mv.rikishi.rank == "O"]
        elif brief["intent"] == "juryo":
            brief["unlucky"] = [
                self._fact(n) for n, mv in self.sim.movements.items()
                if mv.rikishi.rank == "J" and mv.old_label == mv.new_label
                and mv.rikishi.wins - mv.rikishi.losses >= 4
            ]
        return brief

    def _fact(self, name: str) -> dict:
        mv = self.sim.movements[name]
        return {
            "name": name,
            "old": mv.old_label,
            "new": mv.new_label,
            "record": mv.rikishi.record,
            "note": mv.note,
        }

    def _sanyaku_facts(self) -> list[dict]:
        return [self._fact(n) for n, mv in self.sim.movements.items()
                if mv.new_label and any(mv.new_label.startswith(side + rank)
                                        for side in ("东", "西")
                                        for rank in ("关胁", "小结"))]

    def new_banzuke_table(self) -> str:
        """新番付表(直接打印用,不经过模型)。"""
        lines = [f"{'等级':<6}{'东':<10}{'西':<10}", "-" * 26]
        for label, east, west in self.sim.rows:
            lines.append(f"{label:<6}{east:<10}{west:<10}")
        return "\n".join(lines)
