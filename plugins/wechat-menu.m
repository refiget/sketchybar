#import <AppKit/AppKit.h>
#import <CoreGraphics/CoreGraphics.h>

int main(void) {
    @autoreleasepool {
        NSRunningApplication *app =
            [NSRunningApplication runningApplicationsWithBundleIdentifier:@"com.tencent.xinWeChat"].firstObject;
        if (app) {
            NSArray *windows = CFBridgingRelease(CGWindowListCopyWindowInfo(kCGWindowListOptionAll, kCGNullWindowID));
            if (!windows) return 1;
            for (NSDictionary *window in windows) {
                if ([window[(id)kCGWindowOwnerPID] intValue] != app.processIdentifier ||
                    [window[(id)kCGWindowLayer] intValue] != CGWindowLevelForKey(kCGStatusWindowLevelKey)) continue;
                CGRect frame;
                if (!CGRectMakeWithDictionaryRepresentation((__bridge CFDictionaryRef)window[(id)kCGWindowBounds], &frame)) return 1;
                printf("%u-%.0fx%.0f\n", [window[(id)kCGWindowNumber] unsignedIntValue], frame.size.width, frame.size.height);
                return 0;
            }
        }
        puts("offline");
        return 0;
    }
}
