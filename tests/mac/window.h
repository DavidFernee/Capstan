/* The stand-in's part for windows (loader.c includes it): starting a program again, and as much of Apple's library AppKit
   as lib/native/rt_mac_window.cap asks for. No window appears. What the user does comes from MAC_WINDOW, steps with a ;
   between them, and each frame is written to the directory MAC_WINDOW_OUT: 1, 2 and so on, two numbers of 4 bytes
   (width and height) and the pixels.

     frame N         nothing more happens until N frames have been shown
     wait MS         ... for so many milliseconds
     move X Y, down X Y, up X Y, right X Y     the pointer, from the top left of the content
     turn N, glide N the wheel, in steps, or two fingers, in points: up is more
     swallow         the button is let go, but AppKit tells nobody, as when a window is resized
     size W H        the user resizes the window
     scale N         and moves it to a screen with N pixels for each point; it begins on one with MAC_SCALE
     away, back      another program's window is in front, or this one again
     key CODE FLAGS  a key
     close           the window's red button  */
#include <math.h>
#include <sys/wait.h>
static const char *program;
void *on_stack;                                             /* where the last call's stack arguments are */
double fractions[4];                                        /* an answer with fractions */

/* ---- starting a program ---- */
struct actions { int n; struct { int kind, a, b, flags; } of[8]; };
static long f_socketpair(long family, long kind, long protocol, int *two) {
    if (family != 1 || kind != 1 || protocol) bad("socketpair()");
    if (fault("nopair")) { d_errno = 24; return -1; }
    return ret(socketpair(AF_UNIX, SOCK_STREAM, 0, two));
}
static long f_executable_path(char *to, uint32_t *n) {
    if (!realpath(program, to) || strlen(to) >= *n) bad("_NSGetExecutablePath()");
    return 0;
}
static long f_actions_init(struct actions **a) { *a = calloc(1, sizeof **a); return 0; }
static long f_actions_destroy(struct actions **a) { free(*a); *a = (void *)-1; return 0; }
static long f_attr_init(long *a) { *a = 1; return 0; }
static long f_attr_destroy(long *a) { *a = -1; return 0; }
static long f_attr_flags(long *a, long flags) { if (*a != 1 || flags != 0x4000) bad("posix_spawnattr_setflags()"); *a = 2; return 0; }
static long f_add_open(struct actions **a, long fd, const char *path, long flags, long mode) {
    if (strcmp(path, "/dev/null") || flags != 2 || mode) bad("posix_spawn_file_actions_addopen()");
    (*a)->of[(*a)->n].kind = 1; (*a)->of[(*a)->n++].a = (int)fd;
    return 0;
}
static long f_add_dup2(struct actions **a, long from, long to) {
    (*a)->of[(*a)->n].kind = 2; (*a)->of[(*a)->n].a = (int)from; (*a)->of[(*a)->n++].b = (int)to;
    return 0;
}
static long f_spawn(int *pid, const char *path, struct actions **a, long *how, char **argv, char **env) {
    char here[4096];
    if (*how != 2 || !realpath(program, here) || strcmp(here, path) || !argv[0] || argv[1]) bad("posix_spawn()");
    for (char **e = env; *e; e++) if (!strncmp(*e, "CAPSTAN_", 8)) bad("posix_spawn() with what the environment says to Capstan");
    if (fault("nospawn")) return 35;
    *pid = fork();
    if (*pid < 0) return to_darwin(errno);
    if (*pid) return 0;
    int kept[1024] = {0};
    for (int i = 0; i < (*a)->n; i++) {
        int from = (*a)->of[i].a, to = from;
        if ((*a)->of[i].kind == 1) { int fd = open("/dev/null", O_RDWR); if (fd != to) { dup2(fd, to); close(fd); } }
        else { to = (*a)->of[i].b; if (from != to && dup2(from, to) < 0) _exit(98); fcntl(to, F_SETFD, 0); }
        kept[to] = 1;
    }
    for (int fd = 0; fd < 1024; fd++) if (!kept[fd]) close(fd);
    environ = env;
    setenv("MAC_ARGV0", argv[0], 1);
    char qemu[512], self[4096];
    snprintf(qemu, sizeof qemu, "%s", getenv("MAC_QEMU") ? getenv("MAC_QEMU") : "");
    snprintf(self, sizeof self, "%s", getenv("MAC_LOADER") ? getenv("MAC_LOADER") : "/proc/self/exe");
    if (*qemu) execl(qemu, qemu, self, path, (char *)NULL); else execl(self, self, path, (char *)NULL);
    _exit(98);
}

