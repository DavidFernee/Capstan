/* The window that shows Schooner's screen on a Mac, and what is pressed and typed there. `board -w` uses it.
 *
 * The screen is a part of the machine's memory. Where it is, the kernel says, in a page of its own (kernel/desktop_image.cap
 * describes the page and the events), so nothing of that is believed: a screen that does
 * not lie in the machine's memory ends the board. Only what is pressed, typed or scrolled in this window is passed on,
 * and the time of day. Nothing goes the other way but pixels.
 *
 * AppKit is reached through the Objective-C runtime's C functions, declared here from Apple's documentation.
 */
#include "board.h"

typedef void *id;
typedef struct { double x, y; } point;
typedef struct { double x, y, w, h; } rect;

/* libobjc, AppKit and CoreGraphics */
id objc_getClass(const char *name);
void *sel_registerName(const char *name);
void objc_msgSend(void);
void *objc_autoreleasePoolPush(void);
void objc_autoreleasePoolPop(void *pool);
_Bool NSApplicationLoad(void);
id CGColorSpaceCreateDeviceRGB(void);
id CGDataProviderCreateWithData(void *info, const void *data, usize size, void *release);
id CGImageCreate(usize w, usize h, usize bits, usize pixel, usize line, id space, u32 kind, id from, const double *decode, _Bool smooth, int intent);
void CFRelease(id what);

/* libSystem */
long time(long *t);
struct tm { int sec, min, hour, mday, mon, year, wday, yday, isdst; long offset; char *zone; };
struct tm *localtime_r(const long *t, struct tm *to);
int usleep(u32 microseconds);

#define SAY(result, ...) ((result (*)(id, void *, ##__VA_ARGS__))objc_msgSend)
#define SEL(name) sel_registerName(name)
static id ask(id of, const char *what) { return SAY(id)(of, SEL(what)); }
static void tell(id to, const char *what) { SAY(void)(to, SEL(what)); }
static void tell_id(id to, const char *what, id v) { SAY(void, id)(to, SEL(what), v); }
static void tell_yes(id to, const char *what, _Bool v) { SAY(void, _Bool)(to, SEL(what), v); }
static id words(const char *text) { return SAY(id, const char *)(objc_getClass("NSString"), SEL("stringWithUTF8String:"), text); }

#define PAGE 4096ull
#define SHARED 0x2001e000ull /* board_page() of kernel/helm/start.cap, from the start of memory */
#define MARK 0x5343524e30303031ull
#define EVENTS 512u

static volatile u64 *shared;
static u64 sent;

/* One event, one word, so the machine sees all of it or none. What it cannot take in time is dropped. */
static void send_event(u64 kind, u64 says) {
    if (sent - shared[5] >= EVENTS - 8) { return; }
    shared[PAGE / 8 + sent % EVENTS] = (sent % 65535 + 1) << 48 | kind << 44 | (says & 0xfffffffffffull);
    sent += 1;
}

static u64 place(int x, int y) { return (u64)(x & 0xffff) | (u64)(y & 0xffff) << 16; }

enum { MOVED = 1, DOWN = 2, UP = 3, ROLLED = 4, TYPED = 5, HOUR = 6, OTHER = 7 };

static void send_key(id event) {
    static const struct { unsigned short from; u32 to; } named[] = {
        {0x7f, 8}, {0x19, 0x110006}, {3, 13}, {0xf700, 0x110002}, {0xf701, 0x110003}, {0xf702, 0x110000}, {0xf703, 0x110001},
        {0xf728, 127}, {0xf729, 0x110004}, {0xf72b, 0x110005}};
    id text = ask(event, "characters");
    u64 n = text ? SAY(u64)(text, SEL("length")) : 0;
    for (u64 i = 0; i < n && i < 16; i += 1) {
        u32 c = SAY(unsigned short, u64)(text, SEL("characterAtIndex:"), i);
        for (usize k = 0; k < sizeof named / sizeof *named; k += 1) {
            if (named[k].from == c) { c = named[k].to; break; }
        }
        if (c >= 0xd800 && c < 0xdc00 && i + 1 < n) {
            i += 1;
            u32 low = SAY(unsigned short, u64)(text, SEL("characterAtIndex:"), i);
            c = 0x10000 + ((c - 0xd800) << 10) + ((low - 0xdc00) & 0x3ff);
        }
        send_event(TYPED, c);
    }
}

static void send_hour(void) {
    static int last = -1;
    long now = time(0);
    struct tm t;
    if (localtime_r(&now, &t) == 0 || t.min == last) { return; }
    last = t.min;
    send_event(HOUR, (u64)(t.hour * 60 + t.min) | (u64)t.wday << 11 | (u64)t.mday << 14 | (u64)t.mon << 19);
}

