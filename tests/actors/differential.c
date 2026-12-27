/* The actor runtime against the reference machine (concurrency plan, step P4).
 *
 * Runs `episodes` small programs whose handlers do random things through the functions that compiled
 * code calls, and writes the runtime's whole state after every step, in the words of
 * verification/actor_machine.cap (am_key). tests/actors/replay.cap then checks that each state is
 * one the machine allows after the one before it. Usage: differential FIRST_SEED EPISODES
 *
 * With `differential all ACTIONS` nothing is left to chance (step P7): the handlers of one program do
 * everything they could, in every order the scheduler could run them, up to that many actions in all and
 * with at most FEW actors and links. Wherever there is a choice the process forks, and each child makes one
 * of them. A state that was seen before, with as many actions left, is not followed again. The line `back`
 * says that the state after it follows not the last one, but the one before that.
 */
#include "capstan_actors.h"
#include <sys/wait.h>

enum { ACTORS = 5, LINKS = 7, SLOTS = 3, REPLIES = 3, STEPS = 24, CREDITS = SLOTS, FEW = 3 };

/* What an actor holds, in the order the machine uses it up when the actor is stopped. */
typedef struct {
    CapReply *reply[ACTORS][REPLIES];
    struct { CapLink *credit[CREDITS]; CapLink *link; } to[LINKS];
    CapBudget *budget;
} Held;
typedef struct { CapLink *link; CapReply *reply; CapStr *text; } Call;
typedef struct { int64_t tag; int64_t value; void *why; } Answer;
typedef struct { Answer *answer; } Answered;

static uint64_t dice;
static unsigned roll(unsigned n) {
    dice = dice * 6364136223846793005ULL + 1442695040888963407ULL;
    return (unsigned)(dice >> 33) % n;
}

/* Exploring: how many actions are left, and what all the processes share. */
enum { SEEN = 1 << 22 };
static int exploring, actions_left, depth;
static struct { int printed; uint64_t states; uint64_t seen[SEEN]; } *shared;

/* One of n choices, each made by a process of its own. */
static int choose(int n) {
    for (int i = 1; i < n; i++) {
        int status = 0;
        fflush(stdout);
        pid_t child = fork();
        if (child == 0) return i;
        if (child < 0 || waitpid(child, &status, 0) != child) _exit(3);
        if (!WIFEXITED(status) || WEXITSTATUS(status)) _exit(1);
    }
    return 0;
}

/* Prints a state, or ends this process if there is nothing new after it. */
static void explored(const char *state) {
    uint64_t hash = 14695981039346656037ULL + (uint64_t)actions_left;
    for (const char *c = state; *c; c++) hash = (hash ^ (unsigned char)*c) * 1099511628211ULL;
    if (!hash) hash = 1;
    depth++;
    for (; shared->printed >= depth; shared->printed--) printf("back\n");
    fputs(state, stdout);
    shared->printed = depth;
    uint64_t at = hash % SEEN;
    while (shared->seen[at] && shared->seen[at] != hash) at = (at + 1) % SEEN;
    if (shared->seen[at]) { fflush(stdout); _exit(0); }
    if (++shared->states > SEEN / 2) { fprintf(stderr, "too many states\n"); _exit(4); }
    shared->seen[at] = hash;
}

/* The machine names actors and links by the lowest free place. */
static CapActor *actor_at[ACTORS];
static CapLink *link_at[LINKS];
static int link_owner[LINKS];
static int place_of_actor(const CapActor *a) { for (int i = 0; i < ACTORS; i++) if (actor_at[i] == a) return i; return -1; }
static int place_of_link(const CapLink *l) { for (int i = 0; l && i < LINKS; i++) if (link_at[i] == l) return i; return -1; }

