/*
 * Capstan actor runtime (docs/proposals/CONCURRENCY-IMPLEMENTATION-PLAN.md, steps P3 onwards;
 * docs/architecture/CONCURRENCY-ACTORS-V1.md gives the rules it follows)
 *
 * Only a program with actors includes this header, after capstan_rt.h.
 */
#ifndef CAPSTAN_ACTORS_H
#define CAPSTAN_ACTORS_H

#include "capstan_rt.h"

/* ------------------------------------------------------------------ */
/* Shapes: where the references in a value are                         */
/* ------------------------------------------------------------------ */
/* The compiler writes one table of shapes, with an entry for each type that a message can carry (the
 * checker's Copy class). One walker reads it, both to find what a message needs and to copy it, so
 * the two cannot disagree about a type. An optional has the shape of what it may hold: none is
 * NULL. A field that is an int, a bool or an optional of either is not listed: it is copied with
 * the record. A type that must not cross has the shape CAP_SHAPE_NONE.
 *
 * A Link, Credit, Reply or Budget refers to a record of the runtime, which is in no heap. It moves:
 * the copy has the same word, and the sender has given up its own. Its shape is one of CAP_MOVE_*,
 * and `moves` says that a record holds one, itself or in a payload.
 *
 * A Secret or a host handle moves too, but it lies in its owner's heap, so it has a shape of its own.
 * The receiver gets a copy, and what the sender had is wiped or made a closed handle. So there is
 * never a second copy of a key, and never two handles on one descriptor. */

enum {
    CAP_SHAPE_NONE = -1,
    CAP_MOVE_LINK = -2,
    CAP_MOVE_CREDIT = -3,
    CAP_MOVE_REPLY = -4,
    CAP_MOVE_BUDGET = -5,
    /* Not shapes of fields: what cap_each_move calls a value of the last two shapes below. */
    CAP_MOVE_SECRET = -6,
    CAP_MOVE_HANDLE = -7
};

enum {
    CAP_SHAPE_TEXT = 1,      /* string, Tainted, Html, LogText, CsvText: CapStr */
    CAP_SHAPE_INTS,          /* List<int> */
    CAP_SHAPE_BOOLS,         /* List<bool> */
    CAP_SHAPE_LIST,          /* any other list; elem is its elements' shape */
    CAP_SHAPE_MAP,           /* elem is the values' shape, or -1 for int and bool */
    CAP_SHAPE_RECORD,        /* a struct, an enum or a message: size bytes, and count fields from first */
    CAP_SHAPE_ADDRESS,       /* NetAddress */
    CAP_SHAPE_SECRET,        /* Secret: CapStr in secret storage */
    CAP_SHAPE_HANDLE         /* any other host handle: CapHost */
};

typedef struct { int kind, elem; size_t size; int first, count, moves; } CapShape;
/* A reference at byte `at` of a record. In an enum it exists only in the variant with this tag
   (the tag is the record's first word); -1 in a struct or a message. */
typedef struct { size_t at; int64_t tag; int shape; } CapShapeField;
typedef struct { const CapShape *shapes; const CapShapeField *fields; int nshapes, nfields; } CapShapes;
#define CAP_SHAPE_OF_TEXT 0  /* every table starts with the shape of text, which map keys have */
_Static_assert(sizeof(CapVal) == sizeof(void *), "an element, a key and a reference are one word");

/* ------------------------------------------------------------------ */
/* Parcels: a message on its way (step P3; D2, D24)                   */
/* ------------------------------------------------------------------ */
/* A message is a deep copy: the receiver gets its own copy of every object that can be reached from
 * it, with the same aliases and cycles, and shares nothing with the sender but string literals,
 * which are never changed and never freed.
 *
 * The copy is packed into blocks. Objects of up to CAP_PARCEL_SMALL bytes share blocks of up to
 * CAP_PARCEL_BLOCK bytes, those with references apart from those without, so that bytes of text are
 * never taken for addresses. A larger object has a block of its own. An address anywhere in a block
 * keeps the whole block, so what a receiver keeps of a message holds at most one such block more
 * than itself for each object it keeps.
 *
 * Building a parcel allocates nothing in either heap, so it never starts a collection. The walk uses
 * a list, not recursion, so a long chain cannot overflow the stack (CWE-674). It stops as soon as
 * the copy is larger than the receiver's whole quota. */

#define CAP_PARCEL_SMALL 2048u
#define CAP_PARCEL_BLOCK 4096u

typedef struct {
    void *root;                      /* the copy of the message's record */
    size_t bytes;                    /* what was promised for it */
    CapLarge *blocks; size_t nblocks;
} CapParcel;

/* What an entry of the walk copies: an object, or one of the arrays a list or a map keeps apart. */
enum { CAP_COPY_OBJECT, CAP_COPY_RAW, CAP_COPY_REFS };

typedef struct {
    const void *from;
    size_t size;                     /* bytes to copy */
    int what, shape;                 /* the object's shape, or that of what an array refers to */
    size_t block, at;                /* where the copy goes */
} CapCopy;

typedef struct {
    const CapShapes *table;
    CapHeap *from;
    size_t limit;                    /* the receiver's quota */
    CapCopy *copies; size_t n, cap;
    size_t *memo, memo_cap;          /* address -> its entry plus one; open addressing, at most half full */
    CapLarge *blocks; size_t nblocks, capblocks;
    size_t open[2];                  /* the shared block being filled, plus one: with references, without */
    size_t bytes;
    int too_large;
} CapWalk;

static const CapShape *cap_shape(const CapShapes *t, int shape) {
    if (shape < 0 || shape >= t->nshapes) cap_panic("message shape outside its table", "CWE-125", 0);
    return &t->shapes[shape];
}

static size_t cap_walk_slot(const CapWalk *w, const void *p) {
    return (size_t)((((uint64_t)(uintptr_t)p >> 3) * 11400714819323198485ULL) >> 20) & (w->memo_cap - 1);
}

/* The entry that copies p, plus one, or 0. */
static size_t cap_walk_find(const CapWalk *w, const void *p) {
    if (!w->memo_cap) return 0;
    for (size_t s = cap_walk_slot(w, p); w->memo[s]; s = (s + 1) & (w->memo_cap - 1))
        if (w->copies[w->memo[s] - 1].from == p) return w->memo[s];
    return 0;
}

static void cap_walk_remember(CapWalk *w, size_t entry) {
    if (entry * 2 > w->memo_cap) {
        size_t nc = w->memo_cap ? cap_gc_checked_mul(w->memo_cap, 2) : 16;
        free(w->memo);
        w->memo = (size_t *)cap_gc_meta_array(nc, sizeof(size_t));
        w->memo_cap = nc;
        for (size_t i = 1; i < entry; i++) {
            size_t s = cap_walk_slot(w, w->copies[i - 1].from);
            while (w->memo[s]) s = (s + 1) & (nc - 1);
            w->memo[s] = i;
        }
    }
    size_t s = cap_walk_slot(w, w->copies[entry - 1].from);
    while (w->memo[s]) s = (s + 1) & (w->memo_cap - 1);
    w->memo[s] = entry;
}

static size_t cap_walk_block(CapWalk *w, int plain) {
    if (w->nblocks == w->capblocks) {
        size_t nc = w->capblocks ? cap_gc_checked_mul(w->capblocks, 2) : 4;
        CapLarge *nb = (CapLarge *)cap_gc_meta_array(nc, sizeof(CapLarge));
        if (w->nblocks) memcpy(nb, w->blocks, sizeof(CapLarge) * w->nblocks);
        free(w->blocks);
        w->blocks = nb;
        w->capblocks = nc;
    }
    w->blocks[w->nblocks].atomic = plain;
    return w->nblocks++;
}

/* Adds what is at p to the walk and gives its copy a place. */
static void cap_walk_add(CapWalk *w, const void *p, size_t size, int what, int shape, int plain) {
    if (w->too_large) return;
    if (size == 0 || size > CAP_MAX_LEN) cap_panic("invalid size in a message", "CWE-682", 0);
    size_t unit = plain == 2 ? (size_t)CAP_PAGE_SIZE : 16;
    size_t room = (size + unit - 1) & ~(unit - 1);       /* every copy is aligned as calloc aligns */
    if (room > w->limit || w->bytes > w->limit - room) { w->too_large = 1; return; }
    size_t block;
    if (room > CAP_PARCEL_SMALL || plain == 2) {         /* a secret has pages of its own, as in a heap */
        block = cap_walk_block(w, plain);
    } else {
        block = w->open[plain];
        if (!block || w->blocks[block - 1].size + room > CAP_PARCEL_BLOCK) block = w->open[plain] = cap_walk_block(w, plain) + 1;
        block--;
    }
    if (w->n == w->cap) {
        size_t nc = w->cap ? cap_gc_checked_mul(w->cap, 2) : 8;
        CapCopy *ne = (CapCopy *)cap_gc_meta_array(nc, sizeof(CapCopy));
        if (w->n) memcpy(ne, w->copies, sizeof(CapCopy) * w->n);
        free(w->copies);
        w->copies = ne;
        w->cap = nc;
    }
    CapCopy c = {p, size, what, shape, block, w->blocks[block].size};
    w->blocks[block].size += room;
    w->bytes += room;
    w->copies[w->n++] = c;
    cap_walk_remember(w, w->n);
}

/* Adds the object that p refers to, unless there is none, it is in the walk already, or it is a
   string literal, which is outside every heap and is shared (D24). */
static void cap_walk_ref(CapWalk *w, const void *p, int shape) {
    if (!p || w->too_large) return;
    const CapShape *s = cap_shape(w->table, shape);
    if (cap_walk_find(w, p)) return;
    if (!cap_heap_holds(w->from, (uintptr_t)p)) {
        if (s->kind == CAP_SHAPE_TEXT) return;
        cap_panic("a message refers to an object outside its sender's heap", "CWE-416", 0);
    }
    size_t size = 0;
    switch (s->kind) {
    case CAP_SHAPE_TEXT:
        size = cap_rt_checked_string_bytes(((const CapStr *)p)->len, 1, 1, 0);
        break;
    case CAP_SHAPE_INTS: case CAP_SHAPE_LIST: size = sizeof(CapList); break;
    case CAP_SHAPE_BOOLS: size = sizeof(CapBList); break;
    case CAP_SHAPE_MAP: size = sizeof(CapMap); break;
    case CAP_SHAPE_RECORD: size = s->size; break;
    case CAP_SHAPE_ADDRESS:
        cap_host_kind((CapHost *)p, CAP_HK_NET_ADDRESS);
        size = sizeof(CapHost);
        break;
    case CAP_SHAPE_SECRET:
        cap_walk_add(w, p, cap_rt_checked_string_bytes(((const CapStr *)p)->len, 1, 1, 0), CAP_COPY_OBJECT, shape, 2);
        return;
    case CAP_SHAPE_HANDLE:
        /* One that depends on another handle would refer into the sender's heap. The checker sends
           only handles straight from an issuer, which do not. */
        if (((const CapHost *)p)->kind == CAP_HK_NET_ADDRESS || ((const CapHost *)p)->kind == CAP_HK_NET_BYTES || ((const CapHost *)p)->auth)
            cap_panic("a message holds a handle that depends on another", "CWE-567", 0);
        size = sizeof(CapHost);
        break;
    default: cap_panic("unknown message shape", "CWE-682", 0);
    }
    cap_walk_add(w, p, size, CAP_COPY_OBJECT, shape, s->kind == CAP_SHAPE_TEXT);
}

/* Whether the field exists in the record at p. */
static int cap_shape_field_live(const CapShape *s, const CapShapeField *f, const void *p) {
    if (s->size < sizeof(void *) || f->at > s->size - sizeof(void *)) cap_panic("message field outside its record", "CWE-125", 0);
    return f->tag < 0 || *(const int64_t *)p == f->tag;
}

static const CapShapeField *cap_shape_field(const CapShapes *t, const CapShape *s, int i) {
    int at = s->first + i;
    if (s->first < 0 || at < 0 || at >= t->nfields) cap_panic("message field outside its table", "CWE-125", 0);
    return &t->fields[at];
}

/* Adds everything that entry i refers to. */
static void cap_walk_children(CapWalk *w, size_t i) {
    CapCopy c = w->copies[i];
    if (c.what == CAP_COPY_RAW) return;
    if (c.what == CAP_COPY_REFS) {
        const CapVal *v = (const CapVal *)c.from;
        for (size_t k = 0; k < c.size / sizeof(CapVal); k++) cap_walk_ref(w, v[k].p, c.shape);
        return;
    }
    const CapShape *s = cap_shape(w->table, c.shape);
    if (s->kind == CAP_SHAPE_INTS || s->kind == CAP_SHAPE_LIST) {
        const CapList *l = (const CapList *)c.from;
        if (l->len < 0 || l->len > l->cap || (l->len > 0 && !l->items)) cap_panic("invalid list length/capacity", "CWE-682", 0);
        if (l->len == 0) return;
        cap_walk_add(w, l->items, cap_rt_checked_bytes((size_t)l->len, sizeof(CapVal), 0, 0),
                     s->kind == CAP_SHAPE_INTS ? CAP_COPY_RAW : CAP_COPY_REFS, s->elem, s->kind == CAP_SHAPE_INTS);
    } else if (s->kind == CAP_SHAPE_BOOLS) {
        const CapBList *l = (const CapBList *)c.from;
        if (l->len < 0 || l->len > l->cap || (l->len > 0 && !l->items)) cap_panic("invalid boolean-list length/capacity", "CWE-682", 0);
        if (l->len > 0) cap_walk_add(w, l->items, (size_t)l->len * sizeof(bool), CAP_COPY_RAW, -1, 1);
    } else if (s->kind == CAP_SHAPE_MAP) {
        const CapMap *m = (const CapMap *)c.from;
        if (!cap_map_invariants_hold(m)) cap_panic("invalid map length/capacity", "CWE-682", 0);
        if (m->used == 0) return;    /* the copy starts without arrays, as a new map does */
        /* The entries as they lie, removed ones included, and the index that names their positions. */
        size_t used = (size_t)m->used;
        cap_walk_add(w, m->keys, cap_rt_checked_bytes(used, sizeof(CapStr *), 0, 0), CAP_COPY_REFS, CAP_SHAPE_OF_TEXT, 0);
        cap_walk_add(w, m->vals, cap_rt_checked_bytes(used, sizeof(CapVal), 0, 0),
                     s->elem < 0 ? CAP_COPY_RAW : CAP_COPY_REFS, s->elem, s->elem < 0);
        cap_walk_add(w, m->hashes, cap_rt_checked_bytes(used, sizeof(uint64_t), 0, 0), CAP_COPY_RAW, -1, 1);
        cap_walk_add(w, m->index, cap_rt_checked_bytes((size_t)m->index_cap, sizeof(int64_t), 0, 0), CAP_COPY_RAW, -1, 1);
    } else if (s->kind == CAP_SHAPE_HANDLE) {
        cap_walk_ref(w, ((const CapHost *)c.from)->env_names, CAP_SHAPE_OF_TEXT);
    } else if (s->kind == CAP_SHAPE_RECORD) {
        for (int k = 0; k < s->count; k++) {
            const CapShapeField *f = cap_shape_field(w->table, s, k);
            if (!cap_shape_field_live(s, f, c.from)) continue;
            const void *v = *(void *const *)((const char *)c.from + f->at);
            if (f->shape >= 0) cap_walk_ref(w, v, f->shape);
            else if (f->shape == CAP_SHAPE_NONE && v) cap_panic("a message holds a value that cannot be sent", "CWE-567", 0);
        }
    }
}

