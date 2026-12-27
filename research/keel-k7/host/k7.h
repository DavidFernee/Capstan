/* Keel K7 graphics core: one implementation for the native host service
 * (EGL/GLES 3) and for WebAssembly (WebGL 2). No GL name, pointer, shader
 * source or byte offset ever crosses this interface. */
#ifndef K7_H
#define K7_H
#include <stdint.h>
#include <stddef.h>

enum { K7_OK=0, K7_E_FORMAT=-1, K7_E_BUDGET=-2, K7_E_HANDLE=-3, K7_E_RIGHTS=-4,
       K7_E_BUSY=-5, K7_E_LOST=-6, K7_E_DEVICE=-7, K7_E_ARG=-8, K7_E_PENDING=-9, K7_E_EXHAUSTED=-10 };
/* Rights are fixed when a channel is created and can only be reduced. */
enum { K7_R_UPLOAD=1, K7_R_TARGET=2, K7_R_SUBMIT=4, K7_R_READBACK=8, K7_R_FAULT=16, K7_R_ALL=31 };

#define K7_MAX_PACK   (40u<<20)
#define K7_MAX_MESH   256
#define K7_MAX_VIEW   4
#define K7_MAX_DRAW   96
#define K7_MAX_SLOT   256
#define K7_MAX_SESS   8
#define K7_IN_FLIGHT  2
#define K7_MAX_DIM    4096
#define K7_MAX_PIXELS (8u<<20)
#define K7_AGGREGATE  (1400ull<<20)
#define K7_FRAME_TRIS 5500000u

/* stray: 0 for a mesh as it was made. A mesh with a stray is the one before it again in fewer triangles, and says how far it strays from the first,
 * in the units of the pack; one after another they stray further. */
typedef struct { uint32_t nv,ni,voff,ioff; int32_t lo[3],hi[3]; uint32_t stray; } k7_mesh;
typedef struct { uint32_t scene,nmesh,nview,nv,ni,bytes,soup,tris; k7_mesh mesh[K7_MAX_MESH]; int32_t view[K7_MAX_VIEW][24]; } k7_pack;
/* Pure validation, no allocation, no GL. The pack must be complete and canonical. */
int k7_admit(const uint8_t *p, size_t n, k7_pack *out);
int k7_view_ok(const int32_t v[24]);

/* sway 0: fixed. 1: rides the waves with the view's heel. 2: the same, sails shaking.
 * 4: a vessel under way that stands level; pitch is her speed in mm/s, and the one that looms largest leaves a wake.
 * The LAST draw of a frame is its ship. If it is 1 with 1 in its high half, the flags in it stream as the wind felt aboard takes them. 3: attached to the ship; position and angles
 * are in the ship's own axes, so crew and gear move with the deck.
 * 5: a sail on its way up or down, in the axes of the ship, swung by y millidegrees about a mast at x: pitch is how far its head is below its hoisted place, mm; roll its
 * foot * 200 + its head, decimetres; heading how far it goes aft for each metre up, mm. What is at the foot stays where it is.
 * A sail with a gaff has z too: the slope of its gaff when it is up * 1024 + how much less it slopes now, thousandths.
 * The high half of its sway, if it is not 0, is 1 + 1024 - the side it is set on: 1024 as its pack has it, -1024 the same sail seen in a glass, on the other side of the ship.
 * 6: a taut line aboard, from x,y,z to heading,pitch,roll, both in mm in the ship's axes. Its pack is the unit strand.
 * 7: smoke or thrown water, drawn last and seen through (shaders/smoke.vert). x,y,z,heading is where the ship lay when it was made, and pitch how long
 * ago that was, hundredths of a second. Its pack is small squares, one to a puff, whose colour says which puff and when it begins. It throws no shadow.
 * 8: slack rope (lib/physics/bight), its bones where they would be if the ship lay still. What of it is within her sides rolls with her; what is beyond them does not.
 * K7_SPAN + sag (mm, to 20,000): a line from a point on the ship to a fixed point
 * ashore. x,y,z is the shore end; heading,pitch,roll carry the ship end in mm in the
 * ship's axes. Its pack is a unit strand along +X, 0 to 1000 mm. */
