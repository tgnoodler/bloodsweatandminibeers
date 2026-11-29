// Cut a photo down to a square "feed" around the person in it, for the Sunday hub's boxes.
//   swift build/feedcrop.swift <in: jpg/png/heic> <out.jpg> [side=560]
// Finds the face (failing that the head end of a body, failing that whatever draws the eye) and crops a square with the
// face about a third of the way down, so the bottle above it stays in and the score bug below it has room.
// Prints what it keyed on: face, body, salient or none (a plain top-weighted square). Exit 1 if the image cannot be read.
import Foundation
import Vision
import AppKit

let a = CommandLine.arguments
guard a.count >= 3 else { print("usage: feedcrop in out [side]"); exit(2) }
let side = a.count > 3 ? CGFloat(Double(a[3]) ?? 560) : 560
guard let img = NSImage(contentsOfFile: a[1]), let cg = img.cgImage(forProposedRect: nil, context: nil, hints: nil) else { exit(1) }
let W = CGFloat(cg.width), H = CGFloat(cg.height)

let face = VNDetectFaceRectanglesRequest()
let body = VNDetectHumanRectanglesRequest()
if #available(macOS 12.0, *) { body.upperBodyOnly = true }
let sal = VNGenerateAttentionBasedSaliencyImageRequest()
try? VNImageRequestHandler(cgImage: cg, options: [:]).perform([face, body, sal])
func biggest<T: VNDetectedObjectObservation>(_ xs: [T]?) -> CGRect? { (xs ?? []).max(by: { $0.boundingBox.width * $0.boundingBox.height < $1.boundingBox.width * $1.boundingBox.height })?.boundingBox }

var kind = "none", box = CGRect.zero, zoom: CGFloat = 1
if let f = biggest(face.results) { kind = "face"; box = f; zoom = 3.6 }
else if let b = biggest(body.results) { kind = "body"; box = CGRect(x: b.minX, y: b.maxY - b.height * 0.4, width: b.width, height: b.height * 0.4); zoom = 1.7 }
else if let o = sal.results?.first?.salientObjects?.first { kind = "salient"; box = o.boundingBox; zoom = 1.4 }

// Vision boxes are fractions with the origin bottom-left; CGImage crops from the top-left
var s = min(W, H), cx = W / 2, cy = H * 0.42
if kind != "none" {
    s = min(min(W, H), max(max(box.width * W, box.height * H) * zoom, min(W, H) * 0.3))
    cx = box.midX * W; cy = (1 - box.midY) * H + 0.20 * s            // face centre lands 30% down the square
}
let x = max(0, min(W - s, cx - s / 2)), y = max(0, min(H - s, cy - s / 2))
guard let cut = cg.cropping(to: CGRect(x: x.rounded(), y: y.rounded(), width: s.rounded(), height: s.rounded())) else { exit(1) }
let o = Int(min(side, max(s, 280)))
guard let ctx = CGContext(data: nil, width: o, height: o, bitsPerComponent: 8, bytesPerRow: 0, space: CGColorSpaceCreateDeviceRGB(), bitmapInfo: CGImageAlphaInfo.noneSkipLast.rawValue) else { exit(1) }
ctx.interpolationQuality = .high
ctx.draw(cut, in: CGRect(x: 0, y: 0, width: o, height: o))
guard let done = ctx.makeImage(), let jpg = NSBitmapImageRep(cgImage: done).representation(using: .jpeg, properties: [.compressionFactor: 0.76]) else { exit(1) }
do { try jpg.write(to: URL(fileURLWithPath: a[2])) } catch { exit(1) }
print(kind)