static void places(int me) {
    for (int i = 0; i < ACTORS; i++) {
        CapActor *a = cap_actors;
        while (a && a != actor_at[i]) a = a->next;
        actor_at[i] = a;
    }
    for (int i = 0; i < LINKS; i++) {
        CapLink *l = cap_links;
        while (l && l != link_at[i]) l = l->next;
        link_at[i] = l;
    }
    for (CapActor *a = cap_actors; a; a = a->next)
        for (int i = 0; place_of_actor(a) < 0; i++) if (!actor_at[i]) actor_at[i] = a;
    for (CapLink *l = cap_links; l; l = l->next)
        for (int i = 0; place_of_link(l) < 0; i++) if (!link_at[i]) { link_at[i] = l; link_owner[i] = me; }
}

static CapActor *running;
static CapLink *running_credit;
static int running_size, steps_left;

/* am_key: the numbers of AM_ABSENT, AM_IDLE and so on are its own. */
static void show(int me) {
    places(me);
    char *text = NULL;
    size_t size;
    FILE *out = exploring ? open_memstream(&text, &size) : stdout;
    fprintf(out, "0");
    for (int i = 0; i < ACTORS; i++) {
        CapActor *a = actor_at[i];
        int64_t owes[ACTORS] = {0}, reserved = 0;
        if (!a) {
            fprintf(out, ";a0,0,0,0,0,0;0,false,0,0,0,-1");
            for (int j = 0; j < ACTORS; j++) fprintf(out, ";0");
            continue;
        }
        Held *h = (Held *)a->self;
        for (int j = 0; h && j < ACTORS; j++) for (int k = 0; k < REPLIES; k++) owes[j] += h->reply[j][k] != NULL;
        for (CapMessage *m = a->head; m; m = m->next) reserved += m->credit != NULL;
        int64_t budget = i ? a->budget->actors : cap_budget_program.actors + (h && h->budget ? h->budget->actors : 0);
        int run = a == running;
        int status = a->status == CAP_ACTOR_STOPPED ? 3 : run ? 2 : 1;
        fprintf(out, ";a%d,0,%lld,%lld,%d,%lld", status, (long long)budget, (long long)a->retired, run ? running_size : 0, (long long)reserved);
        fprintf(out, ";%lld,false,%lld,%d,%d,%d", (long long)a->waiting, (long long)a->hops, run ? steps_left : 0, run ? running_size : 0,
               run ? place_of_link(running_credit) : -1);
        for (int j = 0; j < ACTORS; j++) fprintf(out, ";%lld", (long long)owes[j]);
        for (CapMessage *m = a->head; m; m = m->next) {
            const Call *c = m->credit ? (const Call *)m->parcel.root : NULL;
            int kind = m->credit ? 1 : m->slot ? 2 : m->about ? 3 : 0;
            fprintf(out, ";m%d,%d,%lld,%d,%d,%d,%d", kind, place_of_link(m->credit), (long long)m->hops, kind == 1,
                   c && c->reply ? place_of_actor(c->reply->asker) : -1, c ? place_of_link(c->link) : -1, place_of_link(m->about));
        }
    }
    for (int i = 0; i < LINKS; i++) {
        CapLink *l = link_at[i];
        if (!l) {
            fprintf(out, ";l0,0,0,0,-1");
            for (int j = 0; j < ACTORS; j++) fprintf(out, ";0");
            continue;
        }
        int held = 0;
        int64_t hands[ACTORS] = {0};
        for (int j = 0; j < ACTORS; j++) {
            Held *h = actor_at[j] ? (Held *)actor_at[j]->self : NULL;
            if (!h) continue;
            if (h->to[i].link) held = 1;
            for (int k = 0; k < CREDITS; k++) hands[j] += h->to[i].credit[k] != NULL;
        }
        fprintf(out, ";l%d,%d,%d,%lld,%lld", l->released ? 3 : held ? 1 : 2, place_of_actor(l->target), link_owner[i], (long long)l->free, (long long)l->asked_hops);
        for (int j = 0; j < ACTORS; j++) fprintf(out, ";%lld", (long long)hands[j]);
    }
    fprintf(out, "\n");
    if (!exploring) return;
    fclose(out);
    explored(text);
    free(text);
}

static CapActorType type_main, type_node;
static CapStr *some_text(void) {
    int n = exploring ? 9 : (int)roll(40);
    char text[40];
    memset(text, exploring ? 'x' : 'a' + (int)roll(26), sizeof text);
    return cap_str_new(text, n);
}

