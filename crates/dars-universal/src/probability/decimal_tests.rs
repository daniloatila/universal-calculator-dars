use super::{MathError, distribution, events};

#[test]
fn discrete_inverse_straddles_each_decimal_jump() {
    // The three JSON numbers all round to the same binary64. The middle
    // value is the exact percentage CDF at the given support point.
    for (law, params, percent, k) in [
        ("bernoulli", r#"{"p":0.1}"#, 90, 0),
        ("bernoulli", r#"{"p":0.2}"#, 80, 0),
        ("bernoulli", r#"{"p":0.5}"#, 50, 0),
        ("binomial", r#"{"n":2,"p":0.1}"#, 81, 0),
        ("binomial", r#"{"n":2,"p":0.1}"#, 99, 1),
        ("binomial", r#"{"n":3,"p":0.5}"#, 50, 1),
        ("geometric", r#"{"p":0.2}"#, 36, 2),
        ("negative_binomial", r#"{"p":0.2,"r":2}"#, 4, 0),
        (
            "hypergeometric",
            r#"{"population":10,"draws":1,"successes":1}"#,
            90,
            0,
        ),
        ("discrete_uniform", r#"{"minimum":1,"maximum":10}"#, 90, 9),
        ("discrete_uniform", r#"{"minimum":-2,"maximum":1}"#, 25, -2),
    ] {
        for offset in [-1_i64, 0, 1] {
            let digits = percent * 10_i64.pow(16) + offset;
            let request = format!(
                r#"{{"distribution":"{law}","parameters":{params},"x":{k},"probability":0.{digits:018}}}"#
            );
            let result = distribution(&request).unwrap().0;
            let expected = k + i32::from(offset > 0);
            assert_eq!(
                result["quantile"]["value"],
                f64::from(expected),
                "{request}"
            );
            let cdf = result["point"]["cdf"].as_f64().unwrap();
            assert!((cdf - percent as f64 / 100.0).abs() < 1e-12, "{request}");
        }
    }
}

#[test]
fn distribution_preserves_decimal_complements_and_widths() {
    for (request, field, expected) in [
        (
            r#"{"distribution":"exponential","parameters":{"rate":1},"probability":0.9999999999999999}"#,
            "/quantile/value",
            36.841_361_487_904_734,
        ),
        (
            r#"{"distribution":"uniform","parameters":{"minimum":1,"maximum":1.0000000000000002},"lower":1,"upper":1.00000000000000012}"#,
            "/interval/probability",
            0.6,
        ),
        (
            r#"{"distribution":"normal","parameters":{"mean":1,"sd":1e-15},"lower":1,"upper":1.00000000000000012}"#,
            "/interval/probability",
            0.047_758_426_020_583_8,
        ),
        (
            r#"{"distribution":"student_t","parameters":{"df":1},"lower":0,"upper":1e-20}"#,
            "/interval/probability",
            3.183_098_861_837_907e-21,
        ),
        (
            r#"{"distribution":"uniform","parameters":{"minimum":0,"maximum":1},"x":0.99999999999999999999}"#,
            "/point/survival",
            1e-20,
        ),
        (
            r#"{"distribution":"beta","parameters":{"alpha":1,"beta":1},"x":0.99999999999999999999}"#,
            "/point/survival",
            1e-20,
        ),
        (
            r#"{"distribution":"beta","parameters":{"alpha":2,"beta":1},"x":0.99999999999999999999}"#,
            "/point/survival",
            2e-20,
        ),
        (
            r#"{"distribution":"beta","parameters":{"alpha":2,"beta":1},"lower":0.99999999999999999999,"upper":2}"#,
            "/interval/probability",
            2e-20,
        ),
    ] {
        let result = distribution(request).unwrap().0;
        let actual = result.pointer(field).unwrap().as_f64().unwrap();
        assert!(
            (actual / expected - 1.0).abs() < 1e-12,
            "{request}: {actual}"
        );
    }
}

#[test]
fn unresolved_precision_is_explicit() {
    for request in [
        r#"{"distribution":"uniform","parameters":{"minimum":1,"maximum":1.00000000000000001}}"#,
        r#"{"distribution":"binomial","parameters":{"n":2,"p":0.9999999999999999},"x":1}"#,
        r#"{"distribution":"gamma","parameters":{"shape":2,"rate":1},"lower":1,"upper":1.00000000000000012}"#,
    ] {
        assert!(
            matches!(distribution(request), Err(MathError::Limit)),
            "{request}"
        );
    }
}

#[test]
fn event_independence_uses_the_exact_decimal_product() {
    for (joint, independent) in [
        ("0.25", true),
        ("0.2500000000000002", false),
        ("0.2499999999999999999", false),
    ] {
        let input = format!(r#"{{"p_a":0.5,"p_b":0.5,"p_ab":{joint}}}"#);
        assert_eq!(events(&input).unwrap()["independent"], independent);
    }
}

#[test]
fn lognormal_keeps_the_log_offset_and_nonzero_variance() {
    let rows = [
        ("1.00000000000000004", "1e-20", 1.0, 1e-40),
        ("1.00000000000000000001", "1e-20", 0.8413447460685429, 1e-40),
        ("1", "1e-10", 0.5, 1e-20),
    ];
    for (x, sd, p, v) in rows {
        let request = format!(
            r#"{{"distribution":"lognormal","parameters":{{"log_mean":0,"log_sd":{sd}}},"x":{x}}}"#
        );
        let out = distribution(&request).unwrap().0;
        assert!((out["point"]["cdf"].as_f64().unwrap() - p).abs() < 1e-14);
        assert!((out["variance"].as_f64().unwrap() / v - 1.0).abs() < 1e-13);
    }
    let out=distribution(r#"{"distribution":"lognormal","parameters":{"log_mean":0,"log_sd":1},"lower":0.5,"upper":2}"#).unwrap().0;
    assert!((out["interval"]["probability"].as_f64().unwrap() - 0.5117828084288346).abs() < 1e-13);
}

#[test]
fn rounded_shape_does_not_change_a_pole_or_endpoint() {
    for request in [
        r#"{"distribution":"gamma","parameters":{"shape":1.000000000000000001,"rate":2},"x":0}"#,
        r#"{"distribution":"weibull","parameters":{"shape":0.999999999999999999,"scale":1},"x":0}"#,
        r#"{"distribution":"beta","parameters":{"alpha":1.00000000000000001,"beta":1},"x":0}"#,
        r#"{"distribution":"student_t","parameters":{"df":2.00000000000000001},"x":1}"#,
        r#"{"distribution":"fisher_f","parameters":{"df1":2,"df2":4.00000000000000001},"x":1}"#,
    ] {
        assert!(matches!(distribution(request), Err(MathError::Limit)));
    }
}
