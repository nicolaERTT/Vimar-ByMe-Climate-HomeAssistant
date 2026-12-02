# Vimar By-me Climate per Home Assistant

Integrazione non ufficiale dei termostati Vimar By-me 20514 tramite l'integrazione KNX nativa di Home Assistant. Il progetto usa template YAML, senza MQTT, senza un nuovo componente custom e senza modificare il firmware dei dispositivi.

> **Stato: R2.2 candidata, sperimentale.** La precedente R2.1 è stata provata in inverno su un impianto reale. La R2.2 è stata verificata offline; il comportamento estivo e il collaudo completo della R2.2 sul bus reale restano da confermare. Non è un'integrazione ufficiale Vimar o Home Assistant, né un pacchetto HACS.

## Funzioni

- Lettura della temperatura ambiente, del setpoint e della modalità operativa dai telegrammi proprietari a quattro byte.
- Entità `climate` native per il controllo in manuale, AUTO e OFF.
- Riconoscimento della stagione dai report del termostato: `heat` in inverno e `cool` in estate. Il cambio di stagione rimane di competenza della centrale Vimar; Home Assistant non lo comanda.
- Lettura dello stato prima della scrittura, controllo dell'indirizzo sorgente e dei flag, conservazione del timer e verifica successiva alla scrittura.
- Visualizzazione del blocco energetico (`forced_off`) senza consentirne l'aggiramento tramite queste entità.
- Aggiornamento periodico e disponibilità subordinata alla freschezza dei dati.

## Come funziona tutto insieme

La centrale continua a gestire la stagione e le proprie logiche domotiche. Home Assistant diventa un'interfaccia aggiuntiva: ascolta il bus Vimar, interpreta i telegrammi proprietari e traduce i comandi delle entità Climate nel formato dei termostati.

```mermaid
flowchart TD
    C["Centrale Vimar 21509<br/>Gestione estate / inverno"]
    G["Vimar 20514<br/>Zona Giorno"]
    N["Vimar 20514<br/>Zona Notte"]
    B["Vimar 20514<br/>Zona Bagni"]
    K["BUS VIMAR / KNX"]
    C --- K
    G --- K
    N --- K
    B --- K
    K <--> I["Interfaccia KNX/IP"]
    subgraph HA["HOME ASSISTANT"]
        R["R1 stagionale<br/>9 sensori: lettura e decodifica"]
        A["R2.2 Climate<br/>3 termostati: controllo e verifica"]
        D["Dashboard<br/>Visualizzazione e comandi"]
        F["Refresh ogni 2 minuti<br/>Sole richieste di lettura"]
        R --> A
        A --> D
        D --> A
    end
    I --> R
    A --> I
    F --> I
    classDef vimar fill:#F7E5BC,stroke:#B58A36,color:#3F2B09
    classDef knx fill:#DDF2E8,stroke:#278064,color:#103C2D
    classDef ha fill:#E0F0FA,stroke:#3583B0,color:#153B57
    class C,G,N,B vimar
    class K,I knx
    class R,A,D,F ha
```

## La novità della R2.2: estate e inverno

![Anteprima illustrativa dei tre termostati nelle due stagioni](docs/termostati-stagionali.svg)

*Schema illustrativo delle schede, non screenshot di Home Assistant. Temperature di esempio; la R2.2 estiva deve ancora essere collaudata sul bus reale.*

| Funzione | 🔥 Inverno | ❄️ Estate |
| --- | --- | --- |
| Modalità manuale | `heat` | `cool` |
| Modalità automatica | `auto` | `auto` |
| Spegnimento | `off` | `off` |
| Relè attivo | `heating` | `cooling` |
| Setpoint ammesso | 5–30 °C | 10–35 °C |
| Origine della stagione | Centrale Vimar | Centrale Vimar |

Le entità Climate ricavano la stagione dal telegramma del termostato, non dalla data o dal calendario. Non modificano la stagione impostata nella centrale. Il selettore di Home Assistant ha limiti statici 5–35 °C; i comandi fuori dall'intervallo stagionale vengono rifiutati prima dell'invio.

## Ambiente di riferimento

