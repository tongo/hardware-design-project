#!/opt/venv/bin/python
"""Sbroglio a mano (da script) di tutte le piste di kline_ducati749, al posto di Freerouting.

Uso: /opt/venv/bin/python hardware/kline_ducati749/scripts/route_manual.py
Poi: zones.py (riempimento) e zones.py --stitch (via di cucitura GND), quindi tools/check.sh.

Cancella tutte le piste e le via e le ridisegna (bloccate). La massa (GND) e' fatta solo dai piani di rame.
Scelte (2026-12-04, richiesta dell'utente di piste piu' ordinate):
- VPU (12V dopo D2) arriva a R1/R2 direttamente da D2; per R3/R4 scende con un ponte sul lato sotto
  (via V1 -> B.Cu verticale x 108.5 -> via V2), invece del giro attorno al morsetto e lungo i bordi;
- +3V3 scende sotto con una via vicino a C2 e raggiunge J1 pin 2 sul lato sotto, lungo il bordo basso;
- K, VBAT, TX e RX restano sul lato sopra con percorsi corti.
"""
from pathlib import Path

import pcbnew

PCB = Path(__file__).resolve().parents[1] / "kline_ducati749.kicad_pcb"
PWR, SIG = 0.4, 0.25
VIA_D, VIA_DRILL = 0.6, 0.3

F, B = pcbnew.F_Cu, pcbnew.B_Cu
# (net, larghezza, layer, [punti])
PATHS = [
    # VBAT: morsetto -> anodo D2 -> C1 -> U1 pin 7 e 8
    ("/VBAT", PWR, F, [(112.5, 103.7), (112.5, 106.05), (113.15, 106.7)]),
    ("/VBAT", PWR, F, [(113.15, 106.7), (111.22, 108.63), (111.22, 108.7)]),
    ("/VBAT", PWR, F, [(111.22, 108.7), (110.97, 108.95), (110.97, 110.8), (109.7, 110.8)]),
    # VPU: catodo D2 -> R2, R1 (riga alta)
    ("/VPU", PWR, F, [(109.85, 106.7), (107.16, 109.39), (104.4, 109.39)]),
    # VPU: ponte sotto verso R3/R4 (riga bassa)
    ("/VPU", PWR, B, [(108.5, 108.05), (108.5, 117.76)]),
    ("/VPU", PWR, F, [(108.5, 117.76), (104.4, 117.76)]),
    # K: morsetto -> TVS D1 con pista larga (percorso dell'ESD), poi R1/R2 -> R3/R4 -> U1 pin 6 (sotto il corpo di U1).
    # Dopo D1 la pista si sposta a x 103.0 per stare a > 0.5 mm dal pad GND di J1 (revisione indipendente, oss. 1)
    ("/K", 0.8, F, [(102.5, 103.7), (102.5, 106.7)]),
    ("/K", PWR, F, [(102.5, 106.7), (103.0, 107.2), (103.0, 110.91), (104.4, 112.31), (111.94, 112.31),
                    (112.23, 112.02), (112.23, 110.8)]),
    ("/K", PWR, F, [(104.4, 112.31), (104.4, 114.84), (106.75, 114.84), (106.75, 112.31)]),
    # +3V3: U1 pin 3 -> C2 -> via V3 -> sotto fino a J1 pin 2
    ("/+3V3", PWR, F, [(112.23, 116.0), (112.23, 117.49), (111.42, 118.3), (110.7, 119.2)]),
    ("/+3V3", PWR, B, [(110.7, 119.2), (108.46, 119.2), (101.27, 112.01)]),
    # Regola: TX/RX (pin dell'ESP32) ad almeno 0.5 mm dal rame a 12 V (revisione indipendente, oss. 2).
    # TX: J1 pin 3 -> da solo al centro tra i pad di R3/R4 (y 116.3, 0.78 mm dai pad) -> sotto il corpo di U1 -> pin 4
    ("/KL_TX", SIG, F, [(101.27, 114.55), (103.02, 116.3), (108.4, 116.3), (108.4, 114.0), (113.5, 114.0),
                        (113.5, 116.0)]),
    # RX: U1 pin 1 -> giu' lungo il bordo basso, sotto R3/R4 -> J1 pin 4
    ("/KL_RX", SIG, F, [(109.7, 116.0), (109.7, 119.1), (102.3, 119.1), (101.27, 118.07), (101.27, 117.09)]),
]
VIAS = [("/VPU", 108.5, 108.05), ("/VPU", 108.5, 117.76), ("/+3V3", 110.7, 119.2)]


def pt(x, y):
    return pcbnew.VECTOR2I(pcbnew.FromMM(x), pcbnew.FromMM(y))


def main():
    board = pcbnew.LoadBoard(str(PCB))
    for t in list(board.GetTracks()):
        board.Delete(t)
    n_seg = 0
    for net, w, layer, pts in PATHS:
        ni = board.FindNet(net)
        assert ni is not None, net
        for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
            s = pcbnew.PCB_TRACK(board)
            s.SetStart(pt(x1, y1))
            s.SetEnd(pt(x2, y2))
            s.SetWidth(pcbnew.FromMM(w))
            s.SetLayer(layer)
            s.SetNet(ni)
            s.SetLocked(True)
            board.Add(s)
            n_seg += 1
    for net, x, y in VIAS:
        v = pcbnew.PCB_VIA(board)
        v.SetPosition(pt(x, y))
        v.SetWidth(pcbnew.FromMM(VIA_D))
        v.SetDrill(pcbnew.FromMM(VIA_DRILL))
        v.SetNet(board.FindNet(net))
        v.SetLocked(True)
        board.Add(v)
    # Anodo del TVS collegato al piano di massa senza razze (ritorno ESD piu' corto, revisione indipendente oss. 6)
    d1 = board.FindFootprintByReference("D1")
    for p in d1.Pads():
        if p.GetNetname() == "/GND":
            p.SetLocalZoneConnection(pcbnew.ZONE_CONNECTION_FULL)
    pcbnew.SaveBoard(str(PCB), board)
    print(f"Piste disegnate: {n_seg} segmenti, {len(VIAS)} via di segnale")


if __name__ == "__main__":
    main()