/* Where the copy of what p refers to is. A string literal is its own copy. */
static void *cap_walk_to(const CapWalk *w, const void *p) {
    size_t e = p ? cap_walk_find(w, p) : 0;
    if (!e) return (void *)(uintptr_t)p;
    const CapCopy *c = &w->copies[e - 1];
    return w->blocks[c->block].base + c->at;
}

static void cap_walk_copy(const CapWalk *w, const CapCopy *c) {
    char *to = w->blocks[c->block].base + c->at;
    memcpy(to, c->from, c->size);
    if (c->what == CAP_COPY_RAW) return;
    if (c->what == CAP_COPY_REFS) {
        CapVal *v = (CapVal *)to;
        for (size_t k = 0; k < c->size / sizeof(CapVal); k++) v[k].p = cap_walk_to(w, v[k].p);
        return;
    }
    const CapShape *s = cap_shape(w->table, c->shape);
    switch (s->kind) {
    case CAP_SHAPE_INTS: case CAP_SHAPE_LIST: {
        CapList *l = (CapList *)to;
        l->cap = l->len;
        l->items = l->len ? (CapVal *)cap_walk_to(w, l->items) : NULL;
        break;
    }
    case CAP_SHAPE_BOOLS: {
        CapBList *l = (CapBList *)to;
        l->cap = l->len;
        l->items = l->len ? (bool *)cap_walk_to(w, l->items) : NULL;
        break;
    }
    case CAP_SHAPE_MAP: {
        CapMap *m = (CapMap *)to;
        if (m->used == 0) { memset(m, 0, sizeof *m); break; }
        m->cap = m->used;
        m->keys = (CapStr **)cap_walk_to(w, m->keys);
        m->vals = (CapVal *)cap_walk_to(w, m->vals);
        m->hashes = (uint64_t *)cap_walk_to(w, m->hashes);
        m->index = (int64_t *)cap_walk_to(w, m->index);
        break;
    }
    case CAP_SHAPE_RECORD:
        for (int k = 0; k < s->count; k++) {
            const CapShapeField *f = cap_shape_field(w->table, s, k);
            void **field = (void **)(to + f->at);
            if (!cap_shape_field_live(s, f, c->from)) *field = NULL;
            else if (f->shape >= 0) *field = cap_walk_to(w, *field);
        }
        break;
    case CAP_SHAPE_ADDRESS: {
        CapHost *h = (CapHost *)to;
        h->auth = NULL;
        h->env_names = NULL;
        break;
    }
    case CAP_SHAPE_HANDLE: {
        CapHost *h = (CapHost *)to;
        h->env_names = (CapStr *)cap_walk_to(w, h->env_names);
        break;
    }
    default: break;                  /* text and a secret refer to nothing */
    }
}

/* Nothing of a secret is left where it was; its length says so. */
static void cap_secret_end(CapStr *s) {
    cap_gc_wipe(s->data, (size_t)s->len);
    s->len = 0;
}

/* The message has its own copy, so the sender's is given up: a secret is wiped, and a handle no longer
   has the descriptors, which are the copy's. It reads as closed. */
static void cap_walk_give_up(const CapWalk *w, const CapCopy *c) {
    if (c->what != CAP_COPY_OBJECT) return;
    int kind = cap_shape(w->table, c->shape)->kind;
    if (kind == CAP_SHAPE_SECRET) cap_secret_end((CapStr *)(uintptr_t)c->from);
    if (kind != CAP_SHAPE_HANDLE) return;
    CapHost *h = (CapHost *)(uintptr_t)c->from;
    h->fd = h->held_fd = h->tmp_parent = -1;
    h->expect_fd = false;
    h->status = CAP_HE_INVALID_CAPABILITY;
}

/* A parcel is made in three parts, so that the copying, which may take long, can be done while other
   workers go on. First what the message refers to is listed: the record is at `record`, of the given shape,
   and need not be in a heap itself. Nothing is changed or allocated in `from`, the sender's heap. If the
   copy would be larger than `limit`, w->too_large is set. */
static void cap_parcel_plan(CapWalk *w, const CapShapes *table, int shape, const void *record, CapHeap *from, size_t limit) {
    memset(w, 0, sizeof *w);
    w->table = table;
    w->from = from;
    w->limit = limit;
    const CapShape *s = cap_shape(table, shape);
    if (s->kind != CAP_SHAPE_RECORD || cap_shape(table, CAP_SHAPE_OF_TEXT)->kind != CAP_SHAPE_TEXT)
        cap_panic("a message is not a record", "CWE-843", 0);
    cap_walk_add(w, record, s->size, CAP_COPY_OBJECT, shape, 0);
    for (size_t i = 0; i < w->n && !w->too_large; i++) cap_walk_children(w, i);
}

/* Then, with w->bytes promised by the receiver's heap, the copy. */
static void cap_parcel_copy(const CapWalk *w) {
    for (size_t b = 0; b < w->nblocks; b++) {
        if (w->blocks[b].atomic == 2) {
            w->blocks[b].base = (char *)mmap(NULL, w->blocks[b].size, PROT_READ | PROT_WRITE, MAP_PRIVATE | MAP_ANONYMOUS, -1, 0);
            if (w->blocks[b].base == MAP_FAILED) cap_gc_oom();
        } else {
            w->blocks[b].base = (char *)cap_gc_meta(w->blocks[b].size);
        }
        w->blocks[b].alloc_size = w->blocks[b].size;
    }
    for (size_t i = 0; i < w->n; i++) cap_walk_copy(w, &w->copies[i]);
}

/* Last, when nothing can stop the message any more, the sender gives up what moves. */
static void cap_parcel_give_up(const CapWalk *w) {
    for (size_t i = 0; i < w->n; i++) cap_walk_give_up(w, &w->copies[i]);
}

/* The parcel, if the copy was made; and the end of the walk. */
static void cap_parcel_done(CapWalk *w, bool made, CapParcel *out) {
    memset(out, 0, sizeof *out);
    if (made) {
        out->root = w->blocks[w->copies[0].block].base + w->copies[0].at;
        out->bytes = w->bytes;
        out->blocks = w->blocks;
        out->nblocks = w->nblocks;
    } else {
        free(w->blocks);
    }
    free(w->copies);
    free(w->memo);
}

/* All of it at once, for a heap that no other worker closes meanwhile. CAP_FITS; or why there is no parcel,
   with nothing promised, changed or left behind. */
static int cap_parcel_make(const CapShapes *table, int shape, const void *record, CapHeap *from, CapHeap *to, CapParcel *out) {
    CapWalk w;
    cap_parcel_plan(&w, table, shape, record, from, to->max_heap);
    int fits = w.too_large ? CAP_TOO_LARGE : cap_heap_promise(to, w.bytes);
    if (fits == CAP_FITS) {
        cap_parcel_copy(&w);
        cap_parcel_give_up(&w);
    }
    cap_parcel_done(&w, fits == CAP_FITS, out);
    return fits;
}

/* The message joins its receiver's heap. Its record is then an object of that heap like any other,
   kept while something refers to it: the handler it is given to, at first. */
static void *cap_parcel_take(CapParcel *p, CapHeap *to) {
    void *root = p->root;
    cap_heap_adopt(to, p->blocks, p->nblocks, p->bytes);
    free(p->blocks);
    memset(p, 0, sizeof *p);
    return root;
}

/* The message will not be handled: it is cleared and freed, and its room given back. */
static void cap_parcel_drop(CapParcel *p, CapHeap *to) {
    cap_heap_unpromise(to, p->bytes);
    for (size_t b = 0; b < p->nblocks; b++) {
        if (p->blocks[b].atomic == 2) {
            cap_gc_wipe(p->blocks[b].base, p->blocks[b].size);
            if (munmap(p->blocks[b].base, p->blocks[b].size) != 0) cap_panic("unable to release wiped secret mapping", "CWE-244", 0);
            continue;
        }
        cap_gc_clear(p->blocks[b].base, p->blocks[b].size);
        free(p->blocks[b].base);
    }
    free(p->blocks);
    memset(p, 0, sizeof *p);
}

/* ------------------------------------------------------------------ */
/* Actors (step P4)                                                   */
/* ------------------------------------------------------------------ */
/* The rules are those of CONCURRENCY-ACTORS-V1.md, whose sections the comments name.
 *
 * Several workers run handlers, each a thread with a stack of its own (step P6). What an actor's handler
 * does with its own fields and heap needs no lock, because at most one worker runs an actor at a time.
 * Everything else here, the records below and the list of what is ready to run, belongs to whoever holds
 * one lock, cap_world. A handler runs without it, and the functions that generated code calls take it for
 * the short time they need it; copying a message is done without it. A function whose comment says
 * nothing about the lock is called by a worker that holds it.
 *
 * The records below are the runtime's own: they are in no actor's heap, and a program holds only
 * their addresses, as Link, Credit, Reply and Budget values. The compiler lets it use each such value
 * exactly once, and each record is freed when no value can name it any more. */

struct CapActor;
struct CapMessage;

/* A pool of credits for one actor (4). A Credit is the address of the link it came from, so that it
   can go back there. */
typedef struct CapLink {
    struct CapActor *target;
    int64_t free;                    /* credits in the pool */
    int64_t out;                     /* credits taken from it that still exist */
    int released;                    /* no Link names it: a credit that comes back retires */
    struct CapActor *asker;          /* who called notify(), while its notice is asked for or queued */
    int64_t asked_hops;              /* the hops of a notice asked for, or -1 */
    struct CapMessage *told;         /* the notice, once queued */
    struct CapLink *next, *prev;     /* every link there is */
} CapLink;

/* A reply slot (5.3): the duty to answer one request. */
typedef struct CapReply {
    struct CapActor *asker;
    int behaviour;                   /* what the answer runs */
    int used;
    int fresh;                       /* made by reply_to() for a send that has not happened yet */
    size_t room;                     /* promised in the asker's heap for a refusal, which must always fit */
    uint64_t holder;                 /* the actor that was given the Reply last, for the error of 8.4 */
    const char *holder_name;
} CapReply;

/* The right to create actors (6.1, 6.4). */
typedef struct CapBudget {
    struct CapBudget *parent, *child, *next, *prev;   /* what it was taken from, and what was taken from it */
    int64_t actors, slots;
    size_t heap;
} CapBudget;

/* FileRead or FileNames: its size, where the text or the names go, and where Failed(error) keeps the error. */
typedef struct { size_t size; int64_t got; size_t at; int64_t failed; size_t error; } CapFileAnswer;

/* Answer<T>: its size, where Refused(why) keeps its reason, and where Value(value) keeps its value. */
typedef struct {
    size_t size;
    int64_t refused; size_t why;
    int64_t value; size_t at;
    const CapFileAnswer *file;       /* the T of an answer about a file, or NULL */
} CapAnswer;

/* A timer that has been started (7.4). When it fires, the answer goes to the slot. */
typedef struct {
    int64_t due;                     /* in the milliseconds of cap_io_now */
    uint64_t order;                  /* of two due together, the one started first fires first */
    CapReply *to;
} CapTimer;

/* A line of standard input that has been asked for (7.4). */
typedef struct CapLineRead {
    struct CapLineRead *next;
    int64_t max;                     /* its longest, in bytes */
    CapReply *to;
} CapLineRead;

/* A file operation that has been started (7.4). A thread for files works on it and touches nothing else, so
   it holds copies of all it needs, in no actor's heap. */
typedef struct CapFileJob {
    struct CapFileJob *next;         /* in the queue, or among those that are done */
    struct CapFileJob *after, *before;   /* every one there is: the scheduler's, like `to` and `room` */
    CapReply *to;                    /* NULL once the actor has stopped */
    size_t room;                     /* promised in its heap for `data` */
    uint64_t who;                    /* its id: an actor's operations are done one at a time, in order */
    int64_t max;                     /* the most bytes or names wanted */
    size_t most;                     /* the most bytes its heap could ever hold */
    int64_t (*write)(CapHost *, CapStr *, CapStr *);   /* what to do: one of these two, or a read or a list */
    int64_t (*name)(CapHost *, CapStr *);
    int list;
    CapHost dir;
    CapStr *path, *data;
    int64_t result;                  /* 0, an error, or CAP_FILE_TOO_LARGE */
    char *got; size_t len, cap;      /* what was read, as a CapStr; or the names, each as a CapStr */
    size_t *names; size_t nnames, names_cap;   /* where in `got` each begins */
} CapFileJob;
#define CAP_FILE_TOO_LARGE 1
#define CAP_FILE_THREADS 4

/* A handle that the runtime uses for an actor: a root of its heap, kept for the next such handle. */
typedef struct CapInUse {
    CapHost *host;                   /* NULL when it is free */
    struct CapInUse *next;            /* of the same actor */
} CapInUse;

/* A network operation that has been started (7.4). The stream stays the actor's. */
typedef struct CapNetJob {
    struct CapNetJob *next;          /* on the same stream, in the order they were started */
    CapReply *to;
    enum { CAP_NET_JOB_CONNECT, CAP_NET_JOB_SEND, CAP_NET_JOB_RECEIVE } kind;
    int begun, ready;                /* ready: it has not been tried yet, or poll() says it can go on */
    int64_t due;                     /* its deadline, in the milliseconds of cap_host_mono_ms */
    size_t room;                     /* promised in the actor's heap for `data`, or for what arrives */
    CapStr *data; int64_t off;       /* what to send, and how much of it is sent */
    int64_t max;                     /* the most bytes to receive */
    struct pollfd *polled;           /* what poll() was asked about it, or NULL */
} CapNetJob;

/* A stream or channel with operations in progress. */
typedef struct CapNetStream {
    struct CapNetStream *next;
    CapInUse *held;
    CapNetJob *first, *last;
} CapNetStream;
#define CAP_NET_DROPS 64             /* datagrams that are dropped before anything else gets its turn */

typedef struct {
    const char *name;
    void (*run)(void *self, void *record);
    int shape;                       /* the message's record, or CAP_SHAPE_NONE if it has no arguments */
    const CapAnswer *answer;         /* for a behaviour whose one parameter is an Answer */
} CapBehaviour;

/* An actor as declared. Its constructor is behaviours[0]. */
typedef struct {
    const char *name;
    const CapShapes *table;
    const CapBehaviour *behaviours; int nbehaviours;
    int told;                        /* credit_returned, or -1 */
    size_t size; int shape;          /* its fields; the shape lists only what holds a Link, Credit, Reply or Budget */
    int64_t mailbox, replies, io, heap, steps;
    int64_t loc;
} CapActorType;

enum { CAP_MESSAGE_CALL, CAP_MESSAGE_ANSWER, CAP_MESSAGE_NOTICE };

typedef struct CapMessage {
    struct CapMessage *next, *prev;
    int kind, behaviour;
    int64_t hops;
    CapLink *credit;                 /* the credit that paid for it (NULL for a constructor, an answer or a notice) */
    CapReply *slot;                  /* CAP_MESSAGE_ANSWER: the slot it arrives in */
    CapLink *about;                  /* CAP_MESSAGE_NOTICE: the link whose notice it is */
    CapParcel parcel;
} CapMessage;

enum { CAP_ACTOR_IDLE, CAP_ACTOR_READY, CAP_ACTOR_RUNNING, CAP_ACTOR_STOPPED };

