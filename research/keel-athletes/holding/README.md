# Grips and ready stances

How a bat, a racquet, a stick or a club is held, and how somebody stands to use it, said the same way for every sport.

```
Holding h=holding_of("a golf drive",GOLF_CLUB,LEFT_SIDE,0,740);       which side is in front; when they are ready, and when the club is at its top, ms
h.held_by(Grip{...},Grip{...});                                    where each hand goes on the handle
h.wants(FRONT_KNEE,AT_READY,14,29,"who measured it");              a published range
h.takes(movement);                                                 the movement now holds it so
h.measured(body,played(body,movement));                            every range, beside what this body does
```

- `holding.cap`: what every sport shares. A grip is four numbers for each hand: how far round the handle the palm is, how far the fingers slant across it, how far up from the end the hand is, and how firmly it holds. The arms, elbows and wrists follow from that, so a sport writes no arm code. A range needs its source: `wants` drops one that has none.
- `three.cap`: the golf club, the baseball bat and the hockey stick, right-handed, one stroke each. These are the grip, the stance and the stroke, and not the games.
- `programs/holding_checks.cap`: a woman and a man of different heights make each stroke, and every range, wrist and hand is measured.
- `programs/settle.cap`: finds where a bat or club can go in hands that hold it as the grip says. It takes minutes, and is run only when a grip or stance changes.
- `programs/dummy.cap`: a jointed wooden figure at six moments of a stroke, from two sides, for a quick look.

Tennis and cricket put their own grips in their own folders, through the same `Holding`. How the fingers close round the handle belongs to Keel's hands.

## Where the numbers come from

"Coaching" means that nobody seems to have measured it, so what coaches teach is used. Papers marked "(not read in full)" were read as an abstract, or as another paper reports them.

| What | Taken from |
|---|---|
| Golf, ready: knees bent about 21° and 24°, hips 34° and 37°, trunk leaning 41°, weight nearly even | Kim and others 2018, [J Sports Sci Med 17(4):589](https://pmc.ncbi.nlm.nih.gov/articles/PMC6243633/) |
| Golf, ready: heels about 400 mm apart | [Kim and others 2022](https://doi.org/10.1038/s41598-022-27160-4) |
| Golf grip: two knuckles of the left hand showing, both Vs towards the right shoulder, 12 to 25 mm of handle past the hand, right little finger over the left hand, held at four or five out of ten | Coaching: Golf Monthly, Tappers Golf |
| Baseball, ready: knees a little bent, weight on the balls of the feet, hands near the back shoulder | Coaching: Batting Fundamentals |
| Baseball grip: in the fingers, with the door-knocking knuckles in one line | Coaching: Little League, Batting Fundamentals |
| Baseball, at the ball: back elbow bent about 78° | [Dowling and Fleisig 2016](https://doi.org/10.1080/14763141.2016.1159320) (not read in full), found through PubMed |
| Baseball: the front foot comes down about 850 mm ahead | [Welch and others 1995](https://doi.org/10.2519/jospt.1995.22.5.193) (not read in full), found through PubMed |
| Hockey grip: left hand at the very top, both Vs down the edge of the stick | Coaching: England Hockey, Field Hockey BC |
| Hockey, at the ball: front knee bent 30° to 51° | Chivers and Elliott 1987 (not read in full), as López de Subijana 2010 gives it; Feeley and others 2019, [PMC6863666](https://pmc.ncbi.nlm.nih.gov/articles/PMC6863666/) |
| Hockey, at the ball: right wrist at 0.38 of height | [Brétigny and others 2008](https://doi.org/10.1123/jab.24.3.215) (not read in full), found through PubMed |

The wrist limits in the checks (70° back or forward, 40° to the little finger, 30° to the thumb) are round figures for a healthy wrist, chosen here and not taken from one paper. The ranges without a spread in their source were given one by us; the text beside each in `three.cap` says so.

**What is not right yet.** The three strokes meet the ball at 11 to 17 m/s as they are written, which is slow. Played through `does`, a trained batter reaches about 26 (a woman) and 30 m/s (a man) with a baseball bat, near the 31 m/s measured in professionals, but gets there by swinging down in about half the time a real player takes, because the wrists here do not yet hold back and let go late as theirs do. The drawn fingers do not close round the handle yet: that waits for Keel's hands. A loose shirt can hang over an arm that is held close in front of it, as a golfer's front arm is when standing ready: the clothes do not yet know that the arm belongs outside.
