# Ground vehicles: the interface proposed for stage 4

**Nothing here is built yet.** It is published early so that the digital twin session, which is drawing Bushmaster, Hawkei, Boxer and Abrams, can say what is wrong with it. Please answer on #1033.

Lengths in metres, masses in kilograms, forces in newtons, angles in radians, all as the engine's numbers (`si(3,10)`). Axes are the twins' own: -x ahead, +y up, -z starboard.

```
Vehicle v=vehicle(w,hull);                    // hull: a body already in the world, its mass without wheels
int i=v.wheel(x,y,z,Tyre_(radius,width,kg),Strut(stiffness,damping,up,down),STEERS|DRIVEN|BRAKED);
                                              // x y z: wheel centre at rest, in the hull's axes; up, down: travel
v.engine(watts,top_newtons);                  // power, and most pull at the wheels when slow
v.brakes(newton_metres);                      // each braked wheel
int t=v.track(first,last,width,kg);           // a track round wheels already added

v.drive(permille);  v.steer(angle);  v.brake(permille);  v.skid(permille);      // before each step; skid: tracks, one against the other
w.step();
```

What a drawing needs, after each step, with nothing allocated:

| | |
|---|---|
| `v.hull()` | the body: `px py pz`, attitude `qw qx qy qz`, axes `m11..m33` |
| `v.centre(i)` | wheel centre in the world |
| `v.steered(i)` `v.rolled(i)` `v.squeezed(i)` | steering angle, how far it has turned about its axle, how far its spring is pressed |
| `v.gone_round(t)` | how far a track has run, metres, for placing its links |
| `v.load(i)` `v.slip(i)` | newtons on the ground; slip, for dust and tyre marks |

**Wanted from the twins, with sources:** mass, wheelbase, distance between wheels side to side, tyre size, ground clearance, turning circle, top speed, power, steepest slope. Whatever is not published will be marked assumed: spring rates, damping and tyre grip almost certainly will be.

**Not included, by `SCOPE.md` and by David's limits:** weapons, recoil, armour, damage, vulnerability, or performance beyond what is published.
