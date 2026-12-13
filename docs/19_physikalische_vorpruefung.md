# Physikalische Vorprüfung im Orbifolder

**Aktualisierung vom 13. Dezember 2026.** Der [Bericht zu 0.3.0](20_release_0_3_0.md) enthält den erreichten Umfang und die verbleibenden Grenzen. Die folgende Darstellung dokumentiert den damaligen Stand.

Stand 12. Dezember 2026 für Version 0.2.1 nach dem [Audit von 0.2.0](18_radikaler_audit_2026-12-11.md).

**Für Anwender.** Dieselbe Geometrie kann man mit verschiedenen Vertretern ihrer Fixorte beschreiben. Die Wahl des Vertreters darf keine Teilchen verschwinden lassen. In einem Z₄-Beispiel lieferte 0.2.0 für dieselbe Eingabe je nach Darstellung 336 oder 416 masselose Felder. Beide Ergebnisse bestanden die Anomalieprüfung. Der neue Kern erkennt den Phasenkonflikt vor der Berechnung. Er gibt für diesen Fall keine der beiden Zahlen als Vorhersage aus.

## Was die API entscheidet

| Ergebnis von `validate_embedding` | Bedeutung für den Anwender |
| --- | --- |
| `verified` | Die Einbettung besteht die implementierten Vorbedingungen. Tachyonen und 4D-Anomalien haben eigene Prüfergebnisse. |
| `failed` | Eine konkret geprüfte Bedingung ist verletzt, etwa die Eichgitterrelation, die modulare Invarianz oder die Quantisierung der Torsion. |
| `unknown` mit `category="unsupported"` | Der Kern unterstützt die angeforderte Rechnung in dieser Form nicht. Die physikalische Gültigkeit unter anderen Konventionen bleibt offen. |

Preflight und Spektrumsrechnung verwenden im Rust-Kern dieselben Bedingungen. Der Geometriestatus beschreibt nur die Einbettungsstufe. Beispielsweise kann eine Geometrie mit vier erhaltenen Superladungen diese Prüfung bestehen und bei der späteren Konstruktion der Supermultipletts auf `unsupported_multiplet` stoßen. Die Python-API kann ein Modell zur Bearbeitung weiterhin einlesen und exportieren. Die Berechnung stoppt bei einem solchen Konflikt in der Stufe `embedding`, auch im Batch und vor einem optionalen Frühabbruch. Die bisherigen Fehlerkategorien der älteren Aufrufe bleiben über `category` verfügbar. Dort enthält `scan_category` die präzisere Einordnung.

| Fehlercode | Geprüfte Bedingung |
| --- | --- |
| `unsupported_theory_geometry` | SUSY erfordert mindestens eine durch alle Twists erhaltene Superladung. Im implementierten non-SUSY-Zweig muss Faktor 0 die Witten-Involution sein. Sie hat Ordnung zwei, wirkt auf dem Torus als Identität und hat einen ganzzahligen Spin-Lift mit ungerader Summe. Die Wahl des linken Eichshifts bleibt frei innerhalb der übrigen Bedingungen. |
| `unsupported_torsion_projection` | Der non-SUSY-Projektor unterstützt keine nichttriviale diskrete Torsion. Ganzzahlige Koeffizienten erzeugen auf den ganzzahligen Gruppenkoordinaten stets die Phase null modulo eins. Die Quantisierung wird vorher geprüft. |
| `unsupported_wilson_phase` | Mindestens eine Wilsonrelation ändert die halbe bilineare Phase im unten erklärten Test. Der Kern ändert keine Eingabevektoren. |
| `unsupported_embedding` | Unter anderem bei einer Generatorverschiebung. In diesem Fall beschreiben die ausgegebenen Wilsonordnungen lediglich den Rotationsanteil. |

`geometry.embedding_profile()["geometry_support"]` bezieht sich auf die voreingestellte Theorie. `validate_embedding`, `prepare_prefix_mask` und die Spektrumsrechnung prüfen die tatsächlich gewählte Theorie einschließlich einer Überschreibung. Eine Maske lässt genau die Präfixe zu, die im vorgegebenen Suchraum zu einer unterstützten Einbettung ergänzt werden können. Eine feste inkompatible Theorie oder eine nicht unterstützte Torsion führt bereits beim Erzeugen der Maske zu einem Fehler.

In Rust liefern `validate_embedding_for_theory` und `PrefixMasker::prepare_for_theory` die entsprechenden Prüfungen. Die älteren Funktionen ohne Theorieparameter bleiben für algebraische Prüfungen verfügbar. `embed` prüft die Theorie immer.

Beim Referenzmodell `non_susy_tachyonic` bleiben 604 masselose Felder und zwölf Tachyonen erhalten. Die frühere SUSY-Überschreibung endet jetzt mit `unsupported_theory_geometry`. In der Fehlerprovenienz bleiben `is_tachyon_free` und `is_anomaly_free` unbestimmt. Eine abgeschlossene, negativ ausgefallene Anomalieprüfung erkennt man in der Summary und in der Provenienz des Kompaktexports an `anomaly_status="computed"` und `is_anomaly_free=false`.

