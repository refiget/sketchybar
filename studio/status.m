// Read only. Link Foundation, Carbon, CoreWLAN and IOKit with -fobjc-arc.
#import <Foundation/Foundation.h>
#import <Carbon/Carbon.h>
#import <CoreWLAN/CoreWLAN.h>
#import <IOKit/ps/IOPSKeys.h>
#import <IOKit/ps/IOPowerSources.h>

static NSString *inputLabel(void) {
    TISInputSourceRef source = TISCopyCurrentKeyboardInputSource();
    if (!source) return @"";
    NSString *identifier = (__bridge NSString *)TISGetInputSourceProperty(source, kTISPropertyInputSourceID);
    NSArray *languages = (__bridge NSArray *)TISGetInputSourceProperty(source, kTISPropertyInputSourceLanguages);
    NSString *lang = [languages.firstObject componentsSeparatedByString:@"-"].firstObject;
    NSString *label = [identifier isEqualToString:@"com.apple.keylayout.ABC"] ? @"En"
                    : @{@"en": @"En", @"zh": @"Cn"}[lang ?: @""] ?: lang.uppercaseString;
    CFRelease(source);
    return label ?: @"";
}

static BOOL isDoNotDisturb(NSDictionary *store) {
    if (![store isKindOfClass:NSDictionary.class] || ![store[@"data"] isKindOfClass:NSArray.class]) return NO;
    for (NSDictionary *entry in store[@"data"]) {
        if (![entry isKindOfClass:NSDictionary.class] || ![entry[@"storeAssertionRecords"] isKindOfClass:NSArray.class]) continue;
        for (NSDictionary *record in entry[@"storeAssertionRecords"]) {
            if (![record isKindOfClass:NSDictionary.class]) continue;
            NSDictionary *details = record[@"assertionDetails"];
            if ([details isKindOfClass:NSDictionary.class] &&
                [details[@"assertionDetailsModeIdentifier"] isEqual:@"com.apple.donotdisturb.mode.default"]) return YES;
        }
    }
    return NO;
}

static NSString *badgeState(NSString *info) {
    // pid distinguishes a running app without a StatusLabel from an absent app.
    if (![info containsString:@"\"pid\"="]) return @"offline";
    NSRange range = [info rangeOfString:@"\"label\"\\s*=\\s*\"[^\"]+\"" options:NSRegularExpressionSearch];
    return range.location != NSNotFound ? @"unread" : @"idle";
}

static NSString *weChatStatus(void) {
    NSString *path = [NSHomeDirectory() stringByAppendingPathComponent:@"Library/DoNotDisturb/DB/Assertions.json"];
    NSData *data = [NSData dataWithContentsOfFile:path];
    if (data && isDoNotDisturb([NSJSONSerialization JSONObjectWithData:data options:0 error:nil])) return @"dnd";

    NSTask *task = [NSTask new];
    task.executableURL = [NSURL fileURLWithPath:@"/usr/bin/lsappinfo"];
    task.arguments = @[@"info", @"-only", @"StatusLabel", @"-only", @"pid", @"com.tencent.xinWeChat"];
    NSPipe *pipe = [NSPipe pipe];
    task.standardOutput = pipe;
    task.standardError = NSFileHandle.fileHandleWithNullDevice;
    dispatch_semaphore_t done = dispatch_semaphore_create(0);
    task.terminationHandler = ^(__unused NSTask *t) { dispatch_semaphore_signal(done); };
    if (![task launchAndReturnError:nil]) return @"offline";
    if (dispatch_semaphore_wait(done, dispatch_time(DISPATCH_TIME_NOW, 500 * NSEC_PER_MSEC))) {
        [task terminate];
        return @"offline";
    }
    if (task.terminationStatus) return @"offline";
    NSData *output = [pipe.fileHandleForReading readDataToEndOfFileAndReturnError:nil];
    return output ? badgeState([[NSString alloc] initWithData:output encoding:NSUTF8StringEncoding]) : @"offline";
}

static NSInteger wifiRSSI(void) {
    CWInterface *wifi = [CWWiFiClient sharedWiFiClient].interface;
    NSInteger rssi = wifi.powerOn ? wifi.rssiValue : 0;
    return rssi < 0 && rssi > -127 ? rssi : 0;
}

static NSString *batteryStatus(void) {
    id info = CFBridgingRelease(IOPSCopyPowerSourcesInfo());
    if (!info) return @"";
    NSArray *sources = CFBridgingRelease(IOPSCopyPowerSourcesList((__bridge CFTypeRef)info));
    for (id source in sources) {
        NSDictionary *desc = (__bridge NSDictionary *)IOPSGetPowerSourceDescription((__bridge CFTypeRef)info, (__bridge CFTypeRef)source);
        if (![desc[@kIOPSTypeKey] isEqual:@kIOPSInternalBatteryType] || [desc[@kIOPSIsPresentKey] isEqual:@NO]) continue;
        NSNumber *value = desc[@kIOPSCurrentCapacityKey], *maximum = desc[@kIOPSMaxCapacityKey];
        if (!value || maximum.intValue <= 0 || value.intValue < 0 || value.intValue > maximum.intValue) continue;
        int percent = (int)lround(100.0 * value.doubleValue / maximum.doubleValue);
        return [NSString stringWithFormat:@"%@%d%%", [desc[@kIOPSIsChargingKey] boolValue] ? @"+" : @"", percent];
    }
    return @"";
}

int main(void) {
    @autoreleasepool {
        NSDictionary *status = @{@"input": inputLabel(), @"wechat": weChatStatus(),
                                 @"rssi": @(wifiRSSI()), @"battery": batteryStatus()};
        NSData *json = [NSJSONSerialization dataWithJSONObject:status options:0 error:nil];
        if (!json) return 1;
        fwrite(json.bytes, 1, json.length, stdout);
        putchar('\n');
    }
    return 0;
}
