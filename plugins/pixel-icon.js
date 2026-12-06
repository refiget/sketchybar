ObjC.import('AppKit')

function run([pid, path]) {
    const app = $.NSRunningApplication.runningApplicationWithProcessIdentifier(Number(pid))
    const image = app.icon
    const preview = $.NSImage.alloc.initWithSize($.NSMakeSize(64, 64))
    preview.lockFocus
    image.drawInRectFromRectOperationFraction(
        $.NSMakeRect(0, 0, 64, 64), $.NSZeroRect, $.NSCompositingOperationSourceOver, 1)
    preview.unlockFocus
    const bitmap = $.NSBitmapImageRep.imageRepWithData(preview.TIFFRepresentation)
    const width = Number(bitmap.pixelsWide), height = Number(bitmap.pixelsHigh)
    let left = width, right = -1, top = height, bottom = -1
    const pixels = []
    for (let y = 0; y < height; y++) {
        for (let x = 0; x < width; x++) {
            const color = bitmap.colorAtXY(x, y).colorUsingColorSpace($.NSColorSpace.sRGBColorSpace)
            const alpha = Number(color.alphaComponent)
            pixels.push([Number(color.redComponent), Number(color.greenComponent), Number(color.blueComponent), alpha])
            if (alpha >= 0.25) {
                left = Math.min(left, x); right = Math.max(right, x)
                top = Math.min(top, y); bottom = Math.max(bottom, y)
            }
        }
    }
    if (right < left) throw Error('Empty application icon for PID ' + pid)
    const step = Math.max(right - left + 1, bottom - top + 1) / 16
    const bins = Array.from({length: 256}, () => [0, 0, 0, 0])
    for (let y = top; y <= bottom; y++) {
        for (let x = left; x <= right; x++) {
            const dx = Math.floor(8 + (x - (left + right) / 2) / step)
            const dy = Math.floor(8 + (y - (top + bottom) / 2) / step)
            const bin = bins[dy * 16 + dx], p = pixels[y * width + x]
            for (let c = 0; c < 3; c++) bin[c] += p[c] * p[3]
            bin[3] += p[3]
        }
    }
    const out = $.NSBitmapImageRep.alloc.initWithBitmapDataPlanesPixelsWidePixelsHighBitsPerSampleSamplesPerPixelHasAlphaIsPlanarColorSpaceNameBytesPerRowBitsPerPixel(null, 16, 16, 8, 4, true, false, "NSDeviceRGBColorSpace", 0, 0)
    bins.forEach(([r, g, b, a], i) => {
        const color = a / (step * step) >= 0.45
            ? $.NSColor.colorWithDeviceRedGreenBlueAlpha(r/a, g/a, b/a, 1)
            : $.NSColor.clearColor
        out.setColorAtXY(color, i % 16, Math.floor(i / 16))
    })
    if (!out.representationUsingTypeProperties($.NSBitmapImageFileTypePNG, $({})).writeToFileAtomically(path, true))
        throw Error('Could not write ' + path)
}