/* ---- AppKit ---- */
struct object { const char *kind; long at; uint8_t *bytes; long n, w, h, row; int type, x, y, code, flags; };
static struct object the_app = {.kind = "app"}, the_window = {.kind = "window"}, the_view = {.kind = "view"}, the_layer = {.kind = "layer"},
    the_colors = {.kind = "colors"}, the_raw = {.kind = "raw"}, the_date = {.kind = "date"}, the_event = {.kind = "event"}, the_screen = {.kind = "screen"};
static struct { int loaded, policy, launched, made, shown, layered, pools, frames, visible, key, pressed, w, h, title, scale; } ui;
static struct object *contents;
static const char *step;
static double until;
static int objects;                                         /* made and not given back */

static double seconds(void) { struct timespec t; clock_gettime(CLOCK_MONOTONIC, &t); return (double)t.tv_sec + (double)t.tv_nsec / 1e9; }
static long f_dlopen(const char *path, long mode) {
    if (strcmp(path, "/System/Library/Frameworks/AppKit.framework/AppKit") || mode != 2) bad("dlopen()");
    if (getenv("MAC_NO_APPKIT")) return 0;
    ui.scale = getenv("MAC_SCALE") ? atoi(getenv("MAC_SCALE")) : 1;
    ui.loaded = 1; ui.visible = 1; ui.key = 1;
    step = getenv("MAC_WINDOW") ? getenv("MAC_WINDOW") : "";
    return 1;
}
static void loaded(void) { if (!ui.loaded) bad("AppKit is not loaded"); }
static long f_class(const char *name) {
    static struct object of[8];
    static const char *const names[] = {"NSApplication", "NSString", "NSDate", "NSWindow", "CALayer", "CATransaction", "NSEvent", "NSScreen"};
    loaded();
    for (int i = 0; i < 8; i++) if (!strcmp(name, names[i])) { of[i].kind = names[i]; return (long)&of[i]; }
    bad("a class that the stand-in does not have");
    return 0;
}
static long f_selector(const char *name) { loaded(); return (long)strdup(name); }
static long f_pool_push(void) { return ++ui.pools; }
static long f_pool_pop(long pool) { if (pool != ui.pools) bad("a pool that is not the last"); ui.pools--; return 0; }
static long f_colors(struct object *name) { loaded(); if (strcmp((char *)name->bytes, "kCGColorSpaceSRGB")) bad("CGColorSpaceCreateWithName()"); return (long)&the_colors; }
static struct object *make(const char *kind) { struct object *o = calloc(1, sizeof *o); o->kind = kind; objects++; return o; }
static long f_data(long a, const uint8_t *p, long n) {
    struct object *o = make("data");
    if (a || n <= 0) bad("CFDataCreate()");
    o->bytes = malloc((size_t)n); o->n = n; memcpy(o->bytes, p, (size_t)n);
    return (long)o;
}
static long f_provider(struct object *d) { struct object *o = make("provider"); if (strcmp(d->kind, "data")) bad("a provider of no data"); o->bytes = d->bytes; o->n = d->n; return (long)o; }
static long f_image(long w, long h, long bits, long pixel, long row, struct object *space, long info, struct object *from) {
    struct object *o = make("image");
    o->at = 1;
    const uint8_t *more = on_stack;
    if (bits != 8 || pixel != 32 || space != &the_colors || (int)info != 0x2006 || strcmp(from->kind, "provider")) bad("CGImageCreate()");
    if (w < 1 || h < 1 || row < 4 * w || row * h > from->n || *(const long *)more || more[8] || *(const int *)(more + 12)) bad("CGImageCreate()'s sizes");
    o->bytes = malloc((size_t)(4 * w * h)); o->w = w; o->h = h;
    for (long y = 0; y < h; y++) memcpy(o->bytes + 4 * w * y, from->bytes + row * y, (size_t)(4 * w));
    return (long)o;
}
static long give_back(struct object *o, const char *kind) { if (strcmp(o->kind, kind)) bad("another object is given back"); o->kind = "gone"; if (strcmp(kind, "provider")) free(o->bytes); objects--; return 0; }
static long f_image_release(struct object *o) { return --o->at ? 0 : give_back(o, "image"); }
static long f_provider_release(struct object *o) { return give_back(o, "provider"); }
static long f_data_release(struct object *o) { return give_back(o, "data"); }

static void show(struct object *image) {
    char name[4096];
    ui.frames++;
    if (getenv("MAC_WINDOW_OUT")) {
        uint32_t size[2] = {(uint32_t)image->w, (uint32_t)image->h};
        snprintf(name, sizeof name, "%s/%d", getenv("MAC_WINDOW_OUT"), ui.frames);
        FILE *f = fopen(name, "wb");
        if (!f || fwrite(size, 4, 2, f) != 2 || fwrite(image->bytes, 4, size[0] * size[1], f) != size[0] * size[1] || fclose(f)) bad("a frame cannot be written");
    }
    image->at++;
    if (contents) f_image_release(contents);
    contents = image;
    if (objects > 3) bad("frames are not given back");
}