typedef struct CapActor {
    const CapActorType *type;
    uint64_t id;                     /* 0 is Main; then in the order they were spawned */
    int status;
    CapHeap *heap;
    size_t limit;                    /* its heap's quota, which never changes */
    int64_t arriving;                /* messages being copied for it: its heap stays until they are done */
    void *self;                      /* its fields, in its heap; the heap's one root */
    CapBudget *budget;               /* what it was spawned with; NULL for Main */
    CapMessage *head, *tail;
    CapReply *slots; int64_t waiting;   /* reply slots; how many are in use */
    int64_t pending;                 /* I/O slots in use: what it has started that has no answer yet */
    CapInUse *held;                  /* the handles that what it has started uses */
    int64_t links;                   /* CapLink records whose target it is */
    int64_t notices;                 /* notices it has asked for that are not queued yet */
    int64_t retired;                 /* credits for it that no longer exist (law 1) */
    int64_t mailbox;                 /* the credits it was made with */
    int64_t hops;                    /* of the message being handled */
    struct CapActor *ready;          /* the next actor in the run queue */
    struct CapActor *check; int checking;   /* the next actor cap_settle looks at */
    struct CapActor *next, *prev;    /* every actor there is */
} CapActor;

#define CAP_HOPS 64                  /* D21 */
#define CAP_BATCH 100
#define CAP_WORKERS_MAX 64
#define CAP_LOCK_TRIES 200
#define CAP_WORKER_STACK_MAX ((size_t)64 << 20)
#define CAP_IO_ROUNDS 16             /* how often the scheduler looks again for more input before actors run */
#define CAP_MAIN_ACTORS 1024
#define CAP_MAIN_SLOTS 65536
#define CAP_TIMER_MIN_MS 1           /* D28: a timer cannot renew hops faster than time passes */
#define CAP_TIMER_MAX_MS INT64_C(31622400000)    /* 366 days */
#define CAP_SEEDED_START_MS 1000000  /* what the clock says when a seeded run starts */

/* ---- records a program holds the addresses of ----

   A link, a credit, a budget and a reply are addresses of the runtime's own records. The program
   cannot use one again once it is used up, but the word may stay in an object of its heap until
   the object goes. So the memory of such a record is never given back to the allocator, which could
   make it part of a heap: a word left over never refers to program data, neither for the collector
   nor for anything else. It is kept for the next record of its size (rounded up to a power of
   two). The lock is held. */

typedef union CapRecord {
    struct { union CapRecord *next; int size_class; } head;
    max_align_t align;
} CapRecord;

static CapRecord *cap_records_free[64];

#ifdef CAP_ASAN
void __asan_poison_memory_region(void const volatile *at, size_t size);
void __asan_unpoison_memory_region(void const volatile *at, size_t size);
#else
#define __asan_poison_memory_region(at, size) ((void)0)
#define __asan_unpoison_memory_region(at, size) ((void)0)
#endif

static void *cap_record_new(size_t count, size_t element_size) {
    size_t need = cap_gc_checked_mul(count, element_size);
    int k = 5;
    while (k < 62 && ((size_t)1 << k) < need) k++;
    size_t size = (size_t)1 << k;
    CapRecord *rec = cap_records_free[k];
    if (rec) {
        cap_records_free[k] = rec->head.next;
        __asan_unpoison_memory_region(rec + 1, size);
        memset(rec + 1, 0, size);
    } else {
        rec = (CapRecord *)cap_gc_meta(cap_gc_checked_add(sizeof(CapRecord), size));
        rec->head.size_class = k;
    }
    rec->head.next = NULL;
    return rec + 1;
}

static void cap_record_free(void *at) {
    if (!at) return;
    CapRecord *rec = (CapRecord *)at - 1;
    int k = rec->head.size_class;
    rec->head.next = cap_records_free[k];
    cap_records_free[k] = rec;
    __asan_poison_memory_region(at, (size_t)1 << k);
}

/* The steps left to the handler that runs. Code that runs before any actor does is not limited. */
static _Thread_local int64_t cap_steps = INT64_MAX;
static _Thread_local CapActor *cap_actor_now = NULL;
static _Thread_local int cap_actor_stopping = 0;

static CapActor *cap_actors = NULL, *cap_actor_main = NULL;
static CapLink *cap_links = NULL;
static size_t cap_nready = 0;            /* actors that are ready to run, in all queues */
static _Thread_local int cap_worker_at = 0;      /* which worker this thread is: the main thread is 0 */
static CapActor *cap_check_first = NULL;
static int cap_settling = 0;
static uint64_t cap_actor_ids = 0;
static CapBudget cap_budget_program;     /* where every budget ends up (6.4) */
static int64_t cap_program_status = 0;
static int cap_sched_seeded = 0, cap_sched_trace = 0, cap_sched_verify = 0;
static uint64_t cap_sched_state = 0;
static CapTimer *cap_timers = NULL;      /* a binary heap: the next to fire is the first */
static size_t cap_ntimers = 0, cap_timers_cap = 0;
static uint64_t cap_timer_order = 0;
static CapNetStream *cap_nets = NULL;    /* every stream with operations in progress */
static size_t cap_nnets = 0;             /* and how many operations they have */
static CapLineRead *cap_line_first = NULL, *cap_line_last = NULL;   /* who waits for a line, in order */
static char *cap_line = NULL;            /* the part of a line that has arrived, for the first of them */
static size_t cap_line_len = 0, cap_line_cap = 0;
static struct {
    CapFileJob *all;                 /* the scheduler's own, like `started` */
    int started;                     /* threads that run */
    int wake[2];                     /* a pipe: a byte arrives when `done` is no longer empty */
    pthread_t thread[CAP_FILE_THREADS];
    /* The rest is read and written only with the lock. */
    pthread_mutex_t lock;
    pthread_cond_t work;
    CapFileJob *first, *last;        /* the queue */
    CapFileJob *done, *done_last;
    uint64_t busy[CAP_FILE_THREADS]; /* whose operation each thread works on: its id and one, or 0 */
    int idle, ending;
} cap_filework = {.wake = {-1, -1}, .lock = PTHREAD_MUTEX_INITIALIZER, .work = PTHREAD_COND_INITIALIZER};
static struct {
    pthread_mutex_t world;           /* see the start of this part */
    pthread_cond_t work;             /* there may be something for a worker that waits */
    pthread_t thread[CAP_WORKERS_MAX];
    /* The actors that each worker made ready, which it runs in that order. One with none of its own takes
       the first of another's. So actors that talk to each other tend to stay on one worker. */
    struct { CapActor *first, *last; } ready[CAP_WORKERS_MAX];
    size_t stack;                    /* of a worker other than the main thread */
    int most, started;               /* workers besides the main thread: allowed, and there */
    int waiting;                     /* workers that wait for `work` */
    int running;                     /* workers that have an actor */
    int polling, asleep;             /* one worker looks after the outside; it waits in poll() */
    int over;                        /* the program is done */
} cap_workers = {.world = PTHREAD_MUTEX_INITIALIZER, .work = PTHREAD_COND_INITIALIZER};
static CapReply cap_reply_none;          /* what reply_to() gives when every slot is in use */

/* Every loop turn, function entry and operation on an actor costs one step (7.1). Running out is
   visible, so no C compiler may remove a charge that could be the last. */
__attribute__((noreturn, cold, noinline)) static void cap_steps_spent(int64_t loc) {
    cap_panic("a handler ran for more steps than its actor allows", "CWE-834", loc);
}
static inline void cap_step(int64_t loc) {
    if (CAP_UNLIKELY(--cap_steps < 0)) cap_steps_spent(loc);
}

static CapActor *cap_acting(void) {
    if (!cap_actor_now) cap_panic("an operation on an actor outside every handler", "CWE-691", 0);
    return cap_actor_now;
}

/* A handler's messages, spawns and notices carry one hop fewer than its own message did (7.2). */
static int64_t cap_hops_after(const CapActor *a) { return a->hops > 0 ? a->hops - 1 : 0; }

/* CAPSTAN_SCHED_TRACE names actors and behaviours and never a value: only the program text and the
   order things happen in. */
#define CAP_TRACE(...) do { if (CAP_UNLIKELY(cap_sched_trace)) fprintf(stderr, __VA_ARGS__); } while (0)

/* ---- workers ---- */

/* It is held for less time than it takes to sleep and be woken, so a worker first asks for it a few times. */
static void cap_lock(void) {
    for (int i = 0; i < CAP_LOCK_TRIES; i++) {
        if (pthread_mutex_trylock(&cap_workers.world) == 0) return;
        for (int k = 0; k < 32; k++) __asm__ __volatile__("" ::: "memory");
    }
    if (pthread_mutex_lock(&cap_workers.world) != 0) cap_panic("cannot lock the scheduler", "CWE-667", 0);
}
static void cap_unlock(void) {
    if (pthread_mutex_unlock(&cap_workers.world) != 0) cap_panic("cannot unlock the scheduler", "CWE-667", 0);
}

/* The worker that waits for the outside looks again at what it waits for. */
static void cap_poll_again(void) {
    if (!cap_workers.asleep) return;
    cap_workers.asleep = 0;
    /* The pipe never holds more than a few bytes: one is written only while its reader waits for it. */
    while (write(cap_filework.wake[1], "", 1) < 0 && errno == EINTR) {}
}

static void *cap_worker_thread(void *arg);

/* An actor is ready and this worker has another one: some other worker should run it. */
static void cap_worker_wake(void) {
    if (cap_workers.waiting) {
        (void)pthread_cond_signal(&cap_workers.work);
    } else if (cap_workers.asleep) {
        cap_poll_again();
    } else if (cap_workers.started < cap_workers.most) {
        /* If no thread can be had, the workers there are do everything. */
        if (cap_worker_create(&cap_workers.thread[cap_workers.started], cap_workers.stack, cap_worker_thread, &cap_workers.ready[cap_workers.started + 1]) == 0) cap_workers.started++;
        else cap_workers.most = cap_workers.started;
    }
}

/* What the outside is asked for has changed. */
static void cap_outside_changed(void) {
    if (cap_workers.asleep) cap_poll_again();
    else if (cap_workers.waiting && !cap_workers.polling) (void)pthread_cond_signal(&cap_workers.work);
}

/* ---- mailboxes ---- */

static void cap_ready_add(CapActor *a) {
    a->status = CAP_ACTOR_READY;
    a->ready = NULL;
    CapActor *last = cap_workers.ready[cap_worker_at].last;
    if (last) last->ready = a; else cap_workers.ready[cap_worker_at].first = a;
    cap_workers.ready[cap_worker_at].last = a;
    cap_nready++;
    /* A worker outside every handler looks at the queue itself before long. */
    if (cap_actor_now) cap_worker_wake();
}

static CapMessage *cap_message(int kind, int behaviour, int64_t hops) {
    CapMessage *m = (CapMessage *)cap_gc_meta(sizeof(CapMessage));
    m->kind = kind;
    m->behaviour = behaviour;
    m->hops = hops;
    return m;
}

static void cap_mailbox_put(CapActor *a, CapMessage *m) {
    if (a->status == CAP_ACTOR_STOPPED) cap_panic("a message was queued for a stopped actor", "CWE-416", 0);
    m->next = NULL;
    m->prev = a->tail;
    if (a->tail) a->tail->next = m; else a->head = m;
    a->tail = m;
    if (a->status == CAP_ACTOR_IDLE) cap_ready_add(a);
}

static void cap_mailbox_remove(CapActor *a, CapMessage *m) {
    if (m->prev) m->prev->next = m->next; else a->head = m->next;
    if (m->next) m->next->prev = m->prev; else a->tail = m->prev;
    m->next = m->prev = NULL;
}

/* ---- the end of an actor ---- */

static void cap_actor_stop(CapActor *a, int holds);

/* The heap of an actor that has stopped, once no message is being copied for it. */
static void cap_actor_heap_end(CapActor *a) {
    if (a->heap == &cap_gc) cap_heap_collect_at_rest(a->heap, 1);   /* Main's also holds the constants */
    else cap_heap_close(a->heap);
    a->heap = NULL;
}

/* Something that kept `a` alive is gone: cap_settle looks whether it was the last. */
static void cap_check(CapActor *a) {
    if (a->checking) return;
    a->checking = 1;
    a->check = cap_check_first;
    cap_check_first = a;
}

static void cap_budget_give_back(CapBudget *b);

/* Stops actors that nothing can reach (6.3), and gives back the records and budgets of stopped ones
   that nothing names (6.4). Each may leave others in the same position, so this works through a
   list and never calls itself. */
static void cap_settle(void) {
    if (cap_settling) return;
    cap_settling = 1;
    while (cap_check_first) {
        CapActor *a = cap_check_first;
        cap_check_first = a->check;
        a->checking = 0;
        if (a == cap_actor_main || a->links || a->waiting) continue;
        /* A notice still to come is a message to come. */
        if (a->status == CAP_ACTOR_IDLE && !a->head && !a->notices) {
            cap_actor_stop(a, 1);    /* and back on the list */
            continue;
        }
        if (a->status != CAP_ACTOR_STOPPED) continue;
        CAP_TRACE("sched: %s#%llu is gone\n", a->type->name, (unsigned long long)a->id);
        a->budget->actors++;         /* itself */
        cap_budget_give_back(a->budget);
        if (a->next) a->next->prev = a->prev;
        if (a->prev) a->prev->next = a->next; else cap_actors = a->next;
        cap_record_free(a->slots);
        /* Main's heap stays, and with it the roots it was given. */
        while (a->held && a != cap_actor_main) {
            CapInUse *next = a->held->next;
            free(a->held);
            a->held = next;
        }
        free(a);
    }
    cap_settling = 0;
}

/* ---- budgets (6.1, 6.4) ---- */

static void cap_budget_attach(CapBudget *b, CapBudget *parent) {
    b->parent = parent;
    b->prev = NULL;
    b->next = parent->child;
    if (b->next) b->next->prev = b;
    parent->child = b;
}

static void cap_budget_detach(CapBudget *b) {
    if (b->prev) b->prev->next = b->next; else b->parent->child = b->next;
    if (b->next) b->next->prev = b->prev;
}

/* b is used up: what was taken from it will go to the budget before it. */
static void cap_budget_used(CapBudget *b) {
    while (b->child) {
        CapBudget *c = b->child;
        cap_budget_detach(c);
        cap_budget_attach(c, b->parent);
    }
}

static CapBudget *cap_budget_part(CapBudget *b, int64_t actors, size_t heap, int64_t slots) {
    CapBudget *part = (CapBudget *)cap_record_new(1, sizeof(CapBudget));
    b->actors -= actors; part->actors = actors;
    b->heap -= heap; part->heap = heap;
    b->slots -= slots; part->slots = slots;
    cap_budget_attach(part, b);
    return part;
}

static void *cap_budget_take(void *budget, int64_t actors, int64_t heap, int64_t slots) {
    CapBudget *b = (CapBudget *)budget;
    if (actors < 1 || heap < 0 || slots < 0) return NULL;
    CapBudget *part = NULL;
    cap_lock();
    if (actors <= b->actors && (uint64_t)heap <= b->heap && slots <= b->slots)
        part = cap_budget_part(b, actors, (size_t)heap, slots);
    cap_unlock();
    return part;
}

static void cap_budget_give_back(CapBudget *b) {
    CapBudget *p = b->parent;
    cap_budget_used(b);
    cap_budget_detach(b);
    p->actors += b->actors;
    p->slots += b->slots;
    p->heap = cap_gc_checked_add(p->heap, b->heap);
    cap_record_free(b);
}

/* ---- links and credits (4) ---- */

static CapLink *cap_link_new(CapActor *target, int64_t credits) {
    CapLink *l = (CapLink *)cap_record_new(1, sizeof(CapLink));
    l->target = target;
    l->free = credits;
    l->asked_hops = -1;
    l->next = cap_links;
    if (l->next) l->next->prev = l;
    cap_links = l;
    target->links++;
    return l;
}

static void cap_link_done(CapLink *l) {
    if (!l->released || l->out) return;
    if (l->next) l->next->prev = l->prev;
    if (l->prev) l->prev->next = l->next; else cap_links = l->next;
    l->target->links--;
    cap_check(l->target);
    cap_record_free(l);
}

