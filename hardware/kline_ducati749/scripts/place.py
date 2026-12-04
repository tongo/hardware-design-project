#!/opt/venv/bin/python
"""Posizionamento componenti, bordo scheda e classi delle piste per kline_ducati749.

Uso: /opt/venv/bin/python hardware/kline_ducati749/scripts/place.py
Rilanciabile: riposiziona tutto da zero. Con --clear-tracks cancella anche piste e via.
Regola: almeno 1 mm tra i pad SMD e i pad dei componenti a foro passante (si saldano a mano sul lato sopra).

Geometria concordata con l'utente (2026-12-04), vista dall'alto (lato SMD), origine in alto a sinistra (100, 100):
- scheda verticale 15 x 20.9 mm;
- J2 morsetto KF301-5.0 sulla faccia SOTTO, in alto, ingresso fili verso il bordo superiore, plastica a filo del bordo
  (sporge oltre il bordo della millefori);
- J1 header 1x5 sulla faccia SOTTO, colonna sul bordo sinistro in basso, plastica a filo dei bordi sinistro e inferiore;
- 0.5 mm tra la plastica di J2 e la plastica di J1;
- tutti gli SMD sul lato sopra (Economic PCBA monta un solo lato).
"""
import json
import sys
from pathlib import Path

import pcbnew

PRJ = Path(__file__).resolve().parents[1]
PCB = PRJ / "kline_ducati749.kicad_pcb"
PRO = PRJ / "kline_ducati749.kicad_pro"

X0, Y0 = 100.0, 100.0          # angolo in alto a sinistra
W = 15.0                       # larghezza
TB_FRONT, TB_BACK = 3.7, 4.0   # morsetto: distanza della plastica dalla linea dei pin (lato fili / lato viti)
TB_PIN_Y = Y0 + TB_FRONT       # lato fili a filo del bordo superiore
GAP = 0.5                      # plastica morsetto -> plastica header
HDR_HALF = 1.27                # header: mezza larghezza della plastica
J1_X = X0 + HDR_HALF
J1_Y1 = TB_PIN_Y + TB_BACK + GAP + HDR_HALF     # pin 1 di J1
H = (J1_Y1 + 4 * 2.54 + HDR_HALF) - Y0          # plastica di J1 a filo del bordo inferiore

# SMD sul lato sopra: (x, y, rotazione in gradi)
TOP = {
    "D1": (101.6, 104.0, 90),     # TVS verticale a sinistra del morsetto, catodo (pad 1) in alto verso K
    "D2": (108.3, 106.9, 180),    # anti-ritorno VBAT (anodo a sinistra) -> VPU (catodo a destra)
    "R1": (105.0, 112.0, 270), "R2": (107.35, 112.0, 270),   # pad 1 (VPU) in alto, pad 2 (K) in basso
    "R3": (109.7, 112.0, 270), "R4": (112.05, 112.0, 270),
    "U1": (108.6, 117.7, 0),      # orientamento scelto sotto (pin 1-4 verso J1)
    "C2": (103.6, 117.7, 90),     # disaccoppiamento VCC (pin 3)
    "C1": (113.7, 117.7, 90),     # disaccoppiamento VS (pin 7)
}


def mm(v):
    return pcbnew.FromMM(v)


def pt(x, y):
    return pcbnew.VECTOR2I(mm(x), mm(y))


def pad_pos(fp, num):
    p = next(p for p in fp.Pads() if p.GetNumber() == num).GetPosition()
    return pcbnew.ToMM(p.x), pcbnew.ToMM(p.y)


def set_netclasses():
    d = json.loads(PRO.read_text())
    ns = d.setdefault("net_settings", {})
    default = next(c for c in ns["classes"] if c["name"] == "Default")
    default["track_width"] = 0.25
    default["clearance"] = 0.2
    power = dict(default, name="Power", track_width=0.4, clearance=0.25, priority=0)
    ns["classes"] = [default, power]
    ns["netclass_patterns"] = [{"netclass": "Power", "pattern": p} for p in ("/VBAT", "/VPU", "/K", "/GND", "/+3V3")]
    PRO.write_text(json.dumps(d, indent=2))


