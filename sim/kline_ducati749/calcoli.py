#!/usr/bin/env python3
"""Calcoli di margine per l'interfaccia K-line (kline_ducati749).

Fonti: datasheet ST L9637 rev 8 (pag. 4-6), SMAJ18CA (hongjiacheng, pag. 2 e 4), ESP32 datasheet (VOH >= 0.8*VDD).
Uso: python3 sim/kline_ducati749/calcoli.py   (stampa una tabella; esito OK/ATTENZIONE)
"""

VBAT_MAX = 14.4        # V, batteria in carica (motore acceso)
VBAT_MIN = 11.0        # V, batteria scarica a motore spento
VD_1N5822 = 0.45       # V, caduta tipica del diodo serie sul datalogger
VCC = 3.3              # V
R_PU = 2000 / 4        # ohm, R1 // R2 // R3 // R4 (4 x 2k)
VD_D2 = 0.75           # V, caduta 1N4148W a ~27 mA (D2, blocco del ritorno verso il datalogger)
N_R = 4
P_R1206 = 0.25         # W, potenza nominale di una 1206 (C4410)

rows = []


def check(nome, valore, limite, ok, nota=""):
    rows.append((nome, valore, limite, "OK" if ok else "ATTENZIONE", nota))


vs_max = VBAT_MAX - VD_1N5822
vs_min = VBAT_MIN - VD_1N5822
vpu_max = vs_max - VD_D2 + 0.15   # caduta minima del diodo a bassa corrente (~0.6 V)
vpu_min = vs_min - VD_D2

# 1. Alimentazioni
check("VS max (pin 7)", f"{vs_max:.1f} V", "36 V (abs max)", vs_max < 36)
check("VS min (pin 7)", f"{vs_min:.1f} V", "4.5 V (min)", vs_min > 4.5)
check("VCC (pin 3)", f"{VCC:.1f} V", "3...7 V", 3.0 <= VCC <= 7.0, "testato a 5 V, garantito by design (nota 1 pag. 6)")

# 2. Pull-up: dissipazione con K tenuta bassa in continuo (caso di guasto firmware)
# K bassa: la corrente e' limitata dalla resistenza (14.4/500 = 28.8 mA) e dal limite del chip (30...100 mA)
i_pu = vpu_max / R_PU
p_tot = vpu_max ** 2 / R_PU
p_each = p_tot / N_R
check("Potenza pull-up totale (K sempre bassa)", f"{p_tot:.2f} W", "-", True)
check("Potenza per resistenza 1206", f"{p_each:.3f} W", f"{P_R1206} W", p_each < 0.85 * P_R1206,
      f"{100 * p_each / P_R1206:.0f}% del nominale")
duty = 0.5
check("Potenza per resistenza in uso normale (duty 50%)", f"{p_each * duty:.3f} W", f"{P_R1206} W", True)
check("Pull-up <= 5 kohm (pag. 9)", f"{R_PU:.0f} ohm", "<= 5000 ohm", R_PU <= 5000)
check("Corrente nel pull-up con K bassa", f"{1000 * i_pu:.1f} mA", "IKSC min 30 mA", i_pu < 0.030,
      "sotto il limite di corrente: il chip porta K a ~0 V")

# 3. Livello basso su K con pull-up della centralina (ignoto): limite di corrente IKSC min 30 mA
# Si cerca il pull-up ECU minimo per cui V_K bassa resta < 0.2*VBAT (soglia prudente ricevitore ISO 9141)
for r_ecu in (1000, 2200, 5100, 10000):
    r_par = 1 / (1 / R_PU + 1 / r_ecu)
    i_need = vpu_max / (r_par + 30)              # con RKON max 30 ohm
    if i_need <= 0.030:
        vk = i_need * 30
    else:                                       # in limitazione a 30 mA (caso peggiore)
        vk = vpu_max - 0.030 * r_par
    check(f"V_K bassa con pull-up ECU {r_ecu} ohm", f"{vk:.2f} V", f"< {0.2 * VBAT_MAX:.1f} V",
          vk < 0.2 * VBAT_MAX, "caso peggiore IKSC = 30 mA")

check("K alta (solo nostro pull-up) vs soglia ricevitore L9637", f"{vpu_min:.1f} V", f">= 0.55*VS = {0.55 * vs_min:.1f} V",
      vpu_min >= 0.55 * vs_min, "caso batteria 11 V")
check("K alta vs soglia centralina (0.7*VBAT, ISO 9141)", f"{vpu_min:.1f} V", f">= {0.7 * VBAT_MIN:.1f} V", vpu_min >= 0.7 * VBAT_MIN)
check("D2: tensione inversa (datalogger spento, moto accesa)", f"{VBAT_MAX:.1f} V", "75 V", VBAT_MAX < 75)
check("D2: corrente con K bassa", f"{1000 * i_pu:.1f} mA", "150 mA", i_pu < 0.150)

# 4. Livelli logici verso l'ESP32
voh_esp = 0.8 * VCC
check("TX: VOH ESP32 vs soglia alta L9637", f"{voh_esp:.2f} V (min)", "VTXhigh >= 2.5 V", voh_esp >= 2.5,
      f"margine {1000 * (voh_esp - 2.5):.0f} mV nel caso peggiore; tipico ~3.3 V")
check("TX: VOL ESP32 vs soglia bassa L9637", "0.33 V (max)", "VTXlow <= 1 V", 0.33 <= 1.0)
check("RX: livello alto verso ESP32", f"{VCC - 0.25:.2f} V (min)", "VIH ESP32 >= 2.48 V", VCC - 0.25 >= 0.75 * VCC)
check("RX: livello alto <= VDD ESP32", f"{VCC:.1f} V", "<= 3.6 V", True, "RX e' riferito a VCC = 3.3 V")
rx_low = 0.090 * 0.001 + 0                    # 90 ohm max, corrente ~0 (ingresso CMOS) + pull-up interno 10k
rx_low = 90 * (VCC / 5000)                    # caso peggiore: pull-up interno min 5 kohm
check("RX: livello basso verso ESP32", f"{rx_low:.2f} V", "VIL ESP32 <= 0.83 V", rx_low <= 0.25 * VCC)

# 5. Protezione TVS
check("TVS (SMAJ18A unidirezionale): tensione di lavoro vs K max", "18 V", f"> {VBAT_MAX} V", 18 > VBAT_MAX, "non conduce in uso normale")
check("TVS: clamp a 13.7 A vs abs max VS", "29.2 V", "VS 36 V / K <= VS", 29.2 < 36,
      "K puo' superare VS durante gli impulsi (pag. 9)")

# 6. Consumi
check("Corrente da +3V3 (ICC max)", "2.3 mA", "-", True, "pull-up TX/RX interni inclusi")
check("Corrente da VBAT a riposo (ISOFF max)", "0.22 mA", "-", True, "+ pull-up esterno solo con K bassa")

w = [max(len(str(r[i])) for r in rows) for i in range(4)]
for r in rows:
    print(f"{r[0]:<{w[0]}}  {r[1]:>{w[1]}}  {r[2]:<{w[2]}}  {r[3]:<10} {r[4]}")
print(f"\nTotale: {sum(r[3] == 'OK' for r in rows)} OK, {sum(r[3] != 'OK' for r in rows)} ATTENZIONE")