static void *cap_link_credit(void *link) {
    CapLink *l = (CapLink *)link;
    cap_lock();
    bool some = l->free > 0;
    if (some) { l->free--; l->out++; }
    cap_unlock();
    return some ? l : NULL;
}

static void *cap_link_split(void *link, int64_t credits) {
    CapLink *l = (CapLink *)link;
    CapLink *part = NULL;
    cap_lock();
    if (credits >= 1 && credits <= l->free) {
        l->free -= credits;
        part = cap_link_new(l->target, credits);
    }
    cap_unlock();
    return part;
}

/* The notice l's holder asked for is not wanted any more. */
static void cap_notice_cancel(CapLink *l) {
    if (!l->asker) return;
    if (l->told) {
        cap_mailbox_remove(l->asker, l->told);
        free(l->told);
        l->told = NULL;
    } else {
        l->asker->notices--;
    }
    cap_check(l->asker);
    l->asker = NULL;
    l->asked_hops = -1;
}

static void cap_notice_queue(CapLink *l) {
    CapMessage *m = cap_message(CAP_MESSAGE_NOTICE, l->asker->type->told, l->asked_hops);
    m->about = l;
    l->told = m;
    l->asked_hops = -1;
    l->asker->notices--;
    cap_mailbox_put(l->asker, m);
}

/* notify(): one message when the next credit comes back, or now if the pool has one already. Asking
   again replaces the request, so a link never has two. 0, or 1 if the handler has no hops left. */
static int64_t cap_link_notify(void *link) {
    CapLink *l = (CapLink *)link;
    CapActor *me = cap_acting();
    if (me->hops < 1) return 1;
    if (me->type->told < 0) cap_panic("an actor without credit_returned asked for a notice", "CWE-691", 0);
    cap_lock();
    cap_notice_cancel(l);
    l->asker = me;
    l->asked_hops = me->hops - 1;
    me->notices++;
    if (l->free > 0) cap_notice_queue(l);
    cap_unlock();
    return 0;
}

/* A credit goes back to the link it came from, or retires (4.3). */
static void cap_credit_return(CapLink *l) {
    if (l->out < 1) cap_panic("a credit came back twice", "CWE-415", 0);
    l->out--;
    if (l->released) {
        l->target->retired++;
        cap_link_done(l);
        return;
    }
    l->free++;
    if (l->asked_hops >= 0) cap_notice_queue(l);
}

static void cap_link_release(CapLink *l) {
    if (l->released) cap_panic("a link was released twice", "CWE-415", 0);
    cap_notice_cancel(l);
    l->target->retired += l->free;
    l->free = 0;
    l->released = 1;
    cap_link_done(l);
}

/* ---- replies (5.3) ---- */

static size_t cap_refusal_bytes(const CapAnswer *a) {
    return 16 + ((a->size + 15) & ~(size_t)15) + 16;
}

/* reply_to(behaviour): one of the actor's slots, with room for a refusal; or cap_reply_none, with
   which the send is refused. */
static void *cap_reply_to(int behaviour) {
    CapActor *me = cap_acting();
    const CapAnswer *answer = me->type->behaviours[behaviour].answer;
    if (!answer) cap_panic("a reply was asked for at a behaviour that takes none", "CWE-843", 0);
    size_t room = cap_refusal_bytes(answer);
    cap_lock();
    if (me->waiting >= me->type->replies || cap_heap_promise(me->heap, room) != CAP_FITS) {
        cap_unlock();
        return &cap_reply_none;
    }
    if (!me->slots) me->slots = (CapReply *)cap_record_new((size_t)me->type->replies, sizeof(CapReply));
    CapReply *r = me->slots;
    while (r->used) r++;
    r->asker = me;
    r->behaviour = behaviour;
    r->used = r->fresh = 1;
    r->room = room;
    me->waiting++;
    cap_unlock();
    return r;
}

static void cap_slot_free(CapReply *r) {
    CapActor *a = r->asker;
    if (!r->used) cap_panic("a reply slot was given back twice", "CWE-415", 0);
    if (r->room) cap_heap_unpromise(a->heap, r->room);
    memset(r, 0, sizeof *r);
    a->waiting--;
    cap_check(a);
}

static void cap_answer_queue(CapReply *r, int64_t hops, const CapParcel *p) {
    CapMessage *m = cap_message(CAP_MESSAGE_ANSWER, r->behaviour, hops);
    m->slot = r;
    m->parcel = *p;
    cap_mailbox_put(r->asker, m);
}

/* Why a request was not answered, in the order AnswerRefusal lists them (compiler/checker.cap). */
enum { CAP_DECLINED, CAP_ANSWER_STOPPED, CAP_ANSWER_HEAP_FULL };

/* Queues an answer that is built here, in the room promised for it when the request was made, so it needs
   nothing that could be missing: Refused(why), or Value(n) of an Answer<int>. */
static void cap_answer_small(CapReply *r, int refused, int64_t n, int64_t hops) {
    CapActor *to = r->asker;
    if (!to || !r->used || r->fresh) cap_panic("a request was answered twice", "CWE-415", 0);
    if (to->status == CAP_ACTOR_STOPPED) { cap_slot_free(r); return; }
    const CapAnswer *a = to->type->behaviours[r->behaviour].answer;
    CapParcel p;
    memset(&p, 0, sizeof p);
    p.bytes = r->room;
    p.nblocks = 1;
    p.blocks = (CapLarge *)cap_gc_meta_array(1, sizeof(CapLarge));
    char *base = (char *)cap_gc_meta(p.bytes);
    p.blocks[0].base = base;
    p.blocks[0].size = p.blocks[0].alloc_size = p.bytes;
    p.root = base;
    char *answer = base + 16, *reason = base + p.bytes - 16;
    *(void **)base = answer;
    if (refused) {
        *(int64_t *)answer = a->refused;
        *(void **)(answer + a->why) = reason;
        *(int64_t *)reason = n;
    } else {
        *(int64_t *)answer = a->value;
        *(int64_t *)(answer + a->at) = n;
    }
    r->room = 0;                     /* the promise is the message's now */
    cap_answer_queue(r, hops, &p);
}

static void cap_reply_refuse(CapReply *r, int64_t why, int64_t hops) { cap_answer_small(r, 1, why, hops); }

/* ---- timers (7.4) ---- */

/* The time that timers go by: the machine's, or in a seeded run the time that moves only when one fires. */
static int64_t cap_io_now(void) { return cap_seeded_ms >= 0 ? cap_seeded_ms : cap_host_mono_ms(); }

static int cap_timer_before(const CapTimer *a, const CapTimer *b) {
    return a->due < b->due || (a->due == b->due && a->order < b->order);
}

/* Puts t in the place `at`, or where its due time belongs above or below that. */
static void cap_timer_place(size_t at, CapTimer t) {
    while (at > 0 && cap_timer_before(&t, &cap_timers[(at - 1) / 2])) {
        cap_timers[at] = cap_timers[(at - 1) / 2];
        at = (at - 1) / 2;
    }
    for (;;) {
        size_t child = 2 * at + 1;
        if (child >= cap_ntimers) break;
        if (child + 1 < cap_ntimers && cap_timer_before(&cap_timers[child + 1], &cap_timers[child])) child++;
        if (!cap_timer_before(&cap_timers[child], &t)) break;
        cap_timers[at] = cap_timers[child];
        at = child;
    }
    cap_timers[at] = t;
}

static CapReply *cap_timer_remove(size_t at) {
    CapReply *to = cap_timers[at].to;
    CapTimer last = cap_timers[--cap_ntimers];
    if (at < cap_ntimers) cap_timer_place(at, last);
    to->asker->pending--;
    return to;
}

/* What came of asking, in the order StartOutcome lists them (compiler/checker.cap). */
enum { CAP_STARTED, CAP_START_NO_REPLY_SLOT, CAP_START_NO_IO_SLOT, CAP_START_OUT_OF_RANGE, CAP_START_CLOCK_FAILED,
       CAP_START_NO_ROOM };

/* The slots for something the acting actor asks of the outside, if its argument is in range and `now`,
   a clock's reading, is one. CAP_STARTED; or why not, with the reply slot free again. */
static int64_t cap_start(CapReply *r, int in_range, int64_t now, const char *what) {
    CapActor *me = cap_acting();
    cap_step(0);
    if (r == &cap_reply_none) return CAP_START_NO_REPLY_SLOT;
    if (r->asker != me || !r->fresh) cap_panic("a request to the outside was given a Reply that is not its own", "CWE-415", 0);
    int64_t why = CAP_STARTED;
    if (me->pending >= me->type->io) why = CAP_START_NO_IO_SLOT;
    else if (!in_range) why = CAP_START_OUT_OF_RANGE;
    else if (now < 0) why = CAP_START_CLOCK_FAILED;
    if (why != CAP_STARTED) { cap_slot_free(r); return why; }
    r->fresh = 0;
    r->holder_name = what;
    me->pending++;
    cap_outside_changed();           /* it sees what was added once this worker gives up the lock */
    return CAP_STARTED;
}

/* start_timer(clock, ms, reply_to(b)): in ms milliseconds, or a little later, b gets the clock's reading. */
static int64_t cap_start_timer(CapHost *clock, int64_t ms, void *reply) {
    int64_t now = cap_clock_now_ms(clock);
    cap_lock();
    int64_t why = cap_start((CapReply *)reply, ms >= CAP_TIMER_MIN_MS && ms <= CAP_TIMER_MAX_MS, now, "a timer");
    if (why != CAP_STARTED) { cap_unlock(); return why; }
    if (cap_ntimers == cap_timers_cap) {
        size_t nc = cap_timers_cap ? cap_gc_checked_mul(cap_timers_cap, 2) : 16;
        CapTimer *nt = (CapTimer *)cap_gc_meta_array(nc, sizeof(CapTimer));
        if (cap_ntimers) memcpy(nt, cap_timers, cap_ntimers * sizeof(CapTimer));
        free(cap_timers);
        cap_timers = nt;
        cap_timers_cap = nc;
    }
    CapTimer t = {now + ms, cap_timer_order++, (CapReply *)reply};
    cap_timer_place(cap_ntimers++, t);
    cap_unlock();
    return CAP_STARTED;
}

/* The first timer fires: outside input, so its message has a full budget of hops (7.2). */
static void cap_timer_fire(int64_t now) {
    CapReply *r = cap_timer_remove(0);
    CAP_TRACE("sched: a timer of %s#%llu fires\n", r->asker->type->name, (unsigned long long)r->asker->id);
    cap_answer_small(r, 0, now, CAP_HOPS);
}

/* ---- standard input (7.4) ---- */

/* start_read_line(max, reply_to(b)): b gets the next line that nobody has asked for before. */
static int64_t cap_start_read_line(int64_t max, void *reply) {
    cap_lock();
    int64_t why = cap_start((CapReply *)reply, max >= 0 && max <= CAP_READ_LINE_MAX, 0, "standard input");
    if (why != CAP_STARTED) { cap_unlock(); return why; }
    CapLineRead *l = (CapLineRead *)cap_gc_meta(sizeof(CapLineRead));
    l->max = max;
    l->to = (CapReply *)reply;
    if (cap_line_last) cap_line_last->next = l; else cap_line_first = l;
    cap_line_last = l;
    cap_unlock();
    return CAP_STARTED;
}

/* Adds a block of what the runtime made to the message that was queued last, which refers to it. Its room
   is promised. */
static void cap_answer_add(CapActor *a, void *base, size_t size, int atomic) {
    CapParcel *p = &a->tail->parcel;
    CapLarge *blocks = (CapLarge *)cap_gc_meta_array(p->nblocks + 1, sizeof(CapLarge));
    memcpy(blocks, p->blocks, p->nblocks * sizeof(CapLarge));
    CapLarge *b = &blocks[p->nblocks];
    b->base = (char *)base;
    b->size = b->alloc_size = size;
    b->atomic = atomic;
    free(p->blocks);
    p->blocks = blocks;
    p->nblocks++;
    p->bytes += size;
}

/* Queues Value(text) of an Answer<Tainted?>: outside input. The actor may have no room for it. */
static void cap_answer_text(CapReply *r, const char *text, size_t len) {
    CapHeap *to = r->asker->heap;
    size_t size = (cap_rt_checked_string_bytes((int64_t)len, 1, 1, 0) + 15) & ~(size_t)15;
    if (cap_heap_promise(to, size) != CAP_FITS) {
        cap_answer_small(r, 1, CAP_ANSWER_HEAP_FULL, CAP_HOPS);
        return;
    }
    CapStr *s = (CapStr *)cap_gc_meta(size);
    s->len = (int64_t)len;
    if (len) memcpy(s->data, text, len);
    CapActor *a = r->asker;
    cap_answer_small(r, 0, (int64_t)(uintptr_t)s, CAP_HOPS);
    cap_answer_add(a, s, size, 1);
}

/* Takes what has arrived, up to a line's end. True when that line, or the end of input, was given to
   the first actor that waits. */
static bool cap_line_take(void) {
    CapLineRead *l = cap_line_first;
    const char *from = cap_in.data + cap_in.at;
    size_t n = cap_in.len - cap_in.at;
    const char *end = n ? (const char *)memchr(from, '\n', n) : NULL;
    if (end) n = (size_t)(end - from);
    if (cap_line_len + n > (size_t)l->max) cap_panic("a line of standard input is longer than start_read_line() allows", "CWE-789", 0);
    if (cap_line_len + n > cap_line_cap) {
        size_t nc = cap_line_cap ? cap_line_cap : 256;
        while (nc < cap_line_len + n) nc = cap_gc_checked_mul(nc, 2);
        char *nl = (char *)cap_gc_meta(nc);
        if (cap_line_len) memcpy(nl, cap_line, cap_line_len);
        free(cap_line);
        cap_line = nl;
        cap_line_cap = nc;
    }
    if (n) memcpy(cap_line + cap_line_len, from, n);
    cap_line_len += n;
    cap_in.at += n + (end != NULL);
    if (!end && !cap_in.ended) return false;
    cap_line_first = l->next;
    if (!cap_line_first) cap_line_last = NULL;
    CapReply *to = l->to;
    free(l);
    to->asker->pending--;
    CAP_TRACE("sched: standard input answers %s#%llu\n", to->asker->type->name, (unsigned long long)to->asker->id);
    if (end || cap_line_len) cap_answer_text(to, cap_line, cap_line_len);
    else cap_answer_small(to, 0, 0, CAP_HOPS);           /* none */
    cap_line_len = 0;
    return true;
}

/* Gives the first actor its line, waiting until there is one. */
static void cap_line_wait(void) {
    while (!cap_line_take()) (void)cap_in_fill();
}

/* An actor that stops waits for nothing. Part of a line may have arrived: the next to ask gets all of it. */
static void cap_lines_cancel(CapActor *a) {
    CapLineRead *last = NULL;
    for (CapLineRead **at = &cap_line_first; *at;) {
        CapLineRead *l = *at;
        if (l->to->asker != a) { last = l; at = &l->next; continue; }
        *at = l->next;
        a->pending--;
        cap_slot_free(l->to);
        free(l);
    }
    cap_line_last = last;
}

/* ---- files (7.4) ---- */
/* File work has no form that never waits, so up to CAP_FILE_THREADS threads do it and nothing else. They
   call the operations that sequential programs use, on copies, and never stop the program: whatever goes
   wrong is the operation's result. In a seeded run there are no such threads, and the seed says when
   each operation is done. */