## Warum die Wilsonprüfung funktioniert

Für reine Drehungen seien $R_i$ die Torusmatrizen, $e_j$ die sechs Torusbasisvektoren und $W(n)=\sum_j n_j W_j$. Die bestehenden Gittertests verlangen für alle 18 Relationen

$$
d_{ij}=W((R_i-I)e_j)\in\Lambda_G.
$$

Der [Projektor](../crates/orbifolder-core/src/physics_engine/states.rs) enthält die Vakuumphase $-(V_g\cdot V_h-v_g\cdot v_h)/2$. Der Faktor $1/2$ macht die Parität relevant. Die Multiplikationsregel und der Vakuumterm sind in [Mirage Torsion, Anhang A, Gleichungen A.8 und A.9](https://arxiv.org/pdf/hep-th/0702176#page=24) beschrieben. Für die hier verwendete lineare Zuordnung wählt Orbifolder folgende **hinreichende** Zusatzbedingung

$$
d_{ij}\cdot X\in2\mathbb Z
\quad\text{für jedes } X\in\{V_0,V_1,V_2,W_1,\ldots,W_6\}.
$$

Bei gleichzeitiger Konjugation von $g$ und $h$ bleiben ihre Punktgruppenexponenten gleich. Die Änderungen $\delta_g,\delta_h$ ihrer lokalen Eichshifts sind ganzzahlige Linearkombinationen der $d_{ij}$. Durch Umbenennen des Gitterimpulses kann man den verschobenen Impuls festhalten. Der Term $p\cdot\delta_h$ ist ganzzahlig. Als Differenz der Phasen bleibt modulo eins

$$
\Delta\phi=\tfrac12(V_g\cdot\delta_h-\delta_g\cdot V_h-\delta_g\cdot\delta_h).
$$

Alle drei Produkte sind gerade, weil lokale Shifts und die Änderungen bei reinen Drehungen ganzzahlige Kombinationen der neun Eingabezeilen sind. Die Phasendifferenz verschwindet. Auch beim Multiplizieren zweier Zentralisatorelemente erzeugt die Drehung der zweiten Translation nur solche Relationsvektoren. Die Überträge aus der Reduktion der Punktgruppenexponenten sind Vielfache von $N_i(V_i,v_i)$. Hier greifen die bestehenden modularen Bedingungen mit $\gcd(N_i,N_j)$, einem Teiler von $N_i$.

Das Kriterium gilt für die gesamte Relationsgruppe, auch wenn ein einzelnes beobachtetes Spektrum keinen Unterschied zeigt. So bleibt der frühere Z₄-Vergleichsfall `d1ee6f2e…` außerhalb des Profils, obwohl die geprüften masselosen Impulspaare übereinstimmten. Eine umfassendere Konvention könnte weitere Eingaben zulassen. Ein automatisches Gleichsetzen gekoppelter Linien kann das Modell ändern und findet daher ausschließlich in den Kontrollversuchen statt.

**Diagnose.** Die nullbasierte Nummer `error.relation = 6*i + j` verweist auf `embedding_profile()["wilson_relations"]`. `error.slot` bestimmt die gepaarte Zeile, zuerst drei Shifts und dann sechs Wilsonlinien. `error.value` ist das exakte Skalarprodukt vor der Halbierung. Die Einzelvalidierung liefert zusätzlich den Relationsvektor in `scaled_vector` und die beteiligten Zeilen in `slots`. Die 45 bisherigen modularen Checks bleiben separat. Die neue Regel steht unter `wilson_phase_pairing`.

## Gegenproben und Grenzen

| Probe | Beobachtung |
| --- | --- |
| 24 Z₄- und 14 weitere Wilsonfälle | Alle 38 Originale ergeben `unknown` mit exaktem Phasenzeugen. Alle 38 gleichgesetzten Kontrollen sind unterstützt und anomaliefrei. Die Einzelprüfung, die vollständigen Maskenbelegungen und die Kompaktberechnung stimmen überein. |
| Ungleiche, phasenkonsistente Z₄-Linien | Die Kontrolle mit $W_2=W_1+8(e_1+e_2)$ im Eichraum behält 822 masselose Felder. Ihr gesamter Kompaktexport stimmt vor und nach Konjugation mit dem der gleichgesetzten Kontrolle überein. |
| Sieben eingefrorene Referenzmodelle | 16 weitere Darstellungen über Gittertranslation und nichttriviale räumliche Generatoren ergeben jeweils identische Kompaktexporte. |
| 60 Geometrien mit reinen Drehungen in je drei Theorie- und Gitterkombinationen sowie 36 zusätzliche Modelle | Die einfachen Eichfaktoren, U(1)-Anzahl, masselosen und tachyonischen Feldzahlen und das Anomalieurteil stimmen in allen 216 Fällen mit den gespeicherten Werten überein. Diese fünf Merkmale decken nur einen Teil des Spektrums ab. |
| Kleine Suchräume | 2.048 unabhängige Z₃-Prüfungen, 729 vollständige Belegungen und 1.089 Präfixmasken ohne Abweichung. Zusätzliche Tests prüfen Wilson-Wilson-Paarungen auf beiden Eichgittern. |
| Drehungen mit Verschiebung | Zehn positive C++-Referenzen und fünf Negativkontrollen bleiben einheitlich gesperrt. Die [Abnahmekriterien für affine Einbettungen](17_release_0_3_0_plan.md) bleiben offen. |

Bei einer gebrochenen Generatorverschiebung kann ein lokaler Shift gebrochene Wilsonanteile enthalten. Dann reicht der obige Schluss über ganzzahlige Kombinationen nicht aus. Vor der Erweiterung müssen die tatsächlichen Generatorpotenzen, Kommutatoren, lokalen Shifts und Projektionsphasen einschließlich des positiven Falls mit Wilsonordnung eins geprüft werden. Der [Audit](18_radikaler_audit_2026-12-11.md) enthält dafür die unabhängigen C++-Referenzen und Gegenbeispiele.

## Auswirkungen auf bisherige Suchläufe

Im Archiv `shared_pure_rotations_020` habe ich 62.507 Datensätze nochmals durch die native Vorprüfung geschickt. Pro Lauf zählen die neu erzeugten Einträge, dadurch kann ein Modell in mehreren Läufen auftauchen. Die Datenbanken wurden nur gelesen. Für diese Gesamtprüfung wurden keine Spektren neu berechnet.

| Abschnitt | Datensätze | Vorprüfung bestanden | Phase außerhalb des Profils |
| --- | ---: | ---: | ---: |
| Sammlung | 35.907 | 34.571 | 1.336 |
| Auswahl | 5.000 | 4.898 | 102 |
| Auswertung | 21.600 | 20.946 | 654 |
| Gesamt | 62.507 | 60.415 | 2.092 |

Die 2.092 betroffenen Datensätze entsprechen 1.933 verschiedenen Modellschlüsseln. **Neun zuvor als konsistent bewertete Einträge** fallen darunter. Einer davon ist der frühere tachyonfreie 3A₁-Treffer `59530f7b…`. Sein Skalarprodukt beträgt 310/3. Für neue Auswertungen sollten diese neun Einträge separat als offen geführt werden. Die [Ergebnisdatei](evidence/wilson_preflight_2026-12-12.json) enthält ihre Schlüssel, die betroffenen Zeilen und die exakten Werte unter `previously_consistent_now_unsupported`.

Eine unabhängige Ganzzahlrechnung rekonstruierte die Vektoren aus den ursprünglichen Konstruktionskoeffizienten. Mit dem gemeinsamen Nenner $D$ prüfte sie die Produkte der skalierten Vektoren modulo $2D^2$. Eine obere Schranke für die Zwischenprodukte wurde vor der Rechnung mit 64-Bit-Ganzzahlen geprüft. Alle 2.718.675 modularen Einzelwerte der akzeptierten Datensätze und alle 2.092 Fehlerzeugen stimmten mit dem Rust-Kern überein. Das prüft die Umsetzung der gewählten Bedingung. Ob eine umfassendere Phasenkonvention einzelne Kandidaten zulässt, bleibt offen.

**Caches getrennt halten.** Der Archivvergleich lief vor der Versionsumstellung mit einem lokal korrigierten Test-Wheel, das noch die Nummer 0.2.0 trug. Sein Hash ist in der Ergebnisdatei festgehalten. Der Release-Build meldet 0.2.1. Für neue Läufe sollten Cache-Schlüssel die Engineversion enthalten. Alte Einträge vor der Übernahme erneut validieren. Die Bibliothek ändert weder bestehende Datenbanken noch die Statusabbildung des externen RL-Adapters.

## Reproduktion

98 Rust-Tests im Release-Profil und 74 isolierte Python-Tests unter CPython 3.12 bestanden. Unter CPython 3.11 und 3.14 bestanden jeweils die 28 Paketierungs- und Vorprüfungstests. Auch Formatierung, Clippy, Rust 1.85 und die Typprüfungen liefen erfolgreich.

Die folgenden Befehle verwenden ein frisch installiertes Wheel dieses Arbeitsstands. Der letzte Befehl für die 180 Standardeinbettungen benötigt den externen C++-Vergleichskatalog. Die Bibliothek selbst hat keine Abhängigkeit von einem Suchprojekt.

```bash
cargo test --release --workspace --locked
python tests/run_installed_tests.py
python tests/benchmark/audit_scan.py verify
python tests/ground_truth/audit_affine.py --mode guard
python tests/benchmark/check_wilson_phases.py
python tests/benchmark/check_wilson_phases.py --threads 4 --catalog ../orbifolder_rl/benchmarks/pure_rotation_catalog.json
```

Der Katalog im Vergleichslauf hatte den SHA-256-Hash `5001e8c0b1e5a0f60ca94ba747239d6925fa4982f7dd677d5dadee391a300e63`. Das historische Skript `audit_wilson.py` dient weiterhin zur Reproduktion der früheren Resultate mit dem unveränderten 0.2.0-Paket.
