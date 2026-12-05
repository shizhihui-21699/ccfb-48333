"""番付推演引擎:按本场战绩机械地排下一场番付。

拍板规则(争议位次一律照此机械执行,不做人情调整):
1. 每位力士算"积分" = 原番位序号 - (胜场 - 负场),数值小者排前。
   番位序号按本场番付从东横纲起连续编号(东1、西1、东2、西2……)。
2. 同分比原番位,原番位高者居前——同等成绩东西谁在前,也由此定。
3. 横纲永不降位,负越也原地不动。
4. 大关负越即列角番;角番再负越(连续两场负越)降出大关,
   按积分落入新番付;降下后下一场10胜即可复归。
5. 关胁、小结保底各两席;积分不劣于原西小结线的力士多于四席时,
   三役名额临时扩充(本场关胁扩到四席、小结三席)。
6. 幕内总人数恒定:积分跌过幕内末位线者强制降十两,
   十两按积分依次递补,一换一。
"""
from __future__ import annotations

from dataclasses import dataclass, field
from itertools import groupby

RANK_ORDER = {"Y": 0, "O": 1, "S": 2, "K": 3, "M": 4, "J": 5}
RANK_NAME = {"Y": "横纲", "O": "大关", "S": "关胁", "K": "小结",
             "M": "前头", "J": "十两"}
SIDE_ORDER = {"东": 0, "西": 1}


@dataclass
class Rikishi:
    name: str
    rank: str        # Y/O/S/K/M/J
    number: int      # 等级内序号(每侧各自从1起)
    side: str        # "东" / "西"
    wins: int
    losses: int
    kadoban: bool = False  # 大关专用:上场已负越,本场再负即降

    @property
    def record(self) -> str:
        return f"{self.wins}胜{self.losses}负"

    @property
    def kachikoshi(self) -> bool:
        return self.wins > self.losses

    @property
    def makekoshi(self) -> bool:
        return self.wins < self.losses


def rank_label(rank: str, number: int, side: str) -> str:
    if rank in ("M", "J"):
        return f"{side}{RANK_NAME[rank]}{number}"
    suffix = str(number) if number > 1 else ""
    return f"{side}{RANK_NAME[rank]}{suffix}"


@dataclass
class Movement:
    rikishi: Rikishi
    old_label: str
    new_label: str
    score: int
    notes: list[str] = field(default_factory=list)

    @property
    def note(self) -> str:
        return "；".join(self.notes)


@dataclass
class Simulation:
    movements: dict[str, Movement]
    rows: list[tuple[str, str, str]]   # (等级, 东, 西) 新番付表
    global_notes: list[str]
    up_from_juryo: list[str]
    down_to_juryo: list[str]