static CapStr *cap_file_text(CapStr *s) {
    size_t size = cap_rt_checked_string_bytes(s->len, 1, 1, 0);
    CapStr *copy = (CapStr *)cap_gc_meta(size);
    copy->len = s->len;
    if (s->len) memcpy(copy->data, s->data, (size_t)s->len);
    return copy;
}

static void cap_file_free(CapFileJob *f) {
    free(f->path);
    free(f->data);
    free(f->got);
    free(f->names);
    free(f);
}

/* Room in f->got for `more` bytes after f->len. */
static int64_t cap_file_grow(CapFileJob *f, size_t more) {
    if (more > f->most || f->len > f->most - more) return CAP_FILE_TOO_LARGE;
    size_t need = f->len + more;
    if (need <= f->cap) return 0;
    size_t nc = f->cap > need / 2 ? 2 * f->cap : need;
    char *ng = (char *)realloc(f->got, nc);
    if (!ng) return CAP_HE_RESOURCE_EXHAUSTED;
    f->got = ng;
    f->cap = nc;
    return 0;
}

/* f->got is a CapStr and its text: f->len counts both. */
static int64_t cap_file_pour(void *to, const char *bytes, int64_t n, int64_t expected) {
    CapFileJob *f = (CapFileJob *)to;
    if (!n) f->len = sizeof(CapStr);
    int64_t err = cap_file_grow(f, (size_t)(n ? n : expected) + 16);     /* the zero byte, and to 16 */
    if (err || !n) return err;
    memcpy(f->got + f->len, bytes, (size_t)n);
    f->len += (size_t)n;
    return 0;
}

static int64_t cap_file_name(void *to, const char *name, size_t n) {
    CapFileJob *f = (CapFileJob *)to;
    size_t size = (sizeof(CapStr) + n + 16) & ~(size_t)15;
    int64_t err = cap_file_grow(f, size);
    if (err) return err;
    if (f->nnames == f->names_cap) {
        size_t nc = f->names_cap ? 2 * f->names_cap : 64;
        size_t *nn = (size_t *)realloc(f->names, nc * sizeof(size_t));   /* at most 2^20 names */
        if (!nn) return CAP_HE_RESOURCE_EXHAUSTED;
        f->names = nn;
        f->names_cap = nc;
    }
    CapStr *s = (CapStr *)(f->got + f->len);
    memset(s, 0, size);
    s->len = (int64_t)n;
    memcpy(s->data, name, n);
    f->names[f->nnames++] = f->len;
    f->len += size;
    return 0;
}

/* Does the operation, on whichever thread this is. */
static void cap_file_do(CapFileJob *f) {
    if (f->write) f->result = f->write(&f->dir, f->path, f->data);
    else if (f->name) f->result = f->name(&f->dir, f->path);
    else if (f->list) f->result = cap_dir_each(&f->dir, f->path, f->max, cap_file_name, f);
    else f->result = cap_dir_pour(&f->dir, f->path, f->max, cap_file_pour, f);
    if (f->dir.fd >= 0) close(f->dir.fd);
    f->dir.fd = -1;
}

/* The k-th operation that may be next, taken out of the queue: the first of its actor's, if none of its
   actor's is being done. With no `out`, how many there are. */
static size_t cap_files_next(size_t k, CapFileJob **out) {
    size_t n = 0;
    for (CapFileJob *f = cap_filework.first, *before = NULL; f; before = f, f = f->next) {
        bool waits = false;
        for (int t = 0; t < CAP_FILE_THREADS; t++) waits = waits || cap_filework.busy[t] == f->who + 1;
        for (CapFileJob *e = cap_filework.first; e != f && !waits; e = e->next) waits = e->who == f->who;
        if (waits || n++ < k || !out) continue;
        if (before) before->next = f->next; else cap_filework.first = f->next;
        if (cap_filework.last == f) cap_filework.last = before;
        f->next = NULL;
        *out = f;
        return n;
    }
    return n;
}

static void cap_file_done(CapFileJob *f) {
    bool first = cap_filework.done == NULL;
    if (first) cap_filework.done = f; else cap_filework.done_last->next = f;
    cap_filework.done_last = f;
    /* The pipe never holds more than a few bytes: this one is written only after the last was taken. */
    if (first) while (write(cap_filework.wake[1], "", 1) < 0 && errno == EINTR) {}
}

/* A thread for files: takes operations until there is none left and the program ends. */
static void *cap_file_thread(void *arg) {
    uint64_t *busy = (uint64_t *)arg;
    cap_worker_start();
    cap_heap = NULL;                 /* it has no heap, so it cannot touch an actor's */
    pthread_mutex_lock(&cap_filework.lock);
    for (;;) {
        CapFileJob *f = NULL;
        cap_files_next(0, &f);
        if (f) {
            *busy = f->who + 1;
            pthread_mutex_unlock(&cap_filework.lock);
            cap_file_do(f);
            pthread_mutex_lock(&cap_filework.lock);
            *busy = 0;
            cap_file_done(f);
            continue;
        }
        if (cap_filework.ending) break;
        cap_filework.idle++;
        pthread_cond_wait(&cap_filework.work, &cap_filework.lock);
        cap_filework.idle--;
    }
    pthread_mutex_unlock(&cap_filework.lock);
    cap_worker_end();
    return NULL;
}

static void cap_files_lock(void) {
    if (pthread_mutex_lock(&cap_filework.lock) != 0) cap_panic("cannot lock the queue for files", "CWE-667", 0);
}
static void cap_files_unlock(void) {
    if (pthread_mutex_unlock(&cap_filework.lock) != 0) cap_panic("cannot unlock the queue for files", "CWE-667", 0);
}

/* The pipe that a thread for files wakes the scheduler with. */
static bool cap_files_pipe(void) {
    if (cap_filework.wake[0] >= 0) return true;
    int p[2];
    if (pipe(p) != 0) return false;
    for (int i = 0; i < 2; i++) {
        if (fcntl(p[i], F_SETFD, FD_CLOEXEC) != 0 || fcntl(p[i], F_SETFL, O_NONBLOCK) != 0) {
            close(p[0]);
            close(p[1]);
            return false;
        }
    }
    cap_filework.wake[0] = p[0];
    cap_filework.wake[1] = p[1];
    return true;
}

/* Hands f to the threads for files, with one more of them if all are busy. */
static void cap_file_queue(CapFileJob *f) {
    f->after = cap_filework.all;
    if (f->after) f->after->before = f;
    cap_filework.all = f;
    cap_files_lock();
    if (cap_filework.last) cap_filework.last->next = f; else cap_filework.first = f;
    cap_filework.last = f;
    bool more = cap_filework.idle == 0 && cap_filework.started < CAP_FILE_THREADS;
    pthread_cond_signal(&cap_filework.work);
    cap_files_unlock();
    if (cap_sched_seeded) return;
    if (more && cap_files_pipe() &&
        cap_worker_create(&cap_filework.thread[cap_filework.started], (size_t)1 << 20, cap_file_thread, &cap_filework.busy[cap_filework.started]) == 0)
        cap_filework.started++;
    if (cap_filework.started) return;
    /* No thread can be had: the scheduler does it. */
    CapFileJob *own = NULL;
    cap_files_next(0, &own);
    cap_file_do(own);
    cap_file_done(own);
}

/* What the start_dir_ functions have in common. The operation has its own descriptor for the directory, so
   closing the Directory afterwards does not change where it works. */
static int64_t cap_file_begin(CapHost *d, CapStr *path, CapStr *data, CapFileJob what, int in_range, void *reply) {
    int64_t closed = cap_dir_live(d);
    int64_t why = cap_start((CapReply *)reply, in_range, 0, "a file operation");
    if (why != CAP_STARTED) return why;
    CapActor *me = cap_acting();
    size_t room = data ? cap_rt_checked_string_bytes(data->len, 1, 1, 0) : 0;
    if (room && cap_heap_promise(me->heap, room) != CAP_FITS) {
        me->pending--;               /* its heap is collected after this handler */
        cap_slot_free((CapReply *)reply);
        return CAP_START_NO_ROOM;
    }
    CapFileJob *f = (CapFileJob *)cap_gc_meta(sizeof(CapFileJob));
    *f = what;
    f->to = (CapReply *)reply;
    f->room = room;
    f->who = me->id;
    f->most = me->heap->max_heap ? me->heap->max_heap : CAP_MAX_LEN;
    f->path = cap_file_text(path);
    f->data = data ? cap_file_text(data) : NULL;
    f->dir = *d;
    f->dir.auth = NULL;
    f->dir.fd = closed ? -1 : fcntl(d->fd, F_DUPFD_CLOEXEC, 3);
    cap_file_queue(f);
    return CAP_STARTED;
}
static int64_t cap_file_start(CapHost *d, CapStr *path, CapStr *data, CapFileJob what, int in_range, void *reply) {
    cap_lock();
    int64_t why = cap_file_begin(d, path, data, what, in_range, reply);
    cap_unlock();
    return why;
}

static int64_t cap_file_write(CapHost *d, CapStr *path, CapStr *data, int64_t (*write)(CapHost *, CapStr *, CapStr *), void *reply) {
    return cap_file_start(d, path, data, (CapFileJob){.write = write}, 1, reply);
}
static int64_t cap_file_change(CapHost *d, CapStr *path, int64_t (*name)(CapHost *, CapStr *), void *reply) {
    return cap_file_start(d, path, NULL, (CapFileJob){.name = name}, 1, reply);
}

static int64_t cap_start_dir_read(CapHost *d, CapStr *path, int64_t max, void *reply) {
    return cap_file_start(d, path, NULL, (CapFileJob){.max = max}, max >= 0 && max <= CAP_READ_FILE_MAX_BYTES, reply);
}
static int64_t cap_start_dir_list(CapHost *d, CapStr *path, int64_t max, void *reply) {
    return cap_file_start(d, path, NULL, (CapFileJob){.max = max, .list = 1}, max >= 1 && max <= CAP_FS_MAX_LIST, reply);
}
static int64_t cap_start_dir_make(CapHost *d, CapStr *path, void *reply) { return cap_file_change(d, path, cap_dir_make, reply); }
static int64_t cap_start_dir_remove(CapHost *d, CapStr *path, void *reply) { return cap_file_change(d, path, cap_dir_remove, reply); }
static int64_t cap_start_dir_remove_dir(CapHost *d, CapStr *path, void *reply) { return cap_file_change(d, path, cap_dir_remove_dir, reply); }
#define CAP_START_DIR_WRITE(op) \
    static int64_t cap_start_dir_##op(CapHost *d, CapStr *path, CapStr *data, void *reply) { return cap_file_write(d, path, data, cap_dir_##op, reply); }
CAP_START_DIR_WRITE(write)
CAP_START_DIR_WRITE(create)
CAP_START_DIR_WRITE(write_html)
CAP_START_DIR_WRITE(write_csv)
CAP_START_DIR_WRITE(write_log)
CAP_START_DIR_WRITE(write_json)
CAP_START_DIR_WRITE(write_c)
CAP_START_DIR_WRITE(write_png)
CAP_START_DIR_WRITE(write_bin)
CAP_START_DIR_WRITE(write_asm)
CAP_START_DIR_WRITE(write_cap)
CAP_START_DIR_WRITE(write_exec)


/* Queues Value(FileRead or FileNames): outside input. The actor may have no room for it. */
static void cap_file_answer(CapReply *r, CapFileJob *f) {
    CapActor *a = r->asker;
    const CapFileAnswer *s = a->type->behaviours[r->behaviour].answer->file;
    if (!s) cap_panic("an answer about a file has nowhere to go", "CWE-843", 0);
    bool ok = f->result == 0;
    size_t size = (s->size + 15) & ~(size_t)15, list = (sizeof(CapList) + 15) & ~(size_t)15;
    size_t text = ok ? (f->list ? f->len : (f->len + 16) & ~(size_t)15) : 0;
    size_t own = size + (ok && f->list ? list + ((f->nnames * sizeof(CapVal) + 15) & ~(size_t)15) : 0);
    if (f->result == CAP_FILE_TOO_LARGE || cap_heap_promise(a->heap, own + text) != CAP_FITS) {
        cap_answer_small(r, 1, CAP_ANSWER_HEAP_FULL, CAP_HOPS);
        return;
    }
    char *v = (char *)cap_gc_meta(own), *got = f->got;
    *(int64_t *)v = ok ? s->got : s->failed;
    if (!ok) {
        *(int64_t *)(v + s->error) = f->result;
    } else if (f->list) {
        CapList *l = (CapList *)(v + size);
        *(void **)(v + s->at) = l;
        l->len = l->cap = (int64_t)f->nnames;
        if (f->nnames) l->items = (CapVal *)(v + size + list);
        for (size_t i = 0; i < f->nnames; i++) l->items[i] = cap_vp(got + f->names[i]);
        if (f->nnames > 1) qsort(l->items, f->nnames, sizeof(CapVal), cap_dir_name_cmp);
    } else {
        ((CapStr *)got)->len = (int64_t)(f->len - sizeof(CapStr));
        memset(got + f->len, 0, text - f->len);
        *(void **)(v + s->at) = got;
    }
    cap_answer_small(r, 0, (int64_t)(uintptr_t)v, CAP_HOPS);
    cap_answer_add(a, v, own, 0);
    if (text) {
        cap_answer_add(a, got, text, 1);
        f->got = NULL;
    }
}

/* The operation is done: its actor, if it has not stopped, gets the answer. */
static void cap_file_finish(CapFileJob *f) {
    if (f->before) f->before->after = f->after; else cap_filework.all = f->after;
    if (f->after) f->after->before = f->before;
    CapReply *r = f->to;
    if (r) {
        CapActor *a = r->asker;
        a->pending--;
        if (f->room) cap_heap_unpromise(a->heap, f->room);
        CAP_TRACE("sched: a file operation answers %s#%llu\n", a->type->name, (unsigned long long)a->id);
        if (f->write || f->name) cap_answer_small(r, 0, f->result, CAP_HOPS);
        else cap_file_answer(r, f);
    }
    cap_file_free(f);
}

/* Answers what the threads have done. */
static bool cap_files_take(void) {
    /* The pipe first: what is done after this writes to it again. */
    char bytes[16];
    while (cap_filework.wake[0] >= 0 && read(cap_filework.wake[0], bytes, sizeof bytes) > 0) {}
    if (!cap_filework.all) return false;
    cap_files_lock();
    CapFileJob *f = cap_filework.done;
    cap_filework.done = cap_filework.done_last = NULL;
    cap_files_unlock();
    bool some = f != NULL;
    while (f) {
        CapFileJob *next = f->next;
        cap_file_finish(f);
        f = next;
    }
    return some;
}

/* In a seeded run the scheduler does the k-th of the operations that may be next. */
static void cap_file_seeded(uint64_t k) {
    CapFileJob *f = NULL;
    cap_files_next((size_t)k, &f);
    if (!f) cap_panic("a file operation was lost", "CWE-682", 0);
    cap_file_do(f);
    cap_file_finish(f);
}

/* An actor that stops waits for nothing. What it started is still done, before the program ends. */
static void cap_files_cancel(CapActor *a) {
    for (CapFileJob *f = cap_filework.all; f && a->pending; f = f->after) {
        if (!f->to || f->to->asker != a) continue;
        if (f->room) cap_heap_unpromise(a->heap, f->room);
        f->room = 0;
        a->pending--;
        cap_slot_free(f->to);
        f->to = NULL;
    }
}

/* At the end no operation is left, so the threads end too. */
static void cap_files_end(void) {
    if (cap_filework.all) cap_panic("the program ends with a file operation left", "CWE-404", 0);
    cap_files_lock();
    cap_filework.ending = 1;
    pthread_cond_broadcast(&cap_filework.work);
    cap_files_unlock();
    for (int i = 0; i < cap_filework.started; i++) {
        if (pthread_join(cap_filework.thread[i], NULL) != 0) cap_panic("a thread for files did not end", "CWE-404", 0);
    }
    cap_filework.started = 0;
}

