# Fleet Control mit getrenntem Live- und Historienabruf

Office-Mission 22. Der M650-Leser liegt in einem separaten Arbeitsstand. Die
versionierte [Änderung](current-history.patch) wird dort auf eine isolierte
Kopie der M650-App angewendet. Sie ändert die Python-Dateien des Lesers und
Mac-Backends. Die Aktivierung der produktiven Laufzeiten ist gesondert freigegeben.

- `GET /v1/current?part=desk` liefert den Konto- und Flottenstand am neuesten
  nativen Kontozeitpunkt. Offene Positionen stammen aus genau dieser Aufnahme.
  Varianten, Pools und Heartbeat sind an dieselbe aktive Sitzung gebunden.
- `GET /v1/current?part=health` liefert die jüngsten VPS-Messfenster und die
  bestehenden Statushinweise. Das Mac-Backend puffert beide aktuellen Teile
  unabhängig voneinander.
- `GET /v1/history?hours=24|168` liefert die vollständigen verfügbaren
  Chartpunkte des Fensters. `&after=<cursor>` liefert geänderte Punkte und
  Löschungen (`null`). Ein unbekannter, fensterfremder oder verdrängter
  Cursor liefert einen neuen vollständigen Stand mit `reset=true`.
  Das jüngste native Equity-Original pro Fünf-Minuten-Fenster bleibt als
  Dezimalstring erhalten. Der Leser berücksichtigt verspätet angenommene
  Originalsätze, Korrekturen und das Aufbewahrungsfenster. Hostfenster können
  sich nachträglich ändern und werden bei gleicher Zeitfenster-ID ersetzt.
  Die Cursor und die letzten zwölf Chartstände je Zeitfenster liegen im
  Leserspeicher. Nach einem Reader-Neustart erfolgt ein neuer Vollabruf.
- Office lädt die Historie separat, sobald eine Ansicht ihren Chart braucht.
  Positionshistorie und Issues nutzen weiterhin den vorhandenen Ereignis-Cursor
  und werden nur im Flottendetail angefordert. Office bindet den Chart-Cursor
  zusätzlich an die aktuelle Einsatzzuordnung. Ändert sie sich, wird das
  angeforderte Fenster vollständig für die neue Zuordnung geladen. Die vorhandenen M650-Routen
  `/v1/desk`, `/v1/health`, `/v1/source-status` und `/v1/events` bleiben für
  bestehende Verbraucher verfügbar.

## Isoliert vorbereiten und prüfen

In einer lokalen Kopie der M650-App mit `fleet_desk/` und ihren eingebundenen
Vendor-Modulen zuerst `git apply --check /absoluter/pfad/current-history.patch`
und dann `git apply /absoluter/pfad/current-history.patch` ausführen. Den Test
aus demselben Arbeitsverzeichnis direkt aufrufen, damit `fleet_desk` aus der
gepatchten Kopie importiert wird:

```sh
PYTHONPATH="$PWD" python3 -B /absoluter/pfad/test_fleet_sync.py
```

Die Office-Prüfungen laufen mit `./desk typecheck`, `./desk test` und
`./desk build`. Der Browserfall `tests/fleet-history-browser.cjs` benutzt
eine isolierte Vorschau und synthetische Antworten.

Bei einer freigegebenen Aktivierung passt der neue VPS-Reader zuerst, danach
das Mac-Datenbackend und danach der Office-Build. Die bestehenden
Collector-Datenbanken, Aufbewahrungsregeln und MT5-Prozesse werden für diese
Änderung weiterverwendet. Die Patch-Anwendbarkeit gegen die konkreten
staging-Kopien gehört zur Vorbereitung dieser Aktivierung.


## Produktiver Betrieb ab 25.11.2026

