# Orbifolder 0.2.0 unter Last und im Physik-Gegencheck

Stand 11. Dezember 2026. Geprüft wurde der Bibliotheksstand `bebdd49` mit dem zu Beginn vorhandenen 0.3-Arbeitsplan und den RL-Evidenzdateien. Der Audit umfasst eine frische Release-Prüfung, C++-Differentialtests, exakte Negativbeispiele, RL-Replays und Benchmarks auf CPU und Radeon-iGPU. Die Audit-Proben sind im Repository abgelegt. Varianten des Rechenkerns liefen in temporären Kopien.

Die [Änderungen in 0.2.1](19_physikalische_vorpruefung.md) behandeln
die hier beschriebenen Projektions-, Theorie- und Torsionsbefunde.
Pfade mit `../orbifolder_rl/` verweisen auf optionale lokale Vergleichsdaten
im Nachbarprojekt. Die gespeicherten Befunde stehen in [evidence](evidence/).

## Fazit zu 0.3 und Massensuchen

| Priorität | Befund | Konsequenz für die Abnahme |
| --- | --- | --- |
| P0 | Z₄-Spektren ändern sich unter Konjugation bei unveränderten Modellvektoren. Zwei anomaliefreie Rechnungen können unterschiedliche Feldzahlen liefern. | Zulässige Wilson-Repräsentanten und Projektionsphasen vor breiten Scans festlegen. Anomaliefreiheit allein beweist die Konsistenz der Eingabe in diesem Profil nicht. |
| P0 | Die Theorie-Überschreibung kann ein tachyonisches Modell mit null Superladungen als SUSY und tachyonfrei deklarieren. | Physikalische Kompatibilität der Theorie mit der vorbereiteten Geometrie im Kern prüfen und die Provenienz erst nach erfolgreicher Prüfung setzen. |
| P0 für affine Unterstützung | Der bestehende Schutz blockiert affine Einbettungen. Seine isolierte Entfernung besteht die neun geplanten Positivfälle und lässt gleichzeitig nachweisbar ungültige Einbettungen zu. | Generatorpotenzen, Kommutatoren und effektive Eichshifts in den vollständigen Vertrag aufnehmen. Die Negativtests und den positiven Ordnung-eins-Gegenfall zur Pflicht machen. |
| P1 | Strukturierte non-SUSY-Torsion kann angenommen und im Spektrum stillschweigend übergangen werden. | Anwendung, Einschränkung oder Ablehnung in API und Provenienz explizit machen. |
| P1 für RL | Der zusammengefasste RL-Status `unknown` verdeckt berechnete Anomalieverletzungen. | Das native Urteil als `failed` weiterreichen und fehlende bzw. unentscheidbare Prüfungen weiterhin als `unknown` modellieren. |
| P1 für Durchsatz | Exakte 3A₁-Ausschlüsse vor der Zustandsrechnung sparen auf dem geprüften RL-Korpus rund 80 % Laufzeit. | Zuerst eine native CPU-Stufe für das belegte Profil entwickeln. Treffer vollständig weiterrechnen und Filterausgänge im Adapter abbilden. |
| P2 | Ein exakter Vulkan-Test läuft auf der Radeon. Einschließlich der Kopien ist die AVX2-Referenz in allen vier Batchgrößen schneller. | GPU erst für dichte, gebündelte Aufgaben mit residenten Daten und gegen eine gute CPU-Referenz weiterverfolgen. |

## Basistests und zusätzliche Grenzfälle

| Test | Ergebnis |
| --- | --- |
| Cargo-Workspace im Release-Profil, Lockfile | 97 bestanden |
| Frisches Linux-ABI3-Wheel in isolierter CPython-3.12-Umgebung | 69 bestanden, darunter alle sieben vollständigen eingefrorenen Modelle |
| Formatierung, Clippy mit `-D warnings`, Build-Check mit Rust 1.85.0 | bestanden |
| Python-Typverträge | mypy, stubtest, Pyright und drei negative Typfälle bestanden. Pyright meldet 97,2 % einschließlich der bekannten `Fraction`-Grenze |
| Unabhängige Z₃-Einbettungsprüfung in Python | 2.048 deterministische Kandidaten, 183 akzeptiert, jede Entscheidung stimmt mit dem nativen Validator überein |
| Exhaustiver Präfixvergleich mit nativem Einzelvalidator | 729 vollständige Belegungen, 1.089 Präfixmasken, 94 gültige Belegungen. Neun Z₃-, Z₆-II- und Z₃×Z₃-Profile mit dichten rationalen Basisvarianten, mehreren Slots und E₈×E₈ bzw. Spin32 |
| BigInt und Äquivalenztest | Eine Verschiebung der ersten Z₃-Koordinate um einen Eichgittervektor der Größe 2²⁵⁶ lässt das detaillierte Feldspektrum und den gesamten Kompaktexport exakt gleich |
| Fehler im gemischten Batch | 15 Ausgaben mit gültigen, formal fehlerhaften und physikalisch ungültigen Eingaben sind seriell und mit vier Threads gleich. Null Suchknoten liefern `resource_limit` |

Die sieben eingefrorenen Modelle tragen Vergleiche für 4.300 masselose und zwölf tachyonische Felder. Die Workspace-Tests prüfen zusätzlich exakte Arithmetik, Lie-Algebren, Oszillatoren, Tachyonfenster, Anomalien, Typtransport und kubische Auswahlregeln. Der breite 180-Paare-Korpus prüft fünf zusammengefasste Observablen pro Einbettung. Die unterschiedliche Prüftiefe zählt für die Freigabe weiterer Geometrien. [Oracle-Umfang](../tests/ground_truth/README.md) · [Zusatzproben](../tests/benchmark/audit_scan.py)

### Fehler an öffentlichen Eingängen