| Componente | Riferimento |
| --- | --- |
| Home Assistant Core | 2026.11.0 |
| Termostato | Vimar 20514, firmware 14 |
| Centrale | Vimar 21509 |
| Firmware centrale analizzato offline | 6.01.000 (versione installata non attestata) |
| Connessione | Integrazione KNX nativa e interfaccia KNX/IP |

Non è stata verificata la compatibilità con altre generazioni di By-me, By-me Plus, altre versioni firmware o altre versioni di Home Assistant.

## Prima di installare: adattare gli indirizzi

**Non copiare e attivare i comandi alla cieca.** I file contengono gli indirizzi KNX e i nomi delle tre zone dell'impianto di riferimento, non valori universali:

| Zona | Indirizzo fisico del termostato | Indirizzo di gruppo | Entità Climate |
| --- | --- | --- | --- |
| Giorno | `1.0.4` | `1/4/122` | `climate.byme_giorno` |
| Notte | `1.0.39` | `1/4/130` | `climate.byme_notte` |
| Bagni | `1.0.6` | `1/4/138` | `climate.byme_bagni` |

Identificare gli indirizzi effettivi del proprio impianto tramite il progetto EasyTool, se disponibile, e il monitor KNX. Confermare i report a quattro byte e l'indirizzo del mittente mediante sole letture. Adattare coerentemente indirizzi, riferimenti dei sensori e identificativi nei template e nell'automazione. Se si cambiano gli identificativi delle entità, aggiornare anche i riferimenti della dashboard. I test originali assumono la mappatura sopra e non attestano una configurazione personalizzata.

## File del repository: quale usare?

Il progetto è modulare: **la parte che legge i dati è separata dalla parte che invia i comandi**.

| File | A cosa serve | Quando utilizzarlo |
| --- | --- | --- |
| [template_R1_stagionale_R2_2.yaml](template_R1_stagionale_R2_2.yaml) | Ricezione e interpretazione dei 9 sensori | Prima fase di una nuova installazione |
| [template_R2_2_append.yaml](template_R2_2_append.yaml) | Controllo delle 3 entità Climate | Dopo aver verificato la lettura |
| [template_ByMe_Climate_R2_2_blocco.yaml](template_ByMe_Climate_R2_2_blocco.yaml) | Unione dei due blocchi precedenti | Alternativa per aggiornare R1/R2.1 contigui |
| [automations_R2_refresh_GIA_INSTALLATA.yaml](automations_R2_refresh_GIA_INSTALLATA.yaml) | Letture periodiche KNX | Solo se manca un refresh equivalente |
| [dashboard_R2_2.yaml](dashboard_R2_2.yaml) | Tre termostati e avvisi energetici | Facoltativo |
| [LEGGIMI.txt](LEGGIMI.txt) | Istruzioni originali, limiti e rollback | Da consultare |
| [PROTOCOLLO.txt](PROTOCOLLO.txt) | Documentazione dei quattro byte | Da consultare |
| [test_offline.py](test_offline.py) | Programma di collaudo sintetico | Test offline |
| [TEST_OFFLINE.txt](TEST_OFFLINE.txt) | Risultati dei test originali | Da consultare |
| [SHA256SUMS.txt](SHA256SUMS.txt) | Impronte dei file del pacchetto originale | Controllo integrità |
| [rollback/](rollback/) | Versioni R1 e R2.1 precedenti | Confronto o ripristino |

### 1. R1 stagionale — l'ascolto dei termostati

Riceve i telegrammi KNX e produce, per ciascuna zona, tre sensori: temperatura ambiente, setpoint e modalità. Il sensore modalità conserva anche stagione, stato del relè, temporizzazione, sorgente e ultimo telegramma.

```mermaid
flowchart LR
    T["Telegramma KNX<br/>4 byte"] --> V{"Sorgente e payload<br/>validi?"}
    V -->|No| X["Ignora il report"]
    V -->|Sì| S["Decodifica R1"]
    S --> A["Temperatura<br/>ambiente"]
    S --> B["Setpoint<br/>stagionale"]
    S --> C["Modalità<br/>e attributi"]
    classDef read fill:#DDF2E8,stroke:#278064,color:#103C2D
    classDef stop fill:#FBE4E4,stroke:#B94A48,color:#681F1F
    class S,A,B,C read
    class X stop
```

