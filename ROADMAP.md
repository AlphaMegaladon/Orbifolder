# Mögliche Erweiterungen

Festgehalten am 2026-11-15 aus der Diskussion über die physikalische Abdeckung.
Dies ist eine Sammlung zukünftiger Arbeitsbereiche, keine Zusage bereits
implementierter Funktionen oder eines vollständigen Ports der C++-Programme.
Der aktuelle Umfang steht im [Portierungs- und Paketierungsreview](./docs/14_precommit_review.md).

## Stand nach v0.3.0

Der [Abnahmebericht](docs/20_release_0_3_0.md) beschreibt den Geometriekatalog,
den affinen Projektor und den gemessenen Eichalgebra-Vorfilter. Für alle
138 räumlichen IDs liegen Vergleichsrechnungen der drei Standardeinbettungen
vor. Eine der 414 C++-Referenzen verwendet rekonstruierte Zentralisatoren.

Offen bleiben insbesondere die Erweiterung über die separat geprüften
Potenz- und Sektionsbedingungen hinaus, die Unterschiede zu vier historischen
Wilson-Tabellen sowie unabhängige Vergleiche weiterer nichttrivialer
Wilsonlinien. Für Massensuchen sind ein nativer Batch für die allgemeine
Eichalgebra und ein CPU-/GPU-Vergleich mit exaktem Kontrollpfad sinnvoll.
Eine Klassifikation sichtbarer Materie und Hyperladung ist separat zu planen.
Der ursprüngliche [Arbeitsplan](docs/17_release_0_3_0_plan.md) und die folgenden
Abschnitte dokumentieren den Ausgangspunkt und die Abnahmekriterien.

## Eicheinbettungen für Rototranslationen

Die [Regression](tests/ground_truth/audit_affine.py) prüft in 0.3.0 mit
`--mode supported` die [zehn positiven und fünf negativen C++-Fälle](docs/evidence/affine_z2xz2_cpp_020.json).
`--mode guard` reproduziert die frühere Sperre mit 0.2.1.

