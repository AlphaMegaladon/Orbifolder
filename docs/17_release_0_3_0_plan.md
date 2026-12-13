# Arbeitsplan für Orbifolder v0.3.0

**Aktualisierung vom 13. Dezember 2026.** Der [Bericht zu 0.3.0](20_release_0_3_0.md) enthält den erreichten Umfang und die verbleibenden Grenzen. Die folgende Darstellung dokumentiert den damaligen Stand.

Stand 11.12.2026 auf Basis von v0.2.0. Das Ziel ist, eine katalogisierte Geometrie in Python auszuwählen, die zulässigen Eich-Shifts und Wilsonlinien zu bestimmen und daraus ein geprüftes 4D-Spektrum zu berechnen. Dafür braucht es korrekte Eicheinbettungen für Rototranslationen, geklärte Regeln für gekoppelte Wilsonlinien und einen aus Python zugänglichen Geometriekatalog. Ein schneller Eichalgebra-Vorfilter ist ein eigener Versuch mit offenem Ausgang. Die Referenzfälle können als erster Schritt bereits in v0.2.1 aufgenommen werden.

**Fortschritt in 0.2.1.** Die [C++-Referenzen](evidence/affine_z2xz2_cpp_020.json)
liegen vor. Für reine Drehungen gilt jetzt die [Vorprüfung der Wilsonphasen](19_physikalische_vorpruefung.md).
Die folgenden Befunde und Reproduktionsbeispiele zu 0.2.0 beschreiben den
historischen Ausgangspunkt. Die Erweiterung auf affine Generatoren bleibt offen.

## Ausgangslage

Die beiden C++-Kataloge beschreiben dieselben 138 räumlichen Geometrien in 17 Punktgruppen. Bei 60 haben alle Twistgeneratoren verschwindende Translation, bei 78 besitzt mindestens einer eine Verschiebung. Über SUSY E₈×E₈, SUSY Spin(32)/ℤ₂ und non-SUSY SO(16)×SO(16) ergibt das **180 bereits erprobte Paare und 234 weitere zu prüfende Paare**. Für den non-SUSY-Zweig verwendet v0.2.0 das Eltern-Eichgitter `E8xE8` mit dem zusätzlichen Witten-Generator. Eine räumliche Geometrie-ID soll über alle drei Theorien dieselbe Geometrie bezeichnen. Die Verschiebung gehört zu dieser ID.

Im Lauf `shared_pure_rotations_020` stimmten auf allen 180 Paaren die einfachen Eichfaktoren, die U(1)-Anzahl, die masselosen und tachyonischen Feldzahlen und die Anomalieentscheidung der Standardeinbettung mit der jeweiligen C++-Referenz überein. Je Paar lieferten außerdem zwei strukturiert gezogene Einbettungen ein Spektrum. Von den 120 Zufallsspektren je Theorie bestanden 120, 120 bzw. 106 das nachgelagerte Konsistenzzertifikat. Diese Stichproben sind der Ausgangspunkt für die Erweiterung.

## 1. Referenzen sichern und Rototranslationen einbetten