/* ---- the network (7.4) ---- */
/* The scheduler does all of it, with sockets that never wait. On one stream the operations that send are done
   in order and so are those that receive, each kind without waiting for the other; both wait for one that
   connects.

   A stream belongs to its actor, whose handler may close it or ask for its status. So while the actor runs,
   its operations rest. */
static bool cap_net_rests(const CapNetStream *n) { return n->first->to->asker->status == CAP_ACTOR_RUNNING; }

static CapInUse *cap_hold(CapActor *a, CapHost *h) {
    CapInUse *k = a->held;
    while (k && k->host) k = k->next;
    if (!k) {
        k = (CapInUse *)cap_gc_meta(sizeof(CapInUse));
        k->next = a->held;
        a->held = k;
        cap_heap_root(a->heap, (void **)&k->host);
    }
    k->host = h;
    return k;
}

/* What the start_tcp_ and start_udp_ functions have in common. */
static int64_t cap_net_begin(CapHost *s, int kind, CapHost *d, CapNetJob what, CapStr *data, size_t room, int in_range, void *reply) {
    cap_host_kind(s, kind);
    int64_t clock = cap_deadline_now(d), now = cap_host_mono_ms();
    int64_t why = cap_start((CapReply *)reply, in_range && d->status != CAP_HE_INVALID_ARGUMENT, clock < 0 ? clock : now, "a network operation");
    if (why != CAP_STARTED) return why;
    CapActor *me = cap_acting();
    if (room && cap_heap_promise(me->heap, room) != CAP_FITS) {
        me->pending--;               /* its heap is collected after this handler */
        cap_slot_free((CapReply *)reply);
        return CAP_START_NO_ROOM;
    }
    CapNetStream *n = cap_nets;
    while (n && n->held->host != s) n = n->next;
    if (!n) {
        n = (CapNetStream *)cap_gc_meta(sizeof(CapNetStream));
        n->held = cap_hold(me, s);
        n->next = cap_nets;
        cap_nets = n;
    }
    CapNetJob *j = (CapNetJob *)cap_gc_meta(sizeof(CapNetJob));
    *j = what;
    j->to = (CapReply *)reply;
    j->ready = 1;
    j->due = now + (d->last_ms - clock);
    j->room = room;
    j->data = data ? cap_file_text(data) : NULL;
    if (n->last) n->last->next = j; else n->first = j;
    n->last = j;
    cap_nnets++;
    return CAP_STARTED;
}
static int64_t cap_net_start(CapHost *s, int kind, CapHost *d, CapNetJob what, CapStr *data, size_t room, int in_range, void *reply) {
    cap_lock();
    int64_t why = cap_net_begin(s, kind, d, what, data, room, in_range, reply);
    cap_unlock();
    return why;
}

static int64_t cap_net_start_send(CapHost *s, int kind, CapStr *data, int64_t most, CapHost *d, void *reply) {
    int fits = data->len > 0 && data->len <= most;
    size_t room = fits ? cap_rt_checked_string_bytes(data->len, 1, 1, 0) : 0;
    return cap_net_start(s, kind, d, (CapNetJob){.kind = CAP_NET_JOB_SEND}, data, room, fits, reply);
}

/* What arrives, as NetBytes and its text. */
static size_t cap_net_room(int64_t len) {
    return ((sizeof(CapHost) + 15) & ~(size_t)15) + ((cap_rt_checked_string_bytes(len, 1, 1, 0) + 15) & ~(size_t)15);
}

static int64_t cap_net_start_receive(CapHost *s, int kind, int64_t max, int64_t most, CapHost *d, void *reply) {
    int fits = max > 0 && max <= most;
    return cap_net_start(s, kind, d, (CapNetJob){.kind = CAP_NET_JOB_RECEIVE, .max = max}, NULL, fits ? cap_net_room(max) : 0, fits, reply);
}

static int64_t cap_start_tcp_connect(CapHost *s, CapHost *d, void *reply) {
    return cap_net_start(s, CAP_HK_TCP, d, (CapNetJob){.kind = CAP_NET_JOB_CONNECT}, NULL, 0, 1, reply);
}
static int64_t cap_start_tcp_send(CapHost *s, CapStr *data, CapHost *d, void *reply) {
    return cap_net_start_send(s, CAP_HK_TCP, data, CAP_NET_MAX_IO, d, reply);
}
static int64_t cap_start_tcp_receive(CapHost *s, int64_t max, CapHost *d, void *reply) {
    return cap_net_start_receive(s, CAP_HK_TCP, max, CAP_NET_MAX_IO, d, reply);
}
static int64_t cap_start_udp_send(CapHost *s, CapStr *data, CapHost *d, void *reply) {
    return cap_net_start_send(s, CAP_HK_UDP, data, CAP_NET_MAX_DATAGRAM, d, reply);
}
static int64_t cap_start_udp_receive(CapHost *s, int64_t max, CapHost *d, void *reply) {
    return cap_net_start_receive(s, CAP_HK_UDP, max, CAP_NET_MAX_DATAGRAM, d, reply);
}

/* Queues Value(NetBytes): len bytes, none before the deadline (0), or a closed stream (-1). */
static void cap_net_answer(CapReply *r, const char *bytes, int64_t len) {
    CapActor *a = r->asker;
    size_t all = len < 0 ? (sizeof(CapHost) + 15) & ~(size_t)15 : cap_net_room(len), own = (sizeof(CapHost) + 15) & ~(size_t)15;
    if (cap_heap_promise(a->heap, all) != CAP_FITS) cap_panic("the room promised for what arrives is gone", "CWE-682", 0);
    CapHost *h = (CapHost *)cap_gc_meta(own);
    cap_host_init(h, CAP_HK_NET_BYTES);
    CapStr *text = NULL;
    if (len >= 0) {
        text = (CapStr *)cap_gc_meta(all - own);
        text->len = len;
        if (len) memcpy(text->data, bytes, (size_t)len);
        h->env_names = text;
    }
    cap_answer_small(r, 0, (int64_t)(uintptr_t)h, CAP_HOPS);
    cap_answer_add(a, h, own, 0);
    if (text) cap_answer_add(a, text, all - own, 1);
}

/* Goes on with j as far as it can without waiting. True when it is done: then *n is its result, or how many
   bytes arrived in *got, as cap_net_answer takes it. */
static bool cap_net_step(CapHost *s, CapNetJob *j, int64_t now, int64_t *n, char **got) {
    static char *arrived = NULL;     /* one buffer for all, as large as the largest needed so far */
    static size_t size = 0;
    int64_t st = cap_net_check(s, s->kind);
    bool late = now >= j->due;
    if (j->kind == CAP_NET_JOB_RECEIVE) {
        *n = -1;
        if (st) return true;
        if (size < (size_t)j->max) {
            free(arrived);
            size = (size_t)j->max;
            arrived = (char *)cap_gc_meta(size);
        }
        *got = arrived;
        for (int drops = 0; j->ready; drops++) {
            *n = s->kind == CAP_HK_TCP ? cap_tcp_receive_step(s, arrived, j->max) : cap_udp_receive_step(s, arrived, j->max);
            if (*n == -1 || *n > 0) return true;
            j->ready = *n == CAP_NET_DROPPED;
            if (drops == CAP_NET_DROPS) break;
        }
        *n = 0;
        return late;
    }
    *n = st;
    if (st) return true;
    if (j->kind == CAP_NET_JOB_CONNECT) {
        if (late && !(j->begun && j->ready)) cap_host_poison(s, CAP_HE_TIMED_OUT);
        else if (!j->ready) return false;
        else if (!j->begun) *n = cap_net_connect_begin(s);
        else *n = cap_net_connect_end(s);
        j->begun = 1;
    } else {
        if (!j->begun && j->data->len > s->auth->size - s->auth->used) { *n = CAP_HE_LIMIT_EXCEEDED; return true; }
        if (!j->begun && s->kind == CAP_HK_TCP) s->auth->used += j->data->len;
        j->begun = 1;
        *n = CAP_NET_WOULD_WAIT;
        if (j->ready) *n = s->kind == CAP_HK_TCP ? cap_tcp_send_step(s, j->data, &j->off) : cap_udp_send_step(s, j->data);
        if (*n == CAP_NET_WOULD_WAIT && late) {
            *n = CAP_HE_TIMED_OUT;
            /* Part of what a TCP stream was to send may be gone; a datagram is sent whole or not at all. */
            if (s->kind == CAP_HK_TCP) cap_host_poison(s, *n);
            return true;
        }
    }
    j->ready = 0;
    if (s->status) *n = s->status;
    return *n != CAP_NET_WOULD_WAIT;
}

/* Takes j, which follows `before`, off its stream, with its I/O slot and its room. */
static CapReply *cap_net_remove(CapNetStream *n, CapNetJob *before, CapNetJob *j) {
    if (before) before->next = j->next; else n->first = j->next;
    if (n->last == j) n->last = before;
    CapReply *to = j->to;
    to->asker->pending--;
    if (j->room) cap_heap_unpromise(to->asker->heap, j->room);
    free(j->data);
    free(j);
    cap_nnets--;
    return to;
}

/* Every operation that can go on does. True if one was answered; *left is the time until the next deadline,
   if that is less. */
static bool cap_net_due(int64_t *left) {
    if (!cap_nets) return false;
    bool some = false;
    int64_t now = cap_host_mono_ms();
    if (now < 0) cap_panic("the clock failed while a network operation was running", "CWE-754", 0);
    for (CapNetStream **at = &cap_nets; *at;) {
        CapNetStream *n = *at;
        if (cap_net_rests(n)) { at = &n->next; continue; }
        CapHost *s = n->held->host;
        bool sends = false, receives = false;       /* one of these is in progress already */
        for (CapNetJob *j = n->first, *before = NULL; j && !(sends && receives);) {
            CapNetJob *next = j->next;
            bool *busy = j->kind == CAP_NET_JOB_RECEIVE ? &receives : &sends;
            int64_t result = 0;
            char *got = NULL;
            if (*busy || (j->kind == CAP_NET_JOB_CONNECT && before)) {
                /* One that connects waits for all before it, and all after it wait for it. */
                if (j->kind == CAP_NET_JOB_CONNECT) break;
            } else if (cap_net_step(s, j, now, &result, &got)) {
                bool receive = j->kind == CAP_NET_JOB_RECEIVE;
                CapReply *to = cap_net_remove(n, before, j);
                CAP_TRACE("sched: a network operation answers %s#%llu\n", to->asker->type->name, (unsigned long long)to->asker->id);
                if (receive) cap_net_answer(to, got, result);
                else cap_answer_small(to, 0, result, CAP_HOPS);
                some = true;
                j = next;
                continue;
            } else {
                *busy = true;
                if (j->due - now < *left) *left = j->due - now;
                if (j->ready) *left = 0;
                if (j->kind == CAP_NET_JOB_CONNECT) break;
            }
            before = j;
            j = next;
        }
        if (n->first) { at = &n->next; continue; }
        n->held->host = NULL;
        *at = n->next;
        free(n);
    }
    return some;
}

/* What poll() is to wait for: for each stream, the first operation of each kind. */
static size_t cap_net_polls(struct pollfd *to) {
    size_t k = 0;
    for (CapNetStream *n = cap_nets; n; n = n->next) {
        if (cap_net_rests(n)) {
            for (CapNetJob *j = n->first; j; j = j->next) j->polled = NULL;
            continue;
        }
        int asked = 0;
        for (CapNetJob *j = n->first; j; j = j->next) {
            short events = j->kind == CAP_NET_JOB_RECEIVE ? POLLIN : POLLOUT;
            j->polled = NULL;
            if ((asked & events) || (j->kind == CAP_NET_JOB_CONNECT && asked)) {
                if (j->kind == CAP_NET_JOB_CONNECT) break;
                continue;
            }
            asked |= events;
            j->polled = &to[k];
            to[k++] = (struct pollfd){n->held->host->fd, events, 0};
            if (j->kind == CAP_NET_JOB_CONNECT) break;
        }
    }
    return k;
}

static void cap_net_polled(void) {
    for (CapNetStream *n = cap_nets; n; n = n->next) {
        for (CapNetJob *j = n->first; j; j = j->next) {
            if (j->polled && j->polled->revents) j->ready = 1;
            j->polled = NULL;
        }
    }
}

/* An actor that stops waits for nothing. What has not been sent yet is not sent: its streams are closed. */
static void cap_net_cancel(CapActor *a) {
    for (CapNetStream **at = &cap_nets; *at;) {
        CapNetStream *n = *at;
        if (n->first->to->asker != a) { at = &n->next; continue; }
        while (n->first) cap_slot_free(cap_net_remove(n, NULL, n->first));
        n->held->host = NULL;
        *at = n->next;
        free(n);
    }
}

/* ---- waiting for the outside ---- */

/* Answers what is due and what has arrived. With `wait`, and nothing yet, waits until there is something.
   In a seeded run this is for the network alone: the seed chooses when the rest is answered. One worker does
   this at a time, and it gives up the lock while it waits. */
static void cap_io_due(int wait) {
    static struct pollfd *from = NULL;
    static size_t room = 0;
    const bool rest = !cap_sched_seeded;
    bool some = false;
    for (int rounds = 0;; rounds++) {
        some = (rest && cap_files_take()) || some;
        if (!(rest && (cap_ntimers || cap_line_first || cap_filework.all)) && !cap_nets) return;
        while (rest && cap_line_first && (cap_in.at < cap_in.len || cap_in.ended)) some = cap_line_take() || some;
        int64_t now = rest && cap_ntimers ? cap_io_now() : 0;
        if (now < 0) cap_panic("the clock failed while a timer was running", "CWE-754", 0);
        while (rest && cap_ntimers && cap_timers[0].due <= now) { cap_timer_fire(now); some = true; }
        int64_t left = 60000;
        some = cap_net_due(&left) || some;
        if (!wait || some) left = 0;
        if (rest && cap_ntimers && cap_timers[0].due - now < left) left = cap_timers[0].due - now;
        if (!left && !(rest && cap_line_first) && !cap_nets) return;
        /* Something else must have its turn, however much arrives. */
        if ((!wait || some) && rounds == CAP_IO_ROUNDS) return;
        if (room < cap_nnets + 2) {
            free(from);
            room = 2 * cap_nnets + 2;
            from = (struct pollfd *)cap_gc_meta_array(room, sizeof(struct pollfd));
        }
        /* poll() passes over a descriptor of -1. */
        from[0] = (struct pollfd){rest && cap_line_first ? STDIN_FILENO : -1, POLLIN, 0};
        from[1] = (struct pollfd){rest ? cap_filework.wake[0] : -1, POLLIN, 0};
        nfds_t n = (nfds_t)(2 + cap_net_polls(from + 2));
        cap_workers.asleep = left && cap_workers.most;
        cap_unlock();
        if (left) cap_out_drain();   /* what was printed is seen before the wait */
        int r = poll(from, n, (int)left), failed = errno;
        cap_lock();
        cap_workers.asleep = 0;
        if (r < 0 && failed != EINTR) cap_panic("cannot wait for a timer, input, a file or the network", "CWE-754", 0);
        if (r > 0) {
            if (from[0].revents) (void)cap_in_fill();
            cap_net_polled();
        }
        if (r <= 0 && (!wait || some)) return;
        if (wait && cap_nready) return;     /* another worker's handler made it ready */
    }
}

