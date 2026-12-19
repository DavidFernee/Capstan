/* Same algorithm in idiomatic C: snprintf words, compared with a table indexed by number. */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
int main(void) {
    char *words[5003];
    char buf[32];
    for (int k = 0; k < 5003; k++) { snprintf(buf, sizeof buf, "w%d", k); words[k] = strdup(buf); }
    int64_t distinct = 0, total = 0;
    for (int64_t i = 0; i < 2000000; i++) {
        int k = (int)(i % 5003);
        snprintf(buf, sizeof buf, "w%d", k);
        if (strcmp(buf, words[k]) == 0) { total++; if (i == k) distinct++; }
    }
    printf("%lld %lld\n", (long long)distinct, (long long)total);
    return 0;
}
