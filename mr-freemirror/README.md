# MR FreeMirror for Freenet 0.6.0
English and Italian are available in the plugin language selector. The reader edition uses the site language. The separate Public Agent signs automatic editions after activation on the Mac.

Autore: Riccardo Marino · Progetto indipendente · GPL-2.0-or-later
Versione 0.6.0 • Abbinamento tramite HTTPS, invio manuale o automatico degli ultimi 1–20 articoli, verifica del nodo e storico. La sincronizzazione parte in pausa. Richiede MR FreeMirror Agent sul dispositivo con il nodo locale. Il codice viene salvato solo come impronta in WordPress. Per disconnettere il dispositivo usa Revoca e metti in pausa. L’Agent locale 0.6.0 non invia in rete pubblica. Il Public Agent 0.6.0 separato può farlo dopo l’attivazione.


An independent WordPress plugin for curating a lightweight text edition of public posts. A companion script runs on the publisher’s machine and uses the official fdev CLI. No endorsement by Freenet is implied.

## Prova in WordPress

1. Carica lo ZIP da Plugin → Aggiungi plugin → Carica plugin. Attiva e apri Strumenti → MR FreeMirror for Freenet con un amministratore. Usa prima un ambiente di prova.
2. Scegli fino a 20 articoli pubblici, salva la selezione, apri Anteprima e controlla i testi. Scarica index.html. La selezione salvata conserva solo gli ID sul sito. La disinstallazione elimina questa impostazione sul singolo sito.
3. Controlla i diritti e il contenuto prima di distribuire. I filtri di paywall e le restrizioni di terze parti potrebbero non applicarsi al testo originale. Escludi articoli riservati, dati personali e materiale a pagamento. Ricontrolla la selezione dopo ogni modifica.

## Laboratorio Freenet locale

Installa Freenet e fdev 1.0 seguendo https://freenet.org/build/manual/publish-a-website/ . Estrai anche una copia dello ZIP sul computer. Usa una porta libera e un profilo dedicato. In un terminale separato, da una cartella di laboratorio nuova, esegui

    mkdir cfg storage
    freenet local --config-dir "$PWD/cfg" --data-dir "$PWD/storage" --ws-api-port 17510 --skip-load-from-network

Verifica che il nodo sia in modalità local. Una porta locale da sola non garantisce l'isolamento. Con un nodo in modalità network si distribuiscono dati sulla rete pubblica. Lascia aperto il terminale. Da un secondo terminale, nella cartella che contiene index.html e mr-freemirror, esegui

    fdev website init example-lab
    sh mr-freemirror/publish.sh publish example-lab 17510 index.html

Apri l'indirizzo restituito sostituendo la porta 7509 con 17510. Per aggiornare, sostituisci index.html con il nuovo download e usa

    sh mr-freemirror/publish.sh update example-lab 17510 index.html

Conserva una copia protetta della chiave fuori da WordPress. Non allegarla allo ZIP. Non rigenerarla per gli aggiornamenti. L'operazione non ritira copie già distribuite.

## Automazione facoltativa

Sul computer che esegue WP-CLI, dalla radice WordPress, il comando wp freemirror export scrive su standard output la selezione salvata aggiornata. Con nodo e fdev disponibili sulla stessa macchina, dopo la prima pubblicazione puoi eseguire

    sh wp-content/plugins/mr-freemirror/publish.sh update example-lab 17510 --wp

Non si avviano attività pianificate all'attivazione. Nessuna chiave va salvata nella directory pubblica. Non abilitare l'automazione con contenuti riservati. Se la selezione diventa vuota il comando si ferma e l'ultima edizione rimane disponibile.

## Limiti e verifiche

Edizione testuale, interfaccia italiana e inglese, un sito per installazione. I blocchi complessi e gli shortcode possono essere omessi. Niente immagini, collegamenti attivi, commenti, account, backup o replica grafica. Limite prudenziale di 3 MB di HTML prima della compressione.


## 0.3.1 · WordPress migration

Install and activate mr-freemirror/mr-freemirror.php on a single site. Activation copies and verifies the previous settings before retiring the legacy plugin. Remove the inactive legacy copy only after verification. Do not uninstall the old copy first. Each user's language preference transfers on first use. Old admin bookmarks and the sync action used by Agent 0.2.0 remain supported. New clients should send mrfm_sync. The WP-CLI command remains wp freemirror export.

Installare e attivare il nuovo pacchetto prima di eliminare quello precedente. La nuova cartella è mr-freemirror e le opzioni usano il prefisso mrfm_. La migrazione conserva abbinamento, selezione, piano, stato e storico. La preferenza della lingua passa al nuovo formato al primo accesso. L’agent 0.2.0 continua a funzionare.

## 0.4.0 · Badge
Tools → MR FreeMirror → Badge. Enter the public contract ID only. No private keys. Enable the automatic footer or place a shortcode in the theme, avoiding both in the same position. The project link is optional. Public verification dates are manual, independent of the local sync. After changing contract ID save again to confirm a new date. QR generation uses Kazuhiko Arase’s bundled MIT implementation (QR-LICENSE.txt). Clicking the badge opens Freenet’s browser gateway. No availability polling.
 
Strumenti → MR FreeMirror → Badge. Usa solo l’ID pubblico. Attiva il footer oppure inserisci lo shortcode. Il QR si genera nel browser solo in modalità estesa. Aggiorna la data manualmente dopo ogni controllo remoto, anche quando cambi edizione. Il badge progetto richiede un link HTTPS. Per rimuovere i badge disattiva entrambe le opzioni del footer e rimuovi gli shortcode.
 
- [mr_freemirror_badge]
- [mr_freemirror_badge variant="minimal" theme="dark" size="small" lang="it"]
- [mr_freemirror_badge variant="extended" qr="1" credit="1" lang="en" size="large"]
- [mr_freemirror_badge variant="project"]
 
0.6.0 — Riccardo Marino · SenzaDistanza.it
Badge settings now come exclusively from the site's WordPress options. Before upgrading a customized 0.5.0 deployment, open Tools → MR FreeMirror → Badge and save the current settings once. Leave the old plugin installed until saved. Replace the plugin in place, never uninstall it. API v1 remains compatible with Public Agent 0.5.1 and 0.6.0. New sites start without a badge. Set an automatic plan and authorize public delivery separately on the Mac. Copies may persist.
Prima di aggiornare un sito 0.5.0 con badge preimpostati, apri Strumenti → MR FreeMirror → Badge e salva i valori già visibili. Sostituisci il plugin senza disinstallarlo. Il plugin esistente resta compatibile con l’agente 0.6.0. Per un nuovo sito abilita il piano automatico e autorizza separatamente l’invio pubblico sul Mac. Le copie possono persistere.
