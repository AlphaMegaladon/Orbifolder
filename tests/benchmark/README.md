# Reproduzierbare Messung

```bash
cargo build --release --locked -p orbifolder-data --example snapshot
# .venv und Entwicklungsabhängigkeiten vorher einrichten (siehe unten)
.venv/bin/python tests/benchmark/run.py --repeats 3 --build-root "$PWD/tests/ground_truth/.build/ubuntu-24.04" --output tests/benchmark/ubuntu-2026-11-15.json
```

[latest.json](./latest.json) enthält Rohwiederholungen, Messumfang, Compiler,
Hardware, Quellen-/Lock-/Input-/C++-Link-SHA-256 und getrennte Exportkosten.
Die C++-Probes müssen unter `<build-root>/{susy,non_susy}/` gebaut sein. Der
Runner akzeptiert `--build-root` oder `LEGACY_BUILD_ROOT`; ohne beides gilt
`tests/ground_truth/.build/`. Die frischen Ubuntu-Builds entstehen entsprechend
der Entwicklungsanleitung unter `.build/ubuntu-24.04/`. Probes verlinken mit:

```bash
LEGACY_BUILD_ROOT="$PWD/tests/ground_truth/.build/ubuntu-24.04" bash tests/ground_truth/build_probes.sh susy non_susy
```

In `.venv` muss außerdem das aktuelle Release-
Wheel installiert sein, da der Runner auch `import orbifolder` verwendet.
Siehe [Ubuntu-Setup](../../docs/11_development_ubuntu.md).
`latest.json` enthält historische Messungen des dort protokollierten Rechners,
keine aktuelle Geschwindigkeitszusage für diesen Checkout. Runtimekopien und Prüfung der
Ausgaben sind außerhalb der Zeitmessung; die Originalquellen bleiben unverändert.

Die 1000-Auswertungen-Messung wiederholt die sieben bestätigten Eingaben mit
gemeinsamen immutable Geometrien in 32er-Chunks; sie erzeugt keine 1000 neuen
unterschiedlichen physikalischen Modelle. Der
[Release-Bericht](../../docs/09_final_verification_and_release.md) interpretiert
Laufzeiten und Abdeckungsgrenzen.


Die [Ubuntu-Messung vom 2026-11-15](./ubuntu-2026-11-15.json) wurde mit frisch
gebauten C++-Probes auf dem aktuellen Rechner wiederholt. Median: Rust seriell
3,031 s, Rayon/8 Threads 1,149 s, also 2,64× innerhalb des Rust-Workloads.
Der C++-Probe-Batch benötigt 13,183 s bei anderem Messumfang. Vollständiger
Python-Export kostet zusätzlich 9,642 s. Interpretation und Grenzen:
[Portierungs-/Paketierungsreview](../../docs/14_precommit_review.md).

## Physikalische Regressionen ab 0.2.1

Nach Installation des Wheels vergleicht `python tests/benchmark/check_wilson_phases.py`
die Vorprüfung, die Präfixmasken und die Spektren mit den eingefrorenen
Gegenproben. Der Standardlauf braucht weder das RL-Projekt noch die
ursprünglichen C++-Programme. `python tests/ground_truth/audit_affine.py --mode supported`
prüft die positiven und negativen Referenzen für affine Einbettungen ab
0.3.0. Beide Läufe gehören zur [Linux-Releaseprüfung](../verify_release.sh).
Mit 0.2.1 prüft `--mode guard` stattdessen die damalige Abdeckungsgrenze.

Die optionalen Katalogdaten und der Umfang der Vergleiche sind im
[Bericht zur Vorprüfung](../../docs/19_physikalische_vorpruefung.md) beschrieben.
Die älteren Skripte `release_020.py` und `audit_wilson.py` setzen für ihre
historischen Spektrumsvergleiche das unveränderte 0.2.0-Paket voraus.

## Exakter Vorfilter für die Eichalgebra

```bash
cargo run --release --locked -p orbifolder-data --example audit_gauge -- \
  tests/benchmark/audit_gauge_corpus.json 3
```

Der Korpus enthält 36 verschiedene Einbettungen auf reinen Drehgeometrien
aus allen drei Theorie- und Gitterkombinationen. Sechs haben die
nichtabelsche Zielalgebra 3A₁. Die allgemeine Probe rekonstruiert aus den
überlebenden Elternwurzeln die gesamte ADE-Faktormultimenge. Sie muss bei
jedem Modell exakt mit der Vollrechnung und dem archivierten Spektrum
übereinstimmen, einschließlich mehrfach auftretender Faktoren.

Der Bericht gibt die Rohzeiten von fünf seriellen Pfaden aus. `full`
berechnet jedes Spektrum. `general` prüft die vorbereitete Einbettung und
deren ADE-Faktormultimenge. `rational` und `fixed` prüfen das 3A₁-Prädikat
mit rationaler Arithmetik beziehungsweise mit beschränkten ganzzahligen
Restklassen. `native` verwendet dieselbe Rust-Funktion wie
`Geometry.gauge_algebra` und vergleicht auch die U(1)-Anzahl mit dem
Vollpfad. Alle Vorfilter rechnen bei Treffern das volle Spektrum und
verlangen dieselbe Summary wie im Vollpfad. Die anschließende Vollrechnung
prüft die Einbettung des Treffers erneut. `microseconds_per_candidate`
misst die Validierung, die drei Prädikate und die native Vorprüfung
einschließlich ihrer Validierung. Der Geometrieaufbau und der
Python-Export liegen außerhalb der Messung.

Die Ganzzahlprobe ist auf das im Korpus belegte Ordnungsprofil beschränkt
und nutzt bei unpassenden Koordinaten den rationalen Pfad. Die Messung
verwendet 1/6 Treffer und einen CPU-Thread. Rototranslationen brauchen
effektive Generator-Shifts einschließlich der Wilsonbeiträge. Dieser
Benchmark lässt solche Einbettungen am Eingang ausdrücklich aus.
