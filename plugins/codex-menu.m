#import <AppKit/AppKit.h>



@interface WorkerRow : NSView
@end
@implementation WorkerRow
- (void)drawRect:(NSRect)dirty {
    [[NSColor colorWithSRGBRed:0.15 green:0.17 blue:0.19 alpha:1] setFill];
    NSRectFill(self.bounds);
    [[NSColor colorWithWhite:0.32 alpha:1] setFill];
    NSRectFill(NSMakeRect(0, 0, self.bounds.size.width, 1));
}
@end

int main(int argc, const char *argv[]) {
    @autoreleasepool {
        [NSApplication sharedApplication];
        [NSApp setActivationPolicy:NSApplicationActivationPolicyAccessory];
        NSApp.appearance = [NSAppearance appearanceNamed:NSAppearanceNameDarkAqua];
        [NSApp finishLaunching];
        if (argc != 5) return 1;
        NSFont *font = [NSFont fontWithName:@"ChakraPetch-Bold" size:16];
        if (!font) return 1;
        NSData *data = [[NSFileHandle fileHandleWithStandardInput] readDataToEndOfFile];
        NSArray *rows = [NSJSONSerialization JSONObjectWithData:data options:0 error:NULL];
        NSMenu *menu = [[NSMenu alloc] init];
        menu.autoenablesItems = NO;
        for (NSArray *row in rows) {
            NSMenuItem *item = [menu addItemWithTitle:row[1] action:nil keyEquivalent:@""];
            NSImage *image = [[NSImage alloc] initWithContentsOfFile:row[0]];
            NSView *line = [[WorkerRow alloc] initWithFrame:NSMakeRect(0, 0, 410, 50)];
            NSImageView *portrait = [[NSImageView alloc] initWithFrame:NSMakeRect(12, 6, 54, 38)];
            portrait.imageAlignment = NSImageAlignCenter;
            portrait.imageScaling = NSImageScaleProportionallyUpOrDown;
            portrait.image = image;
            [line addSubview:portrait];

            NSString *path = row[1];
            NSMutableAttributedString *title = [[NSMutableAttributedString alloc]
                initWithString:path attributes:@{NSFontAttributeName:font,
                    NSForegroundColorAttributeName:NSColor.secondaryLabelColor}];
            NSRange leaf = [path rangeOfString:path.lastPathComponent options:NSBackwardsSearch];
            if (leaf.location != NSNotFound)
                [title addAttributes:@{NSFontAttributeName:font,
                    NSForegroundColorAttributeName:NSColor.labelColor} range:leaf];
            NSTextField *directory = [NSTextField labelWithAttributedString:title];
            NSDictionary *notes = @{@"working": @"Working", @"thinking": @"Thinking", @"ask": @"Waiting", @"unbound": @"Unbound"};
            NSString *note = notes[row[2]];
            directory.frame = NSMakeRect(77, 13, note ? 235 : 318, 24);
            if (note) {
                BOOL waiting = [row[2] isEqual:@"ask"];
                NSColor *ink = [row[2] isEqual:@"working"] ? [NSColor colorWithSRGBRed:.92 green:.80 blue:.47 alpha:1]
                    : waiting ? NSColor.labelColor : NSColor.secondaryLabelColor;
                NSMutableDictionary *attrs = [@{NSForegroundColorAttributeName:ink,
                    NSFontAttributeName:font} mutableCopy];
                if (waiting) {
                    attrs[NSUnderlineStyleAttributeName] = @(NSUnderlineStyleSingle);
                    attrs[NSUnderlineColorAttributeName] = [NSColor colorWithSRGBRed:.8 green:.43 blue:.38 alpha:1];
                }
                NSTextField *annotation = [NSTextField labelWithAttributedString:
                    [[NSAttributedString alloc] initWithString:note attributes:attrs]];
                annotation.frame = NSMakeRect(317, 13, 80, 24);
                annotation.alignment = NSTextAlignmentRight;
                [line addSubview:annotation];
            }
            directory.lineBreakMode = NSLineBreakByTruncatingMiddle;
            directory.toolTip = path;
            [line addSubview:directory];
            item.view = line;
        }
        if (!rows.count) {
            NSMenuItem *empty = [menu addItemWithTitle:@"No running Codex instances" action:nil keyEquivalent:@""];
            empty.attributedTitle = [[NSAttributedString alloc] initWithString:empty.title
                attributes:@{NSFontAttributeName:font}];
        }
        NSScreen *screen = nil;
        for (NSScreen *candidate in NSScreen.screens)
            if ([candidate.deviceDescription[@"NSScreenNumber"] unsignedIntValue] == strtoul(argv[1], NULL, 10))
                screen = candidate;
        if (!screen) return 1;
        NSRect frame = screen.visibleFrame;
        CGFloat width = menu.size.width;
        CGFloat x = MAX(NSMinX(frame), MIN(atof(argv[2]) - width / 2, NSMaxX(frame) - width));
        CGFloat y = NSMaxY(NSScreen.screens.firstObject.frame) - atof(argv[3]) - 3;
        NSPoint point = NSMakePoint(round(x), MIN(y, NSMaxY(frame)));
        id mouse = [NSEvent addGlobalMonitorForEventsMatchingMask:
            NSEventMaskLeftMouseDown | NSEventMaskRightMouseDown handler:^(NSEvent *event) {
                [menu cancelTracking];
            }];
        NSNotificationCenter *workspace = NSWorkspace.sharedWorkspace.notificationCenter;
        id focus = [workspace addObserverForName:NSWorkspaceDidActivateApplicationNotification
            object:nil queue:NSOperationQueue.mainQueue usingBlock:^(NSNotification *note) {
                [menu cancelTracking];
            }];
        [menu popUpMenuPositioningItem:nil atLocation:point inView:nil];
        NSRect logo = NSMakeRect(atof(argv[2]) - 26, y + 3, 52, 32);
        if (NSPointInRect(NSEvent.mouseLocation, logo))
            [NSData.data writeToFile:@(argv[4]) atomically:YES];
        [workspace removeObserver:focus];
        [NSEvent removeMonitor:mouse];
    }
    return 0;
}
