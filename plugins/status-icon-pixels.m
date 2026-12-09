#import <AppKit/AppKit.h>
#import <CoreWLAN/CoreWLAN.h>

int main(int argc, const char **argv) {
    @autoreleasepool {
        if (argc != 4) return 1;
        NSString *symbol = [NSString stringWithUTF8String:argv[1]];
        BOOL battery = [symbol hasPrefix:@"battery."];
        double level = 1;
        if ([symbol isEqualToString:@"wifi"]) {
            CWInterface *wifi = [CWWiFiClient sharedWiFiClient].interface;
            NSInteger rssi = wifi.rssiValue;
            symbol = !wifi || !wifi.powerOn ? @"wifi.slash" : rssi == 0 ? @"wifi.exclamationmark" : @"wifi";
            if ([symbol isEqualToString:@"wifi"]) {
                level = rssi >= -55 ? 1 : rssi >= -70 ? 2.0/3 : 1.0/3;
            }
        }

        NSImage *source = [NSImage imageWithSystemSymbolName:symbol variableValue:level accessibilityDescription:nil];
        if (!source) {
            fprintf(stderr, "System symbol unavailable: %s\n", symbol.UTF8String);
            return 1;
        }
        NSImageSymbolConfiguration *style =
            [NSImageSymbolConfiguration configurationWithPointSize:128 weight:NSFontWeightRegular];
        NSColor *ink = [NSColor colorWithSRGBRed:0.9 green:0.92 blue:0.94 alpha:1];
        style = [style configurationByApplyingConfiguration:
            [NSImageSymbolConfiguration configurationWithPaletteColors:@[ink]]];
        source = [source imageWithSymbolConfiguration:style];
        CGImageRef image = [source CGImageForProposedRect:NULL context:nil hints:nil];
        if (!image) {
            fprintf(stderr, "Could not render system symbol: %s\n", symbol.UTF8String);
            return 1;
        }
        size_t w = CGImageGetWidth(image), h = CGImageGetHeight(image);
        NSMutableData *rgba = [NSMutableData dataWithLength:w*h*4];
        unsigned char *pixels = rgba.mutableBytes;
        CGColorSpaceRef rgb = CGColorSpaceCreateDeviceRGB();
        CGContextRef ctx = CGBitmapContextCreate(pixels,w,h,8,w*4,rgb,kCGImageAlphaPremultipliedLast);
        CGContextDrawImage(ctx,CGRectMake(0,0,w,h),image);
        CGContextRelease(ctx); CGColorSpaceRelease(rgb);
        int left=(int)w, right=-1, top=(int)h, bottom=-1;
        for (int y=0; y<h; y++) for (int x=0; x<w; x++) {
            if (pixels[(y*w+x)*4+3] < 24) continue;
            left=MIN(left,x); right=MAX(right,x); top=MIN(top,y); bottom=MAX(bottom,y);
        }
        if (right<left) { fprintf(stderr,"Rendered symbol is transparent\n"); return 1; }
        for (int variant = 0; variant < 2; variant++) {
            const int size = variant == 0 ? 16 : (battery ? 22 : 20);
            double step = (double)MAX(right-left+1, bottom-top+1) / size;
            double originX = (left + right + 1 - step*size) / 2;
            double originY = (top + bottom + 1 - step*size) / 2;
            NSBitmapImageRep *out = [[NSBitmapImageRep alloc]
                initWithBitmapDataPlanes:NULL pixelsWide:size pixelsHigh:size
                bitsPerSample:8 samplesPerPixel:4 hasAlpha:YES isPlanar:NO
                colorSpaceName:NSDeviceRGBColorSpace bitmapFormat:NSBitmapFormatAlphaNonpremultiplied
                bytesPerRow:size*4 bitsPerPixel:32];
            for (int y=0; y<size; y++) for (int x=0; x<size; x++) {
                double x0 = originX + x*step, y0 = originY + y*step;
                double x1 = x0 + step, y1 = y0 + step;
                double alpha = 0, color[3] = {0};
                for (int sy=MAX(top, floor(y0)); sy<MIN(bottom+1, ceil(y1)); sy++) {
                    for (int sx=MAX(left, floor(x0)); sx<MIN(right+1, ceil(x1)); sx++) {
                        double area = (MIN(x1,sx+1)-MAX(x0,sx)) * (MIN(y1,sy+1)-MAX(y0,sy));
                        const unsigned char *sample = pixels + (sy*w+sx)*4;
                        alpha += sample[3] * area;
                        if (battery) for (int c=0; c<3; c++) color[c] += sample[c] * area;
                    }
                }
                unsigned char *p = out.bitmapData + (y*size+x)*4;
                for (int c=0; c<3; c++) p[c] = battery && alpha ? MIN(255, round(color[c]*255/alpha)) : 255;
                p[3]=MIN(255, round(alpha/(step*step*51))*51);
            }
            NSData *png = [out representationUsingType:NSBitmapImageFileTypePNG properties:@{}];
            NSString *path = [NSString stringWithUTF8String:argv[variant+2]];
            if ([png isEqual:[NSData dataWithContentsOfFile:path]]) continue;
            if (![png writeToFile:path atomically:YES]) return 1;
            printf("%d\n",size);
        }
    }
    return 0;
}