def main():
    set_netclasses()
    board = pcbnew.LoadBoard(str(PCB))
    fps = {f.GetReference(): f for f in board.GetFootprints()}

    # Bordo scheda
    for d in [d for d in board.GetDrawings() if d.GetLayer() == pcbnew.Edge_Cuts]:
        board.Delete(d)
    rect = pcbnew.PCB_SHAPE(board, pcbnew.SHAPE_T_RECTANGLE)
    rect.SetStart(pt(X0, Y0))
    rect.SetEnd(pt(X0 + W, Y0 + H))
    rect.SetLayer(pcbnew.Edge_Cuts)
    rect.SetWidth(mm(0.1))
    board.Add(rect)

    def to_bottom(fp):
        if not fp.IsFlipped():
            fp.Flip(fp.GetPosition(), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)

    def to_top(fp):
        if fp.IsFlipped():
            fp.Flip(fp.GetPosition(), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)

    # J2 morsetto (sotto): ingresso fili (lato +y locale) verso il bordo superiore
    j2 = fps["J2"]
    to_bottom(j2)
    for ang in (0, 90, 180, 270):
        j2.SetOrientationDegrees(ang)
        j2.SetPosition(pt(X0 + W / 2, TB_PIN_Y))
        (x1, y1), (x2, y2) = pad_pos(j2, "1"), pad_pos(j2, "2")
        bb = j2.GetCourtyard(pcbnew.B_CrtYd).BBox() if hasattr(j2, "GetCourtyard") else None
        if abs(y1 - y2) < 0.01 and bb is not None and pcbnew.ToMM(bb.GetTop()) < Y0 + 0.5:
            break
    # J1 header (sotto): pin 1 in alto
    j1 = fps["J1"]
    to_bottom(j1)
    for ang in (0, 180):
        j1.SetOrientationDegrees(ang)
        j1.SetPosition(pt(J1_X, J1_Y1))
        if pad_pos(j1, "5")[1] > pad_pos(j1, "1")[1]:
            break

    for ref, (x, y, r) in TOP.items():
        f = fps[ref]
        to_top(f)
        f.SetOrientationDegrees(r)
        f.SetPosition(pt(x, y))

    # U1: pin 1-4 verso sinistra (J1)
    u1 = fps["U1"]
    for ang in (90, 270):
        u1.SetOrientationDegrees(ang)
        if pad_pos(u1, "1")[0] < u1.GetPosition().x / 1e6:
            break
    # D1: catodo (pad 1) dal lato del pin K del morsetto
    d1 = fps["D1"]
    for ang in (90, 270):
        d1.SetOrientationDegrees(ang)
        if pad_pos(d1, "1")[1] < pad_pos(d1, "2")[1]:
            break

    # Con --clear-tracks cancella piste e via (prima di rifare lo sbroglio)
    if "--clear-tracks" in sys.argv:
        for t in list(board.GetTracks()):
            board.Delete(t)

    pcbnew.SaveBoard(str(PCB), board)

    for ref in ("J1", "J2"):
        bb = fps[ref].GetCourtyard(pcbnew.B_CrtYd).BBox()
        print(f"  {ref} plastica (courtyard sotto): x {pcbnew.ToMM(bb.GetLeft()):.2f}..{pcbnew.ToMM(bb.GetRight()):.2f}  "
              f"y {pcbnew.ToMM(bb.GetTop()):.2f}..{pcbnew.ToMM(bb.GetBottom()):.2f}")

    print(f"Scheda {W:.2f} x {H:.2f} mm")
    for ref in sorted(fps):
        f = fps[ref]
        print(f"  {ref:3s} {'sotto' if f.IsFlipped() else 'sopra':5s} "
              f"({pcbnew.ToMM(f.GetPosition().x):.2f}, {pcbnew.ToMM(f.GetPosition().y):.2f}) "
              f"rot {f.GetOrientationDegrees():.0f}  " +
              " ".join(f"{p.GetNumber()}={p.GetNetname().lstrip('/')}@({pcbnew.ToMM(p.GetPosition().x):.1f},{pcbnew.ToMM(p.GetPosition().y):.1f})"
                       for p in sorted(f.Pads(), key=lambda p: p.GetNumber())))


if __name__ == "__main__":
    main()
