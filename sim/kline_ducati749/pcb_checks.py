#!/opt/venv/bin/python
"""Controlli numerici sul PCB di kline_ducati749 (fase PCB, verifiche B.2-B.4).

Uso: /opt/venv/bin/python sim/kline_ducati749/pcb_checks.py
- larghezza piste vs corrente (IPC-2221, strato esterno, rame 35 um, aumento 10 C) e caduta di tensione;
- distanza minima tra rame a 12 V (VBAT, VPU, K) e altre net;
- distanza dei condensatori di disaccoppiamento dai pin di U1;
- percorso del TVS D1: distanza dal morsetto e via GND vicino all'anodo;
- polarita' di D1/D2 (pad 1 = catodo) e pin 1 di U1.
"""
import math
from pathlib import Path

import pcbnew

PCB = Path(__file__).resolve().parents[2] / "hardware/kline_ducati749/kline_ducati749.kicad_pcb"
mm = pcbnew.ToMM
# corrente massima per net (A), dai calcoli dello schema
I_MAX = {"/VBAT": 0.030, "/VPU": 0.027, "/K": 0.060, "/+3V3": 0.0023, "/KL_TX": 0.001, "/KL_RX": 0.001}
RHO = 1.72e-8      # ohm*m rame
T_CU = 35e-6       # m


def ipc2221_width_mm(i, dt=10.0, t_oz=1.0):
    """Larghezza minima (mm) per strato esterno: I = 0.048 * dT^0.44 * A^0.725 (A in mil^2)."""
    a_mil2 = (i / (0.048 * dt ** 0.44)) ** (1 / 0.725)
    w_mil = a_mil2 / (1.378 * t_oz)
    return w_mil * 0.0254


def main():
    b = pcbnew.LoadBoard(str(PCB))
    ok = True
    print("== Piste: larghezza minima vs IPC-2221 (dT 10 C)")
    for net, imax in I_MAX.items():
        segs = [t for t in b.GetTracks() if t.GetNetname() == net and not isinstance(t, pcbnew.PCB_VIA)]
        wmin = min(mm(t.GetWidth()) for t in segs)
        length = sum(mm(t.GetLength()) for t in segs)
        r = RHO * (length * 1e-3) / (wmin * 1e-3 * T_CU)
        need = ipc2221_width_mm(imax)
        res = "OK" if wmin >= need else "SCARSO"
        ok &= res == "OK"
        print(f"  {net:8s} I {imax*1000:5.1f} mA  w min {wmin:.2f} mm (IPC {need:.3f})  L {length:5.1f} mm  "
              f"R<={r*1000:5.1f} mohm  caduta {imax*r*1000:.2f} mV  {res}")

    hv = {"/VBAT", "/VPU", "/K"}
    items = list(b.GetTracks())
    for fp in b.GetFootprints():
        items.extend(fp.Pads())

    def min_dist(nets_a, nets_b):
        """Distanza minima rame-rame (mm) tra due gruppi di net, sullo stesso strato (ricerca binaria con Collide)."""
        worst = (1e9, "")
        for a in items:
            if a.GetNetname() not in nets_a:
                continue
            for c in items:
                if c.GetNetname() not in nets_b or c.GetNetname() == a.GetNetname():
                    continue
                for layer in (pcbnew.F_Cu, pcbnew.B_Cu):
                    if not (a.IsOnLayer(layer) and c.IsOnLayer(layer)):
                        continue
                    sa, sc = a.GetEffectiveShape(layer), c.GetEffectiveShape(layer)
                    lo, hi = 0.0, 5.0
                    if not sa.Collide(sc, pcbnew.FromMM(hi)):
                        continue
                    for _ in range(14):
                        mid = (lo + hi) / 2
                        if sa.Collide(sc, pcbnew.FromMM(mid)):
                            hi = mid
                        else:
                            lo = mid
                    if hi < worst[0]:
                        worst = (hi, f"{a.GetNetname()} - {c.GetNetname()} su {b.GetLayerName(layer)}")
        return worst

    others = {n for n in (i.GetNetname() for i in items)} - hv
    d, what = min_dist(hv, others)
    print("== Distanza minima rame 12 V (VBAT/VPU/K) da altre net (piste e pad; i piani GND hanno 0.25 mm)")
    print(f"  minima {d:.2f} mm ({what}); richiesto >= 0.25 (regola di progetto), IPC-2221 B2 per <=15 V: 0.05 mm")
    d, what = min_dist(hv, {"/KL_TX", "/KL_RX", "/+3V3"})
    ok &= d >= 0.5 - 0.005
    print(f"  12 V -> pin ESP32 (TX/RX/3V3): minima {d:.2f} mm ({what}); richiesto >= 0.5  {'OK' if d >= 0.495 else 'SCARSO'}")

    fps = {f.GetReference(): f for f in b.GetFootprints()}

    def pad(ref, n):
        return next(p for p in fps[ref].Pads() if p.GetNumber() == n)

    def dist(p, q):
        a, c = p.GetPosition(), q.GetPosition()
        return math.hypot(mm(a.x - c.x), mm(a.y - c.y))

    print("== Disaccoppiamento (distanza centro-pad)")
    print(f"  C1.1 (VBAT) - U1.7 (VS): {dist(pad('C1', '1'), pad('U1', '7')):.1f} mm;"
          f" C1.2 (GND) - U1.5 (GND): {dist(pad('C1', '2'), pad('U1', '5')):.1f} mm")
    print(f"  C2.1 (3V3) - U1.3 (VCC): {dist(pad('C2', '1'), pad('U1', '3')):.1f} mm;"
          f" C2.2 (GND) - U1.5 (GND): {dist(pad('C2', '2'), pad('U1', '5')):.1f} mm (via GND accanto)")

    print("== TVS D1")
    print(f"  D1.1 (catodo, K) - J2.1 (K): {dist(pad('D1', '1'), pad('J2', '1')):.1f} mm;"
          f" D1.2 (anodo, GND) - J2.2 (GND): {dist(pad('D1', '2'), pad('J2', '2')):.1f} mm")
    gvias = [t for t in b.GetTracks() if isinstance(t, pcbnew.PCB_VIA) and t.GetNetname() == "/GND"]
    dv = sorted(math.hypot(mm(v.GetPosition().x - pad('D1', '2').GetPosition().x),
                           mm(v.GetPosition().y - pad('D1', '2').GetPosition().y)) for v in gvias)
    print(f"  via GND piu' vicine all'anodo di D1: {', '.join(f'{d:.1f}' for d in dv[:3])} mm")
    print(f"  via GND totali: {len(gvias)}")

    print("== Polarita' (pad -> net)")
    for ref in ("D1", "D2"):
        print(f"  {ref}: pad 1 (catodo) = {pad(ref, '1').GetNetname()}, pad 2 (anodo) = {pad(ref, '2').GetNetname()}")
    p1 = pad("U1", "1").GetPosition()
    print(f"  U1 pin 1 = {pad('U1', '1').GetNetname()} a ({mm(p1.x):.2f}, {mm(p1.y):.2f}), rot {fps['U1'].GetOrientationDegrees():.0f}")

    print("== Zone di massa")
    for z in b.Zones():
        if z.GetNetname() == "/GND":
            area = z.GetFilledArea() / 1e12 if hasattr(z, "GetFilledArea") else float("nan")
            print(f"  {b.GetLayerName(z.GetFirstLayer())}: area riempita {area:.0f} mm2 su {15 * 20} mm2"
                  f" ({area / 300 * 100:.0f} %)")
    print("ESITO piste:", "OK" if ok else "DA RIVEDERE")


if __name__ == "__main__":
    main()
