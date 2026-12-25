# Ground vehicles: the interface

Built, in `lib/vehicle.cap`. Lengths in metres, angles in radians, speeds in m/s, masses in kilograms: the engine's numbers (`si(3,10)`). Stiffness, damping, watts, newtons and torque: `science/real`'s (`q_int(35000)`). Axes are the twins' own: -x ahead, +y up, -z starboard.

```
Vehicle v=vehicle(w,hull);                    // hull: which body in the world, its mass without wheels, lying level
int i=v.wheel(x,y,z,tyre(radius,width,kg),stiffness,damping,up,down,STEERS|DRIVEN|BRAKED);
                                              // x y z: wheel centre at rest, from the hull's centre; up, down: travel
int t=v.track(first,last,kg);                 // a track round wheels already added; a side each, starboard first.
                                              // give its end wheels the flag RAISED: clear of the ground, bearing nothing until they meet something
v.engine(watts,newtons);  v.brakes(newton_metres);  v.air(square_metres);      // air: drag coefficient times front area
v.settle();  w.load();                        // springs set so that it stands as drawn; v.stands(i): wheel centre above the ground then

v.drive(share);  v.steer(angle);  v.brake(share);  v.skid(share);              // share of 1; steer + to port
v.act();  w.step();                           // each step, 480 a second or more
```

What a drawing needs after each step, with nothing allocated:

| | |
|---|---|
| `w.bodies[v.hull]` | the body: `x() y() z()`, axes `m11..m33` |
| `w.bodies[v.centre(i)]` | the wheel itself, steered and rolled |
| `v.steered(i)` `v.rolled(i)` `v.squeezed(i)` | steering angle, how far it has turned about its axle, how far its spring is pressed |
| `v.gone_round(t)` | how far a track has run, metres, for placing its links; `belting()` in `lib/rolling.cap` lays them round the wheels and on the ground, and may be copied |
| `v.wheels[i].tall` | how high the wheel's middle stands off the ground now: its radius less this is how far the tyre is pressed. `tyre_drawn()` in `lib/rolling.cap` draws a tyre so |
| `v.load(i)` `v.slip(i)` | newtons on the ground; slip speed, for dust and tyre marks |

Ground is a `Land` (heights on a square grid) or a slab. `tyre()` fills in ordinary road figures from the weight, all assumed: set `stiff`, `along`, `across`, `grip`, `relax` and `drag` where something is known.

**Wanted from the twins, with sources:** mass, wheelbase, distance between wheels side to side, tyre size, ground clearance, turning circle, top speed, power, steepest slope. Whatever is not published stays marked assumed.

**Not included, by `SCOPE.md` and by David's limits:** weapons, recoil, armour, damage, vulnerability, or performance beyond what is published.
