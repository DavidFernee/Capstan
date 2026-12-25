/* Keel K7 graphics host for Linux. One process owns the device for its whole
 * life. A client holds a connected socket and nothing else: the descriptor IS
 * the capability, with rights and a byte budget fixed by whoever launched the
 * host. Bulk data travels in sealed memfds, so it is validated in place, once,
 * and cannot change between the check and the upload.
 *
 *   k7-host preview-mesa|require-gpu FD:RIGHTS:MEGABYTES ...
 */
#define _GNU_SOURCE
#include "k7.h"
#include <EGL/egl.h>
#include <EGL/eglext.h>
#include <GLES3/gl3.h>
#include <errno.h>
#include <fcntl.h>
#include <linux/audit.h>
#include <linux/filter.h>
#include <linux/seccomp.h>
#include <poll.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mman.h>
#include <sys/prctl.h>
#include <sys/resource.h>
#include <sys/socket.h>
#include <sys/stat.h>
#include <sys/syscall.h>
#include <unistd.h>
#ifndef __x86_64__
#error "the sandbox filter is written for x86-64 Linux"
#endif
enum{OP_HELLO=1,OP_PACK,OP_TARGET,OP_RELEASE,OP_SUBMIT,OP_POLL,OP_READ,OP_STATS,OP_FAULT,OP_ATTENUATE,OP_PROFILE};
typedef struct{uint32_t magic,op;uint64_t serial;}head;                         /* 16 bytes */
typedef struct{uint32_t magic,op;uint64_t serial;int32_t status;uint32_t epoch;}rhead; /* 24 bytes */
typedef struct{int fd,sess;}chan;
static EGLDisplay dp;static EGLConfig cf;static EGLContext cx;static int robust,tier;
typedef GLenum(*resetfn)(void);static resetfn getreset;
static int has(const char*l,const char*n){size_t k=strlen(n);for(const char*p=l;p&&(p=strstr(p,n));p+=k)if((p==l||p[-1]==' ')&&(p[k]==0||p[k]==' '))return 1;return 0;}
static int context(void){
    EGLint a[]={EGL_CONTEXT_MAJOR_VERSION,3,EGL_NONE,0,0,0,EGL_NONE};
    if(robust){a[2]=EGL_CONTEXT_OPENGL_ROBUST_ACCESS_EXT;a[3]=EGL_TRUE;a[4]=EGL_CONTEXT_OPENGL_RESET_NOTIFICATION_STRATEGY_EXT;a[5]=EGL_LOSE_CONTEXT_ON_RESET_EXT;}
    cx=eglCreateContext(dp,cf,EGL_NO_CONTEXT,a);return cx!=EGL_NO_CONTEXT&&eglMakeCurrent(dp,EGL_NO_SURFACE,EGL_NO_SURFACE,cx);
}
static int bring_up(void){
    dp=eglGetDisplay(EGL_DEFAULT_DISPLAY);if(!dp||!eglInitialize(dp,0,0)||!eglBindAPI(EGL_OPENGL_ES_API))return 0;
    const char*x=eglQueryString(dp,EGL_EXTENSIONS);robust=has(x,"EGL_EXT_create_context_robustness");
    if(!has(x,"EGL_KHR_surfaceless_context"))return 0;
    EGLint a[]={EGL_RENDERABLE_TYPE,EGL_OPENGL_ES3_BIT,EGL_SURFACE_TYPE,0,EGL_NONE},n=0;
    if(!eglChooseConfig(dp,a,&cf,1,&n)||n<1||!context())return 0;
    getreset=(resetfn)eglGetProcAddress("glGetGraphicsResetStatusEXT");return 1;
}
/* Every path into device loss comes here: the reset status after a submit, a
 * failed call, or an injected fault. All handles die before a new context. */
