# Orbifolder 0.3.0 – Geometriekatalog und physikalische Abnahme

Stand 13. Dezember 2026. [Arbeitsplan](17_release_0_3_0_plan.md) · [Katalog und C++-Herkunft](../tests/ground_truth/CATALOG.md) · [Abdeckung je Paar](../python/orbifolder/catalog_coverage.json)

**Was sich praktisch ändert.** Man kann eine von 138 Geometrien wählen und sofort ein Beispielmodell rechnen. Bei 78 dieser Geometrien geht mit der Drehung eine Verschiebung einher. Bewegt man sich etwa eine halbe Gitterstrecke, wirkt auch der entsprechende Anteil der Wilsonlinie auf die Projektion der Teilchen. Ein über die ganze Strecke unsichtbarer Unterschied kann auf halber Strecke sichtbar sein. Im Beispiel Z₂×Z₂ (1,2) ändert eine solche Linie die Eichalgebra von E₆+E₈ auf D₈+E₆ und die Zahl masseloser Felder von 424 auf 266.

## Belegter Rechenumfang

| Profil | Reine Drehungen | Mit Verschiebung | Davon C++ mit rekonstruierter Tabelle |
| --- | ---: | ---: | ---: |
| `susy_e8xe8` | 60 | 78 | 0 |
| `susy_spin32` | 60 | 78 | 0 |
| `non_susy_so16xso16` | 60 | 78 | 1 |

Bei den **414 Standardeinbettungen** stimmen die einfachen Eichfaktoren einschließlich Wiederholungen, die U(1)-Anzahl, die masselosen und tachyonischen Feldzahlen sowie die Anomalieentscheidung mit den Vergleichsrechnungen überein. Für die 180 bisherigen Paare reproduzierte auch das installierte 0.2.1-Paket alle fünf Angaben. Der vollständige native Summary-Export stimmt für jedes Paar zwischen Einzelrechnung über die ID und Batch aus expliziten Daten überein. Der neue Eichalgebra-Aufruf liefert dieselben Faktoren in derselben Reihenfolge und dieselbe U(1)-Anzahl.

Die 413 ursprünglichen C++-Eingaben und die getrennte Rekonstruktion sind im [Katalog](../python/orbifolder/catalog.json) mit SHA-256-Hashes hinterlegt. Zwei vollständige Erzeugungsläufe waren auf dem Prüfsystem bytegleich. Für non-SUSY `Z2xZ2_2_3` ist die Originaltabelle beschädigt. Die Übernahme der geprüften räumlichen Zentralisatoren zusammen mit dem Witten-Generator liefert in C++ und Rust 376 masselose Felder. Zwei automatische C++-Versuche ergaben 74 bzw. 706 und scheiterten an fehlenden Sektoren bzw. nicht kommutierenden Elementen. Der Eintrag behält daher `reference_status="unavailable"` für das Original und `comparison="reconstructed"` für den gelungenen Vergleich.

**Grenze des Nachweises.** Die fünf Vergleichswerte belegen die jeweilige Standardeinbettung. Andere Wilsonlinien, alle einzelnen Ladungen, Kopplungen und Superpotentiale brauchen eigene Prüfungen. Die historische [C++-Anomalieentscheidung](../tests/ground_truth/ANOMALY_VALIDATION_AUDIT.md) hat bekannte Fehler. Orbifolder berechnet die Anomalien selbst. Bei geänderten Modellen die einzelnen Prüfungen im Ergebnis ansehen. `anomaly_status="computed"` mit `is_anomaly_free=False` ist eine ausgeführte, fehlgeschlagene Prüfung. Ohne Prüfung ist der Wert `None`.

## Verwendung für einzelne Modelle und Suchen

