//! Time the public native stages on the seven pinned model inputs.
use orbifolder_core::{
    anomalies::{AnomalyOptions, analyze_anomalies},
    geometry::{embed, validate_embedding},
    physics_engine::{calculate_spectrum, solve_sectors},
};
use orbifolder_data::ModelData;
use serde_json::{Value, json};
use std::hint::black_box;
use std::sync::Arc;
use std::time::Instant;

fn timed<T>(repeats: usize, mut run: impl FnMut() -> T) -> Value {
    black_box(run());
    let mut measurements = (0..repeats)
        .map(|_| {
            let start = Instant::now();
            let result = run();
            let elapsed = start.elapsed().as_secs_f64() * 1000.0;
            black_box(result);
            elapsed
        })
        .collect::<Vec<_>>();
    measurements.sort_by(f64::total_cmp);
    json!({"median_ms": measurements[repeats / 2], "samples_ms": measurements})
}

fn main() {
    let sectors_only = std::env::args().nth(1).as_deref() == Some("--sectors-only");
    let inputs: Value =
        serde_json::from_str(include_str!("../../../tests/python/model_inputs.json")).unwrap();
    let mut cases = serde_json::Map::new();
    for (name, entry) in inputs.as_object().unwrap() {
        let data: ModelData = serde_json::from_value(entry["model"].clone()).unwrap();
        let geometry = data.geometry.build().unwrap();
        let request = data
            .request_prepared(Arc::clone(&geometry), data.embedding().unwrap())
            .unwrap();
        let limits = request.options.limits;
        let search = request.options.tachyons;
        let embed_model = || {
            embed(
                Arc::clone(&geometry),
                request.embedding.clone(),
                request.theory,
            )
            .unwrap()
        };
        let model = embed_model();
        let solve = || solve_sectors(&model, search, limits).unwrap();
        let repeats = 9;
        if sectors_only {
            cases.insert(name.clone(), timed(repeats, solve));
            continue;
        }
        let solved = solve();
        let assemble = || calculate_spectrum(&solved, limits).unwrap();
        let spectrum = assemble();
        cases.insert(
            name.clone(),
            json!({
                "geometry": timed(repeats, || data.geometry.build().unwrap()),
                "validation": timed(repeats, || validate_embedding(&geometry, &request.embedding).unwrap()),
                "embed_including_validation": timed(repeats, embed_model),
                "sectors": timed(repeats, solve),
                "representations_including_gauge_basis": timed(repeats, assemble),
                "anomalies_including_rebase": timed(repeats, || analyze_anomalies(&spectrum, AnomalyOptions::default()).unwrap()),
            }),
        );
    }
    println!("{}", serde_json::to_string_pretty(&cases).unwrap());
}
