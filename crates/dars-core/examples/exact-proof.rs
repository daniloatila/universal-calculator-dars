//! Run with cargo run --locked -p dars-core --example exact-proof.
fn main() {
    let calculation = dars_core::evaluate_value_record_json("9007199254740993+1/3", "{}");
    let record: serde_json::Value = serde_json::from_str(&calculation).expect("valid engine JSON");
    assert_eq!(record["proof"]["result"], "27021597764222980/3");
    println!("{calculation}");
}