```python
from orbifolder import Executor, catalog

profile = "susy_e8xe8"
entries = catalog.entries(profile=profile, verified="spectrum", affine=True)
assert len(entries) == 78
key = "Z2xZ2_10_2"
g = catalog.geometry(key, profile=profile)
params = catalog.standard_embedding(key, profile=profile)
assert g.validate_embedding(**params)["status"] == "verified"
assert g.build_model(**params).compute().summary()["massless_count"] == 184

for j in range(3):
    params["wilson_lines"][j] = [0] * 12 + ["1/2"] * 4
early = g.gauge_algebra(**params)
assert early["status"] == "verified"
row, = Executor(threads=1).compute_summaries([g.request(**params)])
assert row["status"] == "ok" and row["summary"]["massless_count"] == 144
```

`catalog.entries()` gibt jede räumliche ID einmal aus. Die Filter `profile`, `point_group`, `affine` und `verified` lassen sich kombinieren. Die Prüfstufen heißen `geometry`, `embedding` und `spectrum`. `coverage[profile]` enthält die Herkunft und den Vergleichsstatus. Die beiden räumlichen Translationen in der Liste bleiben über die Profile gleich. `geometry.embedding_profile()` zeigt die drei tatsächlichen Slots mit dem Witten-Generator an erster Stelle bei non-SUSY bzw. einem Füllslot am Ende bei SUSY. Die Geometrie enthält keine automatisch ergänzten Kopplungsregeln. Die bisherigen drei Presets bleiben verfügbar.

Die vorbereitete Geometrie kann man für viele Eingaben wiederverwenden. Bei einem Ziel für die vollständige nichtabelsche Algebra vergleicht man sortierte Faktorlisten. Eine Menge würde mehrfache Faktoren verlieren. Nur ein abgesicherter Fehltreffer darf aufgrund der Algebra entfallen. Bei `unknown` bleibt die Zielentscheidung offen. Die Vollrechnung bleibt für Treffer und für offene Fälle maßgeblich. Eine bereits bei der Einbettung nicht unterstützte Eingabe bleibt auch dort gesperrt. Cache-Schlüssel sollten Version, räumliche ID, Profil, vollständige Eingabe und Rechenoptionen berücksichtigen.

## Herleitung des unterstützten affinen Profils

Die Konvention der Eingabedateien ist linear in der tatsächlichen Translation. Für Generatoren $a_i=(R_i,t_i)$ der Punktgruppenordnung $N_i$, rohe Shifts $V_i$ und $W(x)=\sum_j x_j W_j$ gilt

$$
U_i=V_i+W(t_i),\qquad V(g)=\sum_i f_i V_i+W(x_g).
$$

Die API erwartet weiterhin $V_i$. Der Kern bildet $U_i$ selbst. Bei (10,2) ist der Zusatz $(W_1+W_2)/2$. Die modularen Paarungen und die Eichwurzeln benutzen dieselben effektiven Generatoren wie die Zustandsprojektion. Im 424-Felder-Beispiel kann man $W_2$ um eine orthogonale Wurzel $\lambda$ im zweiten E₈ und $V_a$ um $-\lambda/2$ ändern. Die effektiven Shifts, projizierten Sektoren und das Kompaktspektrum bleiben gleich. Eine zusätzliche modulare Prüfung der rohen Shifts würde dieses Beispiel verwerfen.

### Relationen und Phasen

1. Im abelschen Eichbild müssen die Translationen $r_{ij}=(R_i-I)e_j$ und $c_{ij}=t_i+R_i t_j-t_j-R_j t_i$ ins Eichgitter $\Gamma$ abgebildet werden. Ein Verstoß ergibt `failed` mit `wilson_relation`. Die Vorprüfung nennt die betroffenen Slots und den exakten Vektor.
2. Die Generatorpotenz ist die ganzzahlige Translation $P_i=\sum_{k=0}^{N_i-1}R_i^kt_i$. Zuerst gilt die echte Bedingung $N_iU_i-W(P_i)\in\Gamma$. Der implementierte Projektor behandelt die zwei Beiträge separat und fordert auch $W(P_i)\in\Gamma$.
3. Sei $s(f)$ die Translation des geordneten Produkts $a_0^{f_0}a_1^{f_1}a_2^{f_2}$. Die Korrektur $C_f=s(f)-\sum_i f_it_i$ kann gebrochen sein. Für $x_g=s(f)+n$ gilt $V(g)=\sum_i f_i U_i+W(n)+W(C_f)$. Auch $W(C_f)$ muss im unterstützten Profil in $\Gamma$ liegen. Scheitert nur die zusätzliche Gitterbedingung in Schritt 2 oder 3, liefert die API `unknown` mit `unsupported_affine_lift`.
4. Die 45 modularen Prüfungen verwenden $X=(U_0,U_1,U_2,W_1,\ldots,W_6)$ mit den Ordnungen $o$ des Profils und den Twists $v$, bei Wilsonlinien null. Gefordert ist $\gcd(o_i,o_j)(X_i\cdot X_j-v_i\cdot v_j)\in2\mathbb Z$. Für jedes $b$ aus $r,c,P,C$ muss $W(b)$ mit allen neun $X_i$ gerade paaren. Zusätzlich prüft der Kern gebrochene Sektionskorrekturen gegenseitig. Das gerade Eichgitter garantiert gerade Quadrate, aber zwei verschiedene Gittervektoren können ein ungerades Skalarprodukt haben.

