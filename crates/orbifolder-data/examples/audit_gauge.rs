//! Audit prototype for an exact 3A1 prefilter, including full-physics survivors.
use orbifolder_core::{
    execution::{ModelRequest, compute},
    geometry::{embedding_orders, validate_embedding},
    math_core::{GaugeLattice, GaugeVector},
};
use orbifolder_data::{GeometryData, ModelData, summary};
use serde_json::{Value, json};
use std::collections::{BTreeMap, BTreeSet};
use std::hint::black_box;
use std::time::Instant;

struct Roots {
    positive: Vec<GaugeVector>,
    doubled: Vec<[i32; 16]>,
}

impl Roots {
    fn new(lattice: GaugeLattice) -> Self {
        let positive: Vec<_> = lattice
            .roots()
            .into_iter()
            .filter(|root| {
                root.coordinates().iter().find(|x| !x.is_zero()).unwrap()
                    > &orbifolder_core::math_core::Rational::ZERO
            })
            .collect();
        let doubled = positive
            .iter()
            .map(|root| {
                root.coordinates().each_ref().map(|x| {
                    let (n, d) = x.i64_parts().unwrap();
                    (2 * n / d).try_into().unwrap()
                })
            })
            .collect();
        Self { positive, doubled }
    }
}

fn three_orthogonal_pairs(roots: &Roots, survives: impl Fn(usize, &GaugeVector) -> bool) -> bool {
    let mut survivors = Vec::with_capacity(3);
    for (i, root) in roots.positive.iter().enumerate() {
        if survives(i, root) {
            if survivors.len() == 3
                || survivors.iter().any(|&j: &usize| {
                    let other = &roots.doubled[j];
                    roots.doubled[i]
                        .iter()
                        .zip(other)
                        .map(|(a, b)| a * b)
                        .sum::<i32>()
                        != 0
                })
            {
                return false;
            }
            survivors.push(i);
        }
    }
    survivors.len() == 3
}

fn rational_probe(request: &ModelRequest, roots: &Roots) -> bool {
    let vectors = || {
        request
            .embedding
            .shifts
            .iter()
            .chain(&request.embedding.wilson_lines)
    };
    three_orthogonal_pairs(roots, |_, root| vectors().all(|v| root.dot(v).is_integer()))
}

fn fixed_probe(request: &ModelRequest, roots: &Roots, orders: &[i32; 9]) -> Option<bool> {
    let mut constraints = Vec::new();
    let vectors = request
        .embedding
        .shifts
        .iter()
        .chain(&request.embedding.wilson_lines);
    for (v, order) in vectors.zip(orders) {
        let modulus = 4 * order;
        let mut residues = [0; 16];
        for (residue, value) in residues.iter_mut().zip(v.coordinates()) {
            let (n, d) = value.i64_parts()?;
            let scale = i64::from(2 * order);
            if scale % d != 0 {
                return None;
            }
            let n = n.rem_euclid(i64::from(modulus));
            *residue = (n * (scale / d))
                .rem_euclid(i64::from(modulus))
                .try_into()
                .ok()?;
        }
        if residues.iter().any(|&r| r != 0) {
            constraints.push((modulus, residues));
        }
    }
    Some(three_orthogonal_pairs(roots, |i, _| {
        constraints.iter().all(|(m, residues)| {
            roots.doubled[i]
                .iter()
                .zip(residues)
                .map(|(x, y)| x * y)
                .sum::<i32>()
                .rem_euclid(*m)
                == 0
        })
    }))
}

fn relevant_summary(req: &ModelRequest) -> Value {
    let mut data = summary(&compute(req).unwrap());
    data["gauge_factors"]
        .as_array_mut()
        .unwrap()
        .sort_by_cached_key(Value::to_string);
    json!({
        "gauge_factors": data["gauge_factors"],
        "u1_count": data["u1_count"],
        "massless_count": data["massless_count"],
        "tachyon_count": data["tachyon_count"],
        "is_anomaly_free": data["is_anomaly_free"]
    })
}

