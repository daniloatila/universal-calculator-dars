//! Additional black-box checks for the five reachable branches missed by
//! the first 1.0.0 coverage run. The public stored-value API is the boundary.
use dars_core::evaluate_value_json;
use serde_json::{Value, json};

fn eval(expression: &str, encoded: &str) -> Value {
    serde_json::from_str(&evaluate_value_json(
        expression,
        &json!({"1":encoded}).to_string(),
    ))
    .unwrap()
}

#[test]
fn reject_exponents_outside_machine_ranges_before_narrowing() {
    for input in ["2^2147483648", "2^(-2147483649)", "2^(1/4294967296)"] {
        assert_eq!(
            eval(input, "q:1/1"),
            json!({"ok":false,"code":"unsupported_exponent"}),
            "{input}"
        );
    }
}

#[test]
fn uncertain_zero_or_sign_cannot_prove_a_real_root_or_zero_power() {
    for input in ["@1^0", "sqrt(@1)", "root(@1,4)"] {
        assert_eq!(
            eval(input, "i:-1/100:1/100"),
            json!({"ok":false,"code":"precision_limit"}),
            "{input}"
        );
    }
    // Stored endpoints must be reduced before they can be recalled.
    assert_eq!(
        eval("@1^0", "i:1/100:2/100"),
        json!({"ok":false,"code":"invalid_value"})
    );
    assert_eq!(eval("@1^0", "i:1/100:1/50")["exact"], "1");
}

#[test]
fn root_degree_requires_a_proven_integer() {
    assert_eq!(
        eval("root(9,@1)", "i:2/1:3/1"),
        json!({"ok":false,"code":"domain_error"})
    );
}

#[test]
fn repeated_bindings_reuse_the_decoded_rational_without_rounding() {
    assert_eq!(eval("@1+@1+@1", "q:1/3")["exact"], "1");
    assert_eq!(eval("@1/@1", "q:-2/5")["exact"], "1");
}
