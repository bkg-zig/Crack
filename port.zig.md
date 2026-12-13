Ich würde Crack nicht einfach Datei für Datei nach Zig übersetzen. Der sinnvolle Port ist eine **native Zig-Implementierung der Analyse-Engine**, während wir zunächst die vorhandenen Workflows, Prompts und Ausgabeformate kompatibel halten.

Wichtig ist die Trennung: Was ist fachliche Logik, was ist Python-Orchestrierung und was ist nur KI-Anbieter-Anbindung? Sonst portieren wir am Ende Python-Altlasten in Zig und nennen das Fortschritt.# Crack: Zig-Portierungsplan

**Ziel:** `Crack` wird zu einem eigenständigen nativen Zig-Programm. Die sechs Analysen bleiben fachlich erhalten. Python wird langfristig nicht mehr zur Laufzeit benötigt.

Repository: [untouched-dev/Crack](https://github.com/untouched-dev/Crack?utm_source=chatgpt.com)

## **1. Was tatsächlich portiert werden muss**

Der aktuelle Stand hat zwei Ebenen:

- `src/crack/`: die zusammengeführte Python-Implementierung mit CLI, Runner und sechs Analysemodulen.
- `ch02` bis `ch18`: die ursprünglichen Kapitel-Workflows und Lehrbeispiele. Diese sind laut Projektdokumentation eigenständige Lehrmaterialien und sollen nicht verändert werden.

Die sechs Analysebereiche:

1. Product Intent
2. Git History
3. Schema
4. Interfaces
5. Architecture
6. Backend

Gemeinsame Infrastruktur:

- CLI und Argumentverarbeitung
- Repository-Crawler
- Git-Historienanalyse
- Dateifilter und `.gitignore`-Regeln
- Prompt-Verarbeitung
- JSON- und YAML-Parsing
- LLM-Anbindung
- Wiederholungen und Fehlerbehandlung
- Caching
- Markdown- und HTML-Rendering
- Ausgabeorganisation und Gesamtindex

Die Prompts unter `src/crack/analyses/*/prompts/` bleiben zunächst unverändert. Sie enthalten einen wesentlichen Teil des fachlichen Verhaltens.

## **2. Zielarchitektur in Zig**

Vorgeschlagene Struktur:

```

crack-zig/
├── build.zig
├── build.zig.zon
├── src/
│   ├── main.zig
│   ├── cli/
│   │   ├── args.zig
│   │   └── commands.zig
│   ├── core/
│   │   ├── repository.zig
│   │   ├── crawler.zig
│   │   ├── filters.zig
│   │   ├── git.zig
│   │   ├── prompt.zig
│   │   ├── llm.zig
│   │   ├── cache.zig
│   │   ├── retry.zig
│   │   ├── json.zig
│   │   ├── markdown.zig
│   │   ├── render.zig
│   │   └── runner.zig
│   ├── providers/
│   │   ├── provider.zig
│   │   ├── anthropic.zig
│   │   ├── openai.zig
│   │   └── gemini.zig
│   └── analyses/
│       ├── product_intent.zig
│       ├── git_history.zig
│       ├── schema.zig
│       ├── interfaces.zig
│       ├── architecture.zig
│       └── backend.zig
├── prompts/
│   └── ...
└── tests/
    ├── crawler.zig
    ├── filters.zig
    ├── git.zig
    ├── parser.zig
    ├── cache.zig
    └── integration.zig

```

Die konkrete Dateiaufteilung ist ein Entwurf, keine bereits implementierte Struktur.

## **3. Portierungsphasen**

### **Phase 0: Python-Referenz einfrieren**

Vor dem ersten Zig-Code:

- aktuellen `main`-Commit festhalten
- Python-Version und Abhängigkeiten dokumentieren
- vorhandene Tests und Fixtures erfassen
- Beispiel-Repositorys für reproduzierbare Analysen festlegen
- Referenzausgaben für alle sechs Analysen erzeugen
- Prompt-Dateien und ihre Prüfsummen erfassen

**Abnahmekriterium:** Wir haben eine überprüfbare Referenz, gegen die der Zig-Port verglichen werden kann.

Keine Referenz, kein belastbarer Kompatibilitätsnachweis. Ein erstaunlich oft ignoriertes Detail.

### **Phase 1: Fundament**

Zuerst die nicht-KI-abhängige Infrastruktur:

- CLI
- Pfadverwaltung
- Repository-Erkennung
- Dateisystemzugriff
- Crawler
- Dateifilter
- `.gitignore`-Kompatibilität
- Größenlimits
- deterministische Dateireihenfolge

Wichtig: Der Crawler darf nicht einfach nur Dateiendungen sammeln. Er muss die bisherigen Filterregeln, Ausschlüsse und Größenlimits reproduzieren.

**Tests:** identische Dateilisten zwischen Python und Zig für dieselben Test-Repositories.

### **Phase 2: Git-Analyse und Datenverarbeitung**

- Git-Log und Commit-Metadaten
- Branches und Dateiveränderungen
- JSON-Parser
- YAML-Parser
- Markdown-Verarbeitung
- Mermaid-Extraktion
- Prompt-Template-Ersetzung

Git zunächst über das vorhandene Git-CLI ausführen. Eine eigene Git-Implementierung wäre ein unnötiges Nebenprojekt.

**Tests:** identische normalisierte Datenstrukturen und Prompt-Eingaben.

### **Phase 3: LLM-Schicht**

Eine gemeinsame Provider-Schnittstelle:

- Anthropic
- OpenAI
- Gemini

Anforderungen:

- HTTP-Kommunikation
- API-Key ausschließlich aus Umgebungsvariablen
- Provider- und Modellkonfiguration
- Token-Limits
- Fehlerbehandlung
- Retry-Strategie
- Antwortvalidierung
- Hash-basiertes Response-Caching

Das vorhandene Cache-Verhalten muss erhalten bleiben: Schlüssel aus Provider, Modell und Prompt.

Provider-spezifische Funktionen dürfen nicht in den Analysemodulen landen.

**Tests:** Mock-HTTP-Server, Fehlerantworten, ungültiges JSON, Timeouts, Cache-Treffer und Cache-Ausfälle. Keine echten API-Kosten für Unit-Tests.

### **Phase 4: Rendering und Runner**

- gemeinsamer Analyse-Runner
- Markdown-Ausgabe
- HTML-Rendering
- Mermaid-Blöcke
- HTML-Escaping
- Übersichtsseite für `crack all`
- Fehler einzelner Analysen dürfen andere Analysen nicht abbrechen

Das bisherige Ausgabeformat bleibt zunächst kompatibel:

`crack-output/<repo>/<analysis>/index.md`

und

`crack-output/<repo>/<analysis>/index.html`

**Abnahmekriterium:** Python- und Zig-Ausgaben sind strukturell vergleichbar. Dynamische oder nicht deterministische Modellantworten werden separat behandelt.

### **Phase 5: Sechs Analysemodule**

Portierungsreihenfolge:

| Reihenfolge | Modul          | Schwerpunkt                           |
| ----------- | -------------- | ------------------------------------- |
| 1           | Git History    | Git-Daten und historische Entwicklung |
| 2           | Schema         | Datenmodelle und Migrationen          |
| 3           | Interfaces     | API-Oberflächen und Ablaufverfolgung  |
| 4           | Backend        | Sechs Backend-Schichten               |
| 5           | Architecture   | Services und Integrationen            |
| 6           | Product Intent | Produktlogik und Reverse Engineering  |

Die Reihenfolge priorisiert Module, bei denen sich Datenverarbeitung und Ergebnisse relativ gut isolieren lassen.

Jedes Modul erhält:

- eigene Datenstrukturen
- eigene Prompt-Dateien
- definierte Ein- und Ausgaben
- isolierte Tests
- einen Integrationstest gegen die Python-Referenz

### **Phase 6: Python vollständig ablösen**

- alle sechs Analysen laufen nativ
- keine Python-Runtime
- keine PocketFlow-Abhängigkeit
- keine Python-Skripte im Produktionspfad
- native ausführbare Binaries
- reproduzierbare Builds
- Linux und Windows als erste Plattformziele

Die ursprünglichen Kapitelverzeichnisse bleiben unangetastet.

## **4. Technische Leitentscheidungen**

| Bereich      | Entscheidung                                                                   |
| ------------ | ------------------------------------------------------------------------------ |
| Sprache      | Zig                                                                            |
| Speicher     | explizite Allocators                                                           |
| HTTP         | Zig-Standardbibliothek, nach Versionsprüfung                                   |
| Git          | vorhandenes Git-CLI                                                            |
| JSON         | `std.json`                                                                     |
| YAML         | eigene begrenzte Lösung oder geprüfte Bibliothek                               |
| Markdown     | zunächst gezielte Kompatibilität statt vollständiger CommonMark-Neuentwicklung |
| HTML         | eigener Renderer                                                               |
| Cache        | Dateien und SHA-256                                                            |
| Parallelität | zunächst sequenziell, später kontrollierte Worker                              |
| Build        | `zig build`                                                                    |

Bei YAML und Markdown ist besondere Vorsicht angebracht: Die Python-Version verwendet `PyYAML` und `markdown-it-py`. Eine kleine selbstgeschriebene Teilmenge darf nicht stillschweigend als vollständiger Ersatz ausgegeben werden.

## **5. Qualitätssicherung**

Die wichtigste Regel: Nicht nur prüfen, ob der Zig-Code kompiliert. Prüfen, ob er dasselbe tut.

Ich würde drei Testebenen einführen:

**Ebene A: Unit-Tests**

- Filterregeln
- Pfadnormalisierung
- Hashing
- Parsing
- Prompt-Ersetzung
- HTML-Escaping

**Ebene B: Differentialtests**

Python und Zig erhalten exakt dieselben Eingaben.

Verglichen werden:

- gefundene Dateien
- sortierte Dateilisten
- Git-Daten
- Prompt-Inhalte
- normalisierte Analyseergebnisse
- Markdown- und HTML-Struktur

**Ebene C: End-to-End**

Alle sechs Analysen laufen gegen ein festes Test-Repository mit Mock-LLM.

Erst wenn diese Tests bestehen, wird ein Modul als portiert markiert.

## **6. Was ausdrücklich nicht passieren darf**

- Prompts beim Portieren unbemerkt verändern.
- Python-Logik vereinfachen und das als Kompatibilität bezeichnen.
- Alle sechs Module gleichzeitig portieren.
- KI-Antworten als deterministische Testergebnisse behandeln.
- Fehlende Bibliotheksfunktionen durch ungetestete Eigenimplementierungen ersetzen.
- Die Kapitelverzeichnisse umbauen.
- Python entfernen, bevor die sechs Zig-Analysen nachweislich funktionieren.

## **7. Definition of Done**

Port abgeschlossen

- Sechs Analysen nativ implementiert
- CLI kompatibel
- Crawler-Differentialtests bestanden
- Git-Historien-Differentialtests bestanden
- Prompt-Kompatibilität nachgewiesen
- Drei LLM-Provider implementiert
- Cache kompatibel
- Markdown- und HTML-Ausgabe geprüft
- `crack all` funktioniert
- Fehlerisolierung funktioniert
- Linux-Build erfolgreich
- Windows-Build erfolgreich
- Keine Python-Runtime erforderlich

## **Meine Empfehlung**

**Nicht mit dem LLM-Client anfangen. Mit dem Crawler.**

Der Crawler bestimmt, welche Informationen überhaupt in die KI gelangen. Wenn der Zig-Port dort andere Dateien findet, sind sämtliche späteren Analyseergebnisse potenziell anders. Das wäre ein ziemlich teurer Weg, um einen Port zu bauen, der nur denselben Namen trägt.

Der erste konkrete Meilenstein sollte deshalb sein:

**Zig-Crawler mit vollständiger Verhaltenskompatibilität zum Python-Crawler, inklusive Differentialtests.**

Danach Git, Parser, Provider und Analysemodule.

Das ist ein inkrementeller Port mit messbaren Fortschritten statt einer großen Umschreibungswette.&#x20;
