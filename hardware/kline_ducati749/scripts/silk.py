#!/opt/venv/bin/python
"""Serigrafia di kline_ducati749: etichette dei connettori, nome e versione della scheda.

Uso: /opt/venv/bin/python hardware/kline_ducati749/scripts/silk.py
Rilanciabile: cancella e ricrea i testi aggiunti da questo script (riconosciuti dal prefisso nel campo uuid non serve:
si cancellano tutti i testi liberi sulle serigrafie).

- Riferimenti dei componenti nascosti (non c'e' spazio; JLC usa il file CPL, non la serigrafia).
- Sopra: "K" e "GND" accanto ai pin del morsetto J2 (si saldano dal lato sopra).
- Sotto: nomi dei pin di J1 accanto all'header, nome e versione della scheda.
"""
from pathlib import Path

import pcbnew

PCB = Path(__file__).resolve().parents[1] / "kline_ducati749.kicad_pcb"
H, T = 1.0, 0.15   # altezza e spessore minimi JLC (mm)


def add_text(board, txt, x, y, layer, size=H):
    t = pcbnew.PCB_TEXT(board)
    t.SetText(txt)
    t.SetLayer(layer)
    t.SetTextSize(pcbnew.VECTOR2I(pcbnew.FromMM(size), pcbnew.FromMM(size)))
    t.SetTextThickness(pcbnew.FromMM(T))
    t.SetPosition(pcbnew.VECTOR2I(pcbnew.FromMM(x), pcbnew.FromMM(y)))
    t.SetHorizJustify(pcbnew.GR_TEXT_H_ALIGN_CENTER)
    if layer == pcbnew.B_SilkS:
        t.SetMirrored(True)
    board.Add(t)


def main():
    board = pcbnew.LoadBoard(str(PCB))
    for d in list(board.GetDrawings()):
        if isinstance(d, pcbnew.PCB_TEXT) and d.GetLayer() in (pcbnew.F_SilkS, pcbnew.B_SilkS):
            board.Delete(d)
    for fp in board.GetFootprints():
        fp.Reference().SetVisible(False)
        fp.Value().SetVisible(False)

    fps = {f.GetReference(): f for f in board.GetFootprints()}
    # Sopra: etichette del morsetto, sopra ciascun pin
    for pad in fps["J2"].Pads():
        p = pad.GetPosition()
        name = {"VBAT": "12V"}.get(pad.GetNetname().lstrip("/"), pad.GetNetname().lstrip("/"))
        add_text(board, name, pcbnew.ToMM(p.x), pcbnew.ToMM(p.y) - 2.4, pcbnew.F_SilkS)
    # Sotto: nomi dei pin di J1
    labels = {"1": "GND", "2": "3V3", "3": "TX", "4": "RX"}
    for pad in fps["J1"].Pads():
        p = pad.GetPosition()
        add_text(board, labels[pad.GetNumber()], pcbnew.ToMM(p.x) + 3.6, pcbnew.ToMM(p.y), pcbnew.B_SilkS)
    # Sotto: nome e versione
    add_text(board, "KLINE", 111.2, 111.8, pcbnew.B_SilkS)
    add_text(board, "749 v0.1", 111.2, 114.0, pcbnew.B_SilkS)
    add_text(board, "12/2026", 111.2, 116.2, pcbnew.B_SilkS)

    pcbnew.SaveBoard(str(PCB), board)
    print("Serigrafia aggiornata")


if __name__ == "__main__":
    main()