Auf Nutzerfreigabe wurde Build `6e40574f5585` in der Reihenfolge VPS-Reader,
Mac-Datenbackend und Office Desk aktiviert. Der reguläre authentisierte
Office-Abruf lieferte NOVA und VPS-Health als aktuell und nativ. Die
NOVA-Beobachtung war von 21:37:46 MEZ, die VPS-Messung von 21:38:04 MEZ.
Der erste Sieben-Tage-Abruf lieferte 1.790 Equity-Punkte und 1.988
Health-Fenster in 3,54 Sekunden. Der unmittelbar folgende Cursor-Abruf
enthielt keine geänderten Punkte und lieferte 161 Byte in 2,32 Sekunden.
Dies ist die Betriebsquittung der betroffenen Schnittstellen.
Die Review-Restpunkte und Rückrollpfade stehen in
[Office-Mission 22](http://127.0.0.1:43120/missions/22fca50c-fdbb-4483-b15f-96cf5595bf73).

## MT5-Slots in der VPS-Prozessliste

Office-Mission 23 ergänzt am M650-Collector mit dem
[Slot-Patch](mt5-slot-display.patch) ein numerisches Feld aus dem
gemessenen MT5-Programmpfad. Zum Beispiel wird `MetaTrader 5 Slot1` zu
`Slot 1`. Ist im Pfad kein Slot erkennbar, zeigt die Prozessliste
„Slot unbekannt“. Die strikte EA-/Kontozuordnung bleibt ein eigener
Status. Der Desk erhält nur den Slot und keine Programmpfade.

Der Patch wird nach `current-history.patch` in einer isolierten Kopie
angewendet. Prüfen mit `PYTHONPATH="$PWD" python3 -B
/absoluter/pfad/test_mt5_slot_display.py`. Die produktive Anzeige
benötigt den aktualisierten Office-Build und einen Health-Weg, der
den MT5-Pfad lesen darf. Der VPS-Reader reicht das zusätzliche Feld im
bisherigen Health-Format weiter.

Unter `LOCAL SERVICE` hat der Windows-Collector im produktiven
Dienstkontext keinen Zugriff auf den MT5-Programmpfad (OFFICE-BUG-0046).
Der bestehende SSH-Lesezugang kann ihn ermitteln. Der
[Mac-Patch](mt5-slot-mac-ssh.patch) ergänzt deshalb ausschließlich den
aktuellen Health-Abruf. Windows sendet die Slotnummer, PID und native
Startzeit. Der Mac ergänzt den Slot nur bei identischer Prozessinstanz.
Der Programmpfad bleibt auf Windows. Nach einem Fehler der Zusatzabfrage
bleiben die übrigen Health-Daten verfügbar. Der Mac-Patch setzt auf
`current-history.patch` auf und benötigt eine gesondert freigegebene
Aktivierung des Mac-Datenbackends.

Seit 26.11.2026 nutzt der reguläre Mac-Datenleser diesen SSH-Leseweg
für die Slotanzeige. Nach freigegebenem Neustart des Mac-Datenbackends
lieferte der authentisierte Office-Abruf für die Hostmessung von
09:44:48 MEZ **Slot 1** und VPS-Health als aktuell.
[Betriebsbeleg in Office-Mission 23](http://127.0.0.1:43120/missions/6069e4c6-e882-48c9-ac49-4d1ef17c96d2)

## Verlässlicher Hintergrundabruf des aktuellen Stands

Office-Mission 24 (OFFICE-BUG-0031). Der Mac-Hintergrundabruf rief den
aktuellen Flotten- und Health-Stand in einem festen 300-s-Takt ab und
erneuerte nur, wenn seit dem letzten Abruf 300 s vergangen waren. Hatte
eine Office-Anfrage dazwischen abgerufen, übersprang der Takt eine Runde;
der Flottenstand alterte bis etwa 10 Minuten. Fehlschläge wurden ohne Log
verworfen und erst nach weiteren 300 s wiederholt.

Der [Patch](current-refresh.patch) setzt auf `mt5-slot-mac-ssh.patch` auf.
Der Hintergrundabruf wartet jetzt genau bis zur nächsten Fälligkeit
(nach einem Fehlschlag 30 s). Jeder Fehlschlag steht mit Teil und Ursache,
ohne Schlüssel, im datierten Reader-Log. Prüfen mit
`PYTHONPATH="$PWD" python3 -B /absoluter/pfad/test_current_refresh.py`.

## Collector-Wiederanlauf und schnelle aktuelle Flottenabfragen

Office-Mission 26, OFFICE-BUG-0048 und OFFICE-BUG-0049. Der Collector
brach beim Schreiben des Quellstatus mit einer SQLite-Sperre ab. Windows
war für einen Neustart nach Fehlern nicht konfiguriert. Der
Flottenleser nutzte bei vier Abfragen die Konto-ID aus dem
Eindeutigkeitsindex und durchsuchte große Teile der Konto-Historie
mehrmals. Auf dem VPS entfielen rund 2,21 von 2,28 Sekunden des
Current-Abrufs bei normaler Last auf diese vier Abfragen. Bei der Störung
wuchs die Zahl der Reader-Threads auf 332 und der Mac-Abruf erreichte
sein 12-Sekunden-Limit.

Der [Patch](monitoring-recovery.patch) baut auf dem bisherigen
M650-Patchstand auf. Der Collector wiederholt einen Schreibdurchlauf
nach `SQLITE_BUSY` oder `SQLITE_LOCKED` nach fünf Sekunden. Bereits
committete Importe bleiben erhalten. Bei einer Sperre zwischen
Segmentcommit und Exportquittung wird der Import idempotent
wiederholt und die Quittung nachgetragen. Bei einem fehlerhaften
Prozessende startet der Collector-Launcher den Prozess bis zu dreimal
im Minutenabstand erneut. Ein reguläres Prozessende oder der letzte
Fehlercode beendet den Launcher.
Der Installer setzt zusätzlich die Wiederanlaufeinstellungen für die
Collector-Aufgabe. Im nativen VPS-Test reichten diese Einstellungen
allein für einen Python-Exitcode 1 nicht aus.
[Microsoft-Dokumentation zur Windows-Aufgabeneinstellung](https://learn.microsoft.com/en-us/powershell/module/scheduledtasks/new-scheduledtasksettingsset?view=windowsserver2025-ps)

Der Collector legt die SQLite-Indizes beim Start in einer Transaktion
auch für vorhandene Archive an. Sie beschleunigen die Suche nach
Kontostand, zeitgleicher Aufnahme und Manifest. Der Reader verwendet
für Pools, Varianten und Heartbeat einen Index auf der aktiven
Quellsitzung und bildet die Hilfsmenge einmal je Konto. Im lokalen synthetischen Test mit
120.000 Originalen und sechs parallelen Anfragen sank die längste
Laufzeit von 3,88 auf 0,31 Sekunden. Vollständige Antworten waren identisch.

Im gepatchten M650-Arbeitsordner

```sh
PYTHONPATH="$PWD" python3 -B /absoluter/pfad/test_monitoring_recovery.py -v
PYTHONPATH="$PWD" python3 -B /absoluter/pfad/test_fleet_sync.py -v
python3 -B -m unittest discover -s tests -p test_retention.py -v
pwsh -NoProfile -File /absoluter/pfad/test_collector_recovery.ps1
```

Nach Betriebsfreigabe
[`activate-monitoring-recovery.ps1`](activate-monitoring-recovery.ps1)
im Staging-Verzeichnis des VPS ausführen. Dazu gehören die vier
aktualisierten Python-Dateien `__main__.py`, `collector.py`, `retention.py`,
`projection.py`, `scripts/run-collector.cmd` als `run-collector.cmd`
mit Windows-Zeilenenden, `await-indexes.py`,
`enable-collector-recovery.ps1` und `manifest.json`. Das Manifest enthält
den geprüften Commit und die SHA-256-Werte je Dateiname unter
`baseline` und `patched`. Für `baseline` werden Zeilenenden zu LF
normalisiert, für `patched` werden die übertragenen Bytes verwendet.

Das Aktivierungsskript prüft die beiden konkreten Aufgaben und die
installierten Dateiversionen. Es sichert die Ausgangsdateien und
die Collector-Aufgabenregistrierung, stoppt beide Aufgaben und
ersetzt auch den Launcher unter `C:\FleetDesk\app\run-collector.cmd`.
Nach dem Start des Collectors wartet es auf die transaktionale
Indexmigration und startet den Reader. Die reguläre Office-Übersicht
liefert die Betriebsprobe. Die Option für den Scheduler wird als Teil
der Aktivierung über [`enable-collector-recovery.ps1`](enable-collector-recovery.ps1)
gesetzt.

Bei einer fehlgeschlagenen Aktivierung die bisherigen Python-Dateien
einschließlich Launcher und die gesicherten Collector-Aufgabeneinstellungen vor dem Wiederanlauf
zurücksetzen. Die zusätzlichen Indizes sind mit dem bisherigen Reader
kompatibel. Sie enthalten keine eigenen fachlichen Daten.

Am 29.11.2026 wurde Commit `10c9747` nach ausdrücklicher Nutzerfreigabe
in einzeln rücksetzbaren Schritten aktiviert. Der Collector startete
um 15:19:20 MEZ, die drei Indizes lagen vor dem Reader-Start um
15:19:30 MEZ vor. Der erste native Flottenabruf dauerte 1,36 Sekunden.
Um 15:19:52 MEZ meldete Fleet Control VPS-Health, NOVA und Aurora als
aktuell. Der unabhängige Review R3 bestand C1 bis C4. Die
Gesamtentscheidung blieb wegen des automatischen Rollbackpfads
CHANGES_REQUESTED (OFFICE-BUG-0051, MITTEL). Die Rücksetzdateien und
die vorherige Collector-Aufgabenregistrierung liegen im Windows-Staging
unter `office-m26-10c9747-20261129T141749Z/rollback`.
[Office-Mission 26](http://127.0.0.1:43120/missions/6b3ea735-0ae2-4d35-93db-90040e4d95c6)

### Office-Mission 28 · Archivbereinigung im Collector

Der [Folgepatch](incremental-retention.patch) setzt auf dem Stand von
Mission 26 auf. Beide Quellen erhalten bei jedem Poll zuerst Gelegenheit
zum Import. Anschließend bearbeitet der Collector einen Teil der täglichen
Sieben-Tage-Bereinigung. Er löscht je Datenbanktransaktion höchstens 128
Originale, zwei Rohsegmente, 64 Quarantäneeinträge und 128 Lieferungen mit
ihren Quittungen. Die Cursorgrenze wird zusammen mit den Originalen
fortgeschrieben. Die Dateibereinigung blättert durch jeweils 16 Quittungen
und prüft weiterhin Verzeichnis, Dateigröße und Änderungszeit. Bei einem
Neustart ermittelt der Collector die verbleibende Arbeit aus dem Archiv.

SQLite verwendet frei gewordene Seiten für neue Importe. Das vollständige
`VACUUM` entfällt. Beim natürlichen Zurücksetzen des abgeschlossenen
Schreibjournals begrenzt SQLite dessen zurückbehaltene Größe auf 16 MiB.
Ein aktiver Leser kann die Wiederverwendung verzögern. Die
Importgrenze berücksichtigt weiterhin die tatsächlichen Archivdateien
und die 24 MiB Reserve. Der Collector legt vier zusätzliche Altersindizes
beim Start an. Die Codeänderungen betreffen `fleet_desk/__main__.py`,
`collector.py`, `retention.py` und `vendor/telemetry.py`. Den Patch nach der
Übernahme des gebundenen Vendor-Quellstands anwenden. Unter Speicherdruck
gibt SQLite pro Poll bis zu 128 freie Seiten an das Dateisystem zurück.
Die reguläre Größenprüfung umfasst alle physischen Archivdateien.

Ein bestehendes Archiv ohne inkrementellen Auto-Vacuum-Modus braucht
einmalig ein Wartungsfenster. Nur den Collector anhalten und das
[Migrationsskript](prepare-retention-archive.py) mit dem Archivpfad und
einem neuen privaten Sicherungspfad auf demselben Volume ausführen. Es
sichert einen konsistenten SQLite-Stand, stellt das Archiv innerhalb
einer SQLite-Transaktion um und aktiviert den WAL-Modus für den Betrieb.
Während des Umbaus können Flottenabfragen warten. Die vier Code-Dateien
als gemeinsamen Stand installieren und den Collector starten. Für einen
Code-Rückbau das aktuelle Archiv beibehalten, damit seit dem Start
eingegangene Lieferungen erhalten bleiben. Das Dateiformat und die
zusätzlichen Indizes sind mit dem vorherigen Collector kompatibel.

Der [Lasttest](test_incremental_retention.py) verwendet ausschließlich
synthetische Daten und die reguläre Poll-Methode. Aus dem gepatchten
M650-Arbeitsverzeichnis ausführen:

```sh
PYTHONPATH="$PWD:$PWD/tests" python3 -B /absoluter/pfad/test_incremental_retention.py -v
```

[Office-Mission 28](http://127.0.0.1:43120/missions/851ea616-f273-4d36-8f4d-a0dce561dbed)

Am 30.11.2026 wurde `3628a99` nach Nutzerfreigabe auf dem VPS
aktiviert. Die vorherige Bereinigung war beim Stop des Collectors um
17:25 MEZ abgeschlossen. Die SQLite-Sicherung liegt im privaten
Staging unter `office-m28-3628a99/history-before.sqlite`, die vorherigen
Programmdateien unter `office-m28-3628a99/code-before`. Eine temporäre
Sperre beim Wechsel des Journalmodus erforderte einen erneuten Versuch.
Die Archivumstellung war um 17:27:31 abgeschlossen. Der Collector
startete um 17:27:46. Der Reader lief durch. Die normale Office-Übersicht
zeigte um 17:32:14 VPS-Health, NOVA (Messung 17:31:17) und Aurora
(Messung 17:30:40) als aktuell.

Der lokale Lasttest mit 841 MiB Spitzenbelegung und 901 Polls nahm in
jedem Poll Pakete beider Quellen an. Der längste Poll dauerte 24 ms.
Ein separater Grenztest belegte den Wiederanlauf nach der Budgetsperre
bei gleichbleibendem Limit. Claude gab die drei Kriterien in Review
`511d821d4b17479bb0f08acbc7c64fbc` frei. Paket-SHA-256
`5813142c53b6c5458dc35d9917597d019312267a7a4c79f6703202d61eb29bf1`.