def simulate(rikishi_list: list[Rikishi]) -> Simulation:
    ordered = sorted(rikishi_list,
                     key=lambda r: (RANK_ORDER[r.rank], r.number, SIDE_ORDER[r.side]))
    slot = {r.name: i + 1 for i, r in enumerate(ordered)}
    score = {r.name: slot[r.name] - (r.wins - r.losses) for r in ordered}

    makuuchi = [r for r in ordered if r.rank != "J"]
    juryo = [r for r in ordered if r.rank == "J"]
    m_size = len(makuuchi)
    sekiwake_line = max(slot[r.name] for r in makuuchi if r.rank == "S")
    komusubi_line = max(slot[r.name] for r in makuuchi if r.rank == "K")

    # ---- 横纲与大关:先按铁律处理 ----
    yokozuna, ozeki, pool = [], [], []
    new_kadoban, demoted_ozeki = [], []
    for r in makuuchi:
        if r.rank == "Y":
            yokozuna.append(r)                      # 规则3:横纲不降位
        elif r.rank == "O":
            if r.kachikoshi:
                ozeki.append(r)
            elif r.kadoban:
                demoted_ozeki.append(r)             # 规则4:连续两场负越
                pool.append(r)
            else:
                ozeki.append(r)
                new_kadoban.append(r)               # 初负越,下一场角番
        else:
            pool.append(r)

    by_score = lambda r: (score[r.name], slot[r.name])   # 规则1+2
    pool.sort(key=by_score)

    # ---- 三役:保底各两席,达线者多就临时扩充(规则5) ----
    n_sanyaku = max(4, sum(score[r.name] <= komusubi_line for r in pool))
    n_sekiwake = sum(score[r.name] <= sekiwake_line for r in pool[:n_sanyaku])
    n_sekiwake = max(2, min(n_sekiwake, n_sanyaku - 2))
    sekiwake = pool[:n_sekiwake]
    komusubi = pool[n_sekiwake:n_sanyaku]
    rest = pool[n_sanyaku:]

    # ---- 幕内末位线:跌线者降十两,十两递补,一换一(规则6) ----
    down = [r for r in rest if score[r.name] > m_size]
    stay = [r for r in rest if score[r.name] <= m_size]
    n_maegashira = m_size - len(yokozuna) - len(ozeki) - n_sanyaku
    juryo_sorted = sorted(juryo, key=by_score)
    up = juryo_sorted[: n_maegashira - len(stay)]
    # 惜败线:积分贴着最后一位升幕者、且胜差够大的才算"可惜"
    cut = score[up[-1].name] + 5 if up else 0
    unlucky_juryo = [r for r in juryo_sorted[n_maegashira - len(stay):]
                     if r.wins - r.losses >= 4 and score[r.name] <= cut]
    maegashira = sorted(stay + up, key=by_score)

    # ---- 新番付序列 ----
    new_sequence: list[tuple[str, int, str, Rikishi]] = []

    def emit(group, rank):
        for i, r in enumerate(group):
            new_sequence.append((rank, i // 2 + 1, "东" if i % 2 == 0 else "西", r))

    emit(yokozuna, "Y")
    emit(ozeki, "O")
    emit(sekiwake, "S")
    emit(komusubi, "K")
    emit(maegashira, "M")
    new_slot = {r.name: i + 1 for i, (_, _, _, r) in enumerate(new_sequence)}

    # ---- 同分处理记录(规则2) ----
    tie_info: dict[str, str] = {}
    groups: dict[int, list[Rikishi]] = {}
    for r in sekiwake + komusubi + maegashira:
        groups.setdefault(score[r.name], []).append(r)
    for sc, members in groups.items():
        if len(members) > 1:
            for i, m in enumerate(members):
                others = "、".join(x.name for x in members if x is not m)
                where = "居前" if i == 0 else ("居末" if i == len(members) - 1 else "居中")
                tie_info[m.name] = f"与{others}同分(积分{sc}),凭原番位{where}"

    # ---- 逐个力士生成说明 ----
    movements: dict[str, Movement] = {}

    def add(r, rank, number, side, notes):
        movements[r.name] = Movement(
            rikishi=r,
            old_label=rank_label(r.rank, r.number, r.side),
            new_label=rank_label(rank, number, side),
            score=score[r.name],
            notes=notes,
        )

    for rank, number, side, r in new_sequence:
        notes: list[str] = []
        if r.rank == "Y":
            notes.append(f"{r.record}也不动,横纲没有降位一说")
        elif r.rank == "O" and r in demoted_ozeki:
            notes.append("连续两场负越,铁律降出大关")
            notes.append("下一场拿到10胜即可复归大关")
        elif r.rank == "O" and r in new_kadoban:
            notes.append(f"{r.record}初负越,大关不动,下一场列角番")
        elif r.rank == "O":
            notes.append("胜越,大关安稳" + (",角番脱出" if r.kadoban else ""))
        if rank in ("S", "K") and r.rank not in ("Y", "O", "S", "K"):
            notes.append(f"凭{r.record}杀入三役")
        if r.rank in ("S", "K") and rank == "M":
            notes.append("负越跌出三役")
        if r.rank == "J" and rank == "M":
            notes.append(f"十两{r.record},递补升幕内")
        if rank == "M" and r.wins - r.losses >= 5 \
                and slot[r.name] - new_slot[r.name] < 2 * (r.wins - r.losses):
            notes.append(f"胜差+{r.wins - r.losses},但前面没空位,只能小升")
        if rank == "M" and r.makekoshi and score[r.name] == m_size:
            notes.append("负越却压线留在幕内,险!")
        if r.name in tie_info:
            notes.append(tie_info[r.name])
        add(r, rank, number, side, notes)

    for r in down:  # 降十两
        mv = Movement(rikishi=r,
                      old_label=rank_label(r.rank, r.number, r.side),
                      new_label="十两",
                      score=score[r.name],
                      notes=[f"积分{score[r.name]}跌过幕内末位线({m_size}),降十两"])
        movements[r.name] = mv
    for r in unlucky_juryo:  # 十两原地踏步的好成绩者
        mv = Movement(rikishi=r,
                      old_label=rank_label(r.rank, r.number, r.side),
                      new_label=rank_label(r.rank, r.number, r.side),
                      score=score[r.name],
                      notes=[f"{r.record}也没挤上去——递补名额只有"
                             f"{len(up)}个,一换一,没办法"])
        movements[r.name] = mv

    # ---- 新番付表 ----
    rows = []
    for (rank, number), grp in groupby(new_sequence, key=lambda t: (t[0], t[1])):
        g = list(grp)
        east = next((r.name for _, _, s, r in g if s == "东"), "—")
        west = next((r.name for _, _, s, r in g if s == "西"), "—")
        label = RANK_NAME[rank] + (str(number) if number > 1 or rank in ("M", "J") else "")
        rows.append((label, east, west))

    global_notes = []
    if len(sekiwake) > 2 or len(komusubi) > 2:
        global_notes.append(
            f"三役临时扩充:关胁{len(sekiwake)}席、小结{len(komusubi)}席")
    for r in demoted_ozeki:
        global_notes.append(f"{r.name}连续两场负越,降出大关")
    for r in new_kadoban:
        global_notes.append(f"{r.name}初负越,下一场角番")
    global_notes.append(
        f"幕内↔十两:{len(down)}降{len(up)}升,一换一")

    return Simulation(
        movements=movements,
        rows=rows,
        global_notes=global_notes,
        up_from_juryo=[r.name for r in up],
        down_to_juryo=[r.name for r in down],
    )