/* The next thing that the user does, or 0 when nothing has happened by then. */
static struct object *next_event(double by) {
    for (;;) {
        char what[16] = "";
        int a = 0, b = 0, used = 0;
        while (*step == ';' || *step == ' ') step++;
        if (sscanf(step, "%15[a-z] %d %d%n", what, &a, &b, &used) < 3 && sscanf(step, "%15[a-z] %d%n", what, &a, &used) < 2) sscanf(step, "%15[a-z]%n", what, &used);
        int now = *what != 0;
        if (!strcmp(what, "frame")) now = ui.frames >= a;
        if (!strcmp(what, "wait")) { if (until == 0) until = seconds() + a / 1000.0; now = seconds() >= until; if (now) until = 0; }
        if (*what && strcmp(what, "frame") && strcmp(what, "wait") && !ui.shown) now = 0;
        if (!now) {
            double left = by - seconds();
            if (left <= 0) return NULL;
            struct pollfd p = {3, POLLIN, 0};
            poll(&p, 0, (int)(left * 1000) + 1);
            continue;
        }
        step += used;
        struct object *e = &the_event;
        e->type = 0; e->code = a; e->flags = b; e->n = 0;
        if (strcmp(what, "turn") && strcmp(what, "glide") && strcmp(what, "key")) { e->x = a; e->y = b; }
        if (!strcmp(what, "move")) e->type = ui.pressed ? 6 : 5;
        else if (!strcmp(what, "down")) { e->type = 1; ui.pressed = 1; }
        else if (!strcmp(what, "up")) { e->type = 2; ui.pressed = 0; }
        else if (!strcmp(what, "right")) e->type = 3;
        else if (!strcmp(what, "turn") || !strcmp(what, "glide")) { e->type = 22; e->n = what[0] == 'g'; }
        else if (!strcmp(what, "key")) e->type = 10;
        else if (!strcmp(what, "close")) { e->type = 2; e->x = 20; e->y = -10; e->n = 7; }
        else if (!strcmp(what, "size")) { ui.w = a; ui.h = b; }
        else if (!strcmp(what, "scale")) ui.scale = a;
        else if (!strcmp(what, "swallow")) ui.pressed = 0;
        else if (!strcmp(what, "away")) ui.key = 0;
        else if (!strcmp(what, "back")) ui.key = 1;
        else if (strcmp(what, "frame") && strcmp(what, "wait")) bad("MAC_WINDOW has an unknown step");
        if (e->type) return e;
    }
}