Sono nove sensori in totale. Questa parte **non esegue scritture KNX**.

### 2. R2.2 Climate — il motore di controllo

Le tre entità `climate` utilizzano i sensori della R1 e consentono di richiedere modalità e setpoint. Non inviano ciecamente i comandi: ogni azione verifica lo stato effettivo del dispositivo prima e dopo la scrittura.

```mermaid
flowchart TD
    U["Richiesta da Home Assistant"] --> R["Lettura KNX dello stato reale"]
    R --> V{"Sorgente, payload, stagione,<br/>modalità e flag compatibili?"}
    V -->|No| X["STOP<br/>Nessuna scrittura"]
    V -->|Sì| W["Invio di un comando KNX a 4 byte"]
    W --> L["Attesa di 1 secondo e nuova lettura"]
    L --> P{"Risposta coerente<br/>con il comando?"}
    P -->|Sì| OK["Verifica positiva"]
    P -->|No| E["STOP<br/>Controllare il termostato<br/>Nessun reinvio automatico"]
    classDef good fill:#DDF2E8,stroke:#278064,color:#103C2D
    classDef bad fill:#FBE4E4,stroke:#B94A48,color:#681F1F
    classDef read fill:#E0F0FA,stroke:#3583B0,color:#153B57
    class OK good
    class X,E bad
    class R,W,L read
```

Protegge lo stato `forced_off`, conserva il timer, verifica la stagione e consente il setpoint solo in manuale. Un esito inatteso dopo la scrittura non implica un annullamento della scrittura: occorre controllare il dispositivo. Non esiste un lock atomico tra lettura e invio.

### 3. Blocco completo — due modalità di installazione

```mermaid
flowchart TB
    A["R1 stagionale<br/>9 sensori"]
    B["R2.2 Climate<br/>3 entità"]
    C["Blocco completo R2.2<br/>R1 + Climate"]
    A --> C
    B --> C
    classDef part fill:#E0F0FA,stroke:#3583B0,color:#153B57
    classDef full fill:#DDF2E8,stroke:#278064,color:#103C2D
    class A,B part
    class C full
```

Il file completo è l'unione dei due blocchi. Non installare tutti e tre i file: per una nuova installazione si procede per fasi; per l'aggiornamento della baseline contigua si può usare il blocco completo.

### 4. Automazione refresh — mantenere aggiornati i dati

```mermaid
flowchart TD
    A["Avvio HA oppure ogni 2 minuti"] --> B["Attesa 3 secondi"]
    B --> C["knx.read · Giorno · 1/4/122"]
    C --> D["Attesa 1 secondo"]
    D --> E["knx.read · Notte · 1/4/130"]
    E --> F["Attesa 1 secondo"]
    F --> G["knx.read · Bagni · 1/4/138"]
    G --> H["Attesa 1 secondo · Fine"]
```

Il refresh invia esclusivamente richieste di lettura. Se l'ultimo report valido non è sufficientemente recente (soglia di cinque minuti), le entità Climate risultano non disponibili secondo le condizioni del template.

Il nome del file indica che l'automazione era già installata nell'impianto di riferimento: non duplicarla. In una nuova installazione va adattata ai propri indirizzi.

### 5. Dashboard — l'interfaccia grafica

Il file è una griglia facoltativa con tre schede native e avvisi condizionali di blocco energetico. Non contiene il motore di controllo.

Per adattare le schede già esistenti, sostituire solo la configurazione della feature che elenca le modalità:

| Prima: lista fissa invernale | Dopo: modalità dell'entità |
| --- | --- |
| `off`, `heat`, `auto` | `off`, `heat` oppure `cool`, `auto` |

```yaml
features:
  - type: climate-hvac-modes
```

Quando il sensore riporta `forced_off`, la scheda di esempio mostra **⚠️ Blocco energetico attivo**. Il blocco è rispettato anche dal codice di controllo.

### 6. Documentazione, test e ripristino