**Warum das hinreicht.** Beim Umsortieren eines Produkts erzeugt das Verschieben einer ganzzahligen Translation an einer Drehung vorbei Kombinationen der $r$. Das Vertauschen der Drehgeneratoren erzeugt $c$, das Reduzieren ihrer Exponenten $P$. Der Übergang zwischen geordnetem Produkt und tatsächlichem lokalen Shift trägt $C$ bei. Die verbleibenden Überträge $N_i(U_i,v_i)$ paaren wegen der modularen Bedingungen gerade mit allen neun Generatorzeilen. Ihre Paarungen mit den Korrekturen sind durch Schritt 4 abgedeckt. Damit verschwindet die Änderung der halben bilinearen [Vakuumphase](19_physikalische_vorpruefung.md#warum-die-wilsonprüfung-funktioniert) modulo eins nach Umbenennen der Gitterimpulse. Das ist eine hinreichende Konvention. Die Klassifikation allgemeiner gekoppelter Potenzrelationen bleibt offen.

`error.relation` zählt ab null. Zuerst kommen die 18 Spalten $r$, bei affinen Generatoren dann die drei $c$ in der Reihenfolge (0,1), (0,2), (1,2). Danach folgen die drei $P$ und die paarweise verschiedenen, von null abweichenden $C$. Die drei Listen heißen `wilson_relations`, `affine_lift.power_translations` und `affine_lift.section_corrections`. Der Fehler `unsupported_wilson_phase` enthält außerdem den gepaarten effektiven Slot und den Wert. Die Präfixmaske setzt dieselben Bedingungen als lineare und quadratische Kongruenzen um.

### Unabhängige Linien und sichere Perioden

Für die im Profil trivialen Translationen bestimmt der Kern $\mathbb Z^6\cap\mathrm{span}_{\mathbb Z}\{r,c,P,C\}$. Multipliziert man die Spaltenmatrix $B$ mit dem gemeinsamen Nenner $D$, so liefert die Smith-Normalform $U(DB)V=\mathrm{diag}(d)$. Ein ganzzahliges $x$ gehört zum gesuchten Gitter, wenn $d_i$ jeweils $D(Ux)_i$ teilt und die übrigen transformierten Komponenten null sind. Die Basis entsteht aus den Spalten von $U^{-1}$ mit Faktoren $d_i/\gcd(d_i,D)$. Der Quotient liefert `wilson_orders`, `wilson_aliases` und `wilson_quotient`. Die Aliasliste allein erfasst etwa inverse Klassen nicht. Gebrochene Korrekturen und Phasen bleiben separat zu testen.

Für $L=\mathrm{kgV}(o_i)$ genügt pro rohem Shift die Änderung um $2L\lambda$ mit $\lambda\in\Gamma$. Für $W_j$ genügt $2LD_j\lambda$, wobei $D_j$ alle Nenner der jeweiligen Koordinate von $t_i$ und $C_f$ aufnimmt. Jeder lokale Shift ändert sich dann um ein Vielfaches von $2L$ im Gitter. Damit bleiben auch die halbierten Paarungen modulo eins erhalten. `gauge_lattice_periods` gibt diese hinreichenden, eventuell größeren als minimalen Perioden in **ganzen Eichgittervektoren** an. Bei einer Suchbasis $\lambda/q$ sind es entsprechend $q$-mal so viele Koeffizientenschritte. Eine freie Achse mit `None` muss im gegenwärtigen Profil null bleiben.

## Gegenproben mit Wilsonlinien

Die [zehn C++-Fälle](evidence/affine_z2xz2_cpp_020.json) prüfen zusätzlich die lokalen Shifts, ausgewählte Projektionsphasen und die Multiplizitäten nach Multiplettart und Darstellungsdimension. Fünf gezielt verletzte Wilsonrelationen scheitern mit den betroffenen Slots vor der Spektrumberechnung. Der Vergleich verwendet dieselben Modellvektoren wie die eingefrorenen C++-Eingaben.

| Z₂×Z₂ | SUSY E₈×E₈ | SUSY Spin(32)/ℤ₂ | non-SUSY SO(16)×SO(16) |
| --- | ---: | ---: | ---: |
| (1,2), ohne Wilsonlinien | 424 | 498 | 664 |
| (1,2), W₂ im Eichgitter, V fest | 266 | – | – |
| (10,2), ohne Wilsonlinien | 184 | 218 | 304 |
| (10,2), W₁=W₂=W₃ mit vier halben Einträgen | 144 | 196 | 282 |

Zusätzlich bestehen die 38 Wilson-Gegenproben aus [0.2.1](19_physikalische_vorpruefung.md#gegenproben-und-grenzen). Alle 38 Originale liegen außerhalb der Phasenkonvention. Alle 38 gleichgesetzten Kontrollen bestehen. Auch ein ungleiches, phasenkonsistentes Paar und 16 konjugierte Darstellungen der sieben bisherigen Referenzmodelle behalten ihr vollständiges Kompaktspektrum.

Eine [zusätzliche Maskenprüfung](../tests/benchmark/check_affine_masks.py) variiert auf allen 234 affinen Paaren zuerst die an den Verschiebungen beteiligten Wilsonlinien gemeinsam, dann einen Shift zusammen mit einer Linie. Zwei überlappende Richtungen mit je vier Koeffizienten erzeugen 7.488 Belegungen. 1.197 bestehen, 5.969 verletzen eine geprüfte Bedingung und 322 liegen außerhalb des unterstützten Profils. Die Masken stimmen an allen Endpunkten und bei 9.828 Präfixen mit der vollständigen Aufzählung überein. Das prüft die Suchlogik für diese Bereiche.

### Abweichende Wilson-Metadaten

Bei **134 von 138 IDs** stimmen Achsenordnungen und Aliasgruppen mit dem Archiv überein. Die vier Ausnahmen sind über `wilson_metadata_matches=False` auffindbar. Die folgenden separaten SUSY-E₈×E₈-Proben halten die effektiven Shifts fest. Die Zahlen in den Ordnungsspalten entsprechen den sechs Torusachsen.

| ID | Archiv | Profil 0.3.0 | Masselose Felder ohne → mit Wilsonlinien |
| --- | --- | --- | ---: |
| `Z2xZ4_2_4` | 1 1 2 2 2 2 | 1 1 1 1 2 1 | 288 → 216 |
| `Z3xZ3_2_4` | 1 1 1 1 1 1 | 3 3 3 3 3 3 | 196 → 114 |
| `Z4xZ4_1_4` | 1 1 1 1 1 1 | 2 2 1 1 2 2 | 412 → 236 |
| `Z4xZ4_4_2` | 1 1 1 1 1 1 | 1 1 2 2 2 2 | 460 → 256 |

Alle vier Proben bestehen die unabhängigen Sektionsprodukt- und Modularprüfungen und ergeben tachyon- und anomaliefreie Spektren. Beim zweiten Fall erzeugen zwei Aliasgruppen inverse Klassen eines einzigen zyklischen Quotienten der Ordnung drei. Der unveränderte C++-Loader akzeptiert die erste Probe und weist die drei anderen wegen seiner Wilsonvorgaben ab. In getrennten temporären Kopien wurden nur die zulässigen Ordnungen ersetzt und die erzwungene Gleichheit der Linien aufgehoben. Dann reproduziert C++ die fünf Vergleichswerte auch für die drei anderen Proben. Das kontrolliert die Spektrumsrechnung unter diesen Eingaben. Die abweichenden Metadaten bleiben als offene Kompatibilitätsfrage ausgewiesen. Diese Diagnosefälle werden separat von den 414 Standardvergleichen gezählt.

## Geschwindigkeit der Eichalgebra-Vorprüfung

Die 4D-Eichwurzeln müssen ganzzahlig mit den effektiven Generator-Shifts und den sechs primitiven Wilsonlinien paaren. Vorprüfung und Spektrumsrechnung verwenden dieselbe exakte Wurzelzerlegung. Für ein gültiges Modell entfallen im Vorfilter die Zustandssuche und die gesamte Materie- und Anomalierechnung.

Im [Korpus](../tests/benchmark/audit_gauge_corpus.json) trafen sechs der 36 Modelle aus drei Profilen exakt 3A₁. Die Vorprüfung erkannte **alle sechs Treffer und alle 30 Fehltreffer**. Jede Treffer-Summary stimmte nach vollständiger Weiterverarbeitung mit derjenigen des Vollpfads überein. Gemessen wurde im Rust-Release-Build auf einem AMD Ryzen 7 5700U mit einem Thread, vorbereiteten Geometrien und drei Durchgängen mit wechselnder Reihenfolge. Die [Rohzeiten](evidence/gauge_preflight_030.json) enthalten auch die experimentellen Implementierungen.

| Pfad | Sekunden für 36, Median | Spanne | Zeit je Kandidat | Kandidaten/s |
| --- | ---: | ---: | ---: | ---: |
| Alle Spektren | 23,54 | 20,74–30,80 | 654 ms | 1,53 |
| Öffentliche Vorprüfung im Rust-Kern und sechs Spektren | 5,66 | 4,03–9,23 | 157 ms | 6,36 |

Das Verhältnis der Mediane beträgt 4,16. Die Vorprüfung allein benötigte im Mittel 5,24 ms pro Modell. Während der Messung liefen weitere Builds und Tests. Die Streuung ist entsprechend groß. Die Messung gilt für diesen CPU-Korpus mit reinen Drehungen und einer Trefferquote von einem Sechstel. Bei vielen Treffern kostet die wiederholte Einbettungsprüfung zusätzliche Zeit. Für GPU-Suchen bleiben Vektorisierung und die sichere Rückkehr zur exakten Arithmetik eigene Aufgaben. Die öffentliche Schnittstelle enthält weder ein festes Ziel noch eine Bewertungsfunktion.

## Reproduktion

Mit installiertem 0.3.0-Wheel aus dem Repository-Stamm ausführen. Alle folgenden Befehle funktionieren ohne C++-Archive.

```bash
python tests/ground_truth/audit_affine.py --mode supported
python tests/benchmark/check_wilson_phases.py
python tests/benchmark/check_affine_masks.py
python tests/ground_truth/check_catalog_wilsons.py
python tests/ground_truth/verify_catalog.py --threads 4
cargo run --release --locked -p orbifolder-data --example audit_gauge -- tests/benchmark/audit_gauge_corpus.json 3
```

Der [Kataloggenerator](../tests/ground_truth/build_geometry_catalog.py) benötigt die [separat gebauten Originalprogramme](../tests/ground_truth/CATALOG.md#reproduktion). Für die vier zusätzlichen C++-Diagnosen `check_catalog_wilsons.py --build-root "$LEGACY_BUILD_ROOT"` verwenden. Nach einer Katalogänderung zuerst das Wheel mit dem neuen Katalog installieren, dann `verify_catalog.py --write` ausführen und das Wheel mit dem neuen Nachweis erneut bauen. Eine fremde Hash- oder Versionszuordnung führt beim Auflisten zu einem Fehler.
