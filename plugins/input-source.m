#import <Carbon/Carbon.h>
#import <Foundation/Foundation.h>
#include <unistd.h>
#include <fcntl.h>
#include <errno.h>

int main(int argc, const char **argv) {
    @autoreleasepool {
        BOOL printLabel = argc == 2 && strcmp(argv[1], "--label") == 0;
        if (!printLabel && open(argv[0], O_RDONLY | O_EXLOCK | O_NONBLOCK) < 0) {
            if (errno == EWOULDBLOCK) return 0;
            perror("lock input source refresh");
            return 1;
        }
        TISInputSourceRef source = TISCopyCurrentKeyboardInputSource();
        if (!source) {
            fprintf(stderr, "Current input source is unavailable\n");
            return 1;
        }
        NSString *sourceID = (__bridge NSString *)TISGetInputSourceProperty(source, kTISPropertyInputSourceID);
        NSArray *languages = (__bridge NSArray *)TISGetInputSourceProperty(source, kTISPropertyInputSourceLanguages);
        NSString *language = [languages.firstObject componentsSeparatedByString:@"-"].firstObject;
        NSString *label = [sourceID isEqualToString:@"com.apple.keylayout.ABC"] ? @"En"
                        : @{@"en": @"En", @"zh": @"Zn"}[language ?: @""] ?: language.uppercaseString;
        CFRelease(source);
        if (!label.length) {
            fprintf(stderr, "Missing language for current input source\n");
            return 1;
        }
        if (printLabel) {
            puts(label.UTF8String);
            return 0;
        }
        NSString *value = [@"label=" stringByAppendingString:label];
        execl("/opt/homebrew/bin/sketchybar", "sketchybar", "--set", "/^notch[.][0-9][0-9]*[.]cap$/", value.UTF8String, NULL);
        perror("sketchybar");
        return 1;
    }
}