/* In a seeded run time is what the seed makes it: the next timer fires now. */
static void cap_timer_seeded(void) {
    if (cap_timers[0].due > cap_seeded_ms) cap_seeded_ms = cap_timers[0].due;
    cap_timer_fire(cap_seeded_ms);
}

static void cap_timers_cancel(CapActor *a) {
    for (size_t i = 0; a->pending && i < cap_ntimers;) {
        if (cap_timers[i].to->asker != a) { i++; continue; }
        cap_slot_free(cap_timer_remove(i));
        i = 0;                       /* the heap has moved */
    }
}

/* ---- what a record holds that moves ---- */

typedef struct { const void *p; int shape; } CapHeld;

/* Calls `each` on every Link, Credit, Reply, Budget, Secret and host handle in the record. The payload of an enum can
   nest without limit, so this keeps a list (CWE-674). */
static void cap_each_move(const CapShapes *t, int shape, const void *record,
                          void (*each)(int kind, void *value, void *arg), void *arg) {
    if (shape < 0 || !cap_shape(t, shape)->moves) return;
    size_t n = 1, cap = 8;
    CapHeld *held = (CapHeld *)cap_gc_meta_array(cap, sizeof(CapHeld));
    held[0].p = record;
    held[0].shape = shape;
    while (n) {
        CapHeld h = held[--n];
        const CapShape *s = cap_shape(t, h.shape);
        for (int k = 0; k < s->count; k++) {
            const CapShapeField *f = cap_shape_field(t, s, k);
            if (!cap_shape_field_live(s, f, h.p)) continue;
            void *v = *(void *const *)((const char *)h.p + f->at);
            if (!v || f->shape == CAP_SHAPE_NONE) continue;
            if (f->shape < 0) { each(f->shape, v, arg); continue; }
            const CapShape *in = cap_shape(t, f->shape);
            if (in->kind == CAP_SHAPE_SECRET) { each(CAP_MOVE_SECRET, v, arg); continue; }
            if (in->kind == CAP_SHAPE_HANDLE) { each(CAP_MOVE_HANDLE, v, arg); continue; }
            if (!in->moves) continue;
            if (n == cap) {
                size_t nc = cap_gc_checked_mul(cap, 2);
                CapHeld *nh = (CapHeld *)cap_gc_meta_array(nc, sizeof(CapHeld));
                memcpy(nh, held, n * sizeof(CapHeld));
                free(held);
                held = nh;
                cap = nc;
            }
            held[n].p = v;
            held[n++].shape = f->shape;
        }
    }
    free(held);
}

/* A value went to another actor: a notice asked for on a link is cancelled (4.5), and a Reply has a
   new holder. */
static void cap_moved_one(int kind, void *v, void *arg) {
    CapActor *to = (CapActor *)arg;
    if (kind == CAP_MOVE_LINK) cap_notice_cancel((CapLink *)v);
    if (kind == CAP_MOVE_REPLY) {
        CapReply *r = (CapReply *)v;
        r->fresh = 0;
        r->holder = to->id;
        r->holder_name = to->type->name;
    }
}

typedef struct { int64_t why, hops; } CapUseUp;

/* Ends a Secret or a host handle, which its holder may keep to the end. */
static void cap_close_one(int kind, void *v, void *arg) {
    (void)arg;
    if (kind == CAP_MOVE_SECRET) cap_secret_end((CapStr *)v);
    if (kind == CAP_MOVE_HANDLE) cap_host_close((CapHost *)v);
}

/* Uses a value up as its holder would have had to (6.2). */
static void cap_use_up_one(int kind, void *v, void *arg) {
    const CapUseUp *u = (const CapUseUp *)arg;
    if (kind == CAP_MOVE_LINK) cap_link_release((CapLink *)v);
    else if (kind == CAP_MOVE_CREDIT) cap_credit_return((CapLink *)v);
    else if (kind == CAP_MOVE_REPLY) cap_reply_refuse((CapReply *)v, u->why, u->hops);
    else if (kind == CAP_MOVE_BUDGET) cap_budget_give_back((CapBudget *)v);
    else cap_close_one(kind, v, NULL);
}

static void cap_use_up(const CapShapes *t, int shape, const void *record, int64_t why, int64_t hops) {
    CapUseUp u = {why, hops};
    cap_each_move(t, shape, record, cap_use_up_one, &u);
}

/* ---- what a handler does ---- */

/* Why a send was refused: one more than its place in SendRefusal (compiler/checker.cap). They are
   tested in this order, so the same state always gives the same answer (5.1). */
enum { CAP_SENT, CAP_NO_REPLY_SLOT, CAP_RECEIVER_STOPPED, CAP_HOPS_SPENT, CAP_MESSAGE_TOO_LARGE, CAP_RECEIVER_FULL };

/* Copies a message for `to`, which has promised it room, without the lock. `to` may stop meanwhile: then its
   heap waits for the copy, which is dropped here, and the result is 0. */
static bool cap_parcel_deliver(CapWalk *w, CapActor *to, CapParcel *p) {
    to->arriving++;
    cap_unlock();
    cap_parcel_copy(w);
    cap_lock();
    to->arriving--;
    bool there = to->status != CAP_ACTOR_STOPPED;
    if (there) cap_parcel_give_up(w);
    cap_parcel_done(w, true, p);
    if (there) return true;
    cap_parcel_drop(p, to->heap);
    if (!to->arriving) cap_actor_heap_end(to);
    return false;
}

/* Sends the record to a behaviour of the credit's actor. CAP_SENT, and the credit is used up; or the
   reason it was refused, with nothing changed but that replies made for this send are given back
   and their fields in the record cleared. */
static int64_t cap_send(void *credit, int behaviour, void *record) {
    CapLink *l = (CapLink *)credit;
    CapActor *me = cap_acting(), *to = l->target;    /* the credit keeps its record */
    const CapShapes *t = to->type->table;
    int shape = to->type->behaviours[behaviour].shape;
    int moves = shape >= 0 && cap_shape(t, shape)->moves;
    int64_t why = CAP_SENT;
    for (int k = 0; moves && k < cap_shape(t, shape)->count; k++) {
        const CapShapeField *f = cap_shape_field(t, cap_shape(t, shape), k);
        if (f->shape == CAP_MOVE_REPLY && *(void **)((char *)record + f->at) == &cap_reply_none) why = CAP_NO_REPLY_SLOT;
    }
    CapWalk w;
    CapParcel p;
    memset(&w, 0, sizeof w);
    memset(&p, 0, sizeof p);
    bool planned = why == CAP_SENT && me->hops > 0 && shape >= 0;
    if (planned) cap_parcel_plan(&w, t, shape, record, me->heap, to->limit);
    cap_lock();
    if (why == CAP_SENT && to->status == CAP_ACTOR_STOPPED) why = CAP_RECEIVER_STOPPED;
    if (why == CAP_SENT && me->hops < 1) why = CAP_HOPS_SPENT;
    if (why == CAP_SENT && planned) {
        int fits = w.too_large ? CAP_TOO_LARGE : cap_heap_promise(to->heap, w.bytes);
        if (fits != CAP_FITS) why = fits == CAP_TOO_LARGE ? CAP_MESSAGE_TOO_LARGE : CAP_RECEIVER_FULL;
        else if (!cap_parcel_deliver(&w, to, &p)) why = CAP_RECEIVER_STOPPED;
        else planned = false;
        if (why == CAP_RECEIVER_STOPPED) planned = false;
    }
    if (planned) cap_parcel_done(&w, false, &p);
    const char *name = to->type->behaviours[behaviour].name;
    if (why != CAP_SENT) {
        for (int k = 0; moves && k < cap_shape(t, shape)->count; k++) {
            const CapShapeField *f = cap_shape_field(t, cap_shape(t, shape), k);
            CapReply **r = (CapReply **)((char *)record + f->at);
            if (f->shape != CAP_MOVE_REPLY || !*r) continue;
            if (*r != &cap_reply_none && !(*r)->fresh) continue;
            if (*r != &cap_reply_none) cap_slot_free(*r);
            *r = NULL;
        }
        CAP_TRACE("sched:   %s.%s is refused (%lld)\n", to->type->name, name, (long long)why);
        cap_settle();
        cap_unlock();
        return why;
    }
    if (moves) cap_each_move(t, shape, record, cap_moved_one, to);
    CapMessage *m = cap_message(CAP_MESSAGE_CALL, behaviour, me->hops - 1);
    m->credit = l;
    m->parcel = p;
    cap_mailbox_put(to, m);
    CAP_TRACE("sched:   sends %s#%llu.%s\n", to->type->name, (unsigned long long)to->id, name);
    cap_settle();
    cap_unlock();
    return CAP_SENT;
}

static CapActor *cap_actor_make(const CapActorType *type, CapHeap *heap) {
    CapActor *a = (CapActor *)cap_gc_meta(sizeof(CapActor));
    a->type = type;
    a->heap = heap;
    a->limit = heap->max_heap;
    a->id = cap_actor_ids++;
    a->next = cap_actors;
    if (a->next) a->next->prev = a;
    cap_actors = a;
    return a;
}

static size_t cap_state_bytes(const CapActorType *type) {
    return cap_gc_checked_add(type->size, 15) & ~(size_t)15;
}

/* The actor's fields, all zero, as one object of its heap. Their room is promised already. */
static void cap_actor_fields(CapActor *a) {
    CapLarge block;
    memset(&block, 0, sizeof block);
    block.size = block.alloc_size = cap_state_bytes(a->type);
    block.base = (char *)cap_gc_meta(block.size);
    a->self = block.base;
    cap_heap_adopt(a->heap, &block, 1, block.size);
    cap_heap_root(a->heap, &a->self);
}

/* Why a spawn was refused: one more than its place in SpawnRefusal (6.1). */
enum { CAP_SPAWN_HOPS_SPENT = 1, CAP_SPAWN_BUDGET_TOO_SMALL, CAP_SPAWN_TOO_LARGE };

/* A new actor with everything in the budget, which is used up, and the one link to it. NULL, with *why
   set and nothing changed, if it is refused. */
static CapLink *cap_spawn_now(const CapActorType *type, void *budget, const void *record, int64_t *why) {
    CapActor *me = cap_acting();
    CapBudget *b = (CapBudget *)budget;
    size_t state = cap_state_bytes(type);
    *why = 0;
    if (me->hops < 1) *why = CAP_SPAWN_HOPS_SPENT;
    else if (b->actors < 1 || b->slots < 1 || b->heap < CAP_PAGE_SIZE || b->heap < state) *why = CAP_SPAWN_BUDGET_TOO_SMALL;
    if (*why) { CAP_TRACE("sched:   spawn %s is refused (%lld)\n", type->name, (long long)*why); return NULL; }
    CapHeap *heap = cap_heap_open(b->heap);
    if (!heap || cap_heap_promise(heap, state) != CAP_FITS)
        cap_panic("a budget holds more memory than the program has", "CWE-682", 0);
    CapParcel p;
    memset(&p, 0, sizeof p);
    int shape = type->behaviours[0].shape;
    if (shape >= 0 && cap_parcel_make(type->table, shape, record, me->heap, heap, &p) != CAP_FITS) {
        cap_heap_unpromise(heap, state);
        cap_heap_close(heap);
        *why = CAP_SPAWN_TOO_LARGE;
        CAP_TRACE("sched:   spawn %s is refused (%lld)\n", type->name, (long long)*why);
        return NULL;
    }
    CapActor *a = cap_actor_make(type, heap);
    cap_actor_fields(a);
    b->actors--;                     /* the actor itself: given back with its record */
    cap_budget_used(b);
    a->budget = b;
    a->mailbox = b->slots;
    cap_each_move(type->table, shape, record, cap_moved_one, a);
    CapMessage *m = cap_message(CAP_MESSAGE_CALL, 0, me->hops - 1);
    m->parcel = p;
    cap_mailbox_put(a, m);
    CapLink *l = cap_link_new(a, a->mailbox);
    cap_settle();
    CAP_TRACE("sched:   spawns %s#%llu\n", type->name, (unsigned long long)a->id);
    return l;
}
static void *cap_spawn(const CapActorType *type, void *budget, const void *record, int64_t *why) {
    cap_lock();
    CapLink *l = cap_spawn_now(type, budget, record, why);
    cap_unlock();
    return l;
}

/* reply.answer(value): the record holds the Answer, Value(value). */
static void cap_answer(void *reply, const void *record) {
    CapReply *r = (CapReply *)reply;
    CapActor *me = cap_acting(), *to = r->asker;     /* the slot keeps its record */
    if (!to || !r->used || r->fresh) cap_panic("a request was answered twice", "CWE-415", 0);
    const CapShapes *t = to->type->table;
    int shape = to->type->behaviours[r->behaviour].shape;
    const char *name = to->type->behaviours[r->behaviour].name;
    CapWalk w;
    CapParcel p;
    cap_parcel_plan(&w, t, shape, record, me->heap, to->limit);
    cap_lock();
    bool there = to->status != CAP_ACTOR_STOPPED, fits = false;
    if (there) {
        /* The answer may use the room kept for a refusal, which takes it back if the answer does not fit. */
        size_t room = r->room;
        cap_heap_unpromise(to->heap, room);
        r->room = 0;
        fits = !w.too_large && cap_heap_promise(to->heap, w.bytes) == CAP_FITS;
        if (fits) {
            there = cap_parcel_deliver(&w, to, &p);
        } else {
            if (cap_heap_promise(to->heap, room) != CAP_FITS) cap_panic("no room for a refusal that was promised it", "CWE-682", 0);
            r->room = room;
        }
    }
    if (!fits) cap_parcel_done(&w, false, &p);
    if (!there) {
        cap_use_up(t, shape, record, CAP_ANSWER_STOPPED, cap_hops_after(me));
        cap_slot_free(r);
    } else if (fits) {
        cap_each_move(t, shape, record, cap_moved_one, to);
        cap_answer_queue(r, cap_hops_after(me), &p);
    } else {
        cap_use_up(t, shape, record, CAP_ANSWER_HEAP_FULL, cap_hops_after(me));
        cap_reply_refuse(r, CAP_ANSWER_HEAP_FULL, cap_hops_after(me));
    }
    if (there) CAP_TRACE("sched:   answers %s#%llu.%s\n", to->type->name, (unsigned long long)to->id, name);
    cap_settle();
    cap_unlock();
}

static void cap_refuse(void *reply) {
    cap_lock();
    cap_reply_refuse((CapReply *)reply, CAP_DECLINED, cap_hops_after(cap_acting()));
    cap_settle();
    cap_unlock();
}

static void cap_give_back(void *credit) {
    cap_lock();
    cap_credit_return((CapLink *)credit);
    cap_settle();
    cap_unlock();
}
static void cap_release(void *link) {
    cap_lock();
    cap_link_release((CapLink *)link);
    cap_settle();
    cap_unlock();
}
static void cap_return_budget(void *budget) {
    cap_lock();
    cap_budget_give_back((CapBudget *)budget);
    cap_unlock();
}

/* kept.release(): what a refused send or spawn handed back is used up. */
static void cap_kept_release(const CapShapes *t, int shape, const void *kept) {
    cap_lock();
    cap_use_up(t, shape, kept, CAP_DECLINED, cap_hops_after(cap_acting()));
    cap_settle();
    cap_unlock();
}

static void cap_set_exit_status(int64_t status, int64_t loc) {
    if (CAP_UNLIKELY(!CAP_STATUS_OK(status))) cap_panic("exit status outside 0..255", "CWE-681", loc);
    cap_program_status = status;
}

/* ---- the scheduler ---- */

/* 6.2. `holds`: the actor did not call stop(), so its fields still hold what they held. One that did
   has used up its linear values, and what is left of those must not be used again; its secrets and
   handles are ended here either way. */
