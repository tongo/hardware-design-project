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
    # K: morsetto -> TVS D1 -> R1/R2 -> R3/R4 -> U1 pin 6 (passando sotto il corpo di U1)
    ("/K", PWR, F, [(102.5, 103.7), (102.5, 110.41), (104.4, 112.31), (111.94, 112.31), (112.23, 112.02),
                    (112.23, 110.8)]),
    ("/K", PWR, F, [(104.4, 112.31), (104.4, 114.84), (106.75, 114.84), (106.75, 112.31)]),
    # +3V3: U1 pin 3 -> C2 -> via V3 -> sotto fino a J1 pin 2
    ("/+3V3", PWR, F, [(112.23, 116.0), (112.23, 117.49), (111.42, 118.3), (110.4, 119.2)]),
    ("/+3V3", PWR, B, [(110.4, 119.2), (108.46, 119.2), (101.27, 112.01)]),
    # TX: J1 pin 3 -> tra i pad di R3/R4 -> sotto il corpo di U1 -> pin 4
    ("/KL_TX", SIG, F, [(101.27, 114.55), (102.48, 115.76), (107.82, 115.76), (108.81, 114.77), (113.5, 114.77),
                        (113.5, 116.0)]),
    # RX: U1 pin 1 -> tra i pad di R3/R4 -> J1 pin 4
    ("/KL_RX", SIG, F, [(109.7, 116.0), (109.07, 116.63), (101.73, 116.63), (101.27, 117.09)]),
]
VIAS = [("/VPU", 108.5, 108.05), ("/VPU", 108.5, 117.76), ("/+3V3", 110.4, 119.2)]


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
    pcbnew.SaveBoard(str(PCB), board)
    print(f"Piste disegnate: {n_seg} segmenti, {len(VIAS)} via di segnale")


if __name__ == "__main__":
    main()
