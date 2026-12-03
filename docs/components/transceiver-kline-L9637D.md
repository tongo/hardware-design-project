# Transceiver K-line – E-L9637D013TR

| Campo | Valore |
|---|---|
| Funzione nel circuito | Interfaccia tra la K-line della moto (0…VBAT) e la UART dell'ESP32 (3,3 V) |
| Produttore / codice (MPN) | STMicroelectronics E-L9637D013TR (SO-8, bobina, ECOPACK) |
| Codice LCSC | C153038 |
| Categoria JLC | Extended (unico L9637 disponibile) |
| Assemblabile in Economic | sì (SMT) |
| Stock JLC (2026-11-21) | 2646 |
| Prezzo unitario (2026-11-21) | 1,73 USD (1+), 1,47 USD (10+) |
| Stato ciclo di vita (fonte, data) | **Active** – https://www.st.com/en/automotive-analog-and-power/l9637.html, verificato dall'utente dal browser il 2026-12-03 |
| Datasheet | `docs/datasheets/ST_L9637_ds.pdf`, rev 8, settembre 2013 |
| Footprint KiCad | kline:SOIC-8_L4.9-W3.9-P1.27-LS6.0-BL (importato da LCSC con easyeda2kicad; pin verificati vs pag. 3) |

## Requisiti d'uso

- Cosa deve fare: leggere e scrivere sulla K-line della Ducati 749 (half duplex, ISO 9141 / KWP2000).
- Grandezze: K tra 0 e VBAT (fino a ~14,4 V), 10400 baud (il chip regge > 50 kbaud).
- Firmware: UART hardware dell'ESP32 (UART1 o UART2, **non** UART0, che all'avvio trasmette i messaggi di boot).
  RX riceve anche l'eco di ciò che si trasmette (bus half duplex): il firmware deve scartarlo.
  Il "fast init" (impulso basso di 25 ms) si fa pilotando TX come GPIO prima di avviare la UART.
- Ambiente: veicolo, transitori sulla batteria, ESD sulla presa diagnostica.

## Candidati valutati

| Candidato | Stato | Categoria JLC | Prezzo | Pro | Contro |
|---|---|---|---|---|---|
| ST L9637D (C153038) | Active | Extended | 1,47 USD | Richiesto dall'utente, nato per ISO 9141, VCC fino a 3 V | Extended (+3 USD di montaggio a ordine) |

Il componente è stato scelto dall'utente; non sono stati cercati altri candidati.

## Scelta e motivazione

L9637D: VCC 3–7 V (pag. 4, nota 1: testato a 5 V, a 3,3 V garantito dal progetto del chip), quindi si alimenta direttamente
dai 3,3 V dell'ESP32. Le uscite RX/LO hanno il pull-up interno verso VCC, quindi danno livelli a 3,3 V adatti all'ESP32.

## Circuito di contorno

- Riferimento: datasheet pag. 8 (Figure 4, ISO application circuit) e pag. 9.
- VS (pin 7) ← VBAT dal datalogger, con 100 nF / 50 V vicino al pin.
- VCC (pin 3) ← 3,3 V, con 100 nF vicino al pin.
- K (pin 6) → presa moto, con pull-up verso VBAT: **D2 1N4148W + 4 × 2 kΩ 1206 in parallelo = 500 Ω** (al posto di 510 Ω: −2 %, ininfluente).
  - Con K tenuta bassa sempre (solo in caso di guasto del firmware) il pull-up dissipa 0,36 W: 0,089 W per resistenza (36 %).
    Tutte Basic. Sul prototipo se ne possono togliere 1–2 se la centralina avesse un suo pull-up forte.
  - D2 impedisce che, a datalogger spento e moto accesa, la K-line alimenti la linea VBAT del datalogger.
  - Il datasheet chiede un pull-up ≤ 5 kΩ (pag. 9).
- TVS **unidirezionale** SMAJ18A (C19077538, Preferred Extended) tra K (catodo) e GND, vicino a J2: protezione da ESD/transitori
  (il chip regge solo ±2 kV HBM, pag. 4). Tensione di lavoro 18 V > 14,4 V, quindi non interferisce con il segnale;
  limita gli impulsi negativi a circa −1 V. Scelto al posto del bidirezionale SMAJ18CA dopo la revisione indipendente.
- TX (pin 4) ← GPIO ESP32 (pull-up interno da 20 kΩ: se il GPIO è flottante all'avvio, K resta a riposo).
- RX (pin 1) → GPIO ESP32.
- LI (pin 8, ingresso L-line, non usato) collegato a VS: con LI alto il chip ha il minimo consumo (I_SOFF, pag. 5 e 9).
- LO (pin 2, uscita L-line, non usata) non collegato (ha il pull-up interno).

## Note di layout

- Il datasheet non contiene linee guida di layout. Condensatori vicini ai pin VS e VCC, TVS vicino al connettore della moto.

## Verifiche fatte

- [x] Limiti assoluti: VS max 36 V (40 V per 400 ms). Il P6KE18CA del datalogger limita i picchi a ~25 V, quindi c'è margine.
- [x] Soglie TX: V_TXhigh min 2,5 V. L'ESP32 dà ≥ 2,64 V (0,8 × VDD), in pratica ~3,3 V con il carico da 20 kΩ. Margine piccolo ma sufficiente.
- [x] Pin non usati (LI, LO) gestiti come sopra.
- [ ] Footprint confrontato con il land pattern (fase PCB)
- [x] Codice d'ordine E-L9637D013TR = SO-8, bobina, ECOPACK, coerente con C153038 (pag. 1)
- [x] Ciclo di vita Active su st.com (verificato dall'utente, 2026-12-03)