static CapLink **hand(Held *h, int l) {
    for (int k = 0; k < CREDITS; k++) if (!h->to[l].credit[k]) return &h->to[l].credit[k];
    cap_panic("more credits than slots", "CWE-682", 0);
}

static CapLink *take_hand(Held *h, int l) {
    for (int k = CREDITS - 1; k >= 0; k--) {
        CapLink *c = h->to[l].credit[k];
        if (c) { h->to[l].credit[k] = NULL; return c; }
    }
    return NULL;
}

/* Sends with a credit for link l; `carries` is a link of this actor or -1. */
static void send_one(Held *h, int l, int request, int carries) {
    CapLink *credit = take_hand(h, l);
    if (!credit) return;
    Call m = {NULL, NULL, some_text()};
    if (carries >= 0) { m.link = h->to[carries].link; h->to[carries].link = NULL; }
    if (request) m.reply = (CapReply *)cap_reply_to(2);
    if (cap_send(credit, 1, &m) != CAP_SENT) {
        *hand(h, l) = credit;
        if (carries >= 0) h->to[carries].link = m.link;
        if (m.reply) cap_panic("a refused send kept a reply it had made", "CWE-682", 0);
    }
}

/* What a handler can do. `to` is a link, or the actor whose request it answers. */
enum { CREDIT, SEND, GIVE_BACK, SPLIT, RELEASE, NOTIFY, ANSWER, REFUSE, SPAWN, KINDS };
enum { ALONE = -1, REQUEST = -2 };       /* `with` of a send, or the link that it carries */
typedef struct { int kind, to, with; } Act;

static CapReply *owed(const Held *h, int asker) {
    for (int k = REPLIES - 1; k >= 0; k--) if (h->reply[asker][k]) return h->reply[asker][k];
    return NULL;
}

/* Whether the machine would try this. */
static int can(const CapActor *a, const Held *h, Act x) {
    int free_links = exploring ? FEW - LINKS : 0, free_actors = exploring ? FEW - ACTORS : 0;
    for (int i = 0; i < LINKS; i++) free_links += !link_at[i];
    for (int i = 0; i < ACTORS; i++) free_actors += !actor_at[i];
    const CapLink *link = x.to < LINKS ? h->to[x.to].link : NULL;
    switch (x.kind) {
    case CREDIT: return link && link->free > 0;
    case SEND:
        if (!h->to[x.to].credit[0]) return 0;
        return x.with == REQUEST ? a->waiting < REPLIES : x.with == ALONE || h->to[x.with].link != NULL;
    case GIVE_BACK: return h->to[x.to].credit[0] != NULL;
    case SPLIT: return link && link->free > 0 && free_links > 0;
    case RELEASE: return link != NULL;
    /* Asking for the same again would change nothing, so the machine leaves it out. */
    case NOTIFY: return link && a->hops > 0 && link->asked_hops != a->hops - 1;
    case ANSWER: case REFUSE: return owed(h, x.to) != NULL;
    default: return h->budget && h->budget->actors > 0 && free_actors > 0 && free_links > 0 && a->hops > 0;
    }
}

