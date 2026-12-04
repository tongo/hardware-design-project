# Report verifica schema – kline_ducati749 v0.1

Data: 2026-12-03 – Blocco: unico (transceiver K-line + protezione + connettori) – Fase: schema elettrico

**Stato: APPROVATO dall'utente il 2026-12-03.** L'utente ha valutato e scartato l'alternativa a resistenza singola (510 Ω 2010, C3013309, Extended)
e ha confermato il pull-up 4 × 2 kΩ 1206 Basic.

**Modifica del 2026-12-04 (richiesta dell'utente):** J2 diventa un morsetto a vite KF301-5.0-2P (passo 5,0 mm, fori 1,4 mm,
footprint importato da LCSC C474881) al posto dell'header 1×2. Il componente è dell'utente: è saldato a mano e non è nella BOM JLC.
- Controlli ripetuti: ERC 0 errori / 0 warning; netlist invariata (J2.1 = K, J2.2 = GND); check-bom invariato.
- Il morsetto è ora il punto della scheda esposto verso la moto: in fase PCB D1 va messo subito accanto a J2.

**Modifica del 2026-12-04 (seconda, richiesta dell'utente):** J2 diventa un morsetto a 3 poli KF301-5.0-3P (C474882, footprint LCSC):
1 = K, 2 = GND, 3 = 12V (VBAT). Il 12V arriva dal datalogger attraverso il morsetto, sempre a valle del suo P6KE18CA + 1N5822,
quindi le considerazioni sulla protezione restano valide. J1 diventa 1×4 (GND, 3V3, TX, RX).
- Controlli ripetuti: ERC 0 errori / 0 warning; netlist verificata (VBAT = C1, D2 anodo, J2.3, U1.7, U1.8).
- Rischio da ricordare: sul morsetto il 12V sta accanto alla K-line (separati dal GND centrale). Non collegare mai il 12V
  della batteria direttamente al morsetto: salterebbe la protezione del datalogger.

Revisione dello schema dopo la revisione indipendente:
- pull-up 4 × 2 kΩ (al posto di 2 × 1 kΩ);
- TVS unidirezionale SMAJ18A (al posto di SMAJ18CA);
- diodo D2 1N4148W in serie al pull-up, perché datalogger e moto si accendono in modo indipendente.

## Semaforo

| # | Controllo | Esito | Cosa significa | Rischio se ignorato | Affidabilità |
|---|---|---|---|---|---|
| 1 | ERC (controllo regole elettriche KiCad) | 🟢 0 errori, 0 warning | Nessun pin scollegato per errore, nessun conflitto tra uscite, alimentazioni dichiarate | Schema con collegamenti mancanti | Alta |
| 2 | Collegamenti vs datasheet L9637 (pag. 3, 8, 9) | 🟢 | Ogni pin collegato come da circuito ST: VS e LI a VBAT, VCC a 3,3 V, LO libero, K con pull-up | Chip che non comunica o consuma di più | Alta |
| 3 | Pin del simbolo LCSC vs datasheet | 🟢 | Numeri e nomi dei pin 1–8 identici alla tabella di pag. 3; tipi elettrici corretti a mano | Scheda saldata con pin scambiati | Alta |
| 4 | Codici LCSC (check-bom) | 🟢 | 5 codici esistenti e in stock: 3 Basic, 1 Preferred, 1 Extended (L9637D, obbligato) | Ordine bloccato o parte sbagliata | Alta (dati del 2026-11-21) |
| 5 | Ciclo di vita L9637D | 🟢 Active | Verificato dall'utente su st.com | Componente introvabile in futuro | Alta |
| 6 | Livelli 3,3 V verso l'ESP32 | 🟢 | Nessun segnale oltre 3,3 V sui GPIO: RX/TX del chip sono riferiti a VCC = 3,3 V | GPIO dell'ESP32 danneggiato | Alta |
| 7 | Soglia TX (ESP32 → L9637) | 🟡 margine minimo 140 mV | Il chip vede "alto" da 2,5 V; l'ESP32 garantisce ≥ 2,64 V (tipico 3,3 V, carico 20 kΩ) | Bit errati solo in casi estremi | Alta (calcolo su valori minimi) |
| 8 | Dissipazione pull-up R1…R4 | 🟢 | 0,089 W per resistenza (36 % di 0,25 W) anche con K sempre bassa; margine anche a 85 °C | Resistenza surriscaldata | Alta |
| 9 | Livello basso su K con pull-up della centralina | 🟡 | Solo se la centralina avesse un pull-up ≤ ~1,3 kΩ e il chip fosse al suo limite di corrente minimo, il "basso" salirebbe a ~3,4 V | La centralina non capisce i comandi | Media (pull-up della centralina Ducati non noto) |
| 10 | Livello alto su K (con D2) | 🟢 | Con batteria a 11 V la linea sale a 9,8 V: sopra la soglia del chip (5,8 V) e della centralina (7,7 V) | Bit "1" letto male | Alta |
| 11 | Ritorno di corrente verso il datalogger spento (D2) | 🟢 | D2 blocca la corrente dalla K-line verso VBAT del datalogger; regge 75 V (lavoro 14,4 V) | K-line della moto disturbata a datalogger spento | Alta |
| 12 | Forma del segnale K (SPICE) | 🟢 | Fronti ~1–1,2 µs su un bit di 96 µs; larghezza del bit deformata dello 0,03 % | Errori di comunicazione | Media (modello semplificato) |
| 13 | Capacità del TVS sulla K-line | 🟡 | Da qualche centinaio di pF a 1,5 nF (grafico pag. 4), vicino al valore di prova del datasheet ST (1,3 nF). La simulazione dice che a 10400 baud non conta | Fronti più lenti | Media (lettura da grafico) |
| 14 | Protezione TVS SMAJ18A | 🟢 | Non conduce fino a 18 V (> 14,4 V); limita i positivi a 29,2 V (< 36 V) e i negativi a circa −1 V | Chip danneggiato da ESD | Alta |
| 15 | kicad-happy | 🟢 | 0 errori; 1 avviso: J1/J2 senza codice produttore (voluto: header dell'utente). "Modulo GPS" su U1 è un falso positivo | – | Alta |

## Numeri chiave

| Grandezza | Valore |
|---|---|
| Corrente da +3V3 | ≤ 2,3 mA |
| Corrente da VBAT a riposo | ≤ 0,22 mA (+ 27 mA solo mentre K è bassa) |
| VS sul chip | 10,6 … 14,0 V (dopo il 1N5822), limite 36 V |
| Pull-up K | 500 Ω (4 × 2 kΩ 1206) da VBAT − 0,7 V (D2) |
| Fronti su K (simulati) | 1,0 µs discesa / 1,2 µs salita |
| Costo stimato componenti Extended (5 schede) | ~11,65 USD + 3 USD di montaggio |

## Proposte per i punti gialli

- **7 – Soglia TX:** nessuna modifica. Nel firmware non attivare l'open-drain sul pin TX e lasciare la forza di pilotaggio di default (o superiore).
- **9 – Pull-up centralina:** verificare sul prototipo con un oscilloscopio o un multimetro (K bassa < 3 V). Se serve, si dissaldano una o due delle R1…R4 (pull-up 667 Ω o 1 kΩ) senza rifare la scheda.
- **13 – Capacità TVS:** accettabile. Un'alternativa a bassa capacità (PESD1LIN, ~13 pF) è Extended (+3 USD a ordine): da considerare solo se il prototipo mostra problemi.

## Note per il firmware

- Usare UART1 o UART2, non UART0 (GPIO1/3): all'avvio l'ESP32 trasmette i messaggi di boot.
- Non usare per KL_TX/KL_RX i pin di boot (GPIO0, 2, 5, 12, 15) né i GPIO 6–11 (flash). Non usare per KL_TX i GPIO 34–39 (solo ingressi).
  Il pull-down interno di GPIO2/12 abbasserebbe TX sotto 2,5 V all'avvio, trasmettendo un "basso" spurio sulla K-line.
- Bus half duplex: ogni byte trasmesso torna anche su RX (eco) e va scartato.
- Fast init: TX basso 25 ms + alto 25 ms pilotando il pin come GPIO, poi si avvia la UART a 10400 baud.
- Protezione: interrompere la trasmissione se K resta bassa più di ~100 ms.
- Se manca VBAT, RX resta fisso basso (pag. 9): il firmware lo deve riconoscere come "bus assente".

## Revisione indipendente

Eseguita da un subagente con contesto pulito, solo sui file di progetto, sullo schema prima delle modifiche. Nessun errore bloccante.
La netlist esportata coincide con la descrizione; pin, livelli logici e codici LCSC sono stati confermati.

| # | Osservazione | Gravità | Esito |
|---|---|---|---|
| R1 | Pull-up 500 Ω vicino al limite di corrente minimo del chip (30 mA): con un pull-up della centralina ≤ ~1,5 kΩ, K bassa ≈ 4 V | Media | **Mitigata:** 4 × 2 kΩ, se ne possono togliere 1–2 sul prototipo; con D2 la corrente scende a 26,7 mA. Resta 🟡 (punto 9) finché non si conosce la centralina |
| R2 | R1/R2 da 1 kΩ all'83 % del nominale, senza margine a 85 °C | Media | **Risolta:** 4 × 2 kΩ al 36 % |
| R3 | TVS unidirezionale migliore contro gli impulsi negativi | Bassa | **Applicata:** SMAJ18A (C19077538) |
| R4 | A datalogger spento e moto accesa, la K-line alimenta la linea VBAT del datalogger | Bassa | **Applicata:** D2 1N4148W (C81598, Basic). L'utente conferma che le due accensioni sono indipendenti |
| R5 | TX su un pin di boot con pull-down abbasserebbe K all'avvio | Bassa | **Applicata:** nota nello schema e nelle note firmware |
| R6 | Header inseribile spostato di un pin | Bassa | Rimandata alla fase PCB (serigrafia chiara). Resistenze in serie su TX/RX non necessarie con cablaggio corto |
| R7 | Footprint nella scheda del componente diverso da quello usato; rotazione del footprint LCSC nel file CPL | Bassa | Scheda corretta. Rotazione da verificare nella fase di produzione |

**Disaccordo:** il revisore stima la capacità del TVS in "qualche centinaio di pF"; io ho letto 1–1,5 nF dal grafico. In entrambi i casi la simulazione mostra che a 10400 baud l'effetto è trascurabile.

## Limiti

- La simulazione verifica il modello, non la realtà: il driver è modellato come interruttore con limite di corrente, senza il fronte controllato del chip.
- Il pull-up interno della centralina Ducati non è noto.
- Il primo ordine è un prototipo. Collaudo:
  1. alimentare da un alimentatore con limite di corrente (50 mA);
  2. misurare VS, VCC e K a riposo (≈ VBAT − 0,7 V);
  3. con TX tenuto basso, verificare K < 1 V;
  4. infine provare la comunicazione con la moto.

## File

- Calcoli: `sim/kline_ducati749/calcoli.py` – Simulazione: `sim/kline_ducati749/kline_bus.cir` (log in `build/sim/`)
- ERC: `build/reports/erc.json` – BOM: `build/reports/bom-check.md` – kicad-happy: `build/reports/kh-schematic.txt`