void show(u8 *ram, u64 ram_bytes) {
    shared = (volatile u64 *)(ram + SHARED);
    while (shared[0] != MARK) { usleep(5000); }
    u64 wide = shared[1], high = shared[2], first = shared[3], dots = shared[6];
    if (wide < 64 || wide > 8192 || high < 64 || high > 8192 || dots < 1 || dots > 4 || first < SHARED / PAGE + 2 || first >= ram_bytes / PAGE || wide * high * 4 > ram_bytes - first * PAGE) {
        stop("the machine's screen does not lie in its memory", first);
    }
    const u8 *pixels = ram + first * PAGE;
    int w = (int)(wide / dots), h = (int)(high / dots);

    void *pool = objc_autoreleasePoolPush();
    NSApplicationLoad();
    id app = ask(objc_getClass("NSApplication"), "sharedApplication");
    SAY(_Bool, long)(app, SEL("setActivationPolicy:"), 0);
    rect all = {0, 0, w, h};
    id window = ask(objc_getClass("NSWindow"), "alloc");
    window = SAY(id, rect, u64, u64, _Bool)(window, SEL("initWithContentRect:styleMask:backing:defer:"), all, 7, 2, 0);
    if (window == 0) { stop("macOS gives no window", 0); }
    tell_yes(window, "setReleasedWhenClosed:", 0);
    tell_id(window, "setTitle:", words("Schooner"));
    tell_yes(window, "setAcceptsMouseMovedEvents:", 1);
    id layer = ask(objc_getClass("CALayer"), "layer"), view = ask(window, "contentView");
    tell_id(view, "setLayer:", layer);
    tell_yes(view, "setWantsLayer:", 1);
    tell(window, "center");
    tell(app, "finishLaunching");
    tell_id(window, "makeKeyAndOrderFront:", 0);
    tell_yes(app, "activateIgnoringOtherApps:", 1);
    id colours = CGColorSpaceCreateDeviceRGB(), mode = ask(words("kCFRunLoopDefaultMode"), "retain");
    id transaction = objc_getClass("CATransaction"), date = objc_getClass("NSDate");

    u64 shown = 0;
    int again = 1, at_x = -1, at_y = -1, moved = 0;
    double rolled = 0;
    while (SAY(_Bool)(window, SEL("isVisible")) || SAY(_Bool)(window, SEL("isMiniaturized"))) {
        void *each = objc_autoreleasePoolPush();
        id until = SAY(id, double)(date, SEL("dateWithTimeIntervalSinceNow:"), 1.0 / 60);
        for (;;) {
            id event = SAY(id, u64, id, id, _Bool)(app, SEL("nextEventMatchingMask:untilDate:inMode:dequeue:"), ~0ull, until, mode, 1);
            if (event == 0) { break; }
            u64 kind = SAY(u64)(event, SEL("type"));
            if (kind == 10) {
                if (SAY(u64)(event, SEL("modifierFlags")) >> 20 & 1) {      /* the command key: the Mac's, not Schooner's */
                    id text = ask(event, "charactersIgnoringModifiers");
                    if (text && SAY(u64)(text, SEL("length")) == 1 && SAY(unsigned short, u64)(text, SEL("characterAtIndex:"), 0) == 'q') { tell(window, "close"); }
                } else {
                    send_key(event);
                }
                continue;
            }
            if ((kind == 1 || kind == 2 || kind == 3 || kind == 5 || kind == 6 || kind == 22) && ask(event, "window") == window) {
                point p = SAY(point)(event, SEL("locationInWindow"));
                int x = (int)p.x, y = h - 1 - (int)p.y, inside = p.x >= 0 && p.y >= 0 && x < w && y >= 0;
                if (!inside && kind != 2 && kind != 6) { x = -1; y = -1; }
                if (x < -32000 || x > 32000 || y < -32000 || y > 32000) { x = -1; y = -1; }
                if (kind == 22 && inside) {
                    double by = SAY(double)(event, SEL("scrollingDeltaY"));
                    rolled -= SAY(_Bool)(event, SEL("hasPreciseScrollingDeltas")) ? by : 20 * by;
                }
                moved |= x != at_x || y != at_y;
                at_x = x;
                at_y = y;
                /* the right button, or the control key and the left one */
                int other = kind == 3 || (kind == 1 && (SAY(u64)(event, SEL("modifierFlags")) >> 18 & 1));
                if (other && inside) { send_event(OTHER, place(x, y)); moved = 0; }
                if (kind == 1 && !other && inside) { send_event(DOWN, place(x, y)); moved = 0; }
                if (kind == 2) { send_event(UP, place(x, y)); moved = 0; }
            }
            tell_id(app, "sendEvent:", event);
        }
        if (moved) { send_event(MOVED, place(at_x, at_y)); moved = 0; }
        int by = rolled > 2000 ? 2000 : rolled < -2000 ? -2000 : (int)rolled;
        if (by != 0) {
            send_event(ROLLED, place(at_x, at_y) | (u64)(by & 0xfff) << 32);
            rolled -= by;
        }
        send_hour();
        /* A change is shown twice: its last pixels may reach this processor just after the word that counts it. */
        u64 now = shared[4];
        if (now != shown) { again = 2; }
        shown = now;
        if (again > 0) {
            again -= 1;
            id from = CGDataProviderCreateWithData(0, pixels, wide * high * 4, 0);
            id image = CGImageCreate(wide, high, 8, 32, wide * 4, colours, 6 | 2 << 12, from, 0, 1, 0);
            tell(transaction, "begin");
            tell_yes(transaction, "setDisableActions:", 1);
            tell_id(layer, "setContents:", image);
            tell(transaction, "commit");
            tell(transaction, "flush");
            CFRelease(image);
            CFRelease(from);
        }
        objc_autoreleasePoolPop(each);
    }
    objc_autoreleasePoolPop(pool);
}
