#!/opt/venv/bin/python
"""Piani di massa (GND) su entrambi i lati di kline_ducati749 + riempimento.

Uso: /opt/venv/bin/python hardware/kline_ducati749/scripts/zones.py [--stitch]
Rilanciabile: cancella e ricrea le zone GND.
--stitch (da usare DOPO lo sbroglio): cancella e ricrea le via di cucitura GND tra i due piani, solo nei punti
liberi (>= 0.25 mm da piste e pad di altre net, >= 1 mm dai pad a foro passante, >= 0.8 mm dal bordo), poi riempie.
"""
import math
import sys
from pathlib import Path

import pcbnew

PCB = Path(__file__).resolve().parents[1] / "kline_ducati749.kicad_pcb"


VIA_D, VIA_DRILL = 0.6, 0.3
CLR = 0.25          # distanza minima dal rame di altre net (classe Power)
THT_KEEP = 1.0      # spazio libero intorno ai pad saldati a mano
EDGE = 0.8
PITCH = 0.5         # passo della griglia dei punti candidati
MIN_SPACING = 2.0   # distanza minima tra due via di cucitura
# Via GND fisse: (102.8, 114.9) unisce il triangolo di massa sotto (tra la pista +3V3 sul lato sotto e il bordo,
# vicino a J1 TX/RX) al rame sopra; senza, il riempimento lo cancella e TX/RX restano senza piano sotto.
FIXED = [(102.8, 114.9)]


def _seg_dist(px, py, ax, ay, bx, by):
    dx, dy = bx - ax, by - ay
    L2 = dx * dx + dy * dy
    t = 0 if L2 == 0 else max(0, min(1, ((px - ax) * dx + (py - ay) * dy) / L2))
    return math.hypot(px - (ax + t * dx), py - (ay + t * dy))