static int recover(void){
    k7_dev_forget();eglMakeCurrent(dp,EGL_NO_SURFACE,EGL_NO_SURFACE,EGL_NO_CONTEXT);eglDestroyContext(dp,cx);
    return context()&&k7_dev_open(tier,0)==K7_OK;
}
static int sandbox(void){
    struct rlimit core={0,0},as={8ull<<30,8ull<<30},nf={64,64};setrlimit(RLIMIT_CORE,&core);setrlimit(RLIMIT_AS,&as);setrlimit(RLIMIT_NOFILE,&nf);
    if(prctl(PR_SET_DUMPABLE,0)||prctl(PR_SET_NO_NEW_PRIVS,1,0,0,0))return 0;
    /* Allow list. Anything else fails with EPERM; the calls an attacker would
     * want first end the process. A hardware driver also needs ioctl. */
    static const int ok[]={SYS_read,SYS_write,SYS_recvmsg,SYS_sendmsg,SYS_poll,SYS_ppoll,SYS_close,SYS_fstat,SYS_newfstatat,SYS_fcntl,SYS_lseek,SYS_mmap,SYS_munmap,SYS_mremap,SYS_mprotect,SYS_madvise,SYS_brk,
        SYS_futex,SYS_sched_yield,SYS_sched_getaffinity,SYS_nanosleep,SYS_clock_nanosleep,SYS_clock_gettime,SYS_gettid,SYS_getpid,SYS_rt_sigaction,SYS_rt_sigprocmask,SYS_rt_sigreturn,SYS_exit,SYS_exit_group,SYS_getrandom,SYS_restart_syscall,SYS_rseq,SYS_membarrier};
    static const int kill[]={SYS_execve,SYS_execveat,SYS_ptrace,SYS_fork,SYS_vfork,SYS_socket,SYS_connect,SYS_bind,SYS_process_vm_readv,SYS_process_vm_writev,SYS_bpf,SYS_init_module,SYS_mount,SYS_setns,SYS_unshare,SYS_kill,SYS_tkill};
    struct sock_filter f[160];int n=0;
#define I(...) f[n++]=(struct sock_filter)__VA_ARGS__
    I(BPF_STMT(BPF_LD|BPF_W|BPF_ABS,offsetof(struct seccomp_data,arch)));I(BPF_JUMP(BPF_JMP|BPF_JEQ|BPF_K,AUDIT_ARCH_X86_64,1,0));I(BPF_STMT(BPF_RET|BPF_K,SECCOMP_RET_KILL_PROCESS));
    I(BPF_STMT(BPF_LD|BPF_W|BPF_ABS,offsetof(struct seccomp_data,nr)));I(BPF_JUMP(BPF_JMP|BPF_JGE|BPF_K,0x40000000u,0,1));I(BPF_STMT(BPF_RET|BPF_K,SECCOMP_RET_KILL_PROCESS));
    for(unsigned i=0;i<sizeof ok/sizeof*ok;i++){I(BPF_JUMP(BPF_JMP|BPF_JEQ|BPF_K,(unsigned)ok[i],0,1));I(BPF_STMT(BPF_RET|BPF_K,SECCOMP_RET_ALLOW));}
    if(tier){I(BPF_JUMP(BPF_JMP|BPF_JEQ|BPF_K,SYS_ioctl,0,1));I(BPF_STMT(BPF_RET|BPF_K,SECCOMP_RET_ALLOW));}
    for(unsigned i=0;i<sizeof kill/sizeof*kill;i++){I(BPF_JUMP(BPF_JMP|BPF_JEQ|BPF_K,(unsigned)kill[i],0,1));I(BPF_STMT(BPF_RET|BPF_K,SECCOMP_RET_KILL_PROCESS));}
    I(BPF_STMT(BPF_RET|BPF_K,SECCOMP_RET_ERRNO|EPERM));
    struct sock_fprog p={(unsigned short)n,f};
    /* TSYNC: driver threads that already exist are confined too. */
    return syscall(SYS_seccomp,SECCOMP_SET_MODE_FILTER,SECCOMP_FILTER_FLAG_TSYNC,&p)==0;
}
static void*map(int fd,int seals,int writable,size_t max,size_t*n){
    struct stat s;int have=fcntl(fd,F_GET_SEALS);
    if(have<0||(have&seals)!=seals||fstat(fd,&s)||s.st_size<=0||(uint64_t)s.st_size>max)return NULL;
    void*p=mmap(NULL,(size_t)s.st_size,writable?PROT_READ|PROT_WRITE:PROT_READ,MAP_SHARED,fd,0);if(p==MAP_FAILED)return NULL;*n=(size_t)s.st_size;return p;
}
/* Returns 0 to drop the channel: malformed traffic is not negotiated with. */
static int serve(chan*c){
    static uint8_t in[sizeof(k7_frame)+64];uint8_t cb[CMSG_SPACE(sizeof(int)*4)];struct iovec io={in,sizeof in};struct msghdr m={0};m.msg_iov=&io;m.msg_iovlen=1;m.msg_control=cb;m.msg_controllen=sizeof cb;
    ssize_t got=recvmsg(c->fd,&m,MSG_DONTWAIT|MSG_CMSG_CLOEXEC);if(got<0)return errno==EAGAIN||errno==EINTR;
    int fd=-1,extra=0;for(struct cmsghdr*h=CMSG_FIRSTHDR(&m);h;h=CMSG_NXTHDR(&m,h))if(h->cmsg_level==SOL_SOCKET&&h->cmsg_type==SCM_RIGHTS){size_t k=(h->cmsg_len-CMSG_LEN(0))/sizeof(int);for(size_t i=0;i<k;i++){int v;memcpy(&v,CMSG_DATA(h)+i*sizeof v,sizeof v);if(fd<0)fd=v;else{close(v);extra=1;}}}
    head h;if(got<(ssize_t)sizeof h||(m.msg_flags&(MSG_TRUNC|MSG_CTRUNC))||extra)goto bad;
    memcpy(&h,in,sizeof h);if(h.magic!=0x51523757u)goto bad;
    const uint8_t*b=in+sizeof h;size_t bn=(size_t)got-sizeof h;
    struct{rhead h;uint8_t b[256];}o;memset(&o,0,sizeof o);size_t on=0;int st=K7_E_ARG,s=c->sess;
    uint32_t w[8];memset(w,0,sizeof w);
#define WANT(n,f) if(bn!=(n)||(fd>=0)!=(f))goto bad;if((n)<=sizeof w&&(n))memcpy(w,b,(n))
    switch(h.op){
    case OP_HELLO:{WANT(0,0);const char*r=(const char*)glGetString(GL_RENDERER);snprintf((char*)o.b,128,"%s",r?r:"");on=128;st=K7_OK;break;}
    case OP_PACK:{WANT(0,1);size_t n=0;void*p=map(fd,F_SEAL_WRITE|F_SEAL_SHRINK|F_SEAL_GROW|F_SEAL_SEAL,0,K7_MAX_PACK,&n);if(!p){st=K7_E_FORMAT;break;}
        uint32_t r=0;st=k7_pack_create(s,p,n,&r);munmap(p,n);memcpy(o.b,&r,4);on=4;break;}
    case OP_TARGET:{WANT(12,0);uint32_t r=0;st=k7_target_create(s,w[0],w[1],w[2],&r);memcpy(o.b,&r,4);on=4;break;}
    case OP_RELEASE:WANT(4,0);st=k7_release(s,w[0]);break;
    case OP_SUBMIT:{if(fd>=0||bn!=sizeof(k7_frame))goto bad;k7_frame f;memcpy(&f,b,sizeof f);uint64_t e=0;k7_timing t;memset(&t,0,sizeof t);st=k7_submit(s,&f,&e,&t);
        if(st==K7_E_DEVICE||(st==K7_OK&&getreset&&getreset()!=GL_NO_ERROR)){if(!recover())return -1;st=K7_E_LOST;e=0;}
        memcpy(o.b,&e,8);memcpy(o.b+8,&t,sizeof t);on=8+sizeof t;break;}
    case OP_POLL:{WANT(12,0);uint64_t e;memcpy(&e,b,8);if(w[2]>50){st=K7_E_ARG;break;}st=k7_poll(s,e,w[2]*1000000ull);break;}
    case OP_READ:{WANT(12,1);uint64_t e;memcpy(&e,b+4,8);size_t n=0;uint8_t*p=map(fd,F_SEAL_SHRINK|F_SEAL_GROW,1,(size_t)K7_MAX_PIXELS*4,&n);if(!p){st=K7_E_ARG;break;}st=k7_read(s,w[0],e,p,n);munmap(p,n);break;}
    case OP_STATS:{WANT(0,0);k7_stats q;k7_get_stats(&q);memcpy(o.b,&q,sizeof q);on=sizeof q;st=K7_OK;break;}
    case OP_ATTENUATE:WANT(4,0);st=k7_session_attenuate(s,w[0]);break;
    case OP_PROFILE:WANT(4,0);k7_dev_profile(w[0]==1);st=K7_OK;break;
    case OP_FAULT:{WANT(0,0);/* the fault right is granted by the launcher to test channels only */
        if(!k7_has_right(s,K7_R_FAULT)){st=K7_E_RIGHTS;break;}if(!recover())return -1;st=K7_OK;break;}
    default:goto bad;}
    if(fd>=0)close(fd);
    k7_stats q;k7_get_stats(&q);o.h=(rhead){0x53523757u,h.op,h.serial,st,q.epoch};
    {struct iovec r={&o,sizeof o.h+on};struct msghdr rm={0};rm.msg_iov=&r;rm.msg_iovlen=1;ssize_t k=sendmsg(c->fd,&rm,MSG_DONTWAIT|MSG_NOSIGNAL);return k==(ssize_t)r.iov_len;}
bad:if(fd>=0)close(fd);return 0;
}
int main(int ac,char**av){
    if(ac<3||ac>2+K7_MAX_SESS)return 64;
    tier=!strcmp(av[1],"require-gpu");if(!tier&&strcmp(av[1],"preview-mesa"))return 64;
    int probe=getenv("K7_SANDBOX_PROBE")?atoi(getenv("K7_SANDBOX_PROBE")):0;
    if(!tier)setenv("LIBGL_ALWAYS_SOFTWARE","1",1);setenv("EGL_PLATFORM","surfaceless",1);setenv("MESA_SHADER_CACHE_DISABLE","true",1);
    chan c[K7_MAX_SESS];int n=0;unsigned rights[K7_MAX_SESS],mb[K7_MAX_SESS];
    for(int i=2;i<ac;i++){int fd;char z;if(sscanf(av[i],"%d:%u:%u%c",&fd,&rights[n],&mb[n],&z)!=3||fd<3)return 64;c[n++].fd=fd;}
    /* Drop every inherited descriptor that is not a channel. */
    for(int fd=3;fd<1024;fd++){int keep=0;for(int i=0;i<n;i++)keep|=c[i].fd==fd;if(!keep)close(fd);}
    if(!bring_up()){fprintf(stderr,"K7: no usable GLES 3 device\n");return 69;}
    const char*r=(const char*)glGetString(GL_RENDERER);
    if(tier&&(!r||strstr(r,"llvmpipe")||strstr(r,"softpipe")||strstr(r,"SwiftShader"))){fprintf(stderr,"K7: require-gpu refused, renderer is %s\n",r?r:"unknown");return 69;}
    if(k7_dev_open(tier,0)!=K7_OK){fprintf(stderr,"K7: %s\n",k7_dev_error());return 69;}
    for(int i=0;i<n;i++)if((c[i].sess=k7_session_open(rights[i],(uint64_t)mb[i]<<20))<0)return 64;
    if(!sandbox()){fprintf(stderr,"K7: sandbox refused, not serving\n");return 70;}
    if(probe==1){int f=open("/etc/passwd",O_RDONLY);_exit(f<0&&errno==EPERM?0:1);}
    if(probe==2){char*const a[]={"/bin/true",NULL};execv(a[0],a);_exit(1);}
    if(probe==3){socket(AF_INET,SOCK_STREAM,0);_exit(1);}
    for(;;){struct pollfd p[K7_MAX_SESS];int live=0;for(int i=0;i<n;i++){p[i].fd=c[i].fd;p[i].events=POLLIN;p[i].revents=0;live+=c[i].fd>=0;}
        if(!live)break;if(poll(p,(nfds_t)n,-1)<0){if(errno==EINTR)continue;return 71;}
        /* One message per channel per turn: a busy client cannot starve another. */
        for(int i=0;i<n;i++)if(c[i].fd>=0&&p[i].revents){int k=p[i].revents&POLLIN?serve(&c[i]):0;if(k<0){fprintf(stderr,"K7: device could not be restored: %s\n",k7_dev_error());return 72;}if(!k){close(c[i].fd);c[i].fd=-1;k7_session_close(c[i].sess);}}}
    k7_dev_close();return 0;
}