static void act(int me, Held *h, Act x) {
    CapLink *link = x.to < LINKS ? h->to[x.to].link : NULL;
    switch (x.kind) {
    case CREDIT: *hand(h, x.to) = (CapLink *)cap_link_credit(link); return;
    case SEND: send_one(h, x.to, x.with == REQUEST, x.with >= 0 ? x.with : -1); return;
    case GIVE_BACK: cap_give_back(take_hand(h, x.to)); return;
    case SPLIT: {
        CapLink *part = (CapLink *)cap_link_split(link, 1);
        places(me);
        h->to[place_of_link(part)].link = part;
        return;
    }
    case RELEASE:
        h->to[x.to].link = NULL;
        cap_release(link);
        return;
    case NOTIFY:
        if (cap_link_notify(link)) cap_panic("a notice was refused with hops left", "CWE-682", 0);
        return;
    case ANSWER: case REFUSE: {
        CapReply *r = owed(h, x.to);
        for (int k = 0; k < REPLIES; k++) if (h->reply[x.to][k] == r) h->reply[x.to][k] = NULL;
        if (x.kind == REFUSE) { cap_refuse(r); return; }
        Answer *v = (Answer *)cap_alloc(sizeof(Answer));
        Answered m = {v};
        v->value = 7;
        cap_answer(r, &m);
        return;
    }
    default: {
        CapBudget *b = (CapBudget *)cap_budget_take(h->budget, 1, 1 << 20, SLOTS);
        int64_t why;
        CapLink *made = (CapLink *)cap_spawn(&type_node, b, NULL, &why);
        if (!made) cap_panic("a spawn was refused", "CWE-682", 0);
        places(me);
        h->to[place_of_link(made)].link = made;
    }
    }
}

/* Something at random; a handler gives back or releases less often than it uses. */
static Act any(void) {
    static const int kinds[] = {CREDIT, CREDIT, SEND, SEND, SEND, GIVE_BACK, SPLIT, RELEASE, NOTIFY, ANSWER, SPAWN, SPAWN};
    Act x = {kinds[roll(12)], (int)roll(LINKS), ALONE};
    if (x.kind == SEND && roll(3) == 0) x.with = (int)roll(LINKS);
    else if (x.kind == SEND && roll(2)) x.with = REQUEST;
    if (x.kind == ANSWER) { x.kind = roll(2) ? ANSWER : REFUSE; x.to = (int)roll(ACTORS); }
    if ((x.kind == GIVE_BACK && roll(3)) || (x.kind == RELEASE && roll(6))) x.kind = KINDS;
    return x;
}

static int holds_nothing(const Held *h) {
    const void *const *w = (const void *const *)h;
    for (size_t i = 0; i < sizeof(Held) / sizeof(void *); i++) if (w[i]) return 0;
    return 1;
}

/* Any handler: what it was given is in the actor's fields already. */
static void handle(void) {
    CapActor *a = cap_actor_now;
    Held *h = (Held *)a->self;
    running = a;
    steps_left = STEPS;
    show(place_of_actor(a));
    int turns = exploring ? STEPS : (int)roll(8 * STEPS);
    for (int t = 0; t < turns && steps_left; t++) {
        Act x;
        if (exploring) {
            /* All that can be done now; the last choice is to do no more. */
            Act all[KINDS * LINKS * (LINKS + 2)];
            int n = 0;
            for (int kind = 0; kind < KINDS && actions_left; kind++)
                for (int to = 0; to < (kind == ANSWER || kind == REFUSE ? (int)ACTORS : kind == SPAWN ? 1 : (int)LINKS); to++)
                    for (int with = kind == SEND ? REQUEST : ALONE; with < (kind == SEND ? (int)LINKS : 0); with++)
                        if (can(a, h, (Act){kind, to, with})) all[n++] = (Act){kind, to, with};
            int k = choose(n + 1);
            if (k == n) break;
            x = all[k];
            actions_left--;
        } else {
            x = any();
            if (x.kind == KINDS || !can(a, h, x)) continue;
        }
        act(place_of_actor(a), h, x);
        cap_gc_wb(h);
        steps_left--;
        show(place_of_actor(a));
    }
    if (exploring ? choose(2) : (int)roll(3)) return;
    CapBudget *b = h->budget;            /* only Main has one */
    h->budget = NULL;
    if (holds_nothing(h)) {
        if (b) cap_return_budget(b);
        cap_actor_stopping = 1;
    } else {
        h->budget = b;
        cap_gc_wb(h);
    }
}