Rust verarbeitet rationale Generatortranslationen bereits bei Raumgruppenoperationen und Fixorten. Vor der Eicheinbettung liefert v0.2.0 für nichtverschwindende Generatortranslationen `UnsupportedEmbedding`. Als Erstes die bestehenden C++-Beispiele mit Originaleingabe, Geometrie-ID, Eingabe- und Referenzhash als portable Regressionen erfassen. Die Feldzahlen sind `spectrum.field_count` des jeweiligen C++-Exports. [Raumgruppenprüfung](05_geometry_verification.md#bewusste-abdeckungsgrenzen) · [Einbettung im Kern](../crates/orbifolder-core/src/geometry/embedding.rs#L313) · [Eingaben und Wilsonvektor](../ROADMAP.md#eicheinbettungen-für-rototranslationen)

| Z₂×Z₂ | Geometrische Verschiebung | Wilsonlinien | SUSY E₈×E₈ | non-SUSY SO(16)×SO(16) |
|---|---|---|---:|---:|
| (1,2) | e₂/2 | alle null. W₂ hat Katalogordnung 1 | 424 | 664 |
| (10,2) | (e₁ + e₂)/2 | alle null | 184 | 304 |
| (10,2) | (e₁ + e₂)/2 | W₁ = W₂ = W₃ = (0¹², ½, ½, ½, ½), übrige null | 144 | 282 |

Für den dritten Fall den Beitrag (W₁ + W₂)/2 zum lokalen Eichshift in der Legacy-Konvention explizit nachrechnen. Aus Generatorpotenzen, Kommutatoren und Gittertranslationen die Bedingungen an die Einbettung und zulässige Perioden der Eichkoeffizienten herleiten. An konstruierenden Elementen und ihren Zentralisatoren prüfen, welche Projektionsphasen dieselbe Einbettung beschreiben. Die so begründeten Regeln in `embedding_profile`, `validate_embedding`, Modellkonstruktion und den betroffenen Masken konsistent verwenden. [Lokale Shifts](../crates/orbifolder-core/src/geometry/embedding.rs#L282) · [Zustandsprojektionen](../crates/orbifolder-core/src/physics_engine/states.rs) · [Bestehende Geometrietests](../crates/orbifolder-core/tests/geometry_invariants.rs)

**Abnahme.** Für beide Geometrien die lokalen Shifts, Projektionsphasen, 4D-Eichfaktoren und Feldmultiplizitäten prüfen. Die Änderung der Feldzahlen beim Einschalten der Wilsonlinien muss reproduzierbar sein. Eine gezielt verletzte Raumgruppenrelation soll mit betroffenen Generatoren oder Slots erkennbar sein. Eigene C++-Referenzen für Spin(32)/ℤ₂ ergänzen. Anschließend die 78 Geometrien für jede Theorie einzeln prüfen und den erreichten Umfang je Paar ausweisen. Die Abdeckung bezieht sich auf das jeweils getestete Einbettungsprofil. [C++-Referenzverfahren und Herkunft der Archive](../tests/ground_truth/README.md)

## 2. Gekoppelte Wilsonlinien und Anomalieprüfung klären

In 0.2.0 akzeptierte Rust auf non-SUSY Z₄ (1,1) gekoppelte Wilsonvektoren, wenn sie sich um einen Eichgittervektor unterscheiden. Der C++-Loader verlangt für die katalogisierten identischen Linien komponentenweise Gleichheit. Für 24 dokumentierte Einbettungen gibt es Original- und Kontrollrechnungen. Beim Gleichsetzen der Vektoren änderte sich in 13 Fällen die masselose Feldzahl. Das macht die Projektionsphase zu einer konkret prüfbaren Frage. Bei C++-Vergleichen auch die Anomaliespuren auswerten, da der historische boolesche Rückgabewert dokumentierte Fehler hat. [24 Vergleichsfälle](evidence/z4_wilson_020.json) · [Auswahl und Kontrollen](../ROADMAP.md#gekoppelte-wilsonlinien-auf-z₄-als-validierungsfrage-für-die-nächste-version) · [C++-Anomalieaudit](../tests/ground_truth/ANOMALY_VALIDATION_AUDIT.md)

Ein zweiter Befund stammt aus der 180-Paare-Vorprüfung. Alle 14 auffälligen Modelle lagen auf den sieben non-SUSY-Hintergründen, auf denen die Suche unterschiedliche, modulo Eichgitter gleiche Repräsentanten zuließ. Alle bestanden die native Einbettungsprüfung. Bei allen 14 berechnete Orbifolder anschließend die 4D-Anomalien und meldete verletzte Bedingungen. Der RL-Adapter speicherte in diesem Fall den zusammengefassten Zertifikatsstatus `unknown`. Das native Urteil und die konkret fehlgeschlagenen Prüffamilien sind in den Beispielen separat festgehalten. Ob die Repräsentantenwahl die Verletzungen verursacht, ist offen. [14 Modelle mit exakten Eingaben und Befunden](evidence/non_susy_wilson_audit_020.json)

**Erster Versuch.** Einen auffälligen und einen anomaliefreien Originalfall aus dem Z₄-Audit wählen. Bei festen Shifts und sonst identischen Eingaben die gekoppelten Linien zuerst im ursprünglichen Repräsentanten und dann exakt gleich einsetzen. Die lokalen Phasen unabhängig herleiten und verfolgen, an welcher Projektion sich der Feldinhalt ändert. Das Ergebnis als Repräsentantenregel einschließlich der geltenden Phasenkonvention dokumentieren und durch positive und negative Tests absichern. Bei affinen Generatoren denselben Vergleich mit dem gebrochenen Wilson-Beitrag wiederholen.

**Abnahme.** Die API macht erkennbar, welche Bedingungen bereits an der Einbettung geprüft wurden und welche erst am 4D-Spektrum. Eine ausgeführte, fehlgeschlagene Anomalieprüfung muss in Summary und Kompaktexport von einer ausgelassenen oder unentscheidbaren Prüfung unterscheidbar sein. Dass v0.2.0 die 14 Eingaben akzeptiert, ist eine Beobachtung dieser Version. Die hergeleitete Regel entscheidet, welche davon künftig schon bei der Eingabe zurückgewiesen werden.

Die 14 Beobachtungen lassen sich im Repository-Root mit installiertem Orbifolder 0.2.0 nachvollziehen. Geometrien, Modelle und Erwartungswerte stehen in derselben Datei.

```python
import json
from pathlib import Path
import orbifolder

data = json.loads(Path("docs/evidence/non_susy_wilson_audit_020.json").read_text())
assert orbifolder.__version__ == data["engine"]
for case in data["cases"].values():
    geo = orbifolder.Geometry.from_data(case["geometry"], theory_name="non_susy", rules=[])
    for row in case["models"]:
        model, = orbifolder.parse_legacy_models(row["legacy_model"], geo, theory_name="non_susy")
        report = model.compute(anomalies=True).anomalies()
        failed = {c["check"]["kind"] for c in report["checks"]
                  if c["result"]["status"] == "computed" and c["result"]["value"] is False}
        assert report["status"] == "computed" and report["is_anomaly_free"] is False
        assert sorted(failed) == row["failed_check_kinds"]
```

## 3. Geometriekatalog über Python zugänglich machen

Die drei vorhandenen Presets und `Geometry.from_data` bilden den Ausgangspunkt. Anwender sollen alle Katalogeinträge aufzählen, nach Theorie und geprüftem Rechenumfang filtern und eine Geometrie über eine stabile räumliche ID wie `Z2xZ2_10_2` laden können. Der Eintrag soll Punktgruppe, Gitter- und affine Variante, rationale Generatorverschiebungen sowie die Herkunft der Geometriedaten ausweisen. An der geladenen Geometrie sollen Ordnungen, unabhängige Wilsonlinien und ihre Relationen über das bestehende Einbettungsprofil auslesbar sein. [Python-API](../python/orbifolder/__init__.pyi) · [Vorhandene Presets](../python/orbifolder/presets) · [Paketdefinition](../pyproject.toml)

**Abnahme.** Die Auflistung enthält 138 eindeutige räumliche IDs. Für jedes der höchstens 414 Theorie-Geometrie-Paare kann der Anwender den belegten Stand für Geometrie, Eicheinbettung und 4D-Spektrum erkennen. Eine offene Prüfung hat einen nachvollziehbaren Status. Der Katalog muss sich aus dem installierten Wheel verwenden lassen. Für bestätigte Paare sollen Laden per ID, explizite Geometriedaten und Batch-Auswertung übereinstimmende Ergebnisse liefern. Die 180 Paare mit reinen Drehungen dienen als Vergleichsbasis. Quellhashes dokumentieren die Zuordnung zu den Legacy-Geometrien. Die Originalarchive können zur Reproduktion separat bereitgestellt werden. [Referenzverfahren](../tests/ground_truth/README.md) · [Pakettests](../tests/python/test_packaging.py)

## 4. Optionalen Vorfilter für die 4D-Eichalgebra messen

Die erste Nutzerfrage ist „Hat diese Einbettung exakt die nichtabelsche 4D-Eichalgebra 3A₁?“ Die U(1)-Faktoren sind dabei frei. Untersuchen, ab welchem Rechenschritt die vollständige nichtabelsche Algebra sicher feststeht und welche nachfolgenden Arbeiten bei einem erwiesenen Fehltreffer entfallen können. Für Treffer bleiben Materiespektrum und Anomalieprüfung erforderlich. Bei unentschiedenem Vorfilter folgt ebenfalls die volle Rechnung. Vorhandene Batch-Ergebnisse und Prüfprovenienz können eine begründete Filterentscheidung bereits darstellen. [Scan- und Filtervertrag v0.2.0](04_release_0_2_0_plan.md)

**Entscheidung über die Aufnahme.** Einen gemischten Korpus mit echten 3A₁-Treffern und Fehltreffern aus allen drei Theorien verwenden. Auf exakt denselben Einbettungen Trefferentscheidungen gegen die volle Rechnung vergleichen, einschließlich mehrfach auftretender einfacher Faktoren. Jeder verworfene Kandidat muss im Vollpfad ein Fehltreffer sein. Bei gleichem Physikumfang, gleicher Threadzahl und identischer Trefferweiterverarbeitung die Zeit pro Kandidat und den Gesamtdurchsatz messen. Die Aufnahme in die öffentliche API hängt von physikalischer Korrektheit und gemessenem Zeitgewinn ab. [Bestehender Release-Benchmark](../tests/benchmark/release_020.py)

**Einordnung der Laufzeiten.** Im 180-Paare-Lauf summierte sich `native_spectrum` über Sammlung, Nachtraining-Suche und Evaluation auf rund 6 h 26 min. Der Python-Schritt `reward` beanspruchte weitere 3 h 48 min und prüft je nach Modell auch die Hyperladung. Diese Zeit gehört zur Anwendung. Ein allein auf das 3A₁-Ziel zugeschnittener Reward ist eine eigene Aufgabe für das RL-Repo. Die beiden Zeiten sind Messwerte des bestehenden Laufs. Den erzielbaren Gewinn des nativen Vorfilters ermittelt der Vergleich oben.

## Spätere Ausbaustufe für Materiespektren

Als nächsten fachlichen Schritt nach der Geometrieabdeckung eine vorgegebene sichtbare Eichuntergruppe und Hyperladung auswerten. Gewünscht sind netto chirale Generationen, eine nachvollziehbare Hyperladungszuordnung und getrennte Zählungen chiraler und vektorartiger exotischer Felder. Zu jeder Zählung gehören die einbezogenen Darstellungen und ihre Multiplizitäten. Bekannte SUSY- und non-SUSY-Spektren eignen sich als positive und negative Referenzen für präzisere Suchziele. [Bestehender Spektrumsvertrag](06_states_and_spectrum_verification.md) · [Weitere physikalische Arbeitspakete](../ROADMAP.md#nächste-mögliche-arbeitspakete)
