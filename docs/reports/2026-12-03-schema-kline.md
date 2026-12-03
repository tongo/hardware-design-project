# Report verifica schema – kline_ducati749 v0.1

Data: 2026-12-03 – Blocco: unico (transceiver K-line + protezione + connettori) – Fase: schema elettrico

## Semaforo

| # | Controllo | Esito | Cosa significa | Rischio se ignorato | Affidabilità |
|---|---|---|---|---|---|
| 1 | ERC (controllo regole elettriche KiCad) | 🟢 0 errori, 0 warning | Nessun pin scollegato per errore, nessun conflitto tra uscite, alimentazioni dichiarate | Schema con collegamenti mancanti | Alta |
| 2 | Collegamenti vs datasheet L9637 (pag. 3, 8, 9) | 🟢 | Ogni pin collegato come da circuito ST: VS e LI a VBAT, VCC a 3,3 V, LO libero, K con pull-up | Chip che non comunica o consuma di più | Alta |
| 3 | Pin del simbolo LCSC vs datasheet | 🟢 | Numeri e nomi dei pin 1–8 identici alla tabella di pag. 3; tipi elettrici corretti a mano | Scheda saldata con pin scambiati | Alta |
| 4 | Codici LCSC (check-bom) | 🟢 | 4 codici esistenti e in stock: 2 Basic, 1 Preferred, 1 Extended (L9637D, obbligato) | Ordine bloccato o parte sbagliata | Alta (dati del 2026-11-21) |
| 5 | Ciclo di vita L9637D | 🟢 Active | Verificato dall'utente su st.com | Componente introvabile in futuro | Alta |
| 6 | Livelli 3,3 V verso l'ESP32 | 🟢 | Nessun segnale oltre 3,3 V sui GPIO: RX/TX del chip sono riferiti a VCC = 3,3 V | GPIO dell'ESP32 danneggiato | Alta |
| 7 | Soglia TX (ESP32 → L9637) | 🟡 margine minimo 140 mV | Il chip vede "alto" da 2,5 V; l'ESP32 garantisce ≥ 2,64 V (tipico 3,3 V, carico 20 kΩ) | Bit errati solo in casi estremi | Alta (calcolo su valori minimi) |
| 8 | Dissipazione pull-up R1//R2 | 🟢 | 0,21 W per resistenza (83 % di 0,25 W) solo se K resta bassa per sempre (guasto firmware); 0,10 W in uso normale | Resistenza surriscaldata | Alta |
| 9 | Livello basso su K con pull-up della centralina | 🟡 | Se la centralina avesse un pull-up ≤ ~1,5 kΩ e il chip fosse al limite di corrente minimo (30 mA), il "basso" salirebbe a ~4 V | La centralina non capisce i comandi | Media (pull-up della centralina Ducati non noto) |
| 10 | Forma del segnale K (SPICE) | 🟢 | Fronti ~1,1 µs su bit di 96 µs; larghezza bit deformata dello 0,06 % | Errori di comunicazione | Media (modello semplificato) |
| 11 | Capacità del TVS sulla K-line | 🟡 | ~1–1,5 nF (grafico pag. 4), poco sopra il valore di prova del datasheet ST (1,3 nF). La simulazione dice che a 10400 baud non conta | Fronti più lenti | Media (lettura da grafico) |
| 12 | Protezione TVS | 🟢 | Non conduce fino a 18 V (> 14,4 V); limita a 29,2 V (< 36 V del chip) | Chip danneggiato da ESD | Alta |
| 13 | kicad-happy | 🟢 | 0 errori; 1 avviso: J1/J2 senza codice produttore (voluto: header dell'utente). "Modulo GPS" su U1 è un falso positivo | – | Alta |

## Numeri chiave

| Grandezza | Valore |
|---|---|
| Corrente da +3V3 | ≤ 2,3 mA |
| Corrente da VBAT a riposo | ≤ 0,22 mA (+ 28 mA solo mentre K è bassa) |
| VS sul chip | 10,6 … 14,0 V (dopo il 1N5822), limite 36 V |
| Pull-up K | 500 Ω (2 × 1 kΩ 1206) |
| Fronti su K (simulati) | 1,1 µs salita / 1,1 µs discesa |
| Costo stimato componenti Extended (5 schede) | ~11,65 USD + 3 USD di montaggio |

## Proposte per i punti gialli

- **7 – Soglia TX:** nessuna modifica. Nel firmware non attivare l'open-drain sul pin TX e lasciare la forza di pilotaggio di default (o superiore).
- **9 – Pull-up centralina:** verificare sul prototipo con un oscilloscopio o un multimetro (K bassa < 3 V). Se servisse, si toglie R2 (pull-up 1 kΩ) senza rifare la scheda.
- **11 – Capacità TVS:** accettabile. Un'alternativa a bassa capacità (PESD1LIN, ~13 pF) è Extended (+3 USD a ordine): da considerare solo se il prototipo mostra problemi.

## Note per il firmware

- Usare UART1 o UART2, non UART0 (GPIO1/3): all'avvio l'ESP32 trasmette i messaggi di boot.
- Evitare per KL_TX/KL_RX i pin di boot (GPIO0, 2, 5, 12, 15), i GPIO 6–11 (flash) e, per KL_TX, i GPIO 34–39 (solo ingressi).
- Bus half duplex: ogni byte trasmesso torna anche su RX (eco) e va scartato.
- Fast init: TX basso 25 ms + alto 25 ms pilotando il pin come GPIO, poi si avvia la UART a 10400 baud.

## Revisione indipendente

Eseguita da un subagente con contesto pulito, solo sui file di progetto. Nessun errore bloccante. La netlist esportata coincide con la descrizione; pin, livelli logici e codici LCSC sono stati confermati.

| # | Osservazione | Gravità | Esito / proposta |
|---|---|---|---|
| R1 | Pull-up 500 Ω vicino al limite di corrente minimo del chip (30 mA): con un pull-up della centralina ≤ ~1,5 kΩ, K bassa ≈ 4 V | Media | Coincide con il punto 9. **Proposta:** 4 × 2 kΩ 1206 Basic (C17944) = 500 Ω, con la possibilità di toglierne una o due sul prototipo (667 Ω / 1 kΩ) senza parti nuove |
| R2 | R1/R2 all'83 % del nominale: sopra 70 °C le 1206 vanno declassate (a 85 °C margine nullo) | Media | **D'accordo.** Con 4 × 2 kΩ ogni resistenza dissipa 0,104 W (41 %) nel caso peggiore. In più, un controllo nel firmware: stop se K resta bassa > 100 ms |
| R3 | Un TVS unidirezionale (SMAJ18A, C19077538, Preferred) protegge meglio dagli impulsi negativi (la K-line non va mai sotto 0 V) | Bassa | **D'accordo**, stesso footprint e prezzo: da confermare con l'utente |
| R4 | Con la moto accesa e il datalogger spento, la K-line alimenta debolmente la linea VBAT del datalogger attraverso il pull-up e può "caricare" il bus | Bassa | Dipende da come è alimentato il datalogger. Soluzione: un diodo 1N4148W (C81598, Basic) in serie al pull-up |
| R5 | TX su un pin di boot con pull-down (GPIO2/12) potrebbe abbassare K all'avvio | Bassa | Già nelle note firmware (nessun pin di boot); da aggiungere anche nello schema |
| R6 | Header inseribile spostato di un pin: 12 V su linee sbagliate | Bassa | Fase PCB: scritte chiare in serigrafia. Resistenze in serie su TX/RX non necessarie con cablaggio corto |
| R7 | La scheda del componente indicava un footprint diverso da quello usato; nel file CPL va controllata la rotazione del footprint LCSC | Bassa | Scheda corretta. La rotazione si controlla nella fase di produzione |

**Disaccordo:** il revisore stima la capacità del TVS in "qualche centinaio di pF"; io ho letto 1–1,5 nF dal grafico. In entrambi i casi la simulazione mostra che a 10400 baud l'effetto è trascurabile.

## Limiti

- La simulazione verifica il modello, non la realtà: il driver è modellato come interruttore con limite di corrente, senza il fronte controllato del chip.
- Il pull-up interno della centralina Ducati non è noto.
- Il primo ordine è un prototipo. Collaudo: alimentare da un alimentatore con limite di corrente (50 mA), misurare VS, VCC e K a riposo (≈ VBAT), poi provare la comunicazione con la moto.

## File

- Calcoli: `sim/kline_ducati749/calcoli.py` – Simulazione: `sim/kline_ducati749/kline_bus.cir` (log in `build/sim/`)
- ERC: `build/reports/erc.json` – BOM: `build/reports/bom-check.md` – kicad-happy: `build/reports/kh-schematic.txt`