static void run_new(void *self, void *record) {
    (void)self; (void)record;
    running_credit = NULL;
    running_size = 0;
    handle();
}
static void run_main(void *self, void *record) {
    ((Held *)self)->budget = *(CapBudget **)record;
    cap_gc_wb(self);
    run_new(self, record);
}
static void run_call(void *self, void *record) {
    Held *h = (Held *)self;
    const Call *c = (const Call *)record;
    int me = place_of_actor(cap_actor_now);
    for (int i = 0; i < c->text->len; i++) if (c->text->data[i] != c->text->data[0]) cap_panic("a message was changed on its way", "CWE-682", 0);
    if (c->link) { h->to[place_of_link(c->link)].link = c->link; link_owner[place_of_link(c->link)] = me; }
    if (c->reply) {
        CapReply **slot = h->reply[place_of_actor(c->reply->asker)];
        while (*slot) slot++;
        *slot = c->reply;
    }
    cap_gc_wb(h);
    running_size = 1;
    handle();
}

static void run_answer(void *self, void *record) {
    const Answer *v = ((const Answered *)record)->answer;
    if (v->tag == 0 ? v->value != 7 : v->tag != 1 || !v->why) cap_panic("an answer was changed on its way", "CWE-682", 0);
    run_new(self, record);
}

/* cap_actors_run with a small heap, and a line of output after each step. A handler does not see the
   credit that its message holds, so it is noted here. */
static void episode(uint64_t seed) {
    dice = seed * 0x9E3779B97F4A7C15ULL + 1;
    cap_sched_seeded = 1;
    cap_sched_state = seed;
    cap_sched_verify = 1;
    if (!exploring) printf("start\n");
    CapActor *a = cap_actor_make(&type_main, &cap_gc);
    cap_actor_main = a;
    if (!cap_heap_reserve((size_t)64 << 20) || cap_heap_promise(a->heap, cap_state_bytes(&type_main)) != CAP_FITS) cap_gc_oom();
    cap_actor_fields(a);
    cap_budget_program.actors = CAP_MAIN_ACTORS;
    cap_budget_program.heap = (size_t)64 << 20;
    cap_budget_program.slots = CAP_MAIN_SLOTS;
    CapMessage *m = cap_message(CAP_MESSAGE_CALL, 0, CAP_HOPS);
    void *record = cap_budget_part(&cap_budget_program, CAP_MAIN_ACTORS, (size_t)64 << 20, CAP_MAIN_SLOTS);
    if (cap_parcel_make(type_main.table, 1, &record, a->heap, a->heap, &m->parcel) != CAP_FITS) cap_gc_oom();
    cap_mailbox_put(a, m);
    cap_heap = NULL;
    cap_lock();                      /* cap_turn gives it up while the handler runs */
    while (cap_nready) {
        if (exploring) {
            /* A state of the generator from which it makes the choice that this process has to. */
            uint64_t k = (uint64_t)choose((int)cap_nready), from = 0;
            do { cap_sched_state = ++from; } while (cap_sched_next() % cap_nready != k);
            cap_sched_state = from;
        }
        a = cap_ready_take();
        places(0);
        running_credit = a->head->credit;
        cap_turn(a);
        running = NULL;
        int more = a->status == CAP_ACTOR_RUNNING;
        cap_settle();
        cap_laws_check();
        if (more) cap_ready_add(a);
        show(0);
    }
    cap_unlock();
    cap_heap = &cap_gc;
}

