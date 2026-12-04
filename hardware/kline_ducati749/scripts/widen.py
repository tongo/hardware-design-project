#!/opt/venv/bin/python
"""Allarga a 0.4 mm le piste delle net di classe Power (VBAT, VPU, K, +3V3) dove le distanze lo permettono.

Uso: /opt/venv/bin/python hardware/kline_ducati749/scripts/widen.py
Freerouting tende a usare la larghezza di default: questo script porta i segmenti a 0.4 mm, lancia il DRC
e riporta alla larghezza originale i segmenti coinvolti in violazioni, finche' il DRC non e' pulito.
"""
import json
import subprocess
from pathlib import Path

import pcbnew

PRJ = Path(__file__).resolve().parents[1]
PCB = PRJ / "kline_ducati749.kicad_pcb"
REPORT = PRJ.parents[1] / "build" / "reports" / "drc-widen.json"
NETS = {"/VBAT", "/VPU", "/K", "/+3V3"}
WIDTH = pcbnew.FromMM(0.4)


def drc_items():
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(["kicad-cli", "pcb", "drc", "--format", "json", "--severity-error", "-o", str(REPORT), str(PCB)],
                   capture_output=True)
    d = json.loads(REPORT.read_text())
    return [v for v in d.get("violations", []) if v["severity"] == "error"]


def main():
    board = pcbnew.LoadBoard(str(PCB))
    orig = {}
    for t in board.GetTracks():
        if not isinstance(t, pcbnew.PCB_VIA) and t.GetNetname() in NETS and t.GetWidth() < WIDTH:
            orig[str(t.m_Uuid.AsString())] = t.GetWidth()
            t.SetWidth(WIDTH)
    pcbnew.ZONE_FILLER(board).Fill(board.Zones())
    pcbnew.SaveBoard(str(PCB), board)
    for it in range(10):
        bad = {i["uuid"] for v in drc_items() for i in v["items"] if i.get("uuid") in orig}
        if not bad:
            break
        board = pcbnew.LoadBoard(str(PCB))
        for t in board.GetTracks():
            u = str(t.m_Uuid.AsString())
            if u in bad:
                t.SetWidth(orig.pop(u))
        pcbnew.ZONE_FILLER(board).Fill(board.Zones())
        pcbnew.SaveBoard(str(PCB), board)
    print(f"Segmenti allargati a 0.4 mm: {len(orig)}; lasciati stretti (spazio insufficiente): conteggio dal DRC finale")


if __name__ == "__main__":
    main()
