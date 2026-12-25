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
 * the record. A type that must not cross has no shape. */

enum {
    CAP_SHAPE_TEXT = 1,      /* string, Tainted, Html, LogText, CsvText: CapStr */
    CAP_SHAPE_INTS,          /* List<int> */
    CAP_SHAPE_BOOLS,         /* List<bool> */
    CAP_SHAPE_LIST,          /* any other list; elem is its elements' shape */
    CAP_SHAPE_MAP,           /* elem is the values' shape, or -1 for int and bool */
    CAP_SHAPE_RECORD,        /* a struct, an enum or a message: size bytes, and count fields from first */
    CAP_SHAPE_ADDRESS        /* NetAddress */
};

typedef struct { int kind, elem; size_t size; int first, count; } CapShape;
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

static const CapShape *cap_shape(const CapWalk *w, int shape) {
    if (shape < 0 || shape >= w->table->nshapes) cap_panic("message shape outside its table", "CWE-125", 0);
    return &w->table->shapes[shape];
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
    size_t room = (size + 15) & ~(size_t)15;             /* every copy is aligned as calloc aligns */
    if (room > w->limit || w->bytes > w->limit - room) { w->too_large = 1; return; }
    size_t block;
    if (room > CAP_PARCEL_SMALL) {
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
    const CapShape *s = cap_shape(w, shape);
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
    default: cap_panic("unknown message shape", "CWE-682", 0);
    }
    cap_walk_add(w, p, size, CAP_COPY_OBJECT, shape, s->kind == CAP_SHAPE_TEXT);
}

/* Whether the field exists in the record at p. */
static int cap_shape_field_live(const CapShape *s, const CapShapeField *f, const void *p) {
    if (s->size < sizeof(void *) || f->at > s->size - sizeof(void *)) cap_panic("message field outside its record", "CWE-125", 0);
    return f->tag < 0 || *(const int64_t *)p == f->tag;
}

static const CapShapeField *cap_shape_field(const CapWalk *w, const CapShape *s, int i) {
    int at = s->first + i;
    if (s->first < 0 || at < 0 || at >= w->table->nfields) cap_panic("message field outside its table", "CWE-125", 0);
    return &w->table->fields[at];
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
    const CapShape *s = cap_shape(w, c.shape);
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
    } else if (s->kind == CAP_SHAPE_RECORD) {
        for (int k = 0; k < s->count; k++) {
            const CapShapeField *f = cap_shape_field(w, s, k);
            if (cap_shape_field_live(s, f, c.from)) cap_walk_ref(w, *(void *const *)((const char *)c.from + f->at), f->shape);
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
    const CapShape *s = cap_shape(w, c->shape);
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
            const CapShapeField *f = cap_shape_field(w, s, k);
            void **field = (void **)(to + f->at);
            *field = cap_shape_field_live(s, f, c->from) ? cap_walk_to(w, *field) : NULL;
        }
        break;
    case CAP_SHAPE_ADDRESS: {
        CapHost *h = (CapHost *)to;
        h->auth = NULL;
        h->env_names = NULL;
        break;
    }
    default: break;                  /* text refers to nothing */
    }
}

/* Copies the message whose record is at `record` (of the given shape; the record itself need not be
   in a heap) out of `from`, for the actor whose heap is `to`. CAP_FITS, with the room promised in
   `to`; or why there is none, with nothing promised and nothing left behind. */
static int cap_parcel_make(const CapShapes *table, int shape, const void *record, CapHeap *from, CapHeap *to, CapParcel *out) {
    CapWalk w;
    memset(&w, 0, sizeof w);
    w.table = table;
    w.from = from;
    w.limit = to->max_heap;
    const CapShape *s = cap_shape(&w, shape);
    if (s->kind != CAP_SHAPE_RECORD || cap_shape(&w, CAP_SHAPE_OF_TEXT)->kind != CAP_SHAPE_TEXT)
        cap_panic("a message is not a record", "CWE-843", 0);
    cap_walk_add(&w, record, s->size, CAP_COPY_OBJECT, shape, 0);
    for (size_t i = 0; i < w.n && !w.too_large; i++) cap_walk_children(&w, i);
    int fits = w.too_large ? CAP_TOO_LARGE : cap_heap_promise(to, w.bytes);
    memset(out, 0, sizeof *out);
    if (fits == CAP_FITS) {
        for (size_t b = 0; b < w.nblocks; b++) {
            w.blocks[b].base = (char *)cap_gc_meta(w.blocks[b].size);
            w.blocks[b].alloc_size = w.blocks[b].size;
        }
        for (size_t i = 0; i < w.n; i++) cap_walk_copy(&w, &w.copies[i]);
        out->root = w.blocks[w.copies[0].block].base + w.copies[0].at;
        out->bytes = w.bytes;
        out->blocks = w.blocks;
        out->nblocks = w.nblocks;
    } else {
        free(w.blocks);
    }
    free(w.copies);
    free(w.memo);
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
        cap_gc_clear(p->blocks[b].base, p->blocks[b].size);
        free(p->blocks[b].base);
    }
    free(p->blocks);
    memset(p, 0, sizeof *p);
}

#endif