fn main() {
    let path = std::env::args().nth(1).expect("corpus path");
    let repeats: usize = std::env::args().nth(2).map_or(3, |n| n.parse().unwrap());
    let corpus: BTreeMap<String, Value> =
        serde_json::from_slice(&std::fs::read(path).unwrap()).unwrap();
    let e8 = Roots::new(GaugeLattice::E8xE8);
    let spin = Roots::new(GaugeLattice::D16Plus);
    assert_eq!((e8.positive.len(), spin.positive.len()), (240, 240));
    let mut candidates = Vec::new();
    let mut comparisons = 0;
    for (geometry_id, group) in corpus {
        let geometry_data: GeometryData =
            serde_json::from_value(group["geometry"].clone()).unwrap();
        let geometry = geometry_data.build().unwrap();
        // Preset point orders are small. Beyond the explicit i32 dot-product
        // bound use the general rational path.
        let orders: [i32; 9] =
            embedding_orders(&geometry).map(|order| i32::try_from(order).unwrap());
        assert!(orders.iter().all(|&n| (1..=(i32::MAX / 128)).contains(&n)));
        for row in group["models"].as_array().unwrap() {
            let mut input = row["model"].clone();
            input["geometry"] = group["geometry"].clone();
            let req = serde_json::from_value::<ModelData>(input).unwrap();
            let roots = match req.lattice.as_str() {
                "E8xE8" => &e8,
                "Spin32" | "D16Plus" => &spin,
                other => panic!("unexpected lattice {other}"),
            };
            let embedding = req.embedding().unwrap();
            let req = req.request_prepared(geometry.clone(), embedding).unwrap();
            assert!(
                validate_embedding(&geometry, &req.embedding).is_ok(),
                "{geometry_id}"
            );
            let actual = relevant_summary(&req);
            assert_eq!(
                actual, row["expected"],
                "{geometry_id} {}",
                req.embedding.label
            );
            let hit = actual["gauge_factors"] == json!(["A1", "A1", "A1"]);
            assert_eq!(rational_probe(&req, roots), hit, "{geometry_id}");
            assert_eq!(
                fixed_probe(&req, roots, &orders),
                Some(hit),
                "{geometry_id}"
            );
            candidates.push((req, roots, orders, actual, hit));
            comparisons += 1;
        }
    }
    let hits = |outputs: Vec<Value>| {
        outputs
            .into_iter()
            .filter(|out| out["gauge_factors"] == json!(["A1", "A1", "A1"]))
            .collect::<Vec<_>>()
    };
    let expected_hits = hits(
        candidates
            .iter()
            .map(|(_, _, _, out, _)| out.clone())
            .collect(),
    );
    let mut outputs = BTreeMap::new();
    for repeat in 0..repeats {
        // Alternate ordering across repetitions.
        for mode in if repeat % 2 == 0 {
            ["full", "fixed", "rational"]
        } else {
            ["rational", "fixed", "full"]
        } {
            let start = Instant::now();
            let results = candidates
                .iter()
                .filter_map(|(req, roots, orders, _, _)| {
                    if mode != "full" {
                        validate_embedding(&req.geometry, &req.embedding).unwrap();
                        let pass = if mode == "fixed" {
                            fixed_probe(req, roots, orders)
                                .unwrap_or_else(|| rational_probe(req, roots))
                        } else {
                            rational_probe(req, roots)
                        };
                        if !pass {
                            return None;
                        }
                    }
                    Some(relevant_summary(req))
                })
                .collect::<Vec<_>>();
            let seconds = start.elapsed().as_secs_f64();
            assert_eq!(hits(results), expected_hits);
            outputs.entry(mode).or_insert_with(Vec::new).push(seconds);
        }
    }
    let mut phases_us = BTreeMap::new();
    for mode in ["validation", "rational_probe", "fixed_probe"] {
        let repetitions = 128;
        let start = Instant::now();
        for _ in 0..repetitions {
            for (req, roots, orders, _, _) in &candidates {
                match mode {
                    "validation" => {
                        black_box(validate_embedding(&req.geometry, &req.embedding).unwrap());
                    }
                    "rational_probe" => {
                        black_box(rational_probe(req, roots));
                    }
                    "fixed_probe" => {
                        black_box(fixed_probe(req, roots, orders));
                    }
                    _ => unreachable!(),
                }
            }
        }
        phases_us.insert(
            mode,
            start.elapsed().as_secs_f64() * 1e6 / (repetitions * candidates.len()) as f64,
        );
    }
    let branches = candidates
        .iter()
        .map(|(req, _, _, _, _)| {
            (
                format!("{:?}", req.theory),
                format!("{:?}", req.embedding.lattice),
            )
        })
        .collect::<BTreeSet<_>>();
    println!(
        "{}",
        json!({"comparisons":comparisons, "hits":expected_hits.len(), "branches":branches,
                          "seconds_per_batch":outputs,"microseconds_per_candidate":phases_us})
    );
}
