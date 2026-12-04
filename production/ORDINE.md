# Ordine JLCPCB – kline_ducati749

Generato il 2026-12-04 14:58 da `tools/jlc_export.py`. Commit: `a8fc200`

## File da caricare

| File | Dove |
|---|---|
| `kline_ducati749-gerber.zip` | Add gerber file |
| `kline_ducati749-bom.csv` | PCB Assembly → BOM |
| `kline_ducati749-cpl.csv` | PCB Assembly → CPL |

## PCB

| Opzione | Valore | Note |
|---|---|---|
| Base material | FR-4 | |
| Layers | 2 | |
| Dimensions | 15.0 × 20.0 mm | dal bordo scheda; JLC le rilegge dal Gerber: devono coincidere |
| PCB Qty | 5 | scelta dell'utente (2026-12-04): minimo d'ordine |
| Product type | Industrial/Consumer electronics | |
| PCB thickness | 1.6 mm | |
| PCB color | Green | economico, compatibile con Economic PCBA |
| Surface finish | **HASL lead-free** | scelta dell'utente; il passo più fine è 1,27 mm (U1), ENIG non serve. Attenzione: altre finiture fanno passare il montaggio a Standard PCBA (2026-12-04: 43 € invece di circa 19 € per l'ordine completo) |
| Outer copper weight | 1 oz | |
| Via covering | Tented | |
| Mark on PCB | **Remove mark** se costa poco, altrimenti lasciare a JLC | scelta dell'utente: sulla scheda non c'è uno spazio dedicato, quindi senza "Remove mark" JLC stampa il numero dove vuole (magari sopra le scritte; non è un problema elettrico) |

## PCB Assembly

| Opzione | Valore |
|---|---|
| PCBA type | Economic |
| Assembly side | Top |
| PCBA Qty | **2** (minimo JLC; le altre 3 schede arrivano nude) |
| Tooling holes | Added by JLCPCB |
| Confirm parts placement | Yes |

## Componenti

- Montati da JLC: 9 posizioni, 5 righe di BOM.
- Da saldare a mano (senza codice LCSC): J1
- Non montati (DNP): J2
- Rotazioni corrette automaticamente: nessuna

## Controlli durante l'ordine

- [ ] Pagina dei componenti: nessun componente mancante o sostituito, stock sufficiente (`tools/jlc_parts.py check-bom --qty 2`; stima Extended per 2 schede: ~6,5 USD).
- [ ] Anteprima di posizionamento: pin 1 e polarità di: **D1, D2, U1**.
- [ ] Costo degli Extended coerente con il report `build/reports/bom-check.md`.
- [ ] Le dimensioni lette da JLC coincidono con 15.0 × 20.0 mm.

Le regole e i prezzi di JLC cambiano: se qualcosa nel modulo non corrisponde a questa checklist, fermati e chiedi.

## Come devono apparire nell'anteprima di posizionamento JLC

Scheda vista dal lato componenti, con il morsetto (3 fori grandi) in alto, come in `kline_ducati749-top.png`:

| Componente | Posizione corretta |
|---|---|
| **U1** (L9637D, SO-8) | in basso a destra; il **pallino del pin 1 in basso a sinistra** del chip (pin 1 = RX, verso C2/J1) |
| **D1** (SMAJ18A, grande, sotto il pin "K") | la **banda del catodo a sinistra**, sotto il foro "K" |
| **D2** (1N4148W, piccolo, sotto il pin "12V") | la **banda del catodo a sinistra**, verso D1; anodo a destra, sotto il foro "12V" |
| R1–R4, C1, C2 | non hanno verso: basta che ogni componente stia sui suoi pad |

Se un componente appare ruotato (pallino o banda dalla parte sbagliata), correggilo nell'anteprima con i tasti di rotazione,
annota qui sotto di quanti gradi, e fermati a chiedere se non è chiaro.

## Note specifiche di questa scheda

- **Scheda molto piccola (15 × 20 mm).** Se per il montaggio JLC chiede un pannello o dei bordi di servizio (edge rails),
  accetta la loro proposta e annota il costo; se il modulo chiede di scegliere tra opzioni che non capisci, fermati e chiedi.
- **J2 (morsetto KF301-5.0-3P, C474882) è DNP:** JLC non lo monta e non lo spedisce. Se ne vuoi uno con l'ordine,
  aggiungilo a parte al carrello LCSC.
- **J1 (header 1×4)** non è nella distinta: lo saldi tu (faccia sotto, saldatura dal lato sopra, pad quadrato = GND).
- Superficie consigliata: **HASL lead-free**. Il componente a passo più fine è U1 (1,27 mm): ENIG non serve.

## Registro dell'ordine

- Data: 2026-12-04
- Numero d'ordine:
- Opzioni finali: 5 PCB, 2 assemblate (Economic PCBA), HASL lead-free; circa 19 € (PCB + montaggio) + spedizione EuroPacket 9 €
- Correzioni di rotazione fatte nell'anteprima (riportarle in `tools/jlc_rotations.csv`): nessuna. Anteprima di posizionamento controllata dall'utente: U1, D1 e D2 corretti
