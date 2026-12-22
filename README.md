# YouLoad

Interfaccia grafica per [yt-dlp](https://github.com/yt-dlp/yt-dlp), scritta in Python e Tkinter, con coda di download, temi e qualità configurabile.

> `>> YouLoad // fedor design`

## Funzionalità

- **Coda di download:** aggiungi più link e scaricali in sequenza.
- **Tre formati:** MP3, MP4 o BEST (la scelta predefinita di yt-dlp).
- **Qualità MP4:** risoluzione 444p, 720p o 1080p, a 24 o 30 FPS.
- **Split capitoli:** crea anche un file separato per ogni capitolo del video.
- **Frammenti paralleli:** numero di thread regolabile (16 di default).
- **Tre temi:** ASCII arancio/giallo, Scuro e Chiaro.
- **Avanzamento e registro:** barra di progresso, stato e output di yt-dlp in tempo reale.
- **Salvataggio automatico:** impostazioni e coda vengono ripristinate al riavvio.

## Requisiti

| Componente | A cosa serve |
|---|---|
| Python 3.6 o successivo, con Tkinter | Eseguire l'applicazione |
| [yt-dlp](https://github.com/yt-dlp/yt-dlp) nel `PATH` | Scaricare (obbligatorio) |
| [ffmpeg](https://ffmpeg.org/) nel `PATH` | MP3, MP4 e split capitoli (consigliato anche per BEST) |

Non servono librerie Python aggiuntive: il programma usa solo la libreria standard.

## Installazione

**Windows**

```bash
winget install yt-dlp
winget install ffmpeg
```

**macOS** (Homebrew)

```bash
brew install yt-dlp ffmpeg python-tk
```

**Linux** (Debian/Ubuntu)

```bash
sudo apt install python3-tk ffmpeg pipx
pipx install yt-dlp
```

## Avvio

```bash
python YouLoad.v1.py
```

Su macOS e Linux usa `python3`. All'avvio, in alto a destra, viene indicato se yt-dlp e ffmpeg sono stati trovati.

## Utilizzo

1. Incolla un link nel campo **LINK** (o premi **INCOLLA**).
2. Premi **AGGIUNGI** o `Invio`.
3. Scegli la cartella in **SALVA IN** (di default `Downloads`).
4. Seleziona formato e opzioni.
5. Premi **AVVIA CODA**. Con **STOP** interrompi il download in corso e il resto della coda.

Per rimuovere un elemento selezionalo e premi **RIMUOVI**, oppure fai doppio clic. **SVUOTA** cancella tutta la coda.

### Stati della coda

| Simbolo | Significato |
|---|---|
| `[ ]` | In attesa |
| `[>]` | In corso |
| `[+]` | Completato |
| `[!]` | Errore |
| `[-]` | Saltato o interrotto |

Premendo di nuovo **AVVIA CODA** vengono ripresi gli elementi in attesa, in errore e saltati.

## Note

- **Limiti di qualità:** risoluzione e FPS sono preferenze. Se non esiste un formato compatibile, viene ignorato prima il limite FPS e, come ultima risorsa, anche quello di risoluzione.
- **Playlist:** un link che contiene una playlist può scaricarla per intero.
- **Nomi dei file:** `titolo.estensione`. I capitoli diventano `001 - Titolo capitolo.estensione`.
- **Thread:** corrisponde all'opzione `-N` di yt-dlp e ha effetto solo sui download a frammenti.

## Configurazione

Le preferenze e la coda sono salvate in `~/.youload_config.json` (su Windows nella cartella utente). Elimina il file per tornare ai valori predefiniti.

## Risoluzione dei problemi

- **yt-dlp o ffmpeg "MANCANTE":** controlla che siano nel `PATH`, poi riavvia l'applicazione.
- **Download che falliscono all'improvviso:** aggiorna yt-dlp (`winget upgrade yt-dlp`, `brew upgrade yt-dlp` o `pipx upgrade yt-dlp`).
- **`No module named tkinter`:** installa il pacchetto Tkinter per la tua versione di Python.

## Avvertenza

Scarica solo contenuti che hai il diritto di scaricare, nel rispetto del diritto d'autore e dei termini di servizio dei siti.
