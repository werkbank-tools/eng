#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

# 1. Convert SVG -> 1024x1024 PNG -> macOS .icns iconset
rm -rf build/helm_eng.iconset
mkdir -p build/helm_eng.iconset
BASE_PNG="build/helm_eng.svg.png"

if ! qlmanage -t -s 1024 -o build assets/helm_eng.svg >/dev/null 2>&1 || [ ! -f "$BASE_PNG" ]; then
  # Fallback: render the exact 1024x1024 Helm vector mark via native macOS CoreGraphics
  swift - "$BASE_PNG" <<'SWIFT'
import AppKit
import CoreGraphics
import Foundation

let outPath = CommandLine.arguments[1]
let size = 1024
let colorSpace = CGColorSpaceCreateDeviceRGB()
guard let ctx = CGContext(
    data: nil,
    width: size,
    height: size,
    bitsPerComponent: 8,
    bytesPerRow: 0,
    space: colorSpace,
    bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue
) else {
    fputs("Failed to create CGContext\n", stderr)
    exit(1)
}

ctx.setAllowsAntialiasing(true)
ctx.setShouldAntialias(true)
ctx.translateBy(x: 0, y: CGFloat(size))
ctx.scaleBy(x: 1, y: -1)

let navy = CGColor(colorSpace: colorSpace, components: [11.0/255.0, 19.0/255.0, 43.0/255.0, 1.0])!
let gold = CGColor(colorSpace: colorSpace, components: [212.0/255.0, 175.0/255.0, 55.0/255.0, 1.0])!

// Rounded square background (#0B132B, rx=220)
let bgRect = CGRect(x: 0, y: 0, width: 1024, height: 1024)
let bgPath = CGPath(roundedRect: bgRect, cornerWidth: 220, cornerHeight: 220, transform: nil)
ctx.addPath(bgPath)
ctx.setFillColor(navy)
ctx.fillPath()

// Outer ring (r=290, stroke=44)
ctx.setStrokeColor(gold)
ctx.setLineWidth(44)
ctx.strokeEllipse(in: CGRect(x: 512 - 290, y: 512 - 290, width: 580, height: 580))

// Center hub (r=95)
ctx.setFillColor(gold)
ctx.fillEllipse(in: CGRect(x: 512 - 95, y: 512 - 95, width: 190, height: 190))

// 8 Helm spokes (stroke=40, round caps)
ctx.setStrokeColor(gold)
ctx.setLineWidth(40)
ctx.setLineCap(.round)
let spokes: [(CGFloat, CGFloat, CGFloat, CGFloat)] = [
    (512, 130, 512, 290),
    (512, 734, 512, 894),
    (130, 512, 290, 512),
    (734, 512, 894, 512),
    (242, 242, 355, 355),
    (669, 669, 782, 782),
    (782, 242, 669, 355),
    (355, 669, 242, 782),
]
for (x1, y1, x2, y2) in spokes {
    ctx.move(to: CGPoint(x: x1, y: y1))
    ctx.addLine(to: CGPoint(x: x2, y: y2))
}
ctx.strokePath()

guard let cgImage = ctx.makeImage() else {
    fputs("Failed to make CGImage\n", stderr)
    exit(1)
}
let rep = NSBitmapImageRep(cgImage: cgImage)
guard let pngData = rep.representation(using: .png, properties: [:]) else {
    fputs("Failed to encode PNG\n", stderr)
    exit(1)
}
try pngData.write(to: URL(fileURLWithPath: outPath))
SWIFT
fi

for size in 16 32 128 256 512; do
  sips -z "$size" "$size" "$BASE_PNG" --out "build/helm_eng.iconset/icon_${size}x${size}.png" >/dev/null
  double=$((size * 2))
  sips -z "$double" "$double" "$BASE_PNG" --out "build/helm_eng.iconset/icon_${size}x${size}@2x.png" >/dev/null
done
if ! iconutil -c icns build/helm_eng.iconset -o build/helm_eng.icns 2>/dev/null; then
  python3 - <<'PY'
import struct
from pathlib import Path

iconset = Path("build/helm_eng.iconset")
mapping = [
    (b"icp4", "icon_16x16.png"),
    (b"ic11", "icon_16x16@2x.png"),
    (b"icp5", "icon_32x32.png"),
    (b"ic12", "icon_32x32@2x.png"),
    (b"ic07", "icon_128x128.png"),
    (b"ic13", "icon_128x128@2x.png"),
    (b"ic08", "icon_256x256.png"),
    (b"ic14", "icon_256x256@2x.png"),
    (b"ic09", "icon_512x512.png"),
    (b"ic10", "icon_512x512@2x.png"),
]
chunks = bytearray()
for ostype, filename in mapping:
    data = (iconset / filename).read_bytes()
    chunks += ostype + struct.pack(">I", len(data) + 8) + data
icns = b"icns" + struct.pack(">I", len(chunks) + 8) + chunks
Path("build/helm_eng.icns").write_bytes(icns)
PY
fi

# 2. Package standalone macOS .app bundle
if command -v pyinstaller >/dev/null 2>&1; then
  pyinstaller --noconfirm --windowed \
    --name "Helm ENG" \
    --icon "build/helm_eng.icns" \
    --osx-bundle-identifier "com.helm.eng" \
    src/eng_app.py
elif python3 -c "import PyInstaller" >/dev/null 2>&1; then
  python3 -m PyInstaller --noconfirm --windowed \
    --name "Helm ENG" \
    --icon "build/helm_eng.icns" \
    --osx-bundle-identifier "com.helm.eng" \
    src/eng_app.py
else
  # Fallback: build a native macOS .app bundle using system/Homebrew Python3
  APP_DIR="dist/Helm ENG.app"
  rm -rf "$APP_DIR"
  mkdir -p "$APP_DIR/Contents/MacOS" "$APP_DIR/Contents/Resources/app"

  cp build/helm_eng.icns "$APP_DIR/Contents/Resources/helm_eng.icns"
  cp src/db.py src/eng_runner.py src/email_bridge.py src/eng_app.py src/eng_cli.py src/projects.example.json "$APP_DIR/Contents/Resources/app/"

  cat > "$APP_DIR/Contents/Info.plist" <<'PLIST'
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
  <key>CFBundleName</key>
  <string>Helm ENG</string>
  <key>CFBundleDisplayName</key>
  <string>Helm ENG</string>
  <key>CFBundleIdentifier</key>
  <string>com.helm.eng</string>
  <key>CFBundleVersion</key>
  <string>1.0.0</string>
  <key>CFBundleShortVersionString</key>
  <string>1.0.0</string>
  <key>CFBundlePackageType</key>
  <string>APPL</string>
  <key>CFBundleExecutable</key>
  <string>HelmENG</string>
  <key>CFBundleIconFile</key>
  <string>helm_eng</string>
  <key>NSHighResolutionCapable</key>
  <true/>
</dict>
</plist>
PLIST

  cat > "$APP_DIR/Contents/MacOS/HelmENG" <<'LAUNCHER'
#!/usr/bin/env bash
set -euo pipefail
RESOURCES_DIR="$(cd "$(dirname "$0")/../Resources" && pwd)"
APP_SRC="$RESOURCES_DIR/app"
export PATH="/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin:$PATH"
PYTHON_BIN="$(command -v python3 || echo /usr/bin/python3)"
exec "$PYTHON_BIN" "$APP_SRC/eng_app.py"
LAUNCHER
  chmod +x "$APP_DIR/Contents/MacOS/HelmENG"
fi

echo "Built standalone app at: $SCRIPT_DIR/dist/Helm ENG.app"