- **LEGGIMI.txt:** manuale tecnico originale per l'aggiornamento, limiti noti, collaudi e rollback.
- **PROTOCOLLO.txt:** formato dei telegrammi, riscontri invernali e fonti dell'analisi stagionale.
- **test_offline.py:** analizza i template e riproduce risposte sintetiche valide e anomale; non usa il bus reale.
- **TEST_OFFLINE.txt:** conserva il rapporto del collaudo.
- **SHA256SUMS.txt:** consente di controllare l'integrità degli undici file del pacchetto originale elencati nel manifest; non comprende il README e i nuovi schemi illustrativi.
- **rollback/:** conserva R1 e R2.1 come riferimento storico; il backup personale dell'utente rimane il metodo di ripristino preferito.

## Il protocollo proprietario Vimar: quattro byte

Il formato dei report e quello dei comandi non sono identici.

### Report ricevuto dal termostato

| Byte 1 | Byte 2 | Byte 3 | Byte 4 |
| :---: | :---: | :---: | :---: |
| Modalità e flag | Setpoint raw | Bit alto temperatura + timer | Byte basso temperatura |

Il primo byte del report è suddiviso così:

| Bit 7 | Bit 6 | Bit 5 | Bit 4 | Bit 3 | Bit 2 | Bit 1 | Bit 0 |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| Relè | Terziario | Stagione | Centralizzato | M | M | M | M |
| 0x80 | 0x40 | 0x20 | 0x10 | 0x08 | 0x04 | 0x02 | 0x01 |

**M = modalità operativa**: i quattro bit bassi rappresentano il codice della modalità. Il bit 5 indica la stagione (0 = riscaldamento, 1 = condizionamento).

### Comando inviato al termostato

| | Byte 1 | Byte 2 | Byte 3 | Byte 4 |
| --- | :---: | :---: | :---: | :---: |
| Funzione | Modo + flag stagione | Valore fisso | Setpoint raw | Timer |
| 🔥 21,0 °C, inverno (esempio reale) | **22** | **33** | **160** | **0** |
| Valori esadecimali | 0x16 | 0x21 | 0xA0 | 0x00 |
| ❄️ 25,0 °C, estate (esempio candidato) | **54** | **33** | **150** | **0** |
| Valori esadecimali | 0x36 | 0x21 | 0x96 | 0x00 |

| Parametro | 🔥 Inverno | ❄️ Estate |
| --- | ---: | ---: |
| Offset del setpoint | 50 | 100 |
| OFF (byte 1 del comando) | 16 | 48 |
| Manuale | 22 | 54 |
| AUTO | 24 | 56 |
| Setpoint minimo | 5 °C | 10 °C |
| Setpoint massimo | 30 °C | 35 °C |

Decodifica del setpoint ricevuto: `(raw + offset) / 10`. Codifica del setpoint da inviare: `round(T × 10) - offset`. Gli esempi non sono comandi universali: occorre prima qualificare il dispositivo, i suoi indirizzi e lo stato reale, preservando il timer effettivo. La codifica estiva è supportata dall'analisi offline del firmware, ma non ancora dal collaudo sul bus.

Per la descrizione completa, la temperatura ambiente e i riferimenti tecnici consultare [PROTOCOLLO.txt](PROTOCOLLO.txt).

## Installazione prudente

1. Verificare che KNX sia operativo e che Home Assistant supporti i template Climate richiesti. Salvare una copia della configurazione e delle dashboard.
2. Per una prima installazione, iniziare **soltanto** con i sensori di `template_R1_stagionale_R2_2.yaml`, adattati al proprio impianto, nella configurazione `template:` esistente. Se si usa `template: !include template.yaml`, aggiungere i blocchi alla lista in quel file; non sovrascrivere gli altri template. Controllare la configurazione prima di ricaricare. Non duplicare entità già presenti.
3. Verificare in sola lettura temperatura, setpoint, modalità e stagione rispetto ai display dei termostati. Se manca un refresh equivalente, adattare e aggiungere una sola volta l'automazione contenuta in `automations_R2_refresh_GIA_INSTALLATA.yaml` alla propria configurazione delle automazioni, controllare e ricaricare. Questa automazione invia richieste di lettura, non comandi di regolazione.
4. Solo dopo esito positivo, aggiungere il blocco `template_R2_2_append.yaml`, adattato allo stesso impianto. Controllare configurazione, ricaricare Template e verificare gli stati delle entità senza comandare i dispositivi. Per chi aggiorna la baseline R1/R2.1, seguire invece la sostituzione descritta in `LEGGIMI.txt`; il blocco completo e i due blocchi separati sono alternative, non si installano insieme.
5. Facoltativamente aggiungere la scheda manuale `dashboard_R2_2.yaml`, oppure rimuovere l'elenco fisso `hvac_modes` dalle feature `climate-hvac-modes` delle schede esistenti. Conservare il resto della configurazione grafica.
6. Eseguire un solo comando controllato per volta, confrontare con il display del termostato e ripristinare il valore precedente. Non cambiare stagione soltanto per collaudare, se si rischia di disturbare l'impianto. Se una lettura o scrittura ha esito inatteso, fermarsi; non ripetere automaticamente il comando.

