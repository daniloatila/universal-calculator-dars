//! Standalone SDK client. Its two engine dependencies come from the .crate archives.
use serde_json::{Value, json};
use std::io::stdin;

fn main() {
    let vectors: Vec<Value> = serde_json::from_reader(stdin().lock()).expect("oracle vector file");
    assert_eq!(vectors.len(), 191);
    for item in &vectors {
        let request = &item["request"];
        let input = request["input"].as_str().unwrap();
        let options = request["options"].to_string();
        let output = match request["module"].as_str().unwrap() {
            "standard" => dars_core::evaluate_value_record_json(input, &options),
            "data-lab" => dars_universal::data_lab::Dataset::open(input.as_bytes(), &options)
                .unwrap()
                .proof()
                .unwrap(),
            _ => dars_universal::evaluate_tool_json(&request.to_string()),
        };
        let response: Value = serde_json::from_str(&output).expect("SDK JSON");
        assert_eq!(response["ok"], true, "{}", item["id"]);
        assert_eq!(response["proof"], item["proof"], "{}", item["id"]);
    }
    println!("{}", json!({"matched_proofs": vectors.len()}));
}