def stitch(board, gnd):
    """Passata 1: griglia regolare. Passata 2 (dopo il riempimento): una via in ogni pezzo di piano che contiene
    pad SMD di massa ma nessuna via/pad passante (altrimenti quei pad resterebbero scollegati)."""
    mm = pcbnew.ToMM
    for t in list(board.GetTracks()):
        if isinstance(t, pcbnew.PCB_VIA) and t.GetNetCode() == gnd.GetNetCode():
            board.Delete(t)
    segs, boxes, boxes_min = [], [], []
    for t in board.GetTracks():
        if t.GetNetCode() == gnd.GetNetCode():
            continue
        if isinstance(t, pcbnew.PCB_VIA):
            p = t.GetPosition()
            segs.append((mm(p.x), mm(p.y), mm(p.x), mm(p.y), mm(t.GetWidth(pcbnew.F_Cu)) / 2))
        else:
            a, b = t.GetStart(), t.GetEnd()
            segs.append((mm(a.x), mm(a.y), mm(b.x), mm(b.y), mm(t.GetWidth()) / 2))
    for fp in board.GetFootprints():
        for pad in fp.Pads():
            bb = pad.GetBoundingBox()
            keep = THT_KEEP if pad.HasHole() else CLR
            boxes.append((mm(bb.GetLeft()) - keep, mm(bb.GetTop()) - keep, mm(bb.GetRight()) + keep, mm(bb.GetBottom()) + keep))
            boxes_min.append((mm(bb.GetLeft()) - CLR, mm(bb.GetTop()) - CLR, mm(bb.GetRight()) + CLR, mm(bb.GetBottom()) + CLR))
    eb = board.GetBoardEdgesBoundingBox()
    x0, y0, x1, y1 = mm(eb.GetLeft()) + EDGE, mm(eb.GetTop()) + EDGE, mm(eb.GetRight()) - EDGE, mm(eb.GetBottom()) - EDGE
    r = VIA_D / 2
    placed = []

    def free(x, y, spacing, bx=None):
        if not (x0 <= x <= x1 and y0 <= y <= y1):
            return False
        if any(bx0 - r < x < bx1 + r and by0 - r < y < by1 + r for bx0, by0, bx1, by1 in (bx or boxes)):
            return False
        if any(_seg_dist(x, y, ax, ay, bx, by) < hw + r + CLR for ax, ay, bx, by, hw in segs):
            return False
        return all(math.hypot(x - px, y - py) >= spacing for px, py in placed)

    def add(x, y):
        v = pcbnew.PCB_VIA(board)
        v.SetPosition(pcbnew.VECTOR2I(pcbnew.FromMM(x), pcbnew.FromMM(y)))
        v.SetWidth(pcbnew.FromMM(VIA_D))
        v.SetDrill(pcbnew.FromMM(VIA_DRILL))
        v.SetNet(gnd)
        board.Add(v)
        placed.append((x, y))

    # Passata 0a: via fisse scelte a mano (verificate con DRC).
    for x, y in FIXED:
        if free(x, y, 0.8, boxes_min):
            add(x, y)
        else:
            print(f"ATTENZIONE: via fissa ({x}, {y}) non libera: saltata")
    # Passata 0b: una via GND entro 1 mm da ogni via di segnale (ritorno della corrente al cambio di lato,
    # avviso EMC RP-001 di kicad-happy).
    for t in list(board.GetTracks()):
        if not isinstance(t, pcbnew.PCB_VIA) or t.GetNetCode() == gnd.GetNetCode():
            continue
        sx, sy = mm(t.GetPosition().x), mm(t.GetPosition().y)
        cands = [(sx + d * math.cos(a), sy + d * math.sin(a)) for d in (0.9, 0.95, 1.0)
                 for a in (math.radians(k * 15) for k in range(24))]
        # free() scarta i punti troppo vicini alle piste e alla via stessa (sono in segs)
        ok = [c for c in cands if free(c[0], c[1], 0.8, boxes_min)]
        if ok:
            add(*min(ok, key=lambda c: math.hypot(c[0] - sx, c[1] - sy)))
        else:
            print(f"ATTENZIONE: nessuno spazio per una via GND vicino alla via di segnale ({sx:.2f}, {sy:.2f})")

    y = y0
    while y <= y1:
        x = x0
        while x <= x1:
            if free(x, y, MIN_SPACING):
                add(x, y)
            x += PITCH
        y += PITCH

    # Passata 2
    pcbnew.ZONE_FILLER(board).Fill(board.Zones())
    anchors = [pcbnew.VECTOR2I(pcbnew.FromMM(x), pcbnew.FromMM(y)) for x, y in placed]
    # pad di massa da collegare: SMD e anche passanti (un pezzo agganciato solo a un pad passante e' un'isola
    # inutile che il DRC segnala come "starved thermal")
    smd = [p.GetPosition() for fp in board.GetFootprints() for p in fp.Pads()
           if p.GetNetCode() == gnd.GetNetCode()]
    fixed = []
    for z in board.Zones():
        if z.GetNetCode() != gnd.GetNetCode():
            continue
        polys = z.GetFilledPolysList(z.GetLayer())
        for i in range(polys.OutlineCount()):
            ol = polys.Outline(i)
            # ogni pezzo rimasto senza via (il riempimento ha gia' tolto quelli senza alcun collegamento)
            if any(ol.PointInside(a) for a in anchors):
                continue
            bb = ol.BBox()
            cand = []
            yy = mm(bb.GetTop())
            while yy <= mm(bb.GetBottom()):
                xx = mm(bb.GetLeft())
                while xx <= mm(bb.GetRight()):
                    if ol.PointInside(pcbnew.VECTOR2I(pcbnew.FromMM(xx), pcbnew.FromMM(yy))) and free(xx, yy, 0.8, boxes_min):
                        # via coperte dal solder mask: basta la distanza elettrica dai pad passanti
                        cand.append((xx, yy))
                    xx += 0.1
                yy += 0.1
            if cand:
                # il punto piu' vicino a un pad SMD di massa dell'isola
                isl = [p for p in smd if ol.PointInside(p)] or [bb.Centre()]
                x, y = min(cand, key=lambda c: min(math.hypot(c[0] - mm(p.x), c[1] - mm(p.y)) for p in isl))
                add(x, y)
                fixed.append(f"({x:.1f}, {y:.1f})")
            else:
                print(f"ATTENZIONE: pezzo di massa senza spazio per una via, bbox {mm(bb.GetLeft()):.1f},{mm(bb.GetTop()):.1f}")
    if fixed:
        print("Via aggiunte nei pezzi isolati:", ", ".join(fixed))
    return len(placed)


def main():
    board = pcbnew.LoadBoard(str(PCB))
    gnd = board.FindNet("GND") or board.FindNet("/GND")
    if "--stitch" in sys.argv:
        n = stitch(board, gnd)
        pcbnew.ZONE_FILLER(board).Fill(board.Zones())
        # Passata 3: via rimaste fuori dal rame su un lato (pezzo tolto dal riempimento): inutili, il DRC le
        # segnala come "via_dangling" / "unconnected". Si cancellano.
        zones = [z for z in board.Zones() if z.GetNetCode() == gnd.GetNetCode()]
        dangling = []
        for v in [t for t in board.GetTracks() if isinstance(t, pcbnew.PCB_VIA) and t.GetNetCode() == gnd.GetNetCode()]:
            p = v.GetPosition()
            layers = {z.GetLayer() for z in zones if z.GetFilledPolysList(z.GetLayer()).Contains(p)}
            if layers != {pcbnew.F_Cu, pcbnew.B_Cu}:
                dangling.append(f"({pcbnew.ToMM(p.x):.1f}, {pcbnew.ToMM(p.y):.1f})")
                board.Delete(v)
        if dangling:
            n -= len(dangling)
            print("Via tolte (rame GND su un solo lato):", ", ".join(dangling))
            pcbnew.ZONE_FILLER(board).Fill(board.Zones())
        pcbnew.SaveBoard(str(PCB), board)
        print(f"Via di cucitura GND: {n}")
        return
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