## Limiti noti

- Inverno: setpoint 5–30 °C. Estate: 10–35 °C. La scheda presenta limiti statici 5–35 °C; i template rifiutano i setpoint fuori dai limiti stagionali prima di scrivere.
- Il setpoint è modificabile in modalità manuale. In AUTO vale la programmazione del dispositivo.
- Sono gestiti i modi ordinari centralizzati; altri modi e flag non qualificati vengono bloccati.
- Non esiste un lock atomico tra lettura e scrittura KNX; un cambiamento concorrente durante questa finestra resta possibile.
- Le protezioni del codice non costituiscono una garanzia di sicurezza o di compatibilità con altri impianti.

## Collaudi

Riscontri storici della R2.1: comandi invernali su Giorno, riscontri di setpoint nelle altre zone e protezione `forced_off` sui Bagni. Non tutti i comandi sono stati provati su ciascuna zona. Per i dettagli vedere `LEGGIMI.txt` e `PROTOCOLLO.txt`.

### Risultati delle verifiche offline

| Categoria | Verifiche superate | Distribuzione relativa |
| --- | ---: | --- |
| Codifica e flag | 3.840 | 🟩🟩🟩🟩🟩🟩🟩🟩🟩🟩 |
| Regressione invernale | 1.536 | 🟩🟩🟩🟩 |
| Decodifica | 1.536 | 🟩🟩🟩🟩 |
| Limiti di temperatura | 1.518 | 🟩🟩🟩🟩 |
| Risposte anomale | 108 | ▪ |
| Verifica post-scrittura | 96 | ▪ |
| Stati operativi | 48 | ▪ |
| **Totale** | **8.682** | |

| Livello di verifica | Stato |
| --- | --- |
| Parsing YAML e 150 espressioni Jinja | ✅ Verificato offline |
| Test sintetici R2.2 | ✅ Superati |
| R2.1 invernale su impianto reale | ✅ Riscontri parziali documentati |
| R2.2 su Home Assistant e bus reale | ⏳ Da completare |
| Comandi estivi | ⏳ Da collaudare |

Il pacchetto originale riporta 8.682 verifiche sintetiche superate, riprodotte anche durante la preparazione di questo repository. Per rieseguirle in un ambiente Python isolato:

```bash
python -m pip install PyYAML Jinja2
python -X utf8 test_offline.py
```

Il programma non esegue Home Assistant e non genera traffico KNX reale. I risultati non sono un collaudo dell'impianto.

## Ripristino

Ripristinare la propria copia di sicurezza, controllare la configurazione e ricaricare Template. I file `rollback/` sono esempi della precedente configurazione R1/R2.1, non un backup universale. La R2.1 non supporta l'estate: in quella situazione utilizzare la centrale Vimar.

## Contributi

Sono particolarmente utili riscontri su firmware e modelli compatibili, report estivi anonimizzati, verifiche della modalità automatica e del blocco energetico. Non pubblicare credenziali, indirizzi IP privati, database EasyTool completi o immagini firmware. Nelle segnalazioni indicare la versione di Home Assistant, il modello del dispositivo, la stagione, il comando richiesto e il risultato osservato.

Il repository riguarda soltanto la gestione Climate. Non contiene il firmware Vimar, il disassemblato, la configurazione completa dell'abitazione o l'integrazione separata By-me Sync per i relè.
