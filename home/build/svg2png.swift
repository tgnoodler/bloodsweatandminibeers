// Renders an SVG (or any HTML) file to a PNG at an exact pixel size through WebKit.
// usage: swift svg2png.swift in.svg out.png width height   (width/height in CSS px; output is that size)
import Cocoa
import WebKit

let a = CommandLine.arguments
if a.count < 5 { print("usage: svg2png in out width height"); exit(1) }
let w = Double(a[3]) ?? 800, h = Double(a[4]) ?? 600
let inURL = URL(fileURLWithPath: a[1]), outURL = URL(fileURLWithPath: a[2])
let app = NSApplication.shared
app.setActivationPolicy(.prohibited)
let web = WKWebView(frame: NSRect(x: 0, y: 0, width: w, height: h), configuration: WKWebViewConfiguration())
let win = NSWindow(contentRect: NSRect(x: -20000, y: -20000, width: w, height: h), styleMask: [.borderless], backing: .buffered, defer: false)
win.contentView = web
win.orderBack(nil)

final class D: NSObject, WKNavigationDelegate {
    func webView(_ webView: WKWebView, didFinish navigation: WKNavigation!) {
        DispatchQueue.main.asyncAfter(deadline: .now() + 0.8) {
            let c = WKSnapshotConfiguration()
            c.rect = NSRect(x: 0, y: 0, width: w, height: h)
            c.snapshotWidth = NSNumber(value: w)
            webView.takeSnapshot(with: c) { img, err in
                guard let img = img, let tiff = img.tiffRepresentation, let rep = NSBitmapImageRep(data: tiff), let png = rep.representation(using: .png, properties: [:]) else { print("snapshot failed:", err ?? "nil"); exit(2) }
                do { try png.write(to: outURL) } catch { print("write failed:", error); exit(3) }
                print("ok \(rep.pixelsWide)x\(rep.pixelsHigh)")
                exit(0)
            }
        }
    }
    func webView(_ webView: WKWebView, didFail navigation: WKNavigation!, withError error: Error) { print("load failed:", error); exit(4) }
    func webView(_ webView: WKWebView, didFailProvisionalNavigation navigation: WKNavigation!, withError error: Error) { print("load failed:", error); exit(4) }
}
let d = D()
web.navigationDelegate = d
web.setValue(false, forKey: "drawsBackground")
web.loadFileURL(inURL, allowingReadAccessTo: inURL.deletingLastPathComponent())
DispatchQueue.main.asyncAfter(deadline: .now() + 30) { print("timeout"); exit(5) }
app.run()
