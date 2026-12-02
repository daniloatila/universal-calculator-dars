use serde_json::{Value, json};
use std::io::{self, Read};

const MAX_RECORD: usize = 256 * 1024;
const MAX_TOOL: usize = 24 * 1024;

fn input(argument: &str, max: usize) -> Result<String, &'static str> {
    if argument != "-" {
        return (argument.len() <= max)
            .then(|| argument.to_owned())
            .ok_or("input_limit");
    }
    let mut bytes = Vec::new();
    io::stdin()
        .lock()
        .take(max as u64 + 1)
        .read_to_end(&mut bytes)
        .map_err(|_| "read_error")?;
    if bytes.len() > max {
        return Err("input_limit");
    }
    String::from_utf8(bytes).map_err(|_| "invalid_encoding")
}

fn decode(output: &str) -> Value {
    serde_json::from_str(output).expect("DARS engines return JSON")
}

fn record(kind: &str, source: &str) -> Value {
    let result = match kind {
        "standard" => decode(&dars_core::evaluate_value_record_json(source, "{}")),
        "tool" => decode(&dars_universal::evaluate_tool_json(source)),
        _ => return json!({"schema":1,"ok":false,"code":"unsupported"}),
    };
    if result["ok"] != true {
        return json!({"schema":1,"ok":false,"code":result["code"]});
    }
    json!({"schema":1,"ok":true,"kind":kind,"source":source,"proof":result["proof"]})
}

fn replay(text: &str) -> Result<Value, &'static str> {
    let saved: Value = serde_json::from_str(text).map_err(|_| "invalid_record")?;
    let kind = saved["kind"].as_str().ok_or("invalid_record")?;
    let source = saved["source"].as_str().ok_or("invalid_record")?;
    if saved["schema"] != 1
        || saved["ok"] != true
        || saved["proof"]["schema"] != 1
        || saved.as_object().is_none_or(|map| map.len() != 5)
    {
        return Err("invalid_record");
    }
    if saved["proof"]["engine_version"] != env!("CARGO_PKG_VERSION") {
        return Err("historical_record");
    }
    let fresh = record(kind, source);
    if fresh != saved {
        return Err("proof_mismatch");
    }
    Ok(fresh)
}

pub fn run(command: &str, argument: &str) -> String {
    let max = match command {
        "replay" => MAX_RECORD,
        "eval" | "proof" => 4096,
        _ => MAX_TOOL,
    };
    let response = input(argument, max).and_then(|text| match command {
        "eval" => Ok(decode(&dars_core::evaluate_json(&text))),
        "proof" => Ok(record("standard", &text)),
        "tool-record" => Ok(record("tool", &text)),
        "tool" => Ok(decode(&dars_universal::evaluate_tool_json(&text))),
        "replay" => replay(&text),
        _ => Err("unsupported"),
    });
    response
        .unwrap_or_else(|code| json!({"schema":1,"ok":false,"code":code}))
        .to_string()
}
