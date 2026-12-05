"""演示:跑一遍推演,再用几条弹幕问题考考助手。

用法:
    python3 -m banzuke_assistant.demo          # 演示模式
    python3 -m banzuke_assistant.demo --chat   # 互动模式,自己输弹幕
"""
import sys

from .assistant import BanzukeAssistant
from .data import BASHO_NAME

DEMO_QUESTIONS = [
    "下一场番付谁升谁降?给个痛快话!",
    "钢丸还能保住大关吗?",
    "横纲北岚才7胜8负,会不会降?",
    "天山和雷岳成绩都好,谁排前面?",
    "青空11胜4负怎么才升这么点?",
    "十两这边谁能升幕内?",
    "松风12胜3负有戏吗?",
    "若叶3胜12负还不降?高岭4胜11负凭什么降?",
]


def main():
    assistant = BanzukeAssistant()
    print(f"=== {BASHO_NAME} · 千秋乐赛后番付推演 ===\n")
    print("【推演新番付】")
    print(assistant.new_banzuke_table())
    print("\n【拍板要点】")
    for note in assistant.sim.global_notes:
        print(f"· {note}")

    if "--chat" in sys.argv:
        print("\n进入互动模式,输入弹幕提问,空行退出。")
        while True:
            try:
                q = input("\n弹幕> ").strip()
            except EOFError:
                break
            if not q:
                break
            print(f"解说> {assistant.answer(q)}")
        return

    print("\n【弹幕问答演示】")
    for q in DEMO_QUESTIONS:
        print(f"\n弹幕> {q}")
        print(f"解说> {assistant.answer(q)}")


if __name__ == "__main__":
    main()
