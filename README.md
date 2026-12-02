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

## File del repository

| File | Funzione |
| --- | --- |
| `template_ByMe_Climate_R2_2_blocco.yaml` | Blocco completo: nove sensori e tre entità Climate |
| `template_R1_stagionale_R2_2.yaml` | Sola ricezione e decodifica dei report |
| `template_R2_2_append.yaml` | Entità Climate e comandi protetti |
| `automations_R2_refresh_GIA_INSTALLATA.yaml` | Automazione di lettura all'avvio e ogni due minuti; il nome indica che era già presente nell'impianto originale |
| `dashboard_R2_2.yaml` | Scheda grafica opzionale con i tre termostati e avvisi energetici |
| `LEGGIMI.txt` | Procedura originale di aggiornamento R1/R2.1, limiti e rollback |
| `PROTOCOLLO.txt` | Formato dei telegrammi e fonti dell'analisi |
| `test_offline.py` | Collaudo sintetico dei template |
| `TEST_OFFLINE.txt` | Rapporto del collaudo originale |
| `SHA256SUMS.txt` | Impronte dei file del pacchetto originale |
| `rollback/` | Blocchi R1 e R2.1 originali, utili per confronti e ripristino di quella configurazione |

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