#define K7_SPAN 256
/* A living thing: 13 bones, each three rows of a 3x3 in 16384ths followed by a shift in mm, in the axes of its draw,
 * then how hard each of 16 muscles pulls, in 1024ths. Capstan works them out (lib/motion/skeleton, lib/people/skin).
 * Thirteen more are the muscles of the face (lib/people/expression). The draw names its pose in the high half of sway: (index + 1) << 16. The pack is in 1/40 mm, and its vertices carry
 * two bones, a muscle with how far it can lift them (0-15 mm), and a weight in place of uv. */
#define K7_MAX_POSE 32
#define K7_MAX_PRESS 20
#define K7_MUSCLES 16
#define K7_FACE 13
#define K7_BONES 13
#define K7_ROPE 13 /* the places a length of slack rope hangs by, and how far apart it was laid down, m: LINKS + 1 and LINK_ in lib/physics/bight.cap */
#define K7_ROPE_LINK .130f
#define K7_HANDS 2 /* left, right: where a hand that holds something has it, in the same terms as a bone, and how far its fingers
                      have closed, 1 to 1024, or are stretched open, to -1024. 0: it goes with its forearm, and hangs as it was modelled. */
typedef struct { int32_t bone[K7_BONES][3][4], muscle[K7_MUSCLES], face[K7_FACE], hand[K7_HANDS][3][4], closed[K7_HANDS]; } k7_pose;
typedef struct { uint32_t pack; int32_t x,y,z,heading; uint32_t sway; int32_t pitch,roll; } k7_draw;
typedef struct { uint32_t target, time_ms; int32_t view[24]; uint32_t ndraw; k7_draw draw[K7_MAX_DRAW]; uint32_t npose; k7_pose pose[K7_MAX_POSE];
    uint32_t npress; int32_t press[K7_MAX_PRESS][12]; } k7_frame; /* ropes of the ship that are held or stood on, in her own axes (lib/ships/touch): where, how far
                      to the next fastening behind; along the rope in 16384ths, how far to the next before; how far it gives, and
                      arc<<18|core<<12|reach. Millimetres. */
int k7_frame_ok(const k7_frame *f);

typedef struct { uint64_t bytes, peak; uint32_t epoch, live, frames, uploads, compiles, sky_bakes, losses; } k7_stats;
typedef struct { uint32_t draws, tris, culled; double cpu_ms, ms[8]; } k7_timing; /* ms: sky ocean shadow reflect depth+ao main post total */

/* tier 0: software preview; 1: hardware. present: draw frames to framebuffer 0. */
int  k7_dev_ask(int tier, int i);   /* ask for program i ahead of opening; K7_E_ARG past the last */
int  k7_dev_asked(int i);           /* 1 once it is made, or if the driver cannot tell without waiting */
void k7_dev_upto(int k);             /* stop each frame after part k of nine; negative: draw all of it */
int  k7_dev_sky(void);               /* 1 once the sky is finished */
int  k7_dev_open(int tier, int present);
void k7_dev_screen(int w, int h); /* a window's own size, when the picture is drawn at another */
void k7_dev_close(void);
void k7_dev_forget(void);          /* context is gone: drop names without GL calls */
int  k7_dev_lost(void);            /* mark lost; every handle dies at once */
const char *k7_dev_error(void);
/* Where the sea is not as the wind has it: n by n pairs of height, mm, and whiteness, 0 to 255, about a middle and half a side in mm. NULL: nowhere. */
int  k7_dev_swell(const int32_t *map, int n, int32_t x, int32_t z, int32_t half);
void k7_dev_profile(int on);       /* finish between passes, for per-pass timing */

int  k7_session_open(uint32_t rights, uint64_t budget);
int  k7_has_right(int s, uint32_t right);
int  k7_session_attenuate(int s, uint32_t keep);
void k7_session_close(int s);
int  k7_pack_create(int s, const uint8_t *p, size_t n, uint32_t *h);
int  k7_target_create(int s, uint32_t w, uint32_t h, uint32_t samples, uint32_t *out);
int  k7_release(int s, uint32_t h);
int  k7_submit(int s, const k7_frame *f, uint64_t *fence, k7_timing *t);
int  k7_poll(int s, uint64_t fence, uint64_t timeout_ns);      /* OK or PENDING */
/* Copies a completed frame, top row first. dst must hold w*h*4 bytes. */
int  k7_read(int s, uint32_t target, uint64_t fence, uint8_t *dst, size_t n);
void k7_get_stats(k7_stats *out);
#endif