static void cap_actor_stop(CapActor *a, int holds) {
    CAP_TRACE("sched: %s#%llu %s\n", a->type->name, (unsigned long long)a->id, holds ? "is out of reach and stops" : "stops");
    CapMessage *m = a->head;
    a->head = a->tail = NULL;
    a->status = CAP_ACTOR_STOPPED;
    cap_timers_cancel(a);
    cap_lines_cancel(a);
    cap_files_cancel(a);
    cap_net_cancel(a);
    if (a->pending) cap_panic("a stopped actor still waits for the outside", "CWE-416", 0);
    while (m) {
        CapMessage *next = m->next;
        if (m->about) { m->about->told = NULL; m->about->asker = NULL; }
        if (m->slot) cap_slot_free(m->slot);
        if (m->credit) cap_credit_return(m->credit);
        if (m->parcel.nblocks) {
            cap_use_up(a->type->table, a->type->behaviours[m->behaviour].shape, m->parcel.root,
                       CAP_ANSWER_STOPPED, m->hops > 0 ? m->hops - 1 : 0);
            cap_parcel_drop(&m->parcel, a->heap);
        }
        free(m);
        m = next;
    }
    if (holds) cap_use_up(a->type->table, a->type->shape, a->self, CAP_ANSWER_STOPPED, 0);
    else cap_each_move(a->type->table, a->type->shape, a->self, cap_close_one, NULL);
    if (a->notices) cap_panic("a stopped actor still waits for a credit", "CWE-416", 0);
    for (int64_t i = 0; a->waiting && i < a->type->replies; i++) {
        if (a->slots[i].room) cap_heap_unpromise(a->heap, a->slots[i].room);
        a->slots[i].room = 0;
    }
    a->self = NULL;
    if (!a->arriving) cap_actor_heap_end(a);
    cap_outside_changed();
    cap_check(a);
}

typedef struct { void (*run)(void *, void *); void *self, *record; } CapTurn;
static void cap_turn_run(void *arg) {
    const CapTurn *t = (const CapTurn *)arg;
    t->run(t->self, t->record);
}

/* Handles the message at the head of the actor's mailbox. While the handler runs, and what it leaves is
   collected, the actor is this worker's and the lock is free. */
static void cap_turn(CapActor *a) {
    CapMessage *m = a->head;
    const CapBehaviour *b = &a->type->behaviours[m->behaviour];
    cap_mailbox_remove(a, m);
    if (m->slot) cap_slot_free(m->slot);
    if (m->about) { m->about->told = NULL; m->about->asker = NULL; }
    CAP_TRACE("sched: %s#%llu.%s, %lld hops\n", a->type->name, (unsigned long long)a->id, b->name, (long long)m->hops);
    a->status = CAP_ACTOR_RUNNING;
    a->hops = m->hops;
    cap_unlock();
    CapTurn t = {b->run, a->self, m->parcel.nblocks ? cap_parcel_take(&m->parcel, a->heap) : NULL};
    cap_actor_now = a;
    cap_actor_stopping = 0;
    cap_steps = a->type->steps;
    cap_heap_run(a->heap, cap_turn_run, &t);
    cap_steps = INT64_MAX;
    cap_actor_now = NULL;
    if (!cap_actor_stopping) cap_heap_rest(a->heap);
    cap_lock();
    a->hops = 0;
    if (m->credit) cap_credit_return(m->credit);
    free(m);
    a->status = CAP_ACTOR_IDLE;
    if (cap_actor_stopping) {
        cap_actor_stop(a, 0);
    } else if (a->head) {
        a->status = CAP_ACTOR_RUNNING;       /* until cap_work decides its place */
    } else {
        cap_check(a);
    }
}

/* splitmix64 (Steele, Lea and Flood, 2014): the same sequence for the same seed, everywhere. */
static uint64_t cap_sched_next(void) {
    uint64_t z = (cap_sched_state += 0x9E3779B97F4A7C15ULL);
    z = (z ^ (z >> 30)) * 0xBF58476D1CE4E5B9ULL;
    z = (z ^ (z >> 27)) * 0x94D049BB133111EBULL;
    return z ^ (z >> 31);
}

/* Takes the next actor to run out of its queue: the first, or in a seeded run the one the seed chooses. */
static CapActor *cap_ready_take(void) {
    int at = cap_worker_at;
    while (!cap_workers.ready[at].first) at = (at + 1) % CAP_WORKERS_MAX;
    CapActor *before = NULL, *a = cap_workers.ready[at].first;
    if (cap_sched_seeded) for (uint64_t k = cap_sched_next() % cap_nready; k; k--) { before = a; a = a->ready; }
    if (before) before->ready = a->ready; else cap_workers.ready[at].first = a->ready;
    if (cap_workers.ready[at].last == a) cap_workers.ready[at].last = before;
    a->ready = NULL;
    cap_nready--;
    return a;
}

/* CAPSTAN_SCHED_VERIFY: the laws of section 9, between two handlers, when no other worker has an actor. */
static void cap_laws_check(void) {
    int64_t actors = 0;
    for (CapActor *a = cap_actors; a; a = a->next) {
        int64_t credits = a->retired, links = 0, used = 0, answers = 0, calls = 0;
        size_t promised = 0;
        for (CapLink *l = cap_links; l; l = l->next) {
            if (l->target != a) continue;
            if (l->free < 0 || l->out < 0 || (l->released && l->free)) cap_panic("a link holds an impossible number of credits", "CWE-682", 0);
            credits += l->free + l->out;
            links++;
        }
        if (credits != a->mailbox || links != a->links) cap_panic("credits are not conserved", "CWE-682", 0);
        for (CapMessage *m = a->head; m; m = m->next) {
            if (m->hops < 0 || m->hops >= CAP_HOPS + (a == cap_actor_main || m->slot != NULL)) cap_panic("a message's hops are out of range", "CWE-682", 0);
            if (m->credit) calls++;
            if (m->slot) answers++;
            promised += m->parcel.bytes;
        }
        for (int64_t i = 0; a->slots && i < a->type->replies; i++) { used += a->slots[i].used; promised += a->slots[i].room; }
        if (used != a->waiting || used > a->type->replies || answers > used) cap_panic("a reply was lost or duplicated", "CWE-682", 0);
        int64_t asked = 0;
        for (size_t i = 0; i < cap_ntimers; i++) asked += cap_timers[i].to->asker == a;
        for (CapLineRead *l = cap_line_first; l; l = l->next) asked += l->to->asker == a;
        for (CapFileJob *f = cap_filework.all; f; f = f->after) {
            if (!f->to || f->to->asker != a) continue;
            asked++;
            promised += f->room;
        }
        for (CapNetStream *n = cap_nets; n; n = n->next) {
            for (CapNetJob *j = n->first; j; j = j->next) {
                if (j->to->asker != a) continue;
                asked++;
                promised += j->room;
            }
        }
        if (asked != a->pending || asked > a->type->io) cap_panic("an I/O slot was lost or used twice", "CWE-682", 0);
        if (calls > a->mailbox) cap_panic("a mailbox holds more messages than it has slots", "CWE-770", 0);
        if (a->status == CAP_ACTOR_STOPPED ? (a->head || a->heap) : (promised != a->heap->reserved || a->heap->heap + a->heap->reserved > a->heap->max_heap))
            cap_panic("an actor's heap does not match its messages", "CWE-682", 0);
        if (a != cap_actor_main) actors++;
    }
    /* Every budget is below the program's own. */
    CapBudget *b = &cap_budget_program;
    while (b) {
        actors += b->actors;
        if (b->child) { b = b->child; continue; }
        while (b && !b->next) b = b->parent;
        if (b) b = b->next;
    }
    if (actors != CAP_MAIN_ACTORS) cap_panic("the spawn budget is not conserved", "CWE-682", 0);
}

/* Whether anything is asked of the outside that has not been answered. */
static bool cap_outside(void) { return cap_ntimers || cap_line_first || cap_filework.all || cap_nets; }

/* The same as cap_schedule_more for a seeded run, which has one worker. */
static int cap_schedule_seeded(void) {
    while (cap_outside()) {
        /* What the network does no seed can decide: it is answered when it comes. */
        cap_io_due(0);
        /* The next timer can fire, the next line arrive or a file operation be done before any of the actors
           that are ready runs, so the seed chooses. */
        uint64_t n = cap_nready, timer = cap_ntimers != 0, line = cap_line_first != NULL;
        uint64_t all = n + timer + line + cap_files_next(0, NULL);
        if (!all) { cap_io_due(1); continue; }
        uint64_t k = cap_sched_next() % all;
        if (k < n) return 1;
        k -= n;
        if (k < timer) cap_timer_seeded();
        else if (k < timer + line) cap_line_wait();
        else cap_file_seeded(k - timer - line);
    }
    return cap_nready > 0;
}

/* Whether an actor is ready to run, after answering what is due. With nothing ready, one worker waits for
   the next timer, line, file or network operation and the others for something to do. When there is
   neither, and no worker has an actor that could still ask for more, the program is over. */
static int cap_schedule_more(void) {
    if (cap_sched_seeded) return cap_schedule_seeded();
    while (!cap_workers.over) {
        if (cap_outside() && !cap_workers.polling) {
            cap_workers.polling = 1;
            cap_io_due(!cap_nready);
            cap_workers.polling = 0;
            if (cap_nready) return 1;
            continue;                /* an operation of an actor that has stopped is done */
        }
        if (cap_nready) return 1;
        if (!cap_workers.running && !cap_outside()) {
            cap_workers.over = 1;
            cap_poll_again();
            (void)pthread_cond_broadcast(&cap_workers.work);
            break;
        }
        cap_workers.waiting++;
        if (pthread_cond_wait(&cap_workers.work, &cap_workers.world) != 0) cap_panic("a worker cannot wait", "CWE-667", 0);
        cap_workers.waiting--;
    }
    return 0;
}

/* What every worker does until the program is over. */
static void cap_work(void) {
    cap_heap = NULL;                 /* nothing allocates between handlers */
    cap_lock();
    while (cap_schedule_more()) {
        CapActor *a = cap_ready_take();
        cap_workers.running++;
        if (cap_workers.waiting && cap_outside() && !cap_workers.polling) (void)pthread_cond_signal(&cap_workers.work);
        /* With a seed a batch is one message, so that every order of handlers can be chosen. */
        for (int n = cap_sched_seeded ? 1 : CAP_BATCH; n; n--) {
            if (cap_nready && cap_workers.most) cap_worker_wake();
            cap_turn(a);
            int more = a->status == CAP_ACTOR_RUNNING;
            if (n == 1 && more) cap_ready_add(a);
            if ((!more || n == 1) && a->held) cap_outside_changed();     /* its streams have rested */
            cap_settle();            /* a may be gone */
            if (CAP_UNLIKELY(cap_sched_verify) && cap_workers.running == 1) cap_laws_check();
            if (!more) break;
        }
        cap_workers.running--;
    }
    cap_unlock();
}

static void *cap_worker_thread(void *arg) {
    int at = 0;
    while (arg != &cap_workers.ready[at]) at++;
    cap_worker_at = at;
    cap_worker_start();
    cap_work();
    cap_worker_end();
    return NULL;
}

static void cap_schedule(void) {
    if (cap_workers.most > 0 && cap_files_pipe()) {
        /* Another worker has the same room for recursion as the main thread, unless that has no limit. */
        size_t stack = (size_t)(cap_worker.stack_top - cap_worker.stack_low);
        cap_workers.stack = stack < CAP_WORKER_STACK_MAX ? stack & ~((size_t)65535) : CAP_WORKER_STACK_MAX;
        cap_workers_prepare();
        cap_many_workers = 1;
    } else {
        cap_workers.most = 0;
    }
    cap_work();
    for (int i = 0; i < cap_workers.started; i++) {
        if (pthread_join(cap_workers.thread[i], NULL) != 0) cap_panic("a worker did not end", "CWE-404", 0);
    }
    cap_many_workers = 0;
    cap_heap = &cap_gc;
}

static uint64_t cap_sched_number(const char *name) {
    const char *s = getenv(name);
    if (!s) return 0;
    char *end = NULL;
    errno = 0;
    unsigned long long v = s[0] >= '0' && s[0] <= '9' ? strtoull(s, &end, 10) : 0;
    if (!end || *end != '\0' || errno == ERANGE) {
        fprintf(stderr, "capstan: %s is not a number\n", name);
        exit(2);
    }
    return v;
}

/* 8.4: at the end no request may be left without an answer. */
static void cap_check_answered(void) {
    for (CapActor *a = cap_actors; a; a = a->next) {
        for (int64_t i = 0; a->waiting && a->status != CAP_ACTOR_STOPPED && i < a->type->replies; i++) {
            const CapReply *r = &a->slots[i];
            if (!r->used) continue;
            char what[512];
            snprintf(what, sizeof what, "the program has nothing left to do, but %.100s still waits for an answer at %.100s, and %.100s holds the Reply",
                     a->type->name, a->type->behaviours[r->behaviour].name, r->holder_name);
            cap_panic(what, "CWE-833", a->type->loc);
        }
    }
}

/* Runs the program: actor Main, and then every message until there is none (8). */
static int cap_actors_run(const CapActorType *type, int takes_budget) {
    cap_gc_init();
    cap_in.direct = 1;
    cap_sched_seeded = getenv("CAPSTAN_SCHED_SEED") != NULL;
    cap_sched_state = cap_sched_number("CAPSTAN_SCHED_SEED");
    if (cap_sched_seeded) cap_seeded_ms = CAP_SEEDED_START_MS;
    cap_sched_trace = cap_sched_number("CAPSTAN_SCHED_TRACE") != 0;
    cap_sched_verify = cap_sched_number("CAPSTAN_SCHED_VERIFY") != 0;
    uint64_t workers = cap_sched_number("CAPSTAN_WORKERS");
    if (!workers) {
        long cores = sysconf(_SC_NPROCESSORS_ONLN);
        workers = cores > 0 ? (uint64_t)cores : 1;
    }
    if (cap_sched_seeded) workers = 1;
    cap_workers.most = workers < CAP_WORKERS_MAX ? (int)workers - 1 : CAP_WORKERS_MAX - 1;
    /* Main uses the program's heap, where the constants are. It keeps what they use and its own
       declared quota; the rest is for the actors it spawns. */
    size_t own = cap_gc_checked_add(cap_gc.heap, (size_t)type->heap);
    size_t rest = cap_gc.max_heap > own ? cap_gc.max_heap - own : 0;
    if (rest && !cap_heap_reserve(rest)) cap_panic("no room for actors' heaps", "CWE-682", 0);
    CapActor *a = cap_actor_make(type, &cap_gc);
    cap_actor_main = a;
    if (cap_heap_promise(a->heap, cap_state_bytes(type)) != CAP_FITS) cap_gc_oom();
    cap_actor_fields(a);
    cap_budget_program.actors = CAP_MAIN_ACTORS;
    cap_budget_program.heap = rest;
    cap_budget_program.slots = CAP_MAIN_SLOTS;
    CapMessage *m = cap_message(CAP_MESSAGE_CALL, 0, CAP_HOPS);
    if (takes_budget) {
        void *record = cap_budget_part(&cap_budget_program, CAP_MAIN_ACTORS, rest, CAP_MAIN_SLOTS);
        if (cap_parcel_make(type->table, type->behaviours[0].shape, &record, a->heap, a->heap, &m->parcel) != CAP_FITS) cap_gc_oom();
    }
    cap_mailbox_put(a, m);
    cap_schedule();
    cap_files_end();
    cap_check_answered();
    CAP_TRACE("sched: nothing is left to do\n");
    return (int)cap_program_status;
}

#endif
