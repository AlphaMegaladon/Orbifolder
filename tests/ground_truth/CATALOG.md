# C++-Referenzen für den Geometriekatalog

Der portierbare [Geometriekatalog](../../python/orbifolder/catalog.json) enthält 138 räumliche IDs in 17 Punktgruppen. In 60 Geometrien verschwinden alle Generatortranslationen. Die übrigen 78 Geometrien haben mindestens einen affinen Generator. Jede räumliche ID besitzt zwei Raumgruppen-Eingaben. In der non-SUSY-Konvention steht der Witten-Generator vor den räumlichen Generatoren. Die drei Einbettungsprofile sind SUSY E₈×E₈, SUSY Spin(32)/ℤ₂ und non-SUSY SO(16)×SO(16) mit dem E₈×E₈-Elterngitter.

Die Quelldaten verwenden gerundete kartesische Torusbasen. Die Erzeugung rekonstruiert ganzzahlige Gram-Matrizen bei einer maximalen Abweichung von 10⁻⁶ und prüft die exportierten Drehungen exakt auf Isometrie. Die rationalen Generatortranslationen werden direkt mit dem jeweiligen Archiv abgeglichen. Die Information über Wilsonordnungen und gekoppelte Linien stammt aus den Legacy-Quellen. In `legacy_wilson_aliases` beginnen die Indizes bei null. Die Rust-Seite kann die Fixorte und Zentralisatoren aus den kompakten Eingaben selbst berechnen.

Jede Referenz enthält die Eichfaktoren, U(1)-Anzahl, masselosen und tachyonischen Feldzahlen sowie den Rückgabewert der C++-Anomalieprüfung. Der boolesche Rückgabewert hat die bekannten [Grenzen der Legacy-Prüfung](ANOMALY_VALIDATION_AUDIT.md). Für diese Stichprobe sind die archivierten Standardeinbettungen maßgeblich. Spin(32) verwendet dieselben Eichkoordinaten im D₁₆⁺-Gitter. Die 413 originären C++-Referenzen und die einzelne separat rekonstruierte Referenz belegen die jeweils ausgeführten Eingaben. Spektren anderer Einbettungen, diskrete Kopplungsregeln oder Äquivalenzklassen benötigen eigene Vergleiche.

Orbifolder 0.2.1 akzeptierte alle 276 kompakten Geometriedefinitionen. Auf den 60 Geometrien mit reinen Drehungen stimmten alle fünf Vergleichswerte für sämtliche 180 Standardeinbettungen überein. Zwei vollständige Erzeugungsläufe mit denselben lokalen C++-Builds ergaben einen bytegleichen Katalog.

## Beschädigter non-SUSY-Eintrag Z₂×Z₂ (2,3)

Der originale non-SUSY-Loader meldet eine ungleiche Anzahl konstruierender Elemente und Zentralisatoren. Die Torusbasis, beide räumlichen Twist-Lifts und ihre rationalen Translationskoordinaten sind im SUSY-Archiv identisch. Der non-SUSY-Eintrag ergänzt den zentralen Witten-Generator `w`, der auf dem Torus als Identität wirkt. Der Katalog übernimmt deshalb die räumliche Geometrie aus dem abgeglichenen Paar und baut die drei Generatorslots mit `w` auf. Die entsprechende Provenienz steht unter `geometry_source_status="paired_archive"`.

Der Generator prüft drei getrennte temporäre Kopien der beschädigten Eingabe. C++-Quellen und Originalarchive bleiben unverändert.

| Eingabe an den Original-Loader | Konstruierende Elemente | Nicht kommutierende Zentralisatoreinträge | Masselose Felder |
| --- | ---: | ---: | ---: |
| `create constructing elements` und `create centralizer elements` | 1 | 0 | 74 |
| Konstruierende Elemente aus dem SUSY-Archiv mit beiden Witten-Faktoren, automatisch erzeugte Zentralisatoren | 18 | 64 | 706 |
| Konstruierende Elemente und Zentralisatoren aus dem SUSY-Archiv mit expliziter Witten-Erweiterung | 18 | 0 | 376 |

Das C++-Verfahren für die volle automatische Erzeugung lässt hier alle verdrehten Sektoren aus. Bei der automatischen Zentralisatorerzeugung verletzen 64 Einträge die exakte affine Kommutationsgleichung. Die Werte 74 und 706 sind Diagnosewerte aus unvollständigen bzw. falschen Projektionen. Der Katalog führt ihre Hashes unter `reconstruction_diagnostics`.

Die dritte Rechnung verwendet für jedes konstruierende SUSY-Element `g` dessen beiden Lifts `g` und `wg`. Für jeden davon werden die SUSY-Zentralisatorgeneratoren mit Witten-Faktor null übernommen und um `w` ergänzt. Wegen der trivialen Toruswirkung von `w` beschreibt dies den direkten Faktor im Zentralisator. Die exakte Rust-Geometrieprüfung akzeptiert die 18 konstruierenden Elemente und die importierten Zentralisatorpräsentationen. Der unveränderte C++-Spektrumlöser berechnet mit den ursprünglichen non-SUSY-Eichvektoren D₅+D₈, drei U(1)-Faktoren, 376 masselose Felder, null Tachyonen und ein positives Legacy-Anomalieurteil. Zwei unabhängige C++-Prozesse liefern dieselben Exporte.

Die originäre Referenz bleibt `unavailable`, einschließlich der Fehlermeldung. Modell- und Geometriequellhashes bleiben beim ursprünglichen Eintrag. `reconstructed_reference` enthält die Hashes der separaten Eingabe, der von C++ verwendeten Geometriedatei, des C++-Exports und der SUSY-Quelldatei.

## Reproduktion

Die [Legacy-Build-Anleitung](BUILD.md) beschreibt den Bau der beiden Archivversionen. Nach dem Linken der vollen Referenzprobes prüft der Generator zuerst die eingefrorenen Z₂×Z₂-Fälle (1,2) und (10,2) für alle drei Theorie- und Gitterkombinationen. Danach linkt er einen kleinen Katalog-Exporter gegen dieselben unveränderten C++-Objekte und schreibt die Ergebnisse aus isolierten Arbeitsverzeichnissen. Vollständige C++-Ausgaben verbleiben in den temporären Verzeichnissen und werden nach der Auswertung entfernt.

```bash
export LEGACY_BUILD_ROOT="$PWD/tests/ground_truth/.build/ubuntu-24.04"
bash tests/ground_truth/build_probes.sh susy non_susy
python tests/ground_truth/build_geometry_catalog.py \
  --build-root "$LEGACY_BUILD_ROOT" --workers 3 --output /tmp/orbifolder-catalog.json
```

Der Katalog enthält Hashes der vollständigen und kompakten Probeprogramme sowie der beteiligten Quell- und Eingabedateien. Ein Neuaufbau mit anderen Toolchains kann die Binärdateihashes ändern. Bei unveränderten Binärdateien prüft der Generator auch die Rohhashes der eingefrorenen Referenzfälle.