**Theorie-Überschreibung.** Für das Referenzmodell `non_susy_tachyonic` liefert die normale Rechnung 604 masselose Felder, zwölf Tachyonen und die Masse −1/6. Dieselben Vektoren auf derselben vorbereiteten Geometrie liefern mit `theory_name="susy"` ein erfolgreiches Ergebnis mit 600 masselosen Feldern, null Tachyonen, `tachyon_status="excluded_by_theory"`, `preserved_supercharge_count=0` und einem berechneten FI-Koeffizienten von 5. Die Vorprüfung meldet auch dafür `verified`. Im umgekehrten Versuch meldet der non-SUSY-Pfad auf der reinen SUSY-Z₃-Geometrie erst bei den Darstellungen `InvalidRepresentation`. Der Rust-Evaluator setzt Tachyonausschluss aus dem gewählten Theorie-Enum. Die SUSY-Kopplungssicht prüft zusätzlich vorhandene Superladungen. Diese beiden Verträge erlauben widersprüchliche Ergebnisse. Die Regression sollte einzeln und für alle Batch-Einstiege den frühen Fehler bzw. einen sauber definierten Theorieübergang verlangen. [Theorieübergabe](https://github.com/AlphaMegaladon/Orbifolder/blob/v0.2.0/crates/orbifolder-python/src/scan.rs#L413) · [Provenienz](https://github.com/AlphaMegaladon/Orbifolder/blob/v0.2.0/crates/orbifolder-core/src/execution.rs#L203) · [Kopplungssicht](https://github.com/AlphaMegaladon/Orbifolder/blob/v0.2.0/crates/orbifolder-core/src/susy/mod.rs#L109)

**Strukturierte non-SUSY-Torsion.** Auf dem non-SUSY-Z₃×Z₃-Referenzmodell ist eine quantisierte antisymmetrische Eingabe mit (c_{12}=1/3), (c_{21}=-1/3) zulässig. Der Kern hat dafür bewusst die Politik `StoredNotApplied`. Die Vorprüfung akzeptiert die Eingabe, der öffentliche Spektrumspfad gibt denselben Vollsnapshot zurück wie ohne Torsion und die Python-Provenienz nennt diese Politik nicht. Legacy-Eingabetexte mit einem Torsionsabschnitt werden bereits zurückgewiesen. Für wissenschaftliche Scans sollte explizit gewünschte Torsion eine erkennbare Entscheidung erzeugen. [Kernpolitik](https://github.com/AlphaMegaladon/Orbifolder/blob/v0.2.0/crates/orbifolder-core/src/geometry/embedding.rs#L251) · [Legacy-Adapter](https://github.com/AlphaMegaladon/Orbifolder/blob/v0.2.0/crates/orbifolder-data/src/input.rs#L408) · [Zustandsprojektion](https://github.com/AlphaMegaladon/Orbifolder/blob/v0.2.0/crates/orbifolder-core/src/physics_engine/states.rs#L238)

**Grenzen und Fehlerdiagnostik.** Eine Z₃-Maske mit Alphabet `[0, 1/(2**70+3)]` liefert `prefix reachability state limit`, obwohl bereits der für die Darstellung benötigte Modul das `u64`-Format überschreitet. `max_states` zu erhöhen hilft hier nicht. Bei 83 ausgewählten chiralen Feldern umfasst die vollständige Aufzählung bis Grad drei 102.339 Kandidaten und stößt auf das 100.000er-Limit. Python gibt dort `InputError("ResourceLimit")` zurück und bietet keine `AnalysisLimits`. Für große Scans sollten Modulbreite, Vorarbeit und Bytebudget im Masker sowie erzeugte Lösungen, Gesamtarbeit und Ausgabebudget je Modell unterscheidbare Ursachen haben. Die derzeitigen Grenzen gelten an einzelnen Schleifen oder Datenstrukturen. Die Projektion von Links- gegen Rechtsgruppen besitzt keinen eigenen globalen Arbeitszähler. [Präfixmodul](https://github.com/AlphaMegaladon/Orbifolder/blob/v0.2.0/crates/orbifolder-core/src/geometry/prefix.rs#L72) · [Kopplungsgrenzen](https://github.com/AlphaMegaladon/Orbifolder/blob/v0.2.0/crates/orbifolder-core/src/susy/mod.rs#L53) · [Zustandsprojektion](https://github.com/AlphaMegaladon/Orbifolder/blob/v0.2.0/crates/orbifolder-core/src/physics_engine/states.rs#L284)

## Gekoppelte Wilsonlinien und Projektionsphasen

**P0 für Katalogerweiterung und Massensuche.** Orbifolder 0.2.0 kann für dieselben exakten Modellvektoren unterschiedliche 4D-Spektren liefern, wenn man konstruierende Elemente und ihre Zentralisatorpräsentationen durch konjugierte Raumgruppenelemente ersetzt. Für Z₄ (1,1) wurden alle Repräsentanten und Zentralisatoren gleichzeitig mit dem räumlichen Z₄-Generator konjugiert. `Geometry.from_data` akzeptierte beide Präsentationen derselben Konjugationsklassen und `validate_embedding` meldete jeweils `verified`. Im auffälligen Fall `00574a84…` änderte sich die Zahl masseloser Felder von **614 auf 582**. Der Fall `033a2b6b…` blieb bei beiden Auswertungen anomaliefrei und änderte sich von **336 auf 416**. Der Kontrollfall `d1ee6f2e…` ergab zweimal 778 Felder. [Z₄-Eingaben](evidence/z4_wilson_020.json) · [Prüfskript](../tests/benchmark/audit_wilson.py) · [Geometrievalidierung](https://github.com/AlphaMegaladon/Orbifolder/blob/v0.2.0/crates/orbifolder-core/src/geometry/space.rs#L704)

| Probe | Ergebnis |
| --- | --- |
| 24 Z₄-Originale, native Vorprüfung | 24 akzeptiert, 12 anschließend mit verletzten 4D-Anomaliebedingungen |
| Dieselben Modelle mit W₂ = W₁ und W₄ = W₃ | 24 akzeptiert und anomaliefrei, 13 mit geänderter masseloser Feldzahl |
| Dieselben 24 Originale, unveränderter C++-Katalog | 24 wegen der Wilsonlinienrelationen abgewiesen |
| C++-Diagnose mit isolierter Geometriekopie und ausgelassenen Aliasvorgaben | Eichfaktoren, U(1)-, masselose und tachyonische Feldzahlen der 24 Originale reproduziert. Der historische Bool steht in 11 Fällen trotz nachgewiesener Spurverletzung auf `true`. |
| 24 gleichgesetzte Eingaben mit unverändertem C++-Katalog | Alle Vergleichswerte reproduziert. Im ersten Fall stimmen die 614 → 822 masselosen Felder mit Rust überein. Die C++-Spuren ergeben 23/17/13 SU(2)-Dubletts im Original und 32/20/24 im gleichgesetzten Modell. |
| 14 auffällige RL-Modelle auf sieben weiteren non-SUSY-Hintergründen | Alle Einbettungen verifiziert. Alle 14 lieferten dieselben Anomalieverletzungen wie archiviert. `stop_on_anomaly` lieferte 14-mal `filtered` mit Grund `anomaly`. |
| 14 zusätzliche RL-Kontrollen | Gleichsetzen aller vom nativen Profil ausgewiesenen Wilson-Aliasgruppen ergab 14 akzeptierte, anomaliefreie Modelle. Bei allen änderte sich die masselose Feldzahl. |

Die 14 RL-Originale verletzten alle die Prüffamilien `abelian_universal`, `independent_abelian_directions`, `mixed_universal` und `traceless_mixed`. Neun verletzten zusätzlich `witten`, sechs `gauge_cubic`. Rust exportiert `computed` und `is_anomaly_free=false` in Zusammenfassung und Kompaktspektrum. Der RL-Adapter bildet in `_project_spectrum` sowohl einen berechneten negativen Befund als auch eine ausgelassene Prüfung auf `unknown` ab. Dort sollte `failed` für berechnete Verletzungen erhalten bleiben. Die aggregierten Status aus dem bisherigen RL-Lauf müssen mit dieser Abbildung interpretiert werden. [14 RL-Eingaben](evidence/non_susy_wilson_audit_020.json) · RL-Adapter (`../orbifolder_rl/src/orbifolder_rl/env/spectrum.py#L124`) · [Audit des C++-Anomalieurteils](../tests/ground_truth/ANOMALY_VALIDATION_AUDIT.md)

### Exakte Ursache des Präsentationsbefunds

Setze $p_{\rm sh}=p+V_g$, wobei $p$ im Eichgitter liegt. Im aktuellen Projektor enthält die Linksphase den Ausdruck $p_{\rm sh}\cdot V_h-(V_g\cdot V_h-v_g\cdot v_h)/2$ plus Oszillatorbeitrag. Bei festen geometrischen Twists und demselben $p_{\rm sh}$ liefern Eichgitteränderungen $V'_g=V_g+\delta_g,\ V'_h=V_h+\delta_h$ daher

```text
Δφ = (V_g · δ_h − δ_g · V_h − δ_g · δ_h) / 2   (mod 1).
```

Der ganzzahlige Term $p\cdot\delta_h$ fällt modulo eins weg. Das Python-Prüfskript berechnet aus Modellkoordinaten, Elementkoeffizienten, Oszillatoren und Massenschalen mit `Fraction` die links- und rechtsbewegten Phasen für zwei Z₄-Originale samt Kontrollen nach. Die resultierenden masselosen Impulspaare stimmen exakt mit Rust überein. Im Sektor $g=(\theta^2,e_3+e_4)$ und beim zentralisierenden $h=(1,e_5)$ ändert das Gleichsetzen im Fall `00574a84…` die Phase eines konkreten masselosen Impulspaars von $1/2$ auf $0$. Damit überlebt es die Projektion in der Kontrolle. In `d1ee6f2e…` bleiben sämtliche geprüften masselosen Impulspaare erhalten. [Links- und Rechtsprojektion](https://github.com/AlphaMegaladon/Orbifolder/blob/v0.2.0/crates/orbifolder-core/src/physics_engine/states.rs#L219) · [Exakte Gegenrechnungen](../tests/benchmark/audit_wilson.py)

Der Konjugationszeuge im selben auffälligen Original ist $g=(\theta,e_2)\mapsto(\theta,-e_1)$. Der Witten-Generator $h$ bleibt fest. Damit ist $\delta_g=-W_1-W_2$ ein Eichgittervektor und $\delta_h=0$. Das Skalarprodukt $\delta_g\cdot V_h=5$ liefert eine Phasendifferenz von $1/2$ für dieselbe Konjugationsklasse. Eine notwendige Schnellprüfung für diesen Phasenkanal ist im geprüften reinen Drehprofil $V_{\rm Witten}\cdot W((R_i-I)e_j)\in2\mathbb Z$. Sie spricht auf 12/12 anomale und 1/12 anomaliefreie Z₄-Originale an, auf keine der 24 Z₄-Kontrollen und auf 1/14 der auffälligen Modelle der übrigen Hintergründe. Daraus folgt ein konkreter Negativtest, dessen Abdeckung auf den Witten-Kanal begrenzt ist. Die Literatur zur generalisierten Torsion leitet unter ihren eigenen Konsistenzbedingungen ebenfalls phasenwirksame Gitterverschiebungen her. [Mirage Torsion, §4.1](https://arxiv.org/abs/hep-th/0702176)

Die gleiche Phasendifferenz wurde auch für simultane Konjugation durch räumliche Generatoren und sechs Basisgittertranslationen auf den 14 RL-Originalen geprüft. Unter den Zentralisatorpräsentationen mit überlebenden masselosen Zuständen trat sie bei **10/14** Originalen und **0/14** der gleichgesetzten Kontrollen auf. In Z₃×Z₃ (1,1) liefert die Konjugation mit der fünften Gittertranslation eine Differenz von $1/3$ zwischen den beiden räumlichen Generatoren. Rust berechnet bei identischen Vektoren **354 → 402** masselose Felder. Die gleichgesetzte Kontrolle liefert in beiden Präsentationen 752. Für Z₃×Z₃ (2,1) ergab dieselbe Gegenprobe mit der ersten Gittertranslation **200 → 168**, bei der Kontrolle zweimal 664. Bei den je zwei Z₃ (1,1)- und Z₆-II (1,1)-Fällen lieferte dieser endliche Konjugationstest keinen Phasenzeugen, obwohl alle vier Einbettungen die Anomalieprüfung verletzen. Der Prüfauftrag bleibt dort offen. [RL-Eingaben](evidence/non_susy_wilson_audit_020.json) · [Konjugationsprobe](../tests/benchmark/audit_wilson.py)

**Abnahme für 0.3.** Eine konservative Option ist ein explizites Katalogprofil mit komponentenweiser Gleichheit ausgewiesener Aliaslinien. Für allgemeinere Repräsentanten braucht es eine wohldefinierte Projektionsphase auf Konjugationsklassen, Kompatibilität der Phasen mit der Zentralisatorgruppenoperation und eine aus den Modellannahmen hergeleitete Regel für zulässige Gitteränderungen. Die Prüfung sollte dieselben Eingaben im Einbettungsprofil, Vorfilter, Prefix-Masker und Spektrumpfad gleich behandeln. Regressionskriterien sind der Konjugationszeuge, das anomaliefreie Gegenbeispiel `033a2b6b…` und der exakte positive Fall `d1ee6f2e…`. Eine Deduplikation mit Wilsonkoordinaten modulo Eichgitter kann vor dieser Klärung projektionsverschiedene Einbettungen zusammenwerfen. Für affine Generatoren muss die Herleitung mit gebrochenen Translationsbeiträgen wiederholt werden.

```bash
python tests/benchmark/audit_wilson.py
python tests/benchmark/audit_wilson.py --cpp-only \
  --cpp-build tests/ground_truth/.build/ubuntu-24.04/non_susy
```

Der C++-Lauf verwendete die lokal gebaute Oracle-Binärdatei mit SHA-256 `198e7cc9d1a90b1b4803f71637402a643ee9a845447f17e69a78836731aff5c6`. Die Original- und Diagnosegeometrien stimmen bytegenau mit den dokumentierten Hashes überein. Der historische Oracle-Binärhash bezeichnet einen anderen Build derselben im Repository dokumentierten Probe.

## Rototranslationen und Wilsonordnungen für v0.3.0

Der C++-Oracle reproduziert die sechs geplanten Feldzahlen. Für Spin(32)/ℤ₂ habe ich dieselben exakten Eichkoordinaten im SUSY-Oracle mit `Lattice:Spin32` gerechnet. Alle zehn Positivfälle liefen je zweimal mit bytegleichem Oracle-Export. Die Prüfdaten enthalten Legacy-Modelle, Geometrie- und Eingabehashes, Hashes der vollständigen C++-Ausgaben, lokale Shifts, ausgewählte Phasenzeugen sowie die Multiplizitäten nach Multiplet, Algebra und Darstellungsdimension. [Prüfdaten](evidence/affine_z2xz2_cpp_020.json) · [Reproduktionsskript](../tests/ground_truth/audit_affine.py) · [Abnahmekriterien](17_release_0_3_0_plan.md#1-referenzen-sichern-und-rototranslationen-einbetten)

| Geometrie und Wilsonprofil | SUSY E₈×E₈ | SUSY Spin(32)/ℤ₂ | non-SUSY SO(16)×SO(16) |
| --- | ---: | ---: | ---: |
| Z₂×Z₂ (1,2), null | 424 | 498 | 664 |
| Z₂×Z₂ (10,2), null | 184 | 218 | 304 |
| Z₂×Z₂ (10,2), drei gleiche Linien der Ordnung 2 | 144 | 196 | 282 |
| Z₂×Z₂ (1,2), W₂ = (0¹²,1,1,1,1) der Ordnung 1 | 266 | — | — |

Die vier Geometrieeingaben (je zwei räumliche IDs mit und ohne Witten-Generator) werden von `Geometry.from_data` samt Legacy-Fixklassen und -Zentralisatoren akzeptiert. In (1,2) fehlt die frei wirkende Klasse des ersten räumlichen Generators im C++-Katalog; der Import ergänzt an dieser Stelle eine leere Sektorliste. In (10,2) enthält der SUSY-Import 1, 2, 2, 2 Fixklassen. Die reguläre 0.2.0 meldet bei allen Positivfällen an der Einbettung kontrolliert `unsupported_embedding`. Das Einbettungsprofil liefert dabei Wilsonordnungen aus den Rotationen. Bei (1,2) weist es für W₂ Ordnung 2 aus, der C++-Katalog verlangt Ordnung 1. Bei (10,2) weist es für W₁ bis W₃ Ordnung 4 aus, der C++-Katalog verlangt Ordnung 2. Das Profil sollte bei affinen Geometrien die fehlende Einbettungsprüfung ausdrücklich kennzeichnen, solange es nur die Rotationsrelationen ausgibt. [Rotationsquotient](https://github.com/AlphaMegaladon/Orbifolder/blob/v0.2.0/crates/orbifolder-core/src/geometry/space.rs#L617) · [Sperre](https://github.com/AlphaMegaladon/Orbifolder/blob/v0.2.0/crates/orbifolder-core/src/geometry/embedding.rs#L317)

Für einen konstruierenden Raumgruppeneintrag `g=(R_f,n)` ergibt sich nach der Legacy-Konvention `V_g = Σ f_i V_i + W(n)` mit `W(n)=Σ n_j W_j`. Der erste affine Generator in (10,2) trägt dadurch `(W₁+W₂)/2`. Sein Fixklassenrepräsentant mit Übersetzung `(e₁−e₂)/2` trägt bei den gewählten gleichen Linien null. Der kombinierte Sektor mit `(e₁+e₂)/2` trägt `W₁`. In diesem Sektor hat der SUSY-E₈-Fall einen expliziten Oszillatorvakuum-Zeugen mit `g=h`, `p_sh·V_h=0`, `V_g·V_h=5/2` und `v_g·v_h=3/2`. Damit liefert `p_sh·V_h − (V_g·V_h − v_g·v_h)/2 + φ_osc` die Phase `1/2` modulo 1. Bei festem `g,p_sh` verschiebt allein Weglassen des Wilsonanteils in `h` die Phase auf null. Die unabhängige Fraction-Rechnung bestätigt 691 lokale Shifts, 65.608 links- und 776 rechtslaufende Phasenwerte sowie 8.020 Phasengleichheiten bei projizierten masselosen Zuständen. Die Prüfung umfasst die im C++-Export sichtbaren Zustände und keinen Vollständigkeitsbeweis für andere Einbettungen. [Rationale Auswertung](../tests/ground_truth/audit_affine.py) · [Native Projektion](https://github.com/AlphaMegaladon/Orbifolder/blob/v0.2.0/crates/orbifolder-core/src/physics_engine/states.rs#L238)

Die Strukturbedingungen kann man schon vor dem Spektrum prüfen. Setze `a_i=(R_i,t_i)`, `U_i=V_i+W(t_i)` sowie `s_i=Σ_{k=0}^{N_i−1}R_i^k t_i`. Ein Shift-Homomorphismus ins Eichgitterquotient verlangt für jede Potenzrelation `N_i U_i − W(s_i) ∈ Γ`, für jeden Kommutator `W(t_i+R_i t_j−t_j−R_j t_i) ∈ Γ` und für die Konjugation von Translationen `W((R_i−I)e_j) ∈ Γ`. Mit der kanonischen Sektion `s(f)` ist die aus den tatsächlichen Generatoren induzierte Verschiebung `Σ f_i U_i + W(n−s(f))`. Beim Vergleich mit der Legacy-Formel muss der Unterschied `W(Σ f_i t_i−s(f))` geprüft werden. Modulo-`Γ`-Kohärenz der Shifts allein entscheidet die volle Projektionsphase mit ihrem Vakuumterm nicht. [Raumgruppenmultiplikation](https://github.com/AlphaMegaladon/Orbifolder/blob/v0.2.0/crates/orbifolder-core/src/geometry/space.rs#L243) · [Lokale Verschiebung](https://github.com/AlphaMegaladon/Orbifolder/blob/v0.2.0/crates/orbifolder-core/src/geometry/embedding.rs#L282)

### Gegenproben vor Freischaltung

In einem privaten Build mit entfernter Einbettungssperre stimmen die neun geplanten bzw. Spin(32)-Referenzen im Detail der geprüften Projektionen überein. Verglichen wurden Eichfaktoren, U(1)-Anzahl, Feldzahlen, die Multiplizitäten nach Multiplet und Darstellungsdimension, lokale Shifts, ausgewählte affine Phasenzeugen und die native Anomalieentscheidung. Entfernen der Sperre besteht diese Positivproben und akzeptiert trotzdem folgende zwei ungültigen Einbettungen sowohl bei der Vorprüfung als auch beim vollständigen Prefix-Abschluss.

| Eingabe | Verletzte Bedingung | C++-Loader | Rust-Versuch mit entfernter Sperre |
| --- | --- | --- | --- |
| (1,2), W₂ = (0¹²,½,½,½,½), übrige null | `[a,b]=T(e₂)=a²`. Der Kommutator verlangt `W₂∈Γ`. Die Potenzgleichung allein hält, da `2U_a−W₂=2V_a∈Γ`. | weist ab | 234 Felder, anomaliefrei |
| (10,2), W₁=W₂=W₃ identisch, je (0⁸,½,¼,¼,¼,¼,0,0,0) der Ordnung 4 | `[a,b]=T(e₁+e₂)`. `W₁+W₂∉Γ`; `4W₁²=2` erfüllt die Rotationsprüfung. | weist ab | 144 Felder, Anomalieprüfung fehlgeschlagen |

Zusätzlich weist C++ in (10,2) drei Negativkontrollen mit W₁=W₂ der Ordnung 2 und W₃=0 zurück. Auch der private Rust-Build lehnt diese durch die bereits vorhandene Rotationsrelation früh ab. Der anomaliefreie falsche Erfolg mit 234 Feldern zeigt, warum die 4D-Prüfung die fehlende affine Eingabevalidierung nicht ersetzen kann. [Negativkontrollen und Eingaben](evidence/affine_z2xz2_cpp_020.json)

Der gültige zusätzliche Positivfall (1,2) mit W₂ der Ordnung 1 liefert mit unveränderten rohen Shifts im C++-Oracle E₆+D₈ und 266 Felder; W₂=0 liefert E₆+E₈ und 424. W₂ liegt im Eichgitter, sein Beitrag W₂/2 zum tatsächlichen affinen Generator liegt außerhalb. Der private Rust-Build meldet bei W₂≠0 nach bestandener Vorprüfung `Physics(Math(NonIntegral))` beim Darstellungsaufbau. `GaugeBasis::from_solved` filtert Elternwurzeln an rohen Shifts und Wilsonvektoren, wodurch beim affinen Generator genau W₂/2 fehlt. Ein zweiter privater Build verwendet für diese Wurzelprüfung die lokalen Shifts der tatsächlichen affinen Generatoren sowie die sechs Wilsonvektoren. Damit stimmen alle zehn Positivfälle in den verglichenen Merkmalen, einschließlich E₆+D₈ und 266 Feldern beim zusätzlichen Fall. Die affine Relationsvalidierung war in diesem Build weiterhin ausstehend. Die für Massensuchen geplante Wurzelmaske braucht deshalb affine effektive Shifts, nachdem die Einbettungsbedingungen feststehen. Eine Reduktion einzelner Wilsonvektoren modulo Eichgitter kann vor Multiplikation mit gebrochenen Toruskoeffizienten einen anderen Effektivshift ergeben. [Aufbau der Eichbasis](https://github.com/AlphaMegaladon/Orbifolder/blob/v0.2.0/crates/orbifolder-core/src/physics_engine/spectrum.rs#L56) · [Prüfprogramm](../tests/ground_truth/audit_affine.py)

Die gespeicherten Referenzen lassen sich am installierten 0.2.0-Wheel ohne Legacy-Archive prüfen. Für einen neuen Oracle-Export braucht es die beiden nach der Build-Anleitung gelinkten Binärdateien und ihre Laufzeitdaten.

```bash
python tests/ground_truth/audit_affine.py
python tests/ground_truth/audit_affine.py \
  --build-root tests/ground_truth/.build/ubuntu-24.04 \
  --evidence /tmp/affine-z2xz2.json
```

## RL-Katalog und bereits belegte Physik

Ich habe die archivierten C++-Geometriedateien beider Varianten anhand ihrer räumlichen Kennungen und exakten Generatortranslationen verglichen. Nach Herausnehmen des internen non-SUSY-Generators stimmen die 138 Kennungen und ihre Translationen überein. Sie gehören zu 17 Punktgruppen. 60 Geometrien haben reine Drehungen, 78 enthalten eine Verschiebung. Die 138 Namen signalisieren den Umfang des Legacy-Katalogs. Die räumliche ID, Theorie, Eichgitter und Art der jeweils belegten Prüfung sollten in einer Katalog-API getrennte Felder sein. Kataloggenerator im RL-Repo (`../orbifolder_rl/benchmarks/build_pure_rotation_catalog.py`)

| Theorie | Reine Drehungen mit C++-Referenz | Zufallsspektren laut RL-Vorprüfung | Konsistenzzertifikate |
| --- | ---: | ---: | ---: |
| SUSY E₈×E₈ | 60 | 120 | 120 |
| SUSY Spin(32)/ℤ₂ | 60 | 120 | 120 |
| non-SUSY SO(16)×SO(16) | 60 | 120 | 106 |

Die gespeicherten Referenzen (`../orbifolder_rl/benchmarks/pure_rotation_catalog.json`) geben Eichfaktormultimenge, U(1)-Anzahl, masselose und tachyonische Feldzahl sowie das historische C++-Anomalieurteil an. Der Katalog hat SHA-256 `5001e8c0b1e5a0f60ca94ba747239d6925fa4982f7dd677d5dadee391a300e63`. Im erneuten Rust-Release-Lauf stimmten alle fünf Werte für **180/180** Standardeinbettungen mit den archivierten C++-Erwartungen überein. Das prüft gezielt die jeweilige Standardeinbettung. Die nativen Wilson-Ordnungen und nichttrivialen Gleichheitsgruppen stimmen in der erneuten Prüfung auf allen 180 Paaren mit der Referenz überein. Das 0.3-Abnahmeziel für den öffentlichen Katalog bleibt offen. `available_presets()` gibt drei Namen aus und das Wheel enthält deren drei Datenprofile. Die vollständigen Referenzen liegen bisher im Nachbarrepository. RL-Vorprüfung (`../orbifolder_rl/artifacts/phase3/shared_pure_rotations_020/audit/coverage.csv`) · [Presetliste](../crates/orbifolder-data/src/presets.rs)

In der Sammlung, Nachtraining-Suche und Evaluation wurden zusammen 62.507 frische Spektren gezählt. Über die 14 Jobs summieren sich `native_spectrum` auf **23.185 s** und `reward` auf **13.694 s**, rund 56,2 % und 33,2 % der protokollierten Joblaufzeiten. Die erste Zahl umfasst `compute_compact` einschließlich des Python-Dict-Exports. In der zweiten stecken die Klassifikation und je nach Modell die Hyperladungssuche des Adapters. Projektionsarbeit im Adapter (978 s), Eingabevorbereitung und Cache (1.870 s) sowie Speicherung (317 s) werden gesondert gemessen. Die Statistik summiert Joblaufzeit ohne die beiden Trainingsphasen. Adapter (`../orbifolder_rl/src/orbifolder_rl/benchmark/compact_scan.py`) · Sammlung (`../orbifolder_rl/artifacts/phase3/shared_pure_rotations_020/collection/summary.json`) · Suche (`../orbifolder_rl/artifacts/phase3/shared_pure_rotations_020/acquisition/summary.json`) · Evaluation (`../orbifolder_rl/artifacts/phase3/shared_pure_rotations_020/evaluation/summary.json`)

## Früher 3A₁-Filter

`GaugeBasis::from_solved` liest aus dem gelösten Modell für die einfachen Eichfaktoren ausschließlich das Eichgitter, die drei Shifts und die sechs Wilsonvektoren. Es filtert die Wurzeln über ganzzahlige Skalarprodukte und identifiziert deren ADE-Faktoren. Die Algebra des aktuellen unterstützten Profils steht damit nach Prüfung der Einbettung vor Massenhüllen, Oszillatoren, Zustandsprojektion, Darstellungen und Anomalien fest. Die Wurzelmenge wird unter Vorzeichenwechsel erhalten. Genau drei positive überlebende Wurzeln mit paarweise verschwindenden Skalarprodukten ergeben genau 3A₁. Die vierte positive Wurzel oder ein nichtorthogonales Paar reichen bereits als Ausschlusszeugnis. Das Suchprädikat lässt U(1)-Faktoren frei. Der bestehende Rang-16-Pfad liefert für diese Treffer 13 U(1)-Richtungen. [Eichbasis](https://github.com/AlphaMegaladon/Orbifolder/blob/v0.2.0/crates/orbifolder-core/src/physics_engine/spectrum.rs#L51) · [Gitterwurzeln](https://github.com/AlphaMegaladon/Orbifolder/blob/v0.2.0/crates/orbifolder-core/src/math_core/lattice.rs#L122)

Für die Gegenprobe habe ich je Theorie zwei archivierte Hintergründe ausgewählt. Pro Hintergrund enthält der Benchmarkkorpus einen im RL-Lauf zertifizierten und tachyonfreien 3A₁-Treffer und fünf zertifizierte und tachyonfreie Fehltreffer. Die 36 Einbettungen sind exakt als rationale Vektoren eingefroren und referenzieren Datenbankjob, nativen Modellschlüssel und Hash des archivierten Kompaktspektrums. Die Auswahl ist auf Treffer und Fehltreffer ausgerichtet. Ihr Anteil von 1/6 ist eine Eigenschaft des Korpus. Die SQLite-Tabellen des archivierten RL-Laufs enthalten über alle drei Phasen 3.871 algebraische D-Treffer (6,19 % der 62.507 frischen Spektren) und 3.707 zertifizierte D-Treffer. Die Kosten pro Treffer hängen zusätzlich vom Spektrum und der Anomalieprüfung ab. [Korpus](../tests/benchmark/audit_gauge_corpus.json)

Der ganzzahlige Versuchsaufbau nutzt pro geprüftem Slot der Ordnung N den Vektor a = 2NV modulo 4N und für jede positive Wurzel den Vektor b = 2α. Aus der geprüften Gitterordnung folgt a ganzzahlig. Dann ist α·V genau dann ganzzahlig, wenn b·a ≡ 0 mod 4N. Mit |bⱼ| ≤ 2 und 16 Koordinaten genügt 128N ≤ i32::MAX als konservative Schranke für das Skalarprodukt. Inputs, deren Skalierung oder Grenzen außerhalb des Maschinenprofils liegen, brauchen den exakten Rationalpfad oder den vollständigen Evaluator. Der Audit-Prototyp verwendet nur die im Korpus belegten kleinen Ordnungen und leitet den Wechsel für nicht konvertierbare Koordinaten an den Rationalpfad weiter. Der Zustandslöser bleibt auch bei Treffern in der exakten Standardkonfiguration. [Rust-Probe](../crates/orbifolder-data/examples/audit_gauge.rs)

```bash
cargo run --release --locked -p orbifolder-data --example audit_gauge -- \
  tests/benchmark/audit_gauge_corpus.json 3
```

Beide Prädikate stimmten **36/36** mit der erneuten Vollrechnung und den archivierten RL-Erwartungen überein. Alle sechs Treffer lieferten im Filterpfad dieselbe Summary wie im Vollpfad. Unter den zusätzlichen 180 C++-Standardeinbettungen waren beide Prädikate durchgängig korrekt negativ.

| Pfad, Ryzen 7 5700U, ein CPU-Thread | Median pro 36 | Rohwiederholungen | Kandidaten/s |
| --- | ---: | --- | ---: |
| Volle Berechnung für alle | 25,55 s | 24,97 / 25,55 / 30,97 s | 1,41 |
| Rationaler Vorfilter, volle Berechnung für Treffer | 5,07 s | 5,07 / 5,03 / 6,16 s | 7,11 |
| Ganzzahliger Vorfilter, volle Berechnung für Treffer | 5,81 s | 5,26 / 6,85 / 5,81 s | 6,20 |

Das entspricht auf dieser Stichprobe **5,0×** beziehungsweise **4,4×** Durchsatz. Einzeln gemessen kostete das Zielprädikat durchschnittlich 987 µs mit Rational-Arithmetik und 7,0 µs mit vorbereiteten ganzzahligen Ordnungen. Die native Einbettungsvalidierung kostete separat 875 µs. Die verschiedenen Batchzeiten zeigen Streuung durch die vollständige Rechnung der sechs Treffer und gleichzeitige Einzelprüfungen auf anderen CPU-Kernen. Der separate Ganzzahlgewinn ist messbar, ein zusätzlicher End-to-End-Gewinn darüber ist aus diesen drei Wiederholungen nicht ableitbar.

Die Messung hält Korpus, Threadzahl und Trefferverarbeitung fest. Sie vergleicht den vollständigen Pfad mit vorheriger Validierung und Zielprüfung für alle Kandidaten und vollständiger Rechnung für Treffer. Rust erzeugt für jede vollständige Rechnung dieselben fünf prüfbaren Summary-Felder. Geometrieaufbau, Python-Dict und RL-Reward liegen außerhalb dieser Messung. Die Laufzeit hängt vom Trefferanteil und den jeweiligen Geometrien ab. Die unveränderte RL-Auswertung zählt frische Spektren und benötigt deren Speicherung und generischen Reward für ihre bestehenden Berichte. Ein eigener 3A₁-Suchmodus sollte deshalb nach begutachteten, deduplizierten Vorschlägen abrechnen, gefilterte Kandidaten eindeutig markieren und weiterhin native Fehler sowie Konsistenzstatus der Treffer speichern. Die vorhandene kompakte API exportiert bereits genug Informationen für die vollständige Trefferverarbeitung. Der aktuelle Adapter akzeptiert nur erfolgreiche oder fehlerhafte Ausgaben und müsste für `filtered` angepasst werden. RL-Suchschleife (`../orbifolder_rl/benchmarks/run_geometry_choice.py#L173`) · Kompaktadapter (`../orbifolder_rl/src/orbifolder_rl/benchmark/compact_scan.py#L70`)

Auf einer GPU lassen sich dieselben Kongruenzen als dichtes ganzzahliges Feld nach Eichgitter und Slotmodul bündeln. Eine GPU-Stufe kann pro Einbettung 240 positive Wurzeln prüfen und die Überlebenden als Bitmenge oder als Zielentscheidung zurückgeben. Die Nichtorthogonalität lässt sich über statische Wurzelmatrizen testen. Wiederkehrende Vektoren erlauben eine CPU-Variante mit vorberechneten Wurzelbitmengen und schnellem AND über die Slots. Beide Varianten sollten exakte Referenzen, Transfers, Sortierung und Kompaktierung der Treffer im Durchsatzbenchmark berücksichtigen. Mit dem günstigen CPU-Prädikat ist ein zusätzlicher GPU-Gewinn erst ab einer entsprechend großen Batchgröße plausibel. Das GPU-Prädikat darf unter einem unentschiedenen Profil die vollständige Rechnung anstoßen. Ein zukünftiges affines Profil muss separat belegen, ob zusätzliche effektive lokale Eichshifts die Wurzelbedingungen ändern.

## CPU-Kosten und Speichernutzung

Die Messungen stammen vom AMD Ryzen 7 5700U mit acht physischen Kernen und 16 logischen CPUs unter Ubuntu 24.04.5. Das Linux-Wheel wurde mit Rust 1.100.0 und Maturin 1.16.0 gebaut. SHA-256 des Wheels ist `601bc789210edefd71ad8479a702d1627393ca025a1d382bca21db6c84fdf784`. Parallel laufende Einzelprüfungen, Taktwechsel und die gemeinsam genutzte Arbeitsspeicherbandbreite beeinflussen die Einzelzeiten. `perf stat` war mit `perf_event_paranoid=4` gesperrt. Die Stufenmessung verwendet daher Walltime an den tatsächlichen Rust-Aufrufen. [Nativer Stufenbenchmark](../crates/orbifolder-data/examples/audit_stages.rs)

### Rechenstufen

Die Tabelle zeigt Mediane aus neun Wiederholungen in Millisekunden. Die Validierung steckt ebenfalls in der Spalte Einbettung. Die Geometrie kann über einen Scan hinweg vorbereitet bleiben. Die Repräsentationen umfassen die Eichbasis und die Anomaliespalte enthält den Basiswechsel.

| Modell | Geometrie | Validierung | Einbettung | Sektoren | Darstellungen | Anomalien |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| SUSY Z₃ | 20,0 | 0,3 | 3,6 | 144,5 | 240,0 | 8,5 |
| SUSY Z₆-II | 40,0 | 0,3 | 5,2 | 199,3 | 310,2 | 17,1 |
| SUSY Z₃×Z₃ mit WL | 192,9 | 0,3 | 21,9 | 281,1 | 61,4 | 128,1 |
| non-SUSY Z₃ | 93,3 | 0,5 | 11,5 | 324,6 | 258,5 | 18,2 |
| non-SUSY Z₆-II | 171,9 | 0,4 | 14,3 | 419,3 | 317,6 | 23,5 |
| non-SUSY Z₃×Z₃ mit WL | 990,1 | 0,4 | 58,6 | 1.095,7 | 404,8 | 42,9 |
| non-SUSY Z₆-II mit Tachyonen | 450,9 | 0,8 | 59,5 | 466,1 | 250,8 | 37,9 |

Bei allen sieben Referenzen kosten Sektoren und Darstellungen zusammen den Großteil der gemessenen nativen Spektrumszeit. Beim SUSY-Z₃×Z₃-Wilsonfall ist der Anomalieschritt zusätzlich sichtbar. Die Stufenmessung umfasst keine exportierten Python-Felder und keine vollständige SUSY-Kopplungssuche. Validierung allein ist bei vollständig berechneten Kandidaten günstig. Bei einer Pipeline, die viele ungültige Kandidaten oder präfixweise Millionen Aktionen verarbeitet, kann derselbe Schritt die gesamte Laufzeit bestimmen.

**Konkretes CPU-Experiment.** `build_left_movers` berechnet für jedes Gewicht und jedes projizierende Element erneut den gewichtsunabhängigen Vakuum- und Torsionsterm. Für eine bestimmte Oszillatoranregung ist auch der Oszillatoranteil konstant. In einer temporären Kopie habe ich diese Terme pro lokalem Elementpaar bzw. Anregung vorgezogen. Nur das Skalarprodukt des Gewichts und die Normalisierung modulo eins blieben in der inneren Schleife. 23 Zieltests für Spektren, Sektoren und Solver-Invarianten bestanden, einschließlich aller sieben Referenzspektren. Die Verbesserung bezieht sich auf die Sektorstufe. Der Darstellungsaufbau blieb im Experiment derselbe. [Innere Schleife](https://github.com/AlphaMegaladon/Orbifolder/blob/v0.2.0/crates/orbifolder-core/src/physics_engine/states.rs#L238)

| Modell | Sektoren vorher | Sektoren mit vorberechneten Phasenanteilen | Faktor |
| --- | ---: | ---: | ---: |
| SUSY Z₃ | 112,0 | 48,9 | 2,29× |
| SUSY Z₆-II | 153,9 | 69,7 | 2,21× |
| SUSY Z₃×Z₃ mit WL | 239,2 | 113,9 | 2,10× |
| non-SUSY Z₃ | 199,3 | 88,7 | 2,25× |
| non-SUSY Z₆-II | 274,6 | 123,5 | 2,22× |
| non-SUSY Z₃×Z₃ mit WL | 637,4 | 299,1 | 2,13× |
| non-SUSY Z₆-II mit Tachyonen | 199,1 | 97,5 | 2,04× |

Medianzeiten in ms aus drei paarweise auf demselben Kern nacheinander ausgeführten Läufen mit je neun Wiederholungen und wechselnder Reihenfolge. Die Verhältnisse gelten für die Sektorstufe dieser Referenzmodelle.

**Tachyonfilter.** Beim bekannten non-SUSY-Positivfall mit zwölf Tachyonen sinkt der Median von 487 ms auf 16 ms. Bei den drei tachyonfreien Referenzmodellen liegen die Mediane innerhalb von rund 6 % und alle Summaries stimmen überein. Das früh gefundene Tachyon belegt Instabilität. Die zugehörige Masse ist als beobachtet markiert, weil noch negativere Zustände existieren können. Gemessen wurden sieben Wiederholungen auf demselben Thread mit wechselnder Reihenfolge. [Vorfilter und Wiederverwendung](https://github.com/AlphaMegaladon/Orbifolder/blob/v0.2.0/crates/orbifolder-core/src/physics_engine/states.rs#L366)

### Durchsatz und RAM

| Worker | Kandidaten/s | Median je 16er-Block | Größter 16er-Block |
| ---: | ---: | ---: | ---: |
| 1 | 5,51 | 2.956 ms | 3.125 ms |
| 2 | 10,49 | 1.498 ms | 1.649 ms |
| 4 | 16,49 | 976 ms | 1.020 ms |
| 8 | 19,81 | 819 ms | 907 ms |
| 16 | 24,07 | 662 ms | 706 ms |

Der Vergleich verwendet 48 verschiedene zulässige Z₃-Einbettungen mit identischen Optionen, Blöcken zu 16 und jeweils zwei Durchläufen. Die Modellshifts sind hier in der festen Koordinatenbasis sogar modulo Eichgitter verschieden. Weyl-Äquivalenz wurde bei dieser Stichprobe nicht herausgerechnet. Die Serien- und Parallelausgaben einschließlich Indizes sind exakt gleich. Die 48 Kandidaten liefern jeweils ein Spektrum. Alle bestehen den nativen Anomalietest. Die Messung repräsentiert dieses Profil und die getesteten Batchgrößen. Für gemischte Punktgruppen und Wilsonprofile variieren Zeit und RAM je Kandidat erheblich.

| Python-Ausgabe, 32 identische SUSY-Z₃×Z₃-Wilsonanfragen, vier Worker | Laufzeit | Max. RSS |
| --- | ---: | ---: |
| `compute_summaries` | 6,86 s | 97,7 MiB |
| `compute_compact` | 7,72 s | 250,9 MiB |
| `compute_many`, native Resultate gehalten, ohne Voll-JSON-Export | 7,58 s | 567,8 MiB |

Jede RAM-Zeile stammt aus einem frischen Python-Prozess. Die Wiederholung derselben Anfrage teilt die Geometrie und erzwingt weiterhin 32 Rechnungen. Die Summary-Projektion verwirft Vollspektren in den Workern. Der Kompaktpfad hält pro Batch die Rust-`Value`-Bäume und erzeugt anschließend Python-Dicts. Die Ausgabegröße wächst weiter mit dem Batchumfang. `compute_many` behält die vollständigen Zustandsdaten für jedes Resultat. Die Batch-API erwartet eine Sequenz. Ein Listenerator wird abgewiesen. Ein Scan über sehr viele Kandidaten braucht heute bereits auf Aufruferseite begrenzte Chunks. [Batch-Projektion](https://github.com/AlphaMegaladon/Orbifolder/blob/v0.2.0/crates/orbifolder-python/src/scan.rs#L248) · [Vollpfad](https://github.com/AlphaMegaladon/Orbifolder/blob/v0.2.0/crates/orbifolder-python/src/lib.rs#L599)

### Konkrete nächste CPU-Optimierungen

1. **Geometrie und Kinematik vorbereiten.** Rechte Schalen, Oszillatormoden und rechte Projektionszeichen hängen bei fester Geometrie, Theorie, Suchprofil und Budget von wenig Zustandsinformation ab. Dieselben Daten werden pro Kandidat berechnet. Linke Oszillatorexzitierungen für gleiche Sektoren, Massen und Anregungsprofile können gepuffert werden. Fehlermeldungen an Budgetgrenzen müssen bei Cache-Treffern gleich bleiben. [Sektorschleife](https://github.com/AlphaMegaladon/Orbifolder/blob/v0.2.0/crates/orbifolder-core/src/physics_engine/states.rs#L385)
2. **Gewichtsschalen und Phasen günstiger machen.** Schalen nach exakt kanonisiertem lokalen Shift, Gitter und Zielnorm teilen. Ein solcher Cache darf das Phasenproblem oder die Repräsentantenwahl nicht verschlucken. Für E₈×E₈ zwei 8D-Halbsuchen nach exakter Teilnorm und Kosettyp verbinden. D₁₆⁺ braucht seine eigene Paritätsbedingung. Die Python-Exportreihenfolge und Gewichtsindizes müssen sich weiter deterministisch rekonstruieren lassen. [Schalensuche](https://github.com/AlphaMegaladon/Orbifolder/blob/v0.2.0/crates/orbifolder-core/src/physics_engine/shell.rs#L38) · [Heutiger Cache pro Modell](https://github.com/AlphaMegaladon/Orbifolder/blob/v0.2.0/crates/orbifolder-core/src/physics_engine/states.rs#L325)
3. **Projektion und Darstellungen amortisieren.** Rechte Signaturen pro Zentralisator vorberechnen und die kartesische Links-Rechts-Schleife durch einen exakten Join nach Signatur ersetzen. Eichbasis und Darstellungstabellen mit Schlüsseln aus Wurzelmenge, Basis und Dynkinlabels im Scan teilen. `compute_summaries` kann eine leichtere Sicht erhalten, die nach erfolgter Physikprüfung auf Kopien des SUSY-Spektrums und der umgebasisten Felder verzichtet. [Projektion](https://github.com/AlphaMegaladon/Orbifolder/blob/v0.2.0/crates/orbifolder-core/src/physics_engine/states.rs#L284) · [SUSY-Sicht](https://github.com/AlphaMegaladon/Orbifolder/blob/v0.2.0/crates/orbifolder-core/src/susy/mod.rs#L117) · [Umgebasistes Spektrum](https://github.com/AlphaMegaladon/Orbifolder/blob/v0.2.0/crates/orbifolder-core/src/anomalies/report.rs#L121)
4. **Batchgrenzen verschieben.** Ein vorbereiteter nativer Scanner kann zusammenhängende Integer-Puffer einlesen, kleine Ergebniskacheln liefern und pro Kandidat einen stabilen Index, ein Zertifikat und Fehlerstatus ausgeben. Das spart die momentane Kette Python-Werte → `serde_json::Value` → `Exact` und bei Erfolgen die zweite Conversion zurück in viele Python-Objekte. Full-JSON und Feldobjekte können nach Bedarf für Treffer nachgezogen werden. [Python-Eingabekonvertierung](https://github.com/AlphaMegaladon/Orbifolder/blob/v0.2.0/crates/orbifolder-python/src/lib.rs#L25) · [Kompaktexport](https://github.com/AlphaMegaladon/Orbifolder/blob/v0.2.0/crates/orbifolder-python/src/scan.rs#L66)

## GPU und SIMD

Ein Vulkan-Compute-Shader prüft eine feste Teilmenge von SUSY-Z₃ auf E₈×E₈ mit $V=n/3$, ternären $n_i$ sowie allen übrigen Shifts und Wilsonlinien null. In diesem Bereich reichen gerade Koordinatensummen in beiden 8D-Blöcken und $\|n\|^2 \equiv 0\pmod 6$. Dieselbe Bedingung wurde unabhängig in Python gegen die Library validiert. Der C++-Pfad prüft sie einmal mit gewöhnlichen Ganzzahlen und einmal explizit mit AVX2. Der Shader rechnet mit `int32` und ordnet die Koordinaten blockweise so an, dass benachbarte GPU-Threads benachbarte Adressen lesen. Alle drei Varianten lieferten bei 1.118.464 Eingabezeilen pro Lauf bitgleiche Ergebnisse. [Shader](../tests/benchmark/audit_gpu/z3.comp) · [Vulkan- und AVX2-Benchmark](../tests/benchmark/audit_gpu/z3.cpp)

| Eingabezeilen | CPU | CPU AVX2 | GPU-Submit und Fence | GPU mit Ein- und Ausgabekopie | Akzeptiert |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 256 | 2,13 | 0,39 | 130,23 | 138,23 | 25 |
| 4.096 | 33,74 | 5,82 | 153,29 | 305,96 | 370 |
| 65.536 | 1.163,67 | 631,60 | 985,85 | 2.806,31 | 6.176 |
| 1.048.576 | 16.716,60 | 9.908,99 | 6.059,48 | 36.693,20 | 99.035 |

Die Werte sind Mikrosekunden. Gemessen wurden drei separate Läufe mit jeweils 21 Wiederholungen und drei Warmläufen je Größe. Die Tabelle verwendet den Median der drei Laufmediane. Die GPU-Spalte mit Kopien umfasst den Transfer in den gemappten Eingabepuffer, Queue-Submit und Fence-Wartezeit sowie das Kopieren der Ausgabe auf dem Host. Hardware- und Shader-Initialisierung, Kandidatenerzeugung und späterer Orbifolder-Aufruf liegen außerhalb der Zeitmessung. Es handelt sich um die Radeon-iGPU `RADV RENOIR` mit gemeinsamem Speicher. Auf einer diskreten GPU wäre das Transportprofil anders. Für diesen Filter gewinnt auf dem Testrechner AVX2 beim vollständigen Weg. Bei rund einer Million Zeilen kostet die GPU-Stufe einschließlich Submit/Fence allein etwa 6 ms. Von diesem engeren Intervall kann eine spätere Pipeline mit bereits residenten Puffern profitieren. Die Messung belegt keinen GPU-Gewinn für Orbifolder-Spektren.

### Welche Teile sich für eine GPU lohnen könnten

- **Gitter- und Modularprüfung.** Ein gemeinsamer Nenner $D$ pro Profil macht aus $V_i$ und $v_i$ ganzzahlige Vektoren $a_i=DV_i$ und $b_i=Dv_i$. Die 45 modularen Prüfungen haben dann die Form $g_{ij}(a_i\cdot a_j-b_i\cdot b_j)\equiv0\pmod{2D^2}$. Dazu kommen Kosetttests und lineare Wilson-Relationen. Vor dem Dispatch die Schranken für Produkte, Summen, Modul und Ergebnisindizes beweisen. Außerhalb des Maschinenprofils entscheidet Rust mit exakten Rationalen. WebGPU/WGSL stellt regulär `i32` und `u32` bereit. Vulkan-`shaderInt64` ist ein abfragbares Gerätefeature. [WGSL-Spezifikation](https://www.w3.org/TR/WGSL/#integer-types) · [Vulkan-Features](https://docs.vulkan.org/refpages/latest/refpages/source/VkPhysicalDeviceFeatures.html)
- **Eichwurzeln und gezielte Ausschlüsse.** Ein Bitvektor der verbleibenden positiven Wurzeln kann pro Wilsonslot und Shift gebildet und anschließend geschnitten werden. Auf CPU zuerst vorberechnete Masken und Integer-SIMD gegen den präsentierten 7-µs-Pfad vergleichen. Ein GPU-Pfad sollte mehrere Schritte gebündelt auf residenten Puffern ausführen. Für kleine Batches und einzelne RL-Abfragen überwiegt schon im einfachen Test die Dispatch-Latenz. Bei neuer Backend-Arbeit denselben Korpus mit echten 3A₁-Treffern und anschließender vollständiger Physik verwenden. [CUDA-Leitfaden zu Datentransfers und Speicherzugriff](https://docs.nvidia.com/cuda/cuda-c-best-practices-guide/index.html#memory-optimizations)
- **Massenhüllen und Projektionen.** Potenzial besteht bei einem großen Satz gleichartiger Sektoren mit festen Normgrenzen. Erst Tabellen exakter Teilgewichte und dichte Phasensignaturen in Rust messen. Für eine GPU kämen nach Größe gebündelte Sektoren, breitensuchbasierte Frontiers und Ergebnisverdichtung infrage. Unregelmäßige Rekursion, variable Ausgabemengen, BigInt, ADE-Zerlegung und Kopplungsanalysen bleiben als exakte CPU-Stufen. [Schalensuche](https://github.com/AlphaMegaladon/Orbifolder/blob/v0.2.0/crates/orbifolder-core/src/physics_engine/shell.rs#L66) · [NVIDIA zu Divergenz](https://docs.nvidia.com/cuda/cuda-c-best-practices-guide/index.html#branching-and-divergence)
- **Abnahme auf Systemebene.** Die gleiche Kandidatenfolge durch Rust-Skalarpfad, SIMD und GPU schicken. Alle Ausschlüsse müssen sich durch die exakte Referenz bestätigen lassen. Überlaufgrenzen und Rückfall auf die Referenz explizit testen. Kopien, Sortierung, Verdichtung, Angleichung an die Reihenfolge der Eingaben und vollständige Auswertung der Überlebenden messen. Ergebnisgrößen, Quote der Rückfälle und p95/P99 getrennt dokumentieren. GPU-Raten aus einem einzelnen kachelbaren Kernel ersetzen keinen End-to-End-Scan.

## Funktionsumfang und Reihenfolge der Arbeiten

| Bereich | Geprüfter Stand und Abnahme für den Ausbau |
| --- | --- |
| Geometrie, Rotation, Einbettung | Drei Python-Presets, strukturierte Geometrien und breite reine Drehungsreferenz. Affine Einbettungen sind blockiert. Ein Wheel-Katalog soll 138 räumliche IDs mit physischen Profilen und Prüfstufe pro Paar bereitstellen. Die 78 affinen Geometrien ergeben 234 noch zu prüfende Theorie-Geometrie-Paare. |
| Masselose Spektren, Tachyonen und Anomalien | Sieben Detailorakel und 180 Standardvergleiche. Neue Wilson- und Theorie-Gegenbeispiele begrenzen die Aussagekraft bei beliebigen Eingaben. Für neue Profile sind Invarianz unter zulässigen Präsentationen, lokale Phasen und negative Eingabetests mit präziser Provenienz Teil der Abnahme. |
| SUSY-Kopplungen | Der geprüfte Pfad deckt Grad eins bis drei, Gruppeninvarianten und die konfigurierten Raumgruppenregeln ab. Eine symbolische Weiterverarbeitung kann ausgewählte F-Terme, Felderpools, höhere Gradprofile und eindeutige Ressourcenlimits ausbauen. Numerische Yukawas, dynamische VEVs und vollständige Massenmatrizen sind eigenständige Arbeitsbereiche. |
| Phänomenologie | Die RL-Seite besitzt eine erste exakte Hyperladungs- und Spektrumsauswertung. In der Library fehlen sichtbare Untergruppen, Nettochiralität, Generationenzählung, Exoten und Betafunktionen als validierter Scanvertrag. Eine Abnahme braucht Referenzhyperladungen, exakte Normierungen und eine nachprüfbare Zuordnung der Darstellungen und Multiplizitäten. |
| Modellerzeugung und Suche | Präfixmasken helfen bei der Erzeugung eines affinen Vektors aus einem endlichen Alphabet. Auswahl von Profilen, Generator für mehrere unabhängige Slots, physikalisch begründete Deduplikation, streamende Ergebnisausgabe und Wiederaufnahme sind als Library-Workflow offen. |
| Weitere Eingabeprofile | Generalisierte Torsion, frei wirkende Wilsonlinien sowie weitere Gitter- und Theorievarianten brauchen eigene Referenzen und explizite Grenzen. Die geprüften Spin32-Standardeinbettungen und drei positiven affinen C++-Beispiele geben Ansatzpunkte. |

Für Massensuchen würde ich zunächst einen deterministischen nativen Scanner für **ein festes, publiziertes Physikprofil** bauen. Er erzeugt oder liest Kandidaten in Chunks, prüft die Einbettung, führt nur sichere Frühfilter aus und schickt Treffer und unentschiedene Kandidaten an die exakte Vollrechnung. Anomalieverletzung, Budgetabbruch, fachlich ungültig und technisch fehlgeschlagen bekommen getrennte Zustände. Ein stabiler Schlüssel aus Profil, exakter Eingabe, Library-Version und Optionen ermöglicht Wiederaufnahme und schrittweisen Export. Äquivalenzreduktion darf erst eingesetzt werden, wenn die zur Projektion gehörenden Phasen mit in der Äquivalenzdefinition stecken.

Ein Skalierungstest kann mit 1.000, 10.000 und 100.000 Eingaben prüfen, dass Speicher je Chunk begrenzt bleibt und reproduzierbar dieselben Kandidaten ausgewertet werden. Laufzeit pro Vorschlag, pro vollständig geprüftem Modell und pro zertifiziertem Treffer sind verschiedene Kennzahlen. Den RL-Reward für gezielte Eichalgebra-Suchen kann der Adapter nach diesem Vertrag einschränken. Auf demselben Korpus lässt sich dann separat messen, wie viel Zeit in Hyperladung und Spektrumsbewertung steckt.

### Reihenfolge für die Freigabe

1. **Physik sperren und präzisieren.** Theorie-Gegenbeispiel, Wilson-Konjugation und nicht angewandte Torsion als Regression aufnehmen. Den RL-Adapterstatus korrekt abbilden. Für affine Fälle die importierten Referenzen, die zwei verletzten Kommutatoren und den Ordnung-eins-Positivfall als Abnahme verwenden.
2. **Ersten nutzbaren Massensuchpfad schaffen.** Den exakten CPU-3A₁-Vorfilter nach Validierung anbieten, deterministisch chunkweise laufen lassen und die Phasenberechnung im Solver amortisieren. Dieselben vollständigen Ergebnisse für alle Treffer verlangen.
3. **Katalog und Materieziele erweitern.** Profile mit belegtem Umfang im Wheel ausliefern und erst nach Abnahme weitere Geometrien freischalten. Hyperladung, Chiralität und Exoten schrittweise gegen unabhängige Referenzen auswerten.
4. **GPU bei belegter Amortisation integrieren.** Eine größere, zielgetriebene Pipeline mit gemessenen Transferkosten gegen den optimierten CPU-Pfad stellen. Feste Überlaufgrenzen und exakten Rückfall als Teil des Formats absichern.

## Reproduktion

Die Messungen sind im [Rohprotokoll](../tests/benchmark/audit_2026-12-11.json) abgelegt. Das Protokoll enthält die Zeitstichproben des nativen Stufenbenchmarks, die zwei Durchsatzläufe je Workerzahl, mehrere GPU-Laufmediane und die beobachteten API-Grenzfälle. Die hier beschriebenen Produktfehler bleiben am Stand 0.2.0 reproduzierbar. Die Audit-Skripte protokollieren ihr Verhalten. Für korrigierte Versionen gelten die beschriebenen Abnahmekriterien.

```bash
export PYO3_PYTHON="$PWD/.venv/bin/python"
cargo test --release --workspace --locked
cargo clippy --workspace --all-targets --locked -- -D warnings
cargo +1.85.0 check --workspace --all-targets --locked
cargo run --release --locked -p orbifolder-data --example audit_stages
# Mit frisch installiertem 0.2.0-Wheel
python tests/run_installed_tests.py
python tests/benchmark/audit_scan.py verify
python tests/benchmark/audit_scan.py throughput --count 48 --repeats 2
python tests/benchmark/audit_scan.py filters --repeats 7
for mode in summaries compact many; do
  python tests/benchmark/audit_scan.py "$mode" --count 32 --threads 4
done
# Mit glslangValidator und Vulkan-Headern
glslangValidator -V tests/benchmark/audit_gpu/z3.comp -o /tmp/orbifolder-audit-z3.spv
g++ -std=c++17 -O3 -march=native tests/benchmark/audit_gpu/z3.cpp \
  -lvulkan -o /tmp/orbifolder-audit-gpu
VK_DRIVER_FILES=/usr/share/vulkan/icd.d/radeon_icd.json \
  /tmp/orbifolder-audit-gpu /tmp/orbifolder-audit-z3.spv
```

Der frühere abgebrochene Lauf und die bloße Installation aus `.venv` gingen in die Prüfbilanz nicht ein. Dort war ursprünglich noch 0.1.0 installiert und die Shell wählte für Cargo ohne `PYO3_PYTHON` ein Python 3.10. Für die Abnahme verwendete ich das frische 0.2.0-Wheel in einer separaten Umgebung. Auf demselben Linux-Rechner bestanden zusätzlich je 23 Pakettests auf CPython 3.11.16 und 3.14.7. Die Audit-Messungen betreffen diesen Linux-Rechner, das beschriebene Vulkan-Gerät und die ausgewählten Korpora. Weitere Betriebssysteme, diskrete GPUs und die Vollabdeckung der 78 affinen Geometrien bleiben eigene Abnahmen.
