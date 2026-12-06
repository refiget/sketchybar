#import <AppKit/AppKit.h>
#import <CoreGraphics/CoreGraphics.h>
#import <ScreenCaptureKit/ScreenCaptureKit.h>

int main(int argc, const char **argv) {
    @autoreleasepool {
        if (argc != 2 && argc != 4) return 1;
        NSString *item = [NSString stringWithUTF8String:argv[1]];
        BOOL wechat = [item isEqual:@"WeChat"];
        if ((wechat && argc != 2) || (!wechat && argc != 4)) return 1;
        BOOL battery = [item isEqual:@"Battery"];
        [NSApplication sharedApplication];
        dispatch_semaphore_t done = dispatch_semaphore_create(0);
        __block CGImageRef image = NULL;
        __block BOOL missingMenuItem = NO;
        [SCShareableContent getShareableContentExcludingDesktopWindows:YES onScreenWindowsOnly:NO
            completionHandler:^(SCShareableContent *content, NSError *error) {
            for (SCWindow *window in content.windows) {
                if (wechat) {
                    if (![window.owningApplication.bundleIdentifier isEqual:@"com.tencent.xinWeChat"] ||
                        window.windowLayer != CGWindowLevelForKey(kCGStatusWindowLevelKey)) continue;
                } else if (![window.owningApplication.bundleIdentifier isEqual:@"com.apple.controlcenter"] ||
                           ![window.title isEqual:item]) continue;
                SCContentFilter *filter = [[SCContentFilter alloc] initWithDesktopIndependentWindow:window];
                SCStreamConfiguration *config = [SCStreamConfiguration new];
                config.width = round(window.frame.size.width * filter.pointPixelScale);
                config.height = round(window.frame.size.height * filter.pointPixelScale);
                config.showsCursor = NO;
                config.ignoreShadowsSingleWindow = YES;
                config.backgroundColor = CGColorGetConstantColor(kCGColorClear);
                [SCScreenshotManager captureImageWithFilter:filter configuration:config
                    completionHandler:^(CGImageRef result, NSError *captureError) {
                    if (result) image = CGImageRetain(result);
                    else NSLog(@"%@", captureError);
                    dispatch_semaphore_signal(done);
                }];
                return;
            }
            missingMenuItem = (error == nil);
            if (!wechat || error) NSLog(@"%@ menu item unavailable: %@", item, error ?: @"no matching window");
            dispatch_semaphore_signal(done);
        }];
        if (dispatch_semaphore_wait(done, dispatch_time(DISPATCH_TIME_NOW, 4 * NSEC_PER_SEC))) {
            fprintf(stderr, "Timed out capturing menu item\n");
            return 1;
        }
        if (wechat && missingMenuItem) { puts("offline"); return 0; }
        if (!image) return 1;
        size_t w = CGImageGetWidth(image), h = CGImageGetHeight(image);
        NSMutableData *rgba = [NSMutableData dataWithLength:w*h*4];
        unsigned char *pixels = rgba.mutableBytes;
        CGColorSpaceRef rgb = CGColorSpaceCreateDeviceRGB();
        CGContextRef ctx = CGBitmapContextCreate(pixels,w,h,8,w*4,rgb,kCGImageAlphaPremultipliedLast);
        CGContextDrawImage(ctx,CGRectMake(0,0,w,h),image);
        CGContextRelease(ctx); CGColorSpaceRelease(rgb); CGImageRelease(image);
        if (wechat) {
            // WeChat draws the unread count after a clear gutter, or badges the icon in red.
            int red = 0, gap = 0, extraColumns = 0;
            BOOL sawIcon = NO, afterIcon = NO;
            for (size_t x = 0; x < w; x++) {
                int opaque = 0;
                for (size_t y = 0; y < h; y++) {
                    const unsigned char *p = pixels + (y*w+x)*4;
                    if (p[3] < 128) continue;
                    opaque++;
                    if (p[0] > 125 && p[0] > 1.6*p[1] && p[0] > 1.6*p[2]) red++;
                }
                if (!opaque) { if (sawIcon) gap++; continue; }
                if (gap >= MAX(2, (int)round(h*0.045))) afterIcon = YES;
                if (afterIcon) extraColumns++;
                sawIcon = YES;
                gap = 0;
            }
            if (!sawIcon) { fprintf(stderr, "WeChat menu item is transparent\n"); return 1; }
            puts(red >= 3 || extraColumns >= 2 ? "unread" : "idle");
            return 0;
        }
        int left=(int)w, right=-1, top=(int)h, bottom=-1;
        for (int y=0; y<h; y++) for (int x=0; x<w; x++) {
            if (pixels[(y*w+x)*4+3] < 24) continue;
            left=MIN(left,x); right=MAX(right,x); top=MIN(top,y); bottom=MAX(bottom,y);
        }
        if (right<left) { fprintf(stderr,"Menu item window is transparent\n"); return 1; }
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
