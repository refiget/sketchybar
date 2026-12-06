#import <AppKit/AppKit.h>

int main(int argc, const char **argv) {
    @autoreleasepool {
        if (argc != 3) return 1;
        NSImage *icon = [NSRunningApplication runningApplicationWithProcessIdentifier:atoi(argv[1])].icon;
        if (!icon) { fprintf(stderr, "No application icon for PID %s\n", argv[1]); return 1; }
        const int size = 64, target = 16;
        unsigned char rgba[size * size * 4];
        memset(rgba, 0, sizeof(rgba));
        CGColorSpaceRef rgb = CGColorSpaceCreateWithName(kCGColorSpaceSRGB);
        CGContextRef ctx = CGBitmapContextCreate(rgba, size, size, 8, size*4, rgb,
                                                  kCGImageAlphaPremultipliedLast | kCGBitmapByteOrder32Big);
        CGColorSpaceRelease(rgb);
        if (!ctx) return 1;
        NSRect rect = NSMakeRect(0, 0, size, size);
        CGImageRef source = [icon CGImageForProposedRect:&rect context:nil hints:nil];
        if (!source) { CGContextRelease(ctx); return 1; }
        CGContextSetInterpolationQuality(ctx, kCGInterpolationHigh);
        CGContextDrawImage(ctx, CGRectMake(0,0,size,size), source);
        CGContextRelease(ctx);
        int left=size, top=size, right=-1, bottom=-1;
        for (int y=0; y<size; y++) for (int x=0; x<size; x++) {
            if (rgba[(y*size+x)*4+3] < 64) continue;
            left=MIN(left,x); right=MAX(right,x); top=MIN(top,y); bottom=MAX(bottom,y);
        }
        if (right<left) { fprintf(stderr,"Empty icon for PID %s\n",argv[1]); return 1; }
        double step = (double)MAX(right-left+1,bottom-top+1)/target;
        unsigned sums[16*16][4] = {0};
        for (int y=top; y<=bottom; y++) for (int x=left; x<=right; x++) {
            int dx=floor(8+(x-(left+right)/2.0)/step), dy=floor(8+(y-(top+bottom)/2.0)/step);
            for (int c=0; c<4; c++) sums[dy*target+dx][c] += rgba[(y*size+x)*4+c];
        }
        NSBitmapImageRep *out = [[NSBitmapImageRep alloc] initWithBitmapDataPlanes:NULL pixelsWide:target
            pixelsHigh:target bitsPerSample:8 samplesPerPixel:4 hasAlpha:YES isPlanar:NO
            colorSpaceName:NSDeviceRGBColorSpace bitmapFormat:NSBitmapFormatAlphaNonpremultiplied
            bytesPerRow:target*4 bitsPerPixel:32];
        for (int i=0; i<target*target; i++) {
            unsigned *v=sums[i]; unsigned char *p=out.bitmapData+i*4;
            if (v[3] < step*step*255*0.45) { memset(p,0,4); continue; }
            for (int c=0;c<3;c++) p[c]=MIN(255,lround(255.0*v[c]/v[3]));
            p[3]=255;
        }
        NSError *error=nil;
        NSData *png=[out representationUsingType:NSBitmapImageFileTypePNG properties:@{}];
        if (![png writeToFile:@(argv[2]) options:NSDataWritingAtomic error:&error]) { NSLog(@"%@",error); return 1; }
    }
    return 0;
}