Die archivierten SUSY- und non-SUSY-Kataloge enthalten dieselben 138 räumlichen
Geometrien. Bei 60 sind die sechs Translationskoordinaten jedes Twistgenerators
null, bei 78 besitzt mindestens ein Twistgenerator eine Verschiebung.
Die Rust-Geometrie verarbeitet solche Generatoren bereits. In v0.2.0 meldet
`validate_embedding` bei einer Generatorverschiebung ausdrücklich
`UnsupportedEmbedding`. Für die 60 reinen Drehungen lässt sich die Abdeckung
bereits mit v0.2.0 je Theorie und Geometrie gegen Referenzspektren prüfen.
[Geometrie und Einbettungsgrenze](docs/05_geometry_verification.md#bewusste-abdeckungsgrenzen)
· [Prüfung im Rust-Code](crates/orbifolder-core/src/geometry/embedding.rs#L313)

**Reproduzierbare Ausgangsfälle.** Die Tabelle zeigt `spectrum.field_count`
aus der [C++-Referenzrechnung](tests/ground_truth/probes/oracle.cpp).
Beide Varianten verwenden ihre mitgelieferten Modell-Shifts. Im dritten Fall
setzt man in der orthonormalen Eichbasis W₁ = W₂ = W₃ = (0¹², ½, ½, ½, ½).
Alle übrigen Wilsonlinien sind null.

| Z₂×Z₂-Geometrie | Wilsonlinien | SUSY E₈×E₈ | non-SUSY SO(16)×SO(16) |
| --- | --- | ---: | ---: |
| (1,2) | alle null | 424 | 664 |
| (10,2) | alle null | 184 | 304 |
| (10,2) | W₁ = W₂ = W₃ wie oben | 144 | 282 |

Bei (1,2) ist der Generator um e₂/2 verschoben. Der Katalog gibt W₂ Ordnung 1.
Bei (10,2) beträgt die Verschiebung (e₁ + e₂)/2, und die gekoppelten Linien
W₁, W₂ und W₃ erlauben Ordnung 2. Hier lässt sich der Beitrag (W₁ + W₂)/2
zum lokalen Eichshift direkt prüfen. Der SUSY-Lauf für (1,2) meldete beim
Berechnen einer Yukawa-Kopplung eine separate Metrikwarnung.
Die [Anleitung zur Oracle-Reproduktion](tests/ground_truth/README.md)
beschreibt die separat benötigten C++-Quellen. Die Geometriedateien
heißen `Geometry_Z2xZ2_1_2.txt` und `Geometry_Z2xZ2_10_2.txt`.

**Abnahmekriterien des ursprünglichen Plans.** Aus den affinen Raumgruppenrelationen die Bedingungen an
Shifts und Wilsonlinien sowie die zulässigen Koeffizientenperioden herleiten.
Lokale Eichshifts und Projektionsphasen für die Referenzfälle einzeln prüfen,
anschließend die 4D-Eichfaktoren und Feldmultiplizitäten mit C++ vergleichen.
Eine gezielt verletzte Relation als Negativtest aufnehmen. Die bestätigte
Abdeckung je Geometrie und Theorie ausweisen, einschließlich eigener
Referenzmodelle für SUSY Spin(32)/ℤ₂.

## Gekoppelte Wilsonlinien auf Z₄ als Validierungsfrage für die nächste Version

**Stand 0.3.0.** Die [Phasenregel für reine Drehungen](docs/19_physikalische_vorpruefung.md)
gilt jetzt mit effektiven Shifts und zusätzlichen Relationen auch im
[unterstützten affinen Profil](docs/20_release_0_3_0.md).

**Beobachtung mit Orbifolder 0.2.0.** Auf dem
non-SUSY-Hintergrund SO(16) × SO(16), Z₄ (1,1), identifiziert die Raumgruppe
die Paare W1/W2 und W3/W4. Der damalige Einbettungstest prüfte ihre Gleichheit
modulo Eichgitter. Welche unterschiedlichen Gitterrepräsentanten dieser Paare
sind in der implementierten Projektionsphasenkonvention konsistent?

Im Lauf `z4_point_group_transfer_020` bestanden alle 30.000 ausgewerteten
Einbettungen die Vorprüfung. Bei allen waren die Paare modulo Eichgitter
gleich, bei keiner waren beide Paare komponentenweise identisch. Erst die
Prüfung der 4D-Spektren meldete 86 Auswertungen als anomaliefrei. Diese Quote
beschreibt die verwendete Suche. [Einbettungstest](crates/orbifolder-core/src/geometry/embedding.rs)

**Gegenprobe.** Aus jedem der zwölf Suchjobs wurde je ein Fall mit bestandener
und einer mit fehlgeschlagener Anomalieprüfung ausgewählt. Die 24 rationalen
Modelleingaben, Vergleichswerte, Anomaliespuren und Quellhashes liegen im
Repository. [Einzelbefunde und Auswahlverfahren](docs/evidence/z4_wilson_020.json)

| Eingabe und Prüfung | Beobachtung |
| --- | --- |
| Originalvektoren, unveränderter C++-Katalog | Der Loader lehnte alle 24 Eingaben wegen der Wilsonlinien-Relationen vor der Spektrumberechnung ab. |
| Dieselben Vektoren, C++-Katalogkopie mit `none` im Abschnitt `begin identical WLs` | Bei allen 24 stimmten einfache Eichfaktoren, U(1)-Anzahl sowie masselose und tachyonische Feldzahlen mit 0.2.0 überein. Für alle zwölf unter 0.2.0 auffälligen Fälle zeigen die C++-Spurdaten eine verletzte Anomaliebedingung. Der C++-Rückgabewert meldete elf davon als erfolgreich. |
| Kontrollmodelle mit W2 := W1 und W4 := W3, unveränderter Katalog | Beide Implementierungen meldeten alle 24 Kontrollmodelle als anomaliefrei. Bei 13 änderte sich durch das Gleichsetzen die Zahl masseloser Felder. |

**Reproduzierbarer Einzelfall.** Der erste Eintrag in den Einzelbefunden
enthält den Legacy-Eingabetext im Feld `model`. Auf der orthonormalen
Torusbasis dreht der räumliche Generator die drei Ebenen um +90°, +90° und
−180°. Für die Originalvektoren zählt 0.2.0 614 masselose Felder. In der
C++-Diagnose haben die drei SU(2)-Faktoren 23, 17 und 13 Dubletts. Mit den
beiden exakt gleichgesetzten Paaren ergeben sich 822 masselose Felder.
[Dokumentierter C++-Fehler im Anomalierückgabewert](tests/ground_truth/ANOMALY_VALIDATION_AUDIT.md)

**Abnahmekriterien des ursprünglichen Plans.** Für diesen Einzelfall und einen anomaliefreien Originalfall
die Phasen der gekoppelten Translationen in den verdrehten Sektoren unabhängig
herleiten und mit den im Spektrum verwendeten Projektionen vergleichen. Dabei
klären, ob eine zusätzliche Einbettungsbedingung fehlt, ob die
Repräsentantenwahl eine andere Projektionsphase erfordert oder ob das Profil
im Geltungsbereich der API eingeschränkt werden muss. Aus dem Ergebnis einen
Regressionstest mit Original- und Kontrollvektoren ableiten und dokumentieren,
welche Aussage `validate_embedding` vor der Spektrumberechnung erlaubt.

## Nächste mögliche Arbeitspakete

1. **Phänomenologie:** Standardmodell-/PS-/SU(5)-Einbettungen, Hyperladungswahl,
   chirale Generationen, exotische Felder und Betafunktionen nachvollziehbar
   bestimmen. Bestehende C++-Routinen können zusätzliche Referenzen liefern.
2. **Symbolische SUSY-Analyse:** Kopplungsprofile schrittweise erweitern,
   symbolische Superpotentiale/Massenmatrizen und F-Term-Ableitungen auch in
   Python bereitstellen. Nicht berechnete Koeffizienten symbolisch erhalten.
3. **Vorgegebene Vakuumerwartungswerte:** Ungebrochene Eichsymmetrie und
   Massenmatrixstruktur für explizit angegebene VEVs untersuchen; Annahmen zu
   Kählerpotential, Normierung und F-/D-Bedingungen dokumentieren.
4. **Breitere Eingaben:** Weitere Geometrien und vollständige Spin(32)-Spektren
   durch unabhängige Referenzen absichern; Torsion, Rototranslations-Einbettungen
   und zusätzliche Wilsonlinienprofile ausdrücklich abgrenzen und erweitern.
5. **Modellsuche:** Geseedete Erzeugung gültiger Einbettungen, Äquivalenztests,
   Duplikaterkennung und begrenzte Scans. Ein endlicher Scan ist keine
   vollständige Klassifikation aller heterotischen Kompaktifizierungen.

## Größere Forschungs- und Implementierungsschritte

- Numerische Stringamplituden/Yukawa-Kopplungen, Feldnormierungen und die
  Abhängigkeit von geometrischen Moduli berechnen.
- Moduli- und Vakuumstabilisierung, SUSY-Brechung sowie Quantenkorrekturen
  untersuchen; eingegebene Parameter von dynamisch bestimmten Größen trennen.
- Renormierungsgruppenentwicklung und unter diesen Voraussetzungen Massen und
  Mischungen bei niedrigen Energien bestimmen.
- Andere Kompaktifizierungsklassen wie glatte Calabi–Yau-Räume mit Eichbündeln,
  asymmetrische Orbifolds oder allgemeinere Flusshintergründe benötigen eigene
  Eingabemodelle und Rechenverfahren.

F-/D-Term- und Superpotentialanalysen beziehen sich auf SUSY-Konstruktionen.
Ein non-SUSY-Potential benötigt eine eigenständige Beschreibung. Ein nach
Auswahlregeln erlaubter Term ist noch keine numerisch berechnete Amplitude.

Für jedes neue Profil zuerst Umfang, Referenzen und Negativfälle festlegen.
Die sieben bestehenden Modell-Fixtures bleiben als Regression erhalten.
Performance künftig zusätzlich mit identischem Physikumfang und vergleichbaren
Ein-/Ausgabegrenzen zwischen C++ und Rust messen; Skalierung und Exportkosten
weiter getrennt berichten.
