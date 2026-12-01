import Foundation
import Vision
import ImageIO

let root = URL(fileURLWithPath: CommandLine.arguments[1], isDirectory: true)
for y in 0..<16 {
    for x in 0..<8 {
        let path = root.appendingPathComponent("\(x)_\(y).jpg")
        let request = VNRecognizeTextRequest()
        request.recognitionLevel = .fast
        request.usesLanguageCorrection = false
        try VNImageRequestHandler(url: path).perform([request])
        for observation in request.results ?? [] {
            guard let match = observation.topCandidates(1).first,
                  match.confidence >= 0.75 else { continue }
            let px = x * 512 + Int(512 * observation.boundingBox.midX)
            let py = y * 512 + Int(512 * (1 - observation.boundingBox.midY))
            let value = match.string.replacingOccurrences(of: "\t", with: " ")
            print("\(px)\t\(py)\t\(match.confidence)\t\(value)")
        }
    }
}
