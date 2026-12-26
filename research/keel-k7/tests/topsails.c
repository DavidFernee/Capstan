/* Every frame of Redoutable's topsails from one run: the cloth is carried from each to the next, and a copy of the program is made at each to write it.
 * usage: topsails FROM TO, in the directory of the packs; the same files as pack-c redclothN, which works each out from the beginning. */
#define main cap_pack_main
#include "pack_cloth.c"
#undef main
#include <fcntl.h>
#include <sys/wait.h>
#include <unistd.h>
/* tests/topsails.sh renames the two that take long, so that these stand in their place and work each out once. */
static cv_St_Hung*volatile hung_;static cv_St_Log_*volatile log_;
static cv_St_Hung*cv_fn_sails_hung(cv_St_Log_*g){return hung_?hung_:cv_fn_sails_hung_afresh(g);}
static cv_St_Log_*cv_fn_founder(int64_t rounds,int64_t hours){return log_?log_:cv_fn_founder_afresh(rounds,hours);}
int main(int c,char**v){
    if(c<3)return 2;int from=atoi(v[1]),to=atoi(v[2]),busy=0,bad=0,st;cap_gc_init_barriered();cap_init_globals();
    cv_St_Log_*volatile g=cv_fn_founder(cv_g_ROUNDS,12);log_=g;cv_St_Hung*volatile h=cv_fn_sails_hung(g);hung_=h;   /* here on the stack too, where the collector looks */
    for(int k=0;k<to;k++){cv_fn_hung_to(h,k);if(k<from)continue;if(busy>=2){wait(&st);bad|=st;busy--;}
        if(!fork()){char n[64],f[64];snprintf(n,sizeof n,"redcloth%d",k);snprintf(f,sizeof f,"%s.k7",n);int o=open(f,O_WRONLY|O_CREAT|O_TRUNC,0644);dup2(o,1);cap_argc=2;char*a[]={"pack",n,0};cap_argv=a;cap_files=cap_file_names;cap_preopens_init();int r=cap_main_status(cv_fn_main(),79000097);fflush(stdout);_exit(r);}busy++;}
    while(busy--){wait(&st);bad|=st;}return bad!=0;
}
