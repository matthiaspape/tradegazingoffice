# Tradegazing Office

Backoffice und Buchhaltungsintegration für das geplante Prop-Trading-Einzelgewerbe von Matthias.

Repository: [matthiaspape/tradegazingoffice](https://github.com/matthiaspape/tradegazingoffice) · Standardbranch: `main`.

## Tradegazing Office Desk

Das lokale Desk verbindet Controlling und Projektmanagement. Aus dem Aunerio-Desk übernommen, mit dem Tradegazing-Bug-Board und den originalen Tradegazing-Logos ergänzt. Eigene SQLite-Datenbank und Zugangsschlüssel; keine übernommenen Missions-/Researchbestände.

**Controlling** steht vor **Projektmanagement**. Fleet Control ist die Startseite. Office-Mission 8 verbindet die vorhandene M650-VPS-Health mit der Office-Oberfläche: VPS-Rahmen, Flottenkarten und beide Detailseiten. Der gemeinsame [Office Desk auf 43120](http://127.0.0.1:43120/) ist nach ausdrücklicher Nutzerfreigabe aktiviert; auch die vorhandene Mac-App öffnet diesen Einstieg. Hostdaten und die native Kontoaufnahme der FTMO-Demo-Flotte NOVA (Margin-Effizienz V10) sind angebunden. Fiktive Beispiele sind über den Demomodus erreichbar. Unter **Projektmanagement** liegen [Mission Log](http://127.0.0.1:43120/missions), Context Core, [Bug Board](http://127.0.0.1:43120/bugs) und Legal & Lizenzen. [Anschluss und genaue Grenzen](TradegazingOfficeDesk/docs/FLEET_INTEGRATION.md).

Office-Mission 9 behebt OFFICE-BUG-0031 im regulären Desk: erfolgreiche Abrufe lesen ohne zusätzliche Office-Cachefrist, langsame Abrufe werden begrenzt nachgeholt und beim Zurückkehren aktualisiert sich die Ansicht sofort. 17 gezielte Tests, vier Browserabläufe, Typecheck und Build bestanden. Dreamteam bestätigt die Frischekorrektur; die historische M9-Entscheidung CHANGES_REQUESTED 4/5 nennt die damalige Nachweislücke OFFICE-BUG-0034. Mission 10 behebt OFFICE-BUG-0034 mit einem echten React-Unmount-Test, sechs wirksamen Negativkontrollen und portabler Browserauflösung; Dreamteam APPROVED 4/4. [Cleanup-Prüfung](TradegazingOfficeDesk/docs/FLEET_CLEANUP_TEST.md). [Frischevertrag und Belege](TradegazingOfficeDesk/docs/FLEET_FRESHNESS.md).

Office-Mission 11 behebt OFFICE-BUG-0030/0032/0033 im regulären Desk: Demokurven enden beim erklärten Equitywert, Sitzungsablauf verlangt bewussten Reload und beide Detailseiten zeigen Frische, Datenquelle und VPS-Verbindung getrennt. 14 Statusfälle sowie sechs Cleanup-Abläufe mit sechs Negativkontrollen, Typecheck und Build bestanden. Dreamteam APPROVED 5/5; neuer Stand auf 43120 aktiviert. [Prüfung und Grenzen](TradegazingOfficeDesk/docs/mission-11/VALIDATION.md).

Office-Mission 12 behebt OFFICE-BUG-0035 am gemeinsamen Testserver (Dreamteam APPROVED 4/4): belegte Ports werden über Vites Bind-/Retry-Logik umgangen. Beide Browserläufe bestehen gleichzeitig mit 14 Statusfällen, sechs Cleanup-Abläufen und sechs Negativkontrollen; Produkt und regulärer Betrieb bleiben unverändert. [Parallelprüfung](TradegazingOfficeDesk/docs/mission-12/VALIDATION.md).

Office-Mission 13 hat den Mac-Autostart für den gemeinsamen Desk regulär eingerichtet (Dreamteam APPROVED 5/5). `./desk autostart` richtet einen eigenen Benutzer-LaunchAgent mit Wiederanlauf nach Prozessende ein; danach gewollten Stop/Start über `./desk stop`/`./desk launch` führen. Die vorhandenen VPS-Aufgaben sind nach dem tatsächlichen Systemneustart bereits automatisch gestartet. [Neustartbetrieb und Grenzen](TradegazingOfficeDesk/docs/operations/AUTOSTART.md).

Beide Bereiche verwenden den gemeinsamen Rahmen mit originaler Tradegazing-CI, responsiver Navigation sowie Hell- und Dunkelmodus. Das [gemeinsame UI/UX-Konzept](docs/TradegazingOfficeDeskUX.md) beschreibt auch die späteren Ausbaustufen. Die [klickbare Designvorschau](design/tradegazing-office-desk/index.html) hält den früheren Entwurf fest.

[Office-Mission 7](http://127.0.0.1:43120/missions?mission=7) verbindet das Design aus Office-Mission 6 mit Collector und VPS-Health aus Tradegazing-Mission 650 in einem [gemeinsamen Konzept](docs/FleetControlGemeinsamesKonzept.md). Die [klickbare Vorschau](design/fleet-control-unified/index.html) zeigt VPS-Karten mit verschachtelten Flottenkarten sowie VPS-/Flottendetails und Hell/Dunkel. Projektmanagement und Folgeplanung liegen im Tradegazing Office. Die Vorschau verwendet fiktive Werte; die native Healthquelle ist inzwischen im oben beschriebenen M8-Desk angebunden. Dreamteam: **CHANGES_REQUESTED, C1–C3 bestanden, C4/C5 offen**; acht nicht hohe Befunde im Office-Bug-Board zurückgestellt, darunter die Health-Aufbewahrungsgrenze und Demo-Direktlinks im EA-losen Zustand. [Prüfung und Grenzen](docs/FleetControlGemeinsamesReview.md) · [Einordnung und Quellen](ArchitekturDraft.md)

Start, MCP/CLI, Datenablage und Prüfbelege: [TradegazingOfficeDesk/README.md](TradegazingOfficeDesk/README.md). Auf diesem Mac: `cd TradegazingOfficeDesk` und `./desk launch`; die Abhängigkeiten, Einrichtung und der Build müssen vorhanden sein. Die lokale Projektmanagement-Laufzeit ist Node.js 24+ mit React/vinext und SQLite.

Arbeitsweise seit Nutzerauftrag vom 04.11.2026: Neue Aufgaben erhalten automatisch eine thematische Mission; abgeschlossene Zwischenstände werden zeitnah committet. Nach fachlichem Abschluss folgen geordnetes Cleanup, finaler Commit/Push und administrativer Missionsabschluss. Details und Grenzen stehen in [AGENTS.md](AGENTS.md) und im [Missionsworkflow](TradegazingOfficeDesk/docs/MISSION_WORKFLOW.md).

![Tradegazing Office Desk – Fleet Control mit Beispieldaten](TradegazingOfficeDesk/docs/screenshots/fleet-control-demo.png)

## Fleet Control Desk

Erster Konzept- und Designstand vom 04.11.2026 für ein privates Trading Journal zur Kontrolle von Flotten-EAs und ihren Strategievarianten. Die klickbare Designstudie zeigt Flottenübersicht, Varianten, Risiko, Journal, Analyse und Betriebsdaten in Space-Glass-Optik. Alle Handelsdaten sind fiktiv.

![Fleet Control Desk – Flottenübersicht](design/fleet-control-desk/desktop-preview.png)

- [HTML-Vorschau](design/fleet-control-desk/index.html): nach dem Checkout im Browser öffnen; kein Build oder Backend erforderlich.
- [Editierbare Entwurfsquelle](design/fleet-control-desk/fleet-control-desk.html), [Flottendetail](design/fleet-control-desk/fleet-detail-preview.png) und [mobile Risikoansicht](design/fleet-control-desk/mobile-preview.png).
- [Produkt- und Kennzahlenkonzept](docs/FleetControlDeskKonzept.md), [technische Datengrundlage](docs/references/FLEET_CONTROL_DESK_TECHNISCHE_GRUNDLAGE.md) und [Review-/Prüfbelege](docs/FleetControlDeskReview.md).

Die vorhandenen 39 Browserprüfungen und das unabhängige Dreamteam-Konzeptreview sind dokumentiert. Die historische Reviewentscheidung ist `CHANGES_REQUESTED`; nachfolgende Präzisierungen sind keine neue unabhängige Abnahme. Hosting, Collector und Liveanbindung sind noch nicht eingerichtet. Der Entwurf und die Projektgrundlagen wurden aus dem bisherigen Arbeitsordner übernommen; dessen Git-Historie gehört nicht zu diesem neuen Repository.

Backoffice und Trading Journal bleiben Architektur-/Designentwürfe. Das lokale Projektmanagement ist implementiert; daraus folgt keine Einrichtung von Bank-, Buchhaltungs-, Mail- oder MT5-Integrationen und keine Freigabe steuerlicher Regeln.

## Einstieg

- [ArchitekturDraft.md](ArchitekturDraft.md): Zielbild, Entscheidungen, Bank-/Mailanbindung, Tool-Skizze, steuerliche Prüfbereiche, Risiken und Umsetzungsschritte.
- [AGENTS.md](AGENTS.md): Arbeitsregeln für neue Entwicklungssessions und Pflege der Projektunterlagen.
- [DashboardPlan.md](docs/DashboardPlan.md): späteres privates Dashboard als Web-/App-Variante, Fünf-Minuten-Monitoring auf dem Windows-VPS und Login-Entwurf.
- [FleetControlDeskKonzept.md](docs/FleetControlDeskKonzept.md): Konzept vom 04.11.2026 für das private Flotten-EA-Journal „Fleet Control Desk“, Kennzahlen, Detailansichten und Space-Glass-Design. [Review und Prüfbelege](docs/FleetControlDeskReview.md) halten die unabhängige Konzeptprüfung und ihre Grenzen fest. Der grafische Draft verwendet fiktive Daten; keine Liveanbindung.

## Geplante Architektur

```text
FYRST BASE -------- EUR-Bankfeed -------+
                                       v
Wise Business ----- EUR-Bankfeed ---> sevdesk Pro ---> DATEV / Kanzlei
      |
      +-- USD/GBP/FX: berechtigte API oder Auszugsimport
                                       |
                                  Accounting-MCP <--> ChatGPT / gewählter Client
                                                           |
ALL-INKL Geschäftspostfach <---------- Mail-MCP <------------+
```

Wise → FYRST ist eine Umbuchung zwischen eigenen Geschäftskonten und keine zweite Einnahme. Die Steuerlogik wird anhand tatsächlicher Verträge vom Steuerberater freigegeben.

## Nächster fachlicher Schritt

Zuerst die Vertrags-/Steuerregeln und die vollständige Fremdwährungskette prüfen: USD-Payout → Wise-Bestand → FX/Gebühr → EUR-Umbuchung → sevdesk → DATEV-Testimport. Der direkte Wise-Lesezugriff für ein deutsches Profil ist offen; ein gewöhnlicher API-Token garantiert diesen Zugriff nicht.

Danach folgen ein lesender Accounting-/Mail-MVP und kontrollierte Entwürfe. Es gibt noch keine festgelegte Programmiersprache, Laufzeit oder Testanweisung.

Als spätere Ausbaustufe ist ein privates Dashboard gewünscht. Für das mögliche spätere Szenario drei VPS mit je drei MT5-Instanzen wird direkter iOS-/Mac-App-Zugriff auf lokale lesende VPS-APIs empfohlen. Der Transport ist offen: VPN oder öffentliches HTTPS mit Geräteautorisierung. Optional verschlüsselt der VPS Datenpakete für öffentliche Geräteschlüssel; private Entschlüsselungsschlüssel verbleiben in der geschützten Geräteablage. Mehrgerätezugriff und Wiederherstellung sind dabei noch zu klären. Auf Nutzerentscheidung verzichten wir auf Certificate/Public-Key-Pinning. Für Messpakete sind JSON und bei Bedarf GZIP vorgeschlagen, ZIP eher für Exporte. Die VPS sammeln alle fünf Minuten auch bei geschlossener App; die App führt die Ansichten zusammen. ALL-INKL bleibt Mailanbieter und optionaler Kandidat für zentrale Sammlung oder Webansicht. Nur Matthias soll Zugriff erhalten: widerrufbare Geräte-/API-Berechtigungen bei direktem Zugriff, Passkeys als Empfehlung für eine Web-/zentrale Anmeldung. Varianten und Login sind noch nicht umgesetzt oder abschließend ausgewählt. Handelsergebnis, genehmigter Payout, tatsächlicher Geldeingang und gebuchte Einnahme werden getrennt dargestellt. Umsetzung und Bereitstellung sind noch nicht gestartet.

## Daten und Zugänge

Dieses Repository enthält Quellcode, Dokumentation und bereinigte Beispiele. Zugangsdaten, echte Kontoauszüge, Rechnungen, persönliche Verträge und Laufzeitdaten werden in einer getrennten geschützten Ablage verwahrt. Die `.gitignore` unterstützt diese Trennung, ersetzt aber keine Prüfung vor jedem Commit.

Backoffice-Grundlagen: 03.10.2026; Fleet-Control-Desk-Konzept und lokales Office-Projektmanagement ergänzt am 04.11.2026. Ausführliche Quellen und offene Punkte stehen in den verlinkten Unterlagen. Eine produktive Backoffice-/Tradinganbindung und deren Produktionslaufzeit sind weiterhin offen.

### Fleet Control · Journal und Archivreserve

Der neue [Office-Leseanschluss](TradegazingOfficeDesk/docs/FLEET_INTEGRATION.md) verwendet ein serverseitig gefiltertes Journal und zeigt die Archivreserve bei knapper Kapazität an. Die getrennte Installation der Reader ist Voraussetzung für die Aktivierung.
