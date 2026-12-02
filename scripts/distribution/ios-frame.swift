// Inspect a simulator framebuffer with the host’s built-in Vision framework.
import Foundation
import Vision

let image = URL(fileURLWithPath: CommandLine.arguments[1])
let request = VNRecognizeTextRequest()
request.recognitionLevel = .accurate
request.recognitionLanguages = ["en-US"]
request.usesLanguageCorrection = false
try VNImageRequestHandler(url: image).perform([request])
let lines = (request.results ?? []).compactMap { $0.topCandidates(1).first?.string.lowercased() }
let labels = ["standard", "result", "expression", "decimal", "calculate", "history"]
let detected = labels.filter { label in lines.contains { $0.contains(label) } }
let data = try JSONEncoder().encode(detected)
print(String(decoding: data, as: UTF8.self))