#define IS(k, s) (!strcmp(o->kind, k) && !strcmp(selector, s))
static long f_send_message(struct object *o, const char *selector, long a, long b, long c, long d, long e, long f, double x, double y, double w, double h) {
    (void)e; (void)f;
    loaded();
    if (!ui.pools) bad("a message without a pool");
    if (IS("NSApplication", "sharedApplication")) return (long)&the_app;
    if (IS("NSString", "stringWithUTF8String:")) { struct object *s = calloc(1, sizeof *s); s->kind = "string"; s->bytes = (uint8_t *)strdup((char *)a); return (long)s; }
    if (IS("string", "retain") || IS("layer", "retain")) return (long)o;
    if (IS("NSDate", "dateWithTimeIntervalSinceNow:")) { if (!(x > 0 && x < 0.1)) bad("a long wait"); the_date.at = (long)((seconds() + x) * 1e6); return (long)&the_date; }
    if (IS("app", "setActivationPolicy:")) { ui.policy = a == 0; return 1; }
    if (IS("app", "finishLaunching")) { ui.launched = 1; return 0; }
    if (IS("app", "activateIgnoringOtherApps:")) return 0;
    if (IS("app", "isHidden")) return 0x5500;
    if (IS("app", "nextEventMatchingMask:untilDate:inMode:dequeue:")) {
        struct object *mode = (struct object *)c;
        if (a != -1 || (b && b != (long)&the_date) || strcmp((char *)mode->bytes, "kCFRunLoopDefaultMode") || d != 1 || !ui.launched || !ui.policy) bad("nextEventMatchingMask:");
        return (long)next_event(b ? (double)the_date.at / 1e6 : 0);
    }
    if (IS("app", "sendEvent:")) { if (a != (long)&the_event) bad("sendEvent:"); if (the_event.n == 7) ui.visible = 0; return 0; }
    if (IS("event", "type")) return o->type;
    if (IS("event", "window")) return (long)&the_window;
    if (IS("event", "keyCode")) return o->code | 0x770000;
    if (IS("event", "modifierFlags")) return o->flags;
    if (IS("event", "locationInWindow")) { fractions[0] = o->x + 0.5; fractions[1] = ui.h - o->y - 0.5; return 0x1234; }
    if (IS("event", "scrollingDeltaY")) { fractions[0] = o->code; return 0; }
    if (IS("event", "hasPreciseScrollingDeltas")) return o->n | 0x100;
    if (IS("NSEvent", "pressedMouseButtons")) return ui.pressed;
    if (IS("NSWindow", "alloc")) return (long)&the_raw;
    if (IS("raw", "initWithContentRect:styleMask:backing:defer:")) {
        if (a != 15 || b != 2 || c || ui.made || x != 0 || y != 0 || !(w >= 1) || !(h >= 1)) bad("the window");
        ui.made = 1; ui.w = (int)w; ui.h = (int)h;
        return (long)&the_window;
    }
    if (IS("NSScreen", "mainScreen")) return getenv("MAC_NO_SCREEN") ? 0 : (long)&the_screen;
    if (IS("screen", "backingScaleFactor") || IS("window", "backingScaleFactor")) { fractions[0] = ui.scale; return 0; }
    if (IS("window", "contentView")) return (long)&the_view;
    if (IS("window", "setReleasedWhenClosed:")) { if (a) bad("a window that is gone when it is closed"); return 0; }
    if (IS("window", "setAcceptsMouseMovedEvents:")) return 0;
    if (IS("window", "setTitle:")) { ui.title = 1; if (getenv("MAC_WINDOW_OUT")) { char n[4096]; snprintf(n, sizeof n, "%s/title", getenv("MAC_WINDOW_OUT")); FILE *t = fopen(n, "w"); if (t) { fputs((char *)((struct object *)a)->bytes, t); fclose(t); } } return 0; }
    if (IS("window", "center")) return 0;
    if (IS("window", "makeKeyAndOrderFront:")) { if (ui.layered != 3) bad("a window without its layer"); ui.shown = 1; return 0; }
    if (IS("window", "orderOut:")) { ui.visible = 0; return 0; }
    if (IS("window", "isVisible")) return ui.visible | 0x4400;
    if (IS("window", "isMiniaturized")) return 0x4400;
    if (IS("window", "isKeyWindow")) return ui.key;
    if (IS("view", "frame")) { fractions[2] = ui.w; fractions[3] = ui.h; return 0; }
    if (IS("CALayer", "layer")) return (long)&the_layer;
    if (IS("view", "setLayer:")) { if (a != (long)&the_layer || ui.layered) bad("setLayer:"); ui.layered = 1; return 0; }
    if (IS("view", "setWantsLayer:")) { if (a != 1 || ui.layered != 1) bad("setWantsLayer:"); ui.layered = 3; return 0; }
    if (IS("CATransaction", "begin") || IS("CATransaction", "commit") || IS("CATransaction", "setDisableActions:")) return 0;
    if (IS("layer", "setContents:")) { show((struct object *)a); return 0; }
    fprintf(stderr, "loader: %s has no %s\n", o->kind, selector);
    _exit(99);
}
#define WINDOW_FUNCTIONS \
    {"socketpair", f_socketpair, 0}, {"_NSGetExecutablePath", f_executable_path, 0}, {"posix_spawn_file_actions_init", f_actions_init, 0}, \
    {"posix_spawn_file_actions_destroy", f_actions_destroy, 0}, {"posix_spawnattr_init", f_attr_init, 0}, {"posix_spawnattr_destroy", f_attr_destroy, 0}, \
    {"posix_spawnattr_setflags", f_attr_flags, 0}, {"posix_spawn_file_actions_addopen", f_add_open, 0}, {"posix_spawn_file_actions_adddup2", f_add_dup2, 0}, \
    {"posix_spawn", f_spawn, 0}, {"dlopen", f_dlopen, 0}, {"objc_msgSend", f_send_message, 0}, {"objc_getClass", f_class, 0}, {"sel_registerName", f_selector, 0}, \
    {"objc_autoreleasePoolPush", f_pool_push, 0}, {"objc_autoreleasePoolPop", f_pool_pop, 0}, {"CGColorSpaceCreateWithName", f_colors, 0}, \
    {"CFDataCreate", f_data, 0}, {"CGDataProviderCreateWithCFData", f_provider, 0}, {"CGImageCreate", f_image, 0}, {"CGImageRelease", f_image_release, 0}, \
    {"CGDataProviderRelease", f_provider_release, 0}, {"CFRelease", f_data_release, 0}
