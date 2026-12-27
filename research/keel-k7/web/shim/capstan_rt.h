/* Browser stand-in for the Capstan runtime, for ONE program: the Windward rules.
 * It is included by the C that capstanc generated, unmodified. Arithmetic,
 * bounds and shift checks are kept and stop the program. There is no garbage
 * collector: everything is allocated in game_new() from a fixed arena, and a
 * further allocation would stop the program too when the arena is full.
 * This is NOT the Capstan runtime and carries none of its assurance. */
#ifndef CAPSTAN_WEB_SHIM_H
#define CAPSTAN_WEB_SHIM_H
#include <stdint.h>
#include <stdbool.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
typedef union{int64_t i;void*p;bool b;}CapVal;
typedef struct{int64_t len,cap;CapVal*items;}CapList;
typedef const char*CapStr;
static _Noreturn void cap_stop(const char*w,int l){fprintf(stderr,"capstan: %s at line %d\n",w,l);abort();}
#ifndef K7_ARENA
#define K7_ARENA (12<<20)
#endif
static char cap_arena[K7_ARENA];static size_t cap_used;
static void*cap_alloc(size_t n){n=(n+15)&~(size_t)15;if(n>sizeof cap_arena-cap_used)cap_stop("arena exhausted",0);void*p=cap_arena+cap_used;cap_used+=n;memset(p,0,n);return p;}
static CapVal cap_vi(int64_t i){CapVal v;v.i=i;return v;}
static CapVal cap_vp(void*p){CapVal v;v.i=0;v.p=p;return v;}
static CapList*cap_list_new(void){return cap_alloc(sizeof(CapList));}
static void cap_list_push(CapList*l,CapVal v){if(l->len==l->cap){int64_t c=l->cap?l->cap*2:16;CapVal*n=cap_alloc((size_t)c*sizeof(CapVal));if(l->len)memcpy(n,l->items,(size_t)l->len*sizeof(CapVal));l->items=n;l->cap=c;}l->items[l->len++]=v;}
static void cap_ilist_push(CapList*l,int64_t v){cap_list_push(l,cap_vi(v));}
static CapVal cap_list_get(CapList*l,int64_t i,int n){if(i<0||i>=l->len)cap_stop("index",n);return l->items[i];}
static void cap_list_set(CapList*l,int64_t i,CapVal v,int n){if(i<0||i>=l->len)cap_stop("index",n);l->items[i]=v;}
static CapList*cap_ilist_new_filled(int64_t n,int64_t v,int l){(void)l;CapList*r=cap_list_new();for(int64_t i=0;i<n;i++)cap_ilist_push(r,v);return r;}
#define CAP_OV(name,fn) static int64_t name(int64_t a,int64_t b,int l){int64_t r;if(fn(a,b,&r))cap_stop("overflow",l);return r;}
CAP_OV(cap_add,__builtin_add_overflow) CAP_OV(cap_sub,__builtin_sub_overflow) CAP_OV(cap_mul,__builtin_mul_overflow)
static int64_t cap_div(int64_t a,int64_t b,int l){if(b==0||(a==INT64_MIN&&b==-1))cap_stop("division",l);return a/b;}
static int64_t cap_mod(int64_t a,int64_t b,int l){if(b==0)cap_stop("division",l);return b==-1?0:a%b;}
static int64_t cap_neg(int64_t a,int l){if(a==INT64_MIN)cap_stop("overflow",l);return -a;}
static int64_t cap_shl(int64_t a,int64_t n,int l){if(n<0||n>63)cap_stop("shift",l);int64_t r=(int64_t)((uint64_t)a<<n);if((r>>n)!=a)cap_stop("overflow",l);return r;}
static int64_t cap_sar(int64_t a,int64_t n,int l){if(n<0||n>63)cap_stop("shift",l);return a>>n;}
static int64_t cap_shr(int64_t a,int64_t n,int l){if(n<0||n>63)cap_stop("shift",l);return (int64_t)((uint64_t)a>>n);}
static int64_t cap_wrapping_mul(int64_t a,int64_t b){return (int64_t)((uint64_t)a*(uint64_t)b);}
/* "proved" forms: the compiler showed the check cannot fail; checked anyway. */
#define cap_list_get_proved cap_list_get
#define cap_add_proved cap_add
#define cap_sub_proved cap_sub
#define cap_mul_proved cap_mul
#define cap_div_proved cap_div
#define cap_mod_proved cap_mod
#define cap_neg_proved cap_neg
#define cap_shl_proved cap_shl
#define cap_sar_proved cap_sar
#define cap_shr_proved cap_shr
#define cap_gc_wb(x) ((void)(x))
#define CAP_LIT(s,n) (s)
static char cap_text[65536];static size_t cap_text_at;
static CapStr cap_keep(const char*a,const char*b){size_t n=strlen(a)+strlen(b)+1;if(n>4096)cap_stop("text",0);if(cap_text_at+n>sizeof cap_text)cap_text_at=0;char*p=cap_text+cap_text_at;cap_text_at+=n;strcpy(p,a);strcat(p,b);return p;}
static CapStr cap_int_to_str(int64_t v){char t[32];snprintf(t,sizeof t,"%lld",(long long)v);return cap_keep(t,"");}
static CapStr cap_str_concat(CapStr a,CapStr b,int l){(void)l;return cap_keep(a,b);}
static int64_t cap_str_at(CapStr s,int64_t i,int l){if(i<0||(uint64_t)i>=strlen(s))cap_stop("text index",l);return (unsigned char)s[i];}
#define cap_str_at_proved cap_str_at
static void cap_println(CapStr s){puts(s);}
static CapStr cap_escape_log(CapStr s){return s;} /* the traces print only digits and names from this source */
static void cap_gc_init_barriered(void){} static void cap_gc_root(void**p){(void)p;} /* nothing is ever collected; globals are made again after each reset */ static void cap_preopens_init(void){}
static int cap_argc;static char**cap_argv;static const char*const*cap_files;
static int cap_main_status(int64_t v,int l){if(v<0||v>255)cap_stop("status",l);return (int)v;}
#endif
