import Foundation
import RealityKit
import Darwin

@main
struct Capture {
    static func log(_ text: String) {
        print(text)
        fflush(stdout)
    }

    static func main() async {
        let arguments = Array(CommandLine.arguments.dropFirst())
        if arguments == ["--check"] {
            log(PhotogrammetrySession.isSupported ? "Object Capture supported" : "Object Capture unsupported")
            exit(PhotogrammetrySession.isSupported ? 0 : 1)
        }
        guard arguments.count == 2, PhotogrammetrySession.isSupported else {
            log("Usage on a supported Mac: object_capture IMAGE_DIRECTORY NEW_OUTPUT_DIRECTORY")
            exit(2)
        }
        let input = URL(fileURLWithPath: arguments[0], isDirectory: true)
        let folder = URL(fileURLWithPath: arguments[1], isDirectory: true)
        let fm = FileManager.default
        do {
            // Reserve a fresh output directory so failed or independent runs never mix.
            try fm.createDirectory(at: folder, withIntermediateDirectories: false)
            let model = folder.appendingPathComponent("scan.usdz")
            var config = PhotogrammetrySession.Configuration()
            config.sampleOrdering = .unordered
            config.featureSensitivity = .high
            config.isObjectMaskingEnabled = false
            let session = try PhotogrammetrySession(input: input, configuration: config)
            let mesh = PhotogrammetrySession.Request.modelFile(url: model, detail: .raw)
            try session.process(requests: [.poses, .pointCloud, mesh])
            var savedMesh = false
            var bucket = -1
            for try await event in session.outputs {
                switch event {
                case .invalidSample(let id, let reason):
                    log("Invalid sample \(id): \(reason)")
                case .skippedSample(let id):
                    log("Skipped sample \(id)")
                case .stitchingIncomplete:
                    log("Incomplete stitching; inspect camera coverage and surface")
                case .automaticDownsampling:
                    log("Automatic image downsampling")
                case .requestProgress(let request, let progress) where request == mesh:
                    let next = Int(100 * progress) / 5
                    if next > bucket {
                        log("Mesh \(next * 5)%")
                        bucket = next
                    }
                case .requestError(let request, let error):
                    log("Request failed: \(request): \(error)")
                case .requestComplete(_, let result):
                    switch result {
                    case .poses(let poses):
                        let rows: [[String: Any]] = poses.posesBySample.sorted { $0.key < $1.key }.map { id, pose in
                            let t = pose.translation, q = pose.rotation.vector
                            return ["id": id, "name": poses.urlsBySample[id]?.lastPathComponent ?? "",
                                    "t": [t.x, t.y, t.z], "xyzw": [q.x, q.y, q.z, q.w]]
                        }
                        let data = try JSONSerialization.data(withJSONObject: rows, options: [.sortedKeys])
                        try data.write(to: folder.appendingPathComponent("poses.json"), options: .atomic)
                        log("\(rows.count) registered views")
                    case .pointCloud(let points):
                        log("\(points.points.count) triangulated features")
                    case .modelFile(let url):
                        savedMesh = fm.fileExists(atPath: url.path)
                        log("Mesh saved: \(url.path)")
                    default:
                        break
                    }
                case .processingCancelled:
                    log("Cancelled")
                    exit(2)
                case .processingComplete:
                    exit(savedMesh ? 0 : 1)
                default:
                    break
                }
            }
            exit(savedMesh ? 0 : 1)
        } catch {
            log("Capture failed: \(error)")
            exit(1)
        }
    }
}
