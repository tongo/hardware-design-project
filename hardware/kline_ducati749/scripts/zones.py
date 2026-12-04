#!/opt/venv/bin/python
"""Piani di massa (GND) su entrambi i lati di kline_ducati749 + riempimento.

Uso: /opt/venv/bin/python hardware/kline_ducati749/scripts/zones.py
Rilanciabile: cancella e ricrea le zone GND.
"""
from pathlib import Path

import pcbnew

PCB = Path(__file__).resolve().parents[1] / "kline_ducati749.kicad_pcb"


def main():
    board = pcbnew.LoadBoard(str(PCB))
    gnd = board.FindNet("GND") or board.FindNet("/GND")
    for z in list(board.Zones()):
        if z.GetNetname() in ("GND", "/GND"):
            board.Delete(z)
    bb = board.GetBoardEdgesBoundingBox()
    for layer in (pcbnew.F_Cu, pcbnew.B_Cu):
        z = pcbnew.ZONE(board)
        z.SetLayer(layer)
        z.SetNet(gnd)
        z.SetIsRuleArea(False)
        z.SetLocalClearance(pcbnew.FromMM(0.25))
        z.SetMinThickness(pcbnew.FromMM(0.2))
        z.SetThermalReliefGap(pcbnew.FromMM(0.3))
        z.SetThermalReliefSpokeWidth(pcbnew.FromMM(0.4))
        z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL)
        z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
        ol = z.Outline()
        ol.NewOutline()
        for x, y in ((bb.GetLeft(), bb.GetTop()), (bb.GetRight(), bb.GetTop()),
                     (bb.GetRight(), bb.GetBottom()), (bb.GetLeft(), bb.GetBottom())):
            ol.Append(x, y)
        board.Add(z)
    pcbnew.ZONE_FILLER(board).Fill(board.Zones())
    pcbnew.SaveBoard(str(PCB), board)
    print("Zone GND create e riempite su F.Cu e B.Cu")


if __name__ == "__main__":
    main()