#define AT(type, member) offsetof(type, member)
int main(int argc, char **argv) {
    enum { HELD_FIELDS = ACTORS * REPLIES + LINKS * (CREDITS + 1) + 1 };
    static CapShapeField fields[6 + HELD_FIELDS];
    static CapShape shapes[6];
    int n = 0;
    fields[n++] = (CapShapeField){0, -1, CAP_MOVE_BUDGET};
    fields[n++] = (CapShapeField){AT(Call, link), -1, CAP_MOVE_LINK};
    fields[n++] = (CapShapeField){AT(Call, reply), -1, CAP_MOVE_REPLY};
    fields[n++] = (CapShapeField){AT(Call, text), -1, CAP_SHAPE_OF_TEXT};
    fields[n++] = (CapShapeField){AT(Answered, answer), -1, 4};
    fields[n++] = (CapShapeField){AT(Answer, why), 1, CAP_SHAPE_OF_TEXT};   /* never a text: the runtime makes it */
    for (int i = 0; i < ACTORS; i++) for (int k = 0; k < REPLIES; k++) fields[n++] = (CapShapeField){AT(Held, reply[i][k]), -1, CAP_MOVE_REPLY};
    for (int i = 0; i < LINKS; i++) {
        for (int k = 0; k < CREDITS; k++) fields[n++] = (CapShapeField){AT(Held, to[i].credit[k]), -1, CAP_MOVE_CREDIT};
        fields[n++] = (CapShapeField){AT(Held, to[i].link), -1, CAP_MOVE_LINK};
    }
    fields[n++] = (CapShapeField){AT(Held, budget), -1, CAP_MOVE_BUDGET};
    shapes[0] = (CapShape){CAP_SHAPE_TEXT, -1, 0, 0, 0, 0};
    shapes[1] = (CapShape){CAP_SHAPE_RECORD, -1, sizeof(void *), 0, 1, 1};
    shapes[2] = (CapShape){CAP_SHAPE_RECORD, -1, sizeof(Call), 1, 3, 1};
    shapes[3] = (CapShape){CAP_SHAPE_RECORD, -1, sizeof(Answered), 4, 1, 0};
    shapes[4] = (CapShape){CAP_SHAPE_RECORD, -1, sizeof(Answer), 5, 1, 0};
    shapes[5] = (CapShape){CAP_SHAPE_RECORD, -1, sizeof(Held), 6, HELD_FIELDS, 1};
    static CapShapes table;
    table = (CapShapes){shapes, fields, 6, n};
    static CapAnswer answer_laid_out;
    answer_laid_out = (CapAnswer){sizeof(Answer), 1, AT(Answer, why)};
    static CapBehaviour main_does[] = {{"new", run_main, 1, NULL}, {"call", run_call, 2, NULL}, {"answered", run_answer, 3, &answer_laid_out}, {"credit_returned", run_new, -1, NULL}};
    static CapBehaviour node_does[] = {{"new", run_new, -1, NULL}, {"call", run_call, 2, NULL}, {"answered", run_answer, 3, &answer_laid_out}, {"credit_returned", run_new, -1, NULL}};
    type_main = (CapActorType){"Main", &table, main_does, 4, 3, sizeof(Held), 5, SLOTS, REPLIES, 0, 1 << 20, INT64_MAX, 0};
    type_node = type_main;
    type_node.name = "Node";
    type_node.behaviours = node_does;
    if (argc != 3) return 2;
    if (strcmp(argv[1], "all") == 0) {
        shared = mmap(NULL, sizeof *shared, PROT_READ | PROT_WRITE, MAP_SHARED | MAP_ANONYMOUS, -1, 0);
        if (shared == MAP_FAILED) return 3;
        exploring = 1;
        actions_left = atoi(argv[2]);
        printf("start\n");
        fflush(stdout);
        cap_gc_init();
        cap_gc.barriered = 1;
        int status = 0;
        pid_t child = fork();
        if (child == 0) { episode(1); fflush(stdout); _exit(0); }
        if (child < 0 || waitpid(child, &status, 0) != child || !WIFEXITED(status) || WEXITSTATUS(status)) return 1;
        fprintf(stderr, "%llu states\n", (unsigned long long)shared->states);
        printf("end\n");
        return 0;
    }
    uint64_t first = strtoull(argv[1], NULL, 10), episodes = strtoull(argv[2], NULL, 10);
    cap_gc_init();
    cap_gc.barriered = 1;
    /* A process each, since the runtime's state lasts as long as the program. */
    for (uint64_t e = 0; e < episodes; e++) {
        fflush(stdout);
        pid_t child = fork();
        if (child == 0) { episode(first + e); fflush(stdout); return 0; }
        int status = 0;
        if (child < 0 || waitpid(child, &status, 0) != child) return 3;
        if (!WIFEXITED(status) || WEXITSTATUS(status)) { fprintf(stderr, "episode %llu failed\n", (unsigned long long)(first + e)); return 1; }
    }
    printf("end\n");
    return 0;
}
