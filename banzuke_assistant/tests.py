"""推演引擎的断言测试:python3 -m banzuke_assistant.tests"""
from .assistant import BanzukeAssistant
from .data import CURRENT_BANZUKE
from .engine import simulate


def main():
    sim = simulate(CURRENT_BANZUKE)
    mv = sim.movements

    # 规则3:横纲负越不降位
    assert mv["北岚"].new_label == "东横纲"
    # 规则4:初负越留任列角番;连续两场负越降出大关
    assert mv["苍海"].new_label == "东大关" and "角番" in mv["苍海"].note
    assert mv["钢丸"].new_label == "东小结"
    # 规则5:三役临时扩充(关胁4席、小结3席)
    sanyaku = [m.new_label for m in mv.values()
               if "关胁" in m.new_label or "小结" in m.new_label]
    assert len(sanyaku) == 7, sanyaku
    # 规则2:同分凭原番位——雷岳(原小结)压天山(原前头3)
    assert mv["雷岳"].new_label == "东关胁2"
    assert mv["天山"].new_label == "西关胁2"
    # 大胜小升:青空11胜只到前头10
    assert mv["青空"].new_label == "东前头10"
    # 规则6:一换一,压线留幕 vs 多一胜反降
    assert sim.up_from_juryo == ["东云", "南岳", "西風"]
    assert sim.down_to_juryo == ["高岭", "石桥", "早川"]
    assert mv["若叶"].new_label == "西前头16"
    assert mv["高岭"].new_label == "十两"
    # 幕内总人数恒定
    total = sum(1 for m in mv.values() if m.new_label != "十两"
                and not m.new_label.startswith("东十两")
                and not m.new_label.startswith("西十两"))
    makuuchi_before = sum(1 for r in CURRENT_BANZUKE if r.rank != "J")
    assert total == makuuchi_before, (total, makuuchi_before)
    # 助手能答弹幕
    assistant = BanzukeAssistant()
    assert "东小结" in assistant.answer("钢丸还能保住大关吗?")
    assert "一换一" in assistant.answer("十两这边谁能升幕内?")

    print("全部断言通过。")


if __name__ == "__main__":
    main()
