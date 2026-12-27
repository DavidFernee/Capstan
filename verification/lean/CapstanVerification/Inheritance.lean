/-!
The two safety statements of the inheritance design (`docs/proposals/INHERITANCE-V0.1.md`, section 6,
item 7), for a small language with the rules of that design.

A child holds its parent as an object of its own. A child that guards something must be the only one to
hold it: otherwise somebody else could change the parent behind the child's back. The statements are:

1. `parent_is_private`: in every state that an accepted program reaches, a reference to the parent inside a
   guarding child is one that the child's own file handed on with `c as P`, or `self` in a running method
   that does not keep `self`. (`handed_on_inside`: only code in the child's file hands it on.)
2. `types_are_exact`: a variable, field or `self` declared as a `P` holds an object made as a `P`, never as a
   child of it, and the reverse. So nothing turns one into the other.

What the model leaves out makes it accept more, not less: it lets any code read and write a parent's fields and
call any method that does not keep `self`, whether offered or not. It has no lists or closures of their own:
both are objects with fields here, and storing in a list or capturing is writing a field. It has no
generics, interfaces or actors. It is about the rules, and does not show that the compiler's checker follows
them.
-/

namespace CapstanVerification.Inheritance

abbrev Class := Nat
abbrev Var := Nat
abbrev Addr := Nat
abbrev File := Nat

/-! ### Programs -/

structure ClassDecl where
  parent : Option Class
  /-- The child has a private field or is opaque. -/
  guarded : Bool
  file : File
  /-- The type of each field. -/
  fields : Nat → Option Class

/-- `self`, or a variable. -/
inductive Base where
  | self
  | var (x : Var)
  deriving DecidableEq

/-- `base as P1 as P2 ...`, `up` levels up. -/
structure Place where
  base : Base
  up : Nat

/-- One step of a function's body. The parent of a new object is a value without a name, so each running
function has one place for such a value: `new`, `extend`, `make` and `build` fill or use it and `name` ends it. -/
inductive Instr where
  /-- `x = pl` -/
  | copy (x : Var) (pl : Place)
  /-- `x = pl.f` -/
  | get (x : Var) (pl : Place) (f : Nat)
  /-- `pl.f = y` -/
  | set (pl : Place) (f : Nat) (y : Var)
  /-- `(pl as P) = y` -/
  | setParent (pl : Place) (y : Var)
  /-- `x = pl.m(args)`, or without a result -/
  | call (x : Option Var) (pl : Place) (m : Nat) (args : List Var)
  /-- `x = m(args)`, or without a result -/
  | callFn (x : Option Var) (m : Nat) (args : List Var)
  /-- `new K{fields}` -/
  | new (k : Class) (init : Nat → Option Var)
  /-- `new K{P: (the unnamed value), fields}` -/
  | extend (k : Class) (init : Nat → Option Var)
  /-- `new K{P: y, fields}`, the parent being a value that has a name -/
  | extendNamed (k : Class) (init : Nat → Option Var) (y : Var)
  /-- `m(args)` for the unnamed value, `m` being a maker -/
  | make (m : Nat) (args : List Var)
  /-- `(the unnamed value).m(args)`, giving the same value back -/
  | build (up : Nat) (m : Nat) (args : List Var)
  /-- `x = (the unnamed value)` -/
  | name (x : Var)
  | ret (pl : Place)
  /-- `return (the unnamed value)` -/
  | retNew
  /-- Return without a value. `return self` in a method with result `Self` is this: the caller has the value. -/
  | retNone

structure Method where
  /-- The class of `self`; a function has none. -/
  owner : Option Class
  file : File
  params : List Class
  result : Option Class
  vars : Var → Class
  /-- The ways through the body. Conditions and loops choose between them, so there may be infinitely many. -/
  paths : List Instr → Prop

structure Program where
  cls : Class → ClassDecl
  meth : Nat → Method

/-! ### Running -/

/-- A reference. `handed` is a mark for the statements, which running a program never looks at: for each guarding
child passed on the way to the object, the file of the code that went past it, and that child. -/
structure Val where
  addr : Addr
  handed : List (File × Addr)

structure Obj where
  cls : Class
  parent : Option Addr
  fld : Nat → Option Val

abbrev Heap := Addr → Option Obj

/-- Where the caller wants the result. -/
inductive Dst where
  | drop
  | var (x : Var)
  | unnamed

structure Frame where
  m : Nat
  code : List Instr
  env : Var → Option Val
  self : Option Val
  /-- The value without a name. -/
  acc : Option Addr
  dst : Dst

structure State where
  heap : Heap
  next : Addr
  /-- The running function first. -/
  stack : List Frame

def par (h : Heap) (a : Addr) : Option Addr := (h a).bind Obj.parent

/-- `k` levels up from an object. -/
def up (h : Heap) : Addr → Nat → Option Addr
  | a, 0 => some a
  | a, k + 1 => (par h a).bind fun p => up h p k

/-- `b` is a guarding child, declared in the file `F`. -/
def Guards (P : Program) (h : Heap) (b : Addr) (F : File) : Prop :=
  ∃ o, h b = some o ∧ (P.cls o.cls).guarded = true ∧ (P.cls o.cls).file = F

def guards (P : Program) (h : Heap) (b : Addr) : Bool :=
  match h b with
  | none => false
  | some o => (P.cls o.cls).guarded

/-- The guarding children passed in going `k` levels up. -/
def passed (P : Program) (h : Heap) (a : Addr) (k : Nat) : List Addr :=
  (List.range k).filterMap fun i => (up h a i).filter (guards P h)

def baseVal (fr : Frame) : Base → Option Val
  | .self => fr.self
  | .var x => fr.env x

def placeVal (P : Program) (h : Heap) (fr : Frame) (pl : Place) : Option Val :=
  match baseVal fr pl.base with
  | none => none
  | some v => (up h v.addr pl.up).map fun a =>
      ⟨a, (passed P h v.addr pl.up).map (fun b => ((P.meth fr.m).file, b)) ++ v.handed⟩

def setEnv (env : Var → Option Val) (x : Var) (v : Option Val) : Var → Option Val :=
  fun y => if y = x then v else env y

def bindArgs (env : Var → Option Val) (args : List Var) : Var → Option Val :=
  fun i => (args[i]?).bind env

def initFields (env : Var → Option Val) (init : Nat → Option Var) : Nat → Option Val :=
  fun f => (init f).bind env

def write (h : Heap) (a : Addr) (o : Obj) : Heap := fun b => if b = a then some o else h b

def toDst : Option Var → Dst
  | none => .drop
  | some x => .var x

/-- A result arrives in the caller. -/
def receive (fr : Frame) (v : Option Val) : Dst → Frame
  | .drop => fr
  | .var x => { fr with env := setEnv fr.env x v }
  | .unnamed => { fr with acc := v.map Val.addr }

def enter (m : Nat) (p : List Instr) (env : Var → Option Val) (self : Option Val) (d : Dst) : Frame :=
  { m := m, code := p, env := env, self := self, acc := none, dst := d }

/-- One step, for any program, accepted or not. -/
inductive Step (P : Program) : State → State → Prop where
  | copy {h n fr rest x pl r v} : fr.code = .copy x pl :: r → placeVal P h fr pl = some v →
      Step P ⟨h, n, fr :: rest⟩ ⟨h, n, { fr with code := r, env := setEnv fr.env x (some v) } :: rest⟩
  | get {h n fr rest x pl f r v o} : fr.code = .get x pl f :: r → placeVal P h fr pl = some v → h v.addr = some o →
      Step P ⟨h, n, fr :: rest⟩ ⟨h, n, { fr with code := r, env := setEnv fr.env x (o.fld f) } :: rest⟩
  | set {h n fr rest pl f y r v o} : fr.code = .set pl f y :: r → placeVal P h fr pl = some v → h v.addr = some o →
      Step P ⟨h, n, fr :: rest⟩
        ⟨write h v.addr { o with fld := fun g => if g = f then fr.env y else o.fld g }, n, { fr with code := r } :: rest⟩
  | setParent {h n fr rest pl y r v w o} : fr.code = .setParent pl y :: r → placeVal P h fr pl = some v →
      h v.addr = some o → fr.env y = some w →
      Step P ⟨h, n, fr :: rest⟩ ⟨write h v.addr { o with parent := some w.addr }, n, { fr with code := r } :: rest⟩
  | call {h n fr rest x pl m args r v p} : fr.code = .call x pl m args :: r → placeVal P h fr pl = some v →
      (P.meth m).paths p →
      Step P ⟨h, n, fr :: rest⟩
        ⟨h, n, enter m p (bindArgs fr.env args) (some v) (toDst x) :: { fr with code := r } :: rest⟩
  | callFn {h n fr rest x m args r p} : fr.code = .callFn x m args :: r → (P.meth m).paths p →
      Step P ⟨h, n, fr :: rest⟩
        ⟨h, n, enter m p (bindArgs fr.env args) none (toDst x) :: { fr with code := r } :: rest⟩
  | new {h n fr rest k init r} : fr.code = .new k init :: r →
      Step P ⟨h, n, fr :: rest⟩
        ⟨write h n ⟨k, none, initFields fr.env init⟩, n + 1, { fr with code := r, acc := some n } :: rest⟩
  | extend {h n fr rest k init r q} : fr.code = .extend k init :: r → fr.acc = some q →
      Step P ⟨h, n, fr :: rest⟩
        ⟨write h n ⟨k, some q, initFields fr.env init⟩, n + 1, { fr with code := r, acc := some n } :: rest⟩
  | extendNamed {h n fr rest k init y r w} : fr.code = .extendNamed k init y :: r → fr.env y = some w →
      Step P ⟨h, n, fr :: rest⟩
        ⟨write h n ⟨k, some w.addr, initFields fr.env init⟩, n + 1, { fr with code := r, acc := some n } :: rest⟩
  | make {h n fr rest m args r p} : fr.code = .make m args :: r → (P.meth m).paths p →
      Step P ⟨h, n, fr :: rest⟩
        ⟨h, n, enter m p (bindArgs fr.env args) none .unnamed :: { fr with code := r } :: rest⟩
  | build {h n fr rest k m args r p q t} : fr.code = .build k m args :: r → fr.acc = some q →
      up h q k = some t → (P.meth m).paths p →
      Step P ⟨h, n, fr :: rest⟩
        ⟨h, n, enter m p (bindArgs fr.env args) (some ⟨t, []⟩) .drop :: { fr with code := r } :: rest⟩
  | name {h n fr rest x r q} : fr.code = .name x :: r → fr.acc = some q →
      Step P ⟨h, n, fr :: rest⟩
        ⟨h, n, { fr with code := r, env := setEnv fr.env x (some ⟨q, []⟩), acc := none } :: rest⟩
  | ret {h n fr g rest pl r v} : fr.code = .ret pl :: r → placeVal P h fr pl = some v →
      Step P ⟨h, n, fr :: g :: rest⟩ ⟨h, n, receive g (some v) fr.dst :: rest⟩
  | retNew {h n fr g rest r q} : fr.code = .retNew :: r → fr.acc = some q →
      Step P ⟨h, n, fr :: g :: rest⟩ ⟨h, n, receive g (some ⟨q, []⟩) fr.dst :: rest⟩
  | retNone {h n fr g rest r} : fr.code = .retNone :: r →
      Step P ⟨h, n, fr :: g :: rest⟩ ⟨h, n, receive g none fr.dst :: rest⟩

/-- A program starts in a function without arguments. -/
inductive Reach (P : Program) (main : Nat) : State → Prop where
  | start {p} : (P.meth main).paths p → Reach P main ⟨fun _ => none, 0, [enter main p (fun _ => none) none .drop]⟩
  | step {s t} : Reach P main s → Step P s t → Reach P main t

/-! ### The rules -/

/-- The class `k` levels up. -/
def climbT (P : Program) : Class → Nat → Option Class
  | K, 0 => some K
  | K, k + 1 => (P.cls K).parent.bind fun Q => climbT P Q k

/-- Every guarding child passed on the way up is declared in the file `F`. -/
def Inside (P : Program) (F : File) : Class → Nat → Prop
  | _, 0 => True
  | K, k + 1 => ((P.cls K).guarded = true → (P.cls K).file = F) ∧
      ∀ Q, (P.cls K).parent = some Q → Inside P F Q k

def baseT (P : Program) (m : Nat) : Base → Option Class
  | .self => (P.meth m).owner
  | .var x => some ((P.meth m).vars x)

/-- The place has the class `K`. -/
def PlaceT (P : Program) (m : Nat) (pl : Place) (K : Class) : Prop :=
  ∃ B, baseT P m pl.base = some B ∧ climbT P B pl.up = some K

/-- The place may be used as a value: in a method that does not keep `self` it is not `self`, and it passes only
guarding children of this file. -/
def MayHand (P : Program) (N : Nat → Prop) (m : Nat) (pl : Place) : Prop :=
  (N m → pl.base ≠ .self) ∧ ∀ B, baseT P m pl.base = some B → Inside P (P.meth m).file B pl.up

def ArgsT (P : Program) (m : Nat) (args : List Var) (m' : Nat) : Prop :=
  args.map (P.meth m).vars = (P.meth m').params

def InitT (P : Program) (m : Nat) (k : Class) (init : Nat → Option Var) : Prop :=
  ∀ f x, init f = some x → (P.cls k).fields f = some ((P.meth m).vars x)

def DstT (P : Program) (m m' : Nat) (x : Option Var) : Prop :=
  ∀ y, x = some y → (P.meth m').result = some ((P.meth m).vars y)

/-- The rules for a way through the body of `m`. `N` are the methods taken not to keep `self`, `M` the makers, and
`T` is the class of the value without a name. -/
def Ok (P : Program) (N M : Nat → Prop) (m : Nat) : Option Class → List Instr → Prop
  | _, [] => True
  | T, .copy x pl :: r => PlaceT P m pl ((P.meth m).vars x) ∧ MayHand P N m pl ∧ Ok P N M m T r
  | T, .get x pl f :: r =>
      (∃ K, PlaceT P m pl K ∧ (P.cls K).fields f = some ((P.meth m).vars x)) ∧ Ok P N M m T r
  | T, .set pl f y :: r =>
      (∃ K, PlaceT P m pl K ∧ (P.cls K).fields f = some ((P.meth m).vars y)) ∧ Ok P N M m T r
  | _, .setParent _ _ :: _ => False
  | T, .call x pl m' args :: r =>
      (∃ K, PlaceT P m pl K ∧ (P.meth m').owner = some K) ∧ ArgsT P m args m' ∧ DstT P m m' x ∧
        (N m' ∨ MayHand P N m pl) ∧ ¬ M m' ∧ Ok P N M m T r
  | T, .callFn x m' args :: r => (P.meth m').owner = none ∧ ArgsT P m args m' ∧ DstT P m m' x ∧ Ok P N M m T r
  | T, .new k init :: r => T = none ∧ (P.cls k).parent = none ∧ InitT P m k init ∧ Ok P N M m (some k) r
  | T, .extend k init :: r =>
      (∃ Q, T = some Q ∧ (P.cls k).parent = some Q) ∧ InitT P m k init ∧ Ok P N M m (some k) r
  | _, .extendNamed _ _ _ :: _ => False
  | T, .make m' args :: r => T = none ∧ (P.meth m').owner = none ∧ M m' ∧ ArgsT P m args m' ∧
      ∃ K, (P.meth m').result = some K ∧ Ok P N M m (some K) r
  | T, .build k m' args :: r => (∃ Q K, T = some Q ∧ climbT P Q k = some K ∧ (P.meth m').owner = some K) ∧
      N m' ∧ ArgsT P m args m' ∧ Ok P N M m T r
  | T, .name x :: r => T = some ((P.meth m).vars x) ∧ Ok P N M m none r
  | _, .ret pl :: _ => (∃ K, PlaceT P m pl K ∧ (P.meth m).result = some K) ∧ MayHand P N m pl ∧ ¬ M m
  | T, .retNew :: _ => ∃ K, T = some K ∧ (P.meth m).result = some K
  | _, .retNone :: _ => ¬ M m

/-- The program is accepted: there are sets of methods that do not keep `self` and of makers for which every
function follows the rules. -/
structure Accepted (P : Program) (N M : Nat → Prop) : Prop where
  ok : ∀ m p, (P.meth m).paths p → Ok P N M m none p
  params : ∀ m i K, (P.meth m).params[i]? = some K → (P.meth m).vars i = K

/-! ### Going up -/

theorem up_last {h : Heap} : ∀ {k a c}, up h a (k + 1) = some c → ∃ m, up h a k = some m ∧ par h m = some c := by
  intro k
  induction k with
  | zero =>
      intro a c e
      cases hp : par h a <;> simp_all [up]
  | succ k ih =>
      intro a c e
      cases hp : par h a with
      | none => simp [up, hp] at e
      | some p =>
          rw [up, hp] at e
          obtain ⟨m, e1, e2⟩ := ih e
          exact ⟨m, by rw [up, hp]; exact e1, e2⟩

/-- An object is the parent of one child at most, so two ways up to it are one way. -/
theorem up_meet {h : Heap} (inj : ∀ a b p, par h a = some p → par h b = some p → a = b) :
    ∀ {j d w b a}, up h w (d + j) = some a → up h b j = some a → up h w d = some b := by
  intro j
  induction j with
  | zero => intro d w b a e1 e2; simp [up] at e2; subst e2; exact e1
  | succ j ih =>
      intro d w b a e1 e2
      obtain ⟨m1, f1, g1⟩ := up_last (k := d + j) e1
      obtain ⟨m2, f2, g2⟩ := up_last e2
      have := inj _ _ _ g1 g2
      subst this
      exact ih f1 f2

theorem up_congr {h h' : Heap} (e : ∀ a, par h' a = par h a) : ∀ k a, up h' a k = up h a k := by
  intro k
  induction k with
  | zero => intro a; rfl
  | succ k ih => intro a; simp only [up, e, ih]

theorem mem_passed {P : Program} {h : Heap} {a b : Addr} {k i : Nat} {F : File} (hi : i < k)
    (e : up h a i = some b) (g : Guards P h b F) : b ∈ passed P h a k := by
  obtain ⟨o, e1, e2, _⟩ := g
  simp only [passed, List.mem_filterMap, List.mem_range]
  exact ⟨i, hi, by simp [e, guards, e1, e2]⟩

/-! ### What stays true while an accepted program runs -/

def Has (h : Heap) (a : Addr) (K : Class) : Prop := ∃ o, h a = some o ∧ o.cls = K

structure HeapOk (P : Program) (h : Heap) (n : Addr) : Prop where
  lt : ∀ a o, h a = some o → a < n
  par : ∀ a o p, h a = some o → o.parent = some p → ∃ Q, (P.cls o.cls).parent = some Q ∧ Has h p Q
  fld : ∀ a o f v, h a = some o → o.fld f = some v → ∃ K, (P.cls o.cls).fields f = some K ∧ Has h v.addr K
  inj : ∀ a b p, Inheritance.par h a = some p → Inheritance.par h b = some p → a = b

/-- A frame follows the rules, its value without a name having the class `T`. -/
structure FrameOk (P : Program) (N M : Nat → Prop) (h : Heap) (T : Option Class) (fr : Frame) : Prop where
  ok : Ok P N M fr.m T fr.code
  env : ∀ x v, fr.env x = some v → Has h v.addr ((P.meth fr.m).vars x)
  self : ∀ v, fr.self = some v → ∃ K, (P.meth fr.m).owner = some K ∧ Has h v.addr K
  acc : ∀ q, fr.acc = some q → ∃ K, T = some K ∧ Has h q K

/-- What the frame of `m` gives back fits the caller, a frame of `g` that expects `U`. -/
def Link (P : Program) (M : Nat → Prop) (m : Nat) (d : Dst) (g : Nat) (U : Option Class) : Prop :=
  match d with
  | .drop => True
  | .var x => (P.meth m).result = some ((P.meth g).vars x)
  | .unnamed => M m ∧ U = (P.meth m).result

inductive StackOk (P : Program) (N M : Nat → Prop) (h : Heap) : Option Class → List Frame → Prop where
  | one {T fr} : FrameOk P N M h T fr → StackOk P N M h T [fr]
  | more {T U fr g rest} : FrameOk P N M h T fr → Link P M fr.m fr.dst g.m U → StackOk P N M h U (g :: rest) →
      StackOk P N M h T (fr :: g :: rest)

/-- The values without a name. -/
def accs (s : List Frame) : List Addr := s.filterMap Frame.acc

/-- The reference may be there: every guarding child above its object handed it on, and its object is not in a
value without a name. -/
structure Good (P : Program) (h : Heap) (A : List Addr) (v : Val) : Prop where
  own : ∀ b j F, up h b (j + 1) = some v.addr → Guards P h b F → (F, b) ∈ v.handed
  fresh : ∀ q j, q ∈ A → up h q j ≠ some v.addr

structure FrameRefs (P : Program) (N : Nat → Prop) (h : Heap) (A : List Addr) (fr : Frame) : Prop where
  env : ∀ x v, fr.env x = some v → Good P h A v
  self : ¬ N fr.m → ∀ v, fr.self = some v → Good P h A v

structure Inv (P : Program) (N M : Nat → Prop) (s : State) : Prop where
  heap : HeapOk P s.heap s.next
  stack : ∃ T, StackOk P N M s.heap T s.stack
  nodup : (accs s.stack).Nodup
  root : ∀ a p, par s.heap a = some p → p ∉ accs s.stack
  refs : ∀ fr ∈ s.stack, FrameRefs P N s.heap (accs s.stack) fr
  flds : ∀ a o f v, s.heap a = some o → o.fld f = some v → Good P s.heap (accs s.stack) v

theorem Good.sub {P : Program} {h : Heap} {A B : List Addr} {v : Val} (g : Good P h A v) (s : ∀ q ∈ B, q ∈ A) :
    Good P h B v := ⟨g.own, fun q j m => g.fresh q j (s q m)⟩

theorem FrameRefs.sub {P N h A B fr} (g : FrameRefs P N h A fr) (s : ∀ q ∈ B, q ∈ A) : FrameRefs P N h B fr :=
  ⟨fun x v e => (g.env x v e).sub s, fun n v e => (g.self n v e).sub s⟩

theorem FrameOk.lift {P N M h h' T fr} (g : FrameOk P N M h T fr) (s : ∀ a K, Has h a K → Has h' a K) :
    FrameOk P N M h' T fr :=
  ⟨g.ok, fun x v e => s _ _ (g.env x v e), fun v e => let ⟨K, a, b⟩ := g.self v e; ⟨K, a, s _ _ b⟩,
    fun q e => let ⟨K, a, b⟩ := g.acc q e; ⟨K, a, s _ _ b⟩⟩

theorem StackOk.lift {P N M h h' T fs} (g : StackOk P N M h T fs) (s : ∀ a K, Has h a K → Has h' a K) :
    StackOk P N M h' T fs := by
  induction g with
  | one f => exact .one (f.lift s)
  | more f l _ ih => exact .more (f.lift s) l ih

/-- Going up follows the declared classes. -/
theorem has_up {P : Program} {h : Heap} {n : Addr} (H : HeapOk P h n) : ∀ {k a K a'}, Has h a K →
    up h a k = some a' → ∃ K', climbT P K k = some K' ∧ Has h a' K' := by
  intro k
  induction k with
  | zero => intro a K a' ha e; simp [up] at e; subst e; exact ⟨K, rfl, ha⟩
  | succ k ih =>
      intro a K a' ⟨o, ho, hK⟩ e
      cases hp : o.parent with
      | none => simp [up, par, ho, hp] at e
      | some p =>
          obtain ⟨Q, h1, h2⟩ := H.par a o p ho hp
          have e' : up h p k = some a' := by simpa [up, par, ho, hp] using e
          obtain ⟨K', h3, h4⟩ := ih h2 e'
          subst hK
          exact ⟨K', by simp [climbT, h1, h3], h4⟩

/-- A guarding child that code of the file `F` may pass is declared there. -/
theorem inside_file {P : Program} {h : Heap} {n : Addr} (H : HeapOk P h n) {F G : File} {b : Addr} :
    ∀ {i k a K}, Has h a K → Inside P F K k → i < k → up h a i = some b → Guards P h b G → G = F := by
  intro i
  induction i with
  | zero =>
      intro k a K ⟨o, ho, hK⟩ hin hi e ⟨o', ho', g1, g2⟩
      cases k with
      | zero => omega
      | succ k =>
          simp [up] at e
          subst e
          rw [ho] at ho'
          cases ho'
          subst hK
          rw [← g2]
          exact hin.1 g1
  | succ i ih =>
      intro k a K ⟨o, ho, hK⟩ hin hi e g
      cases k with
      | zero => omega
      | succ k =>
          cases hp : o.parent with
          | none => simp [up, par, ho, hp] at e
          | some p =>
              obtain ⟨Q, h1, h2⟩ := H.par a o p ho hp
              subst hK
              exact ih h2 (hin.2 Q h1) (by omega) (by simpa [up, par, ho, hp] using e) g

theorem placeVal_eq {P h fr pl v} (e : placeVal P h fr pl = some v) : ∃ w, baseVal fr pl.base = some w ∧
    up h w.addr pl.up = some v.addr ∧
    v.handed = (passed P h w.addr pl.up).map (fun b => ((P.meth fr.m).file, b)) ++ w.handed := by
  unfold placeVal at e
  split at e
  · cases e
  · rename_i w hw
    cases hu : up h w.addr pl.up with
    | none => simp [hu] at e
    | some a => simp [hu] at e; subst e; exact ⟨w, hw, hu, rfl⟩

theorem base_has {P N M h T fr b w} (f : FrameOk P N M h T fr) (e : baseVal fr b = some w) :
    ∃ B, baseT P fr.m b = some B ∧ Has h w.addr B := by
  cases b with
  | self => exact f.self w e
  | var x => exact ⟨_, rfl, f.env x w e⟩

theorem place_has {P N M h n T fr pl v K} (H : HeapOk P h n) (f : FrameOk P N M h T fr)
    (e : placeVal P h fr pl = some v) (t : PlaceT P fr.m pl K) : Has h v.addr K := by
  obtain ⟨w, e1, e2, _⟩ := placeVal_eq e
  obtain ⟨B, b1, b2⟩ := base_has f e1
  obtain ⟨B', b3, b4⟩ := t
  rw [b1] at b3; cases b3
  obtain ⟨K', k1, k2⟩ := has_up H b2 e2
  rw [b4] at k1; cases k1
  exact k2

/-- The value of a place that may be handed on may be anywhere. -/
theorem place_good {P N M h n T fr pl v A} (H : HeapOk P h n) (f : FrameOk P N M h T fr)
    (rt : ∀ a p, par h a = some p → p ∉ A) (g : FrameRefs P N h A fr)
    (e : placeVal P h fr pl = some v) (m : MayHand P N fr.m pl) : Good P h A v := by
  obtain ⟨w, e1, e2, e3⟩ := placeVal_eq e
  obtain ⟨B, b1, b2⟩ := base_has f e1
  have gw : Good P h A w := by
    cases hb : pl.base with
    | self => rw [hb] at e1; exact g.self (fun hn => m.1 hn hb) w e1
    | var x => rw [hb] at e1; exact g.env x w e1
  constructor
  · intro b j F hu hg
    rw [e3, List.mem_append]
    by_cases hj : j + 1 ≤ pl.up
    · left
      have hw : up h w.addr (pl.up - (j + 1)) = some b :=
        up_meet H.inj (j := j + 1) (by rw [Nat.sub_add_cancel hj]; exact e2) hu
      have hF := inside_file H b2 (m.2 B b1) (by omega) hw hg
      subst hF
      exact List.mem_map.2 ⟨b, mem_passed (by omega) hw hg, rfl⟩
    · right
      have hw : up h b (j - pl.up + 1) = some w.addr :=
        up_meet H.inj (j := pl.up) (by rw [show j - pl.up + 1 + pl.up = j + 1 by omega]; exact hu) e2
      exact gw.own b _ F hw hg
  · intro q j hq hu
    by_cases hj : j < pl.up
    · have hw : up h w.addr (pl.up - j - 1 + 1) = some q :=
        up_meet H.inj (j := j) (by rw [show pl.up - j - 1 + 1 + j = pl.up by omega]; exact e2) hu
      obtain ⟨m', _, h2⟩ := up_last hw
      exact rt _ _ h2 hq
    · have hw : up h q (j - pl.up) = some w.addr :=
        up_meet H.inj (j := pl.up) (by rw [Nat.sub_add_cancel (by omega)]; exact hu) e2
      exact gw.fresh q _ hq hw

/-! ### Changing the heap -/

theorem Guards.has {P h b F K} (g : Guards P h b F) (k : Has h b K) :
    (P.cls K).guarded = true ∧ (P.cls K).file = F := by
  obtain ⟨o, e, g1, g2⟩ := g
  obtain ⟨o', e', c⟩ := k
  rw [e] at e'; cases e'; subst c; exact ⟨g1, g2⟩

/-- Writing a field changes no class and no parent. -/
theorem write_same {P : Program} {h : Heap} {a : Addr} {o : Obj} {fl : Nat → Option Val} (e : h a = some o) :
    (∀ b, par (write h a { o with fld := fl }) b = par h b) ∧
    (∀ b K, Has h b K ↔ Has (write h a { o with fld := fl }) b K) ∧
    (∀ b F, Guards P (write h a { o with fld := fl }) b F ↔ Guards P h b F) := by
  refine ⟨fun b => ?_, fun b K => ?_, fun b F => ?_⟩ <;> by_cases hb : b = a
  · subst hb; simp [par, write, e]
  · simp [par, write, hb]
  · subst hb; simp [Has, write, e]
  · simp [Has, write, hb]
  · subst hb; simp [Guards, write, e]
  · simp [Guards, write, hb]

theorem Good.congr {P h h' A v} (g : Good P h A v) (e : ∀ b, par h' b = par h b)
    (gu : ∀ b F, Guards P h' b F ↔ Guards P h b F) : Good P h' A v :=
  ⟨fun b j F u k => g.own b j F (by rw [← up_congr e]; exact u) ((gu b F).1 k),
   fun q j m u => g.fresh q j m (by rw [← up_congr e]; exact u)⟩

section Alloc
variable {P : Program} {h : Heap} {n : Addr} {o : Obj}

theorem alloc_old (b : Addr) (hb : b ≠ n) : write h n o b = h b := by simp [write, hb]

theorem alloc_has (H : HeapOk P h n) (a : Addr) (K : Class) (g : Has h a K) : Has (write h n o) a K := by
  obtain ⟨o', e, c⟩ := g
  exact ⟨o', by rw [alloc_old _ (Nat.ne_of_lt (H.lt a o' e))]; exact e, c⟩

theorem has_lt (H : HeapOk P h n) {a K} (g : Has h a K) : a < n := by
  obtain ⟨o', e, _⟩ := g; exact H.lt a o' e

theorem alloc_up (H : HeapOk P h n) : ∀ k b c, b < n → up (write h n o) b k = some c → up h b k = some c := by
  intro k
  induction k with
  | zero => intro b c _ e; exact e
  | succ k ih =>
      intro b c hb e
      have hp : par (write h n o) b = par h b := by simp [par, alloc_old b (Nat.ne_of_lt hb)]
      rw [up, hp] at e
      cases hq : par h b with
      | none => simp [hq] at e
      | some p =>
          rw [hq] at e
          rw [up, hq]
          refine ih p c ?_ e
          cases ho : h b with
          | none => simp [par, ho] at hq
          | some o' =>
              obtain ⟨Q, _, h2⟩ := H.par b o' p ho (by simpa [par, ho] using hq)
              exact has_lt H h2

/-- A new object whose parent, if any, was a value without a name leaves every reference as good as it was. -/
theorem alloc_good (H : HeapOk P h n) {A B : List Addr} {v : Val} {K : Class} (g : Good P h A v)
    (hv : Has h v.addr K) (hp : ∀ q, o.parent = some q → q ∈ A ∧ q < n) (hB : ∀ q ∈ B, q = n ∨ (q ∈ A ∧ q < n)) :
    Good P (write h n o) B v := by
  have hvn := has_lt H hv
  have fromN : ∀ j, up (write h n o) n j ≠ some v.addr := by
    intro j e
    cases j with
    | zero => simp [up] at e; rw [← e] at hvn; exact Nat.lt_irrefl _ hvn
    | succ j =>
        cases ho : o.parent with
        | none => simp [up, par, write, ho] at e
        | some q =>
            obtain ⟨q1, q2⟩ := hp q ho
            have e' : up (write h n o) q j = some v.addr := by simpa [up, par, write, ho] using e
            exact g.fresh q j q1 (alloc_up H j q _ q2 e')
  constructor
  · intro b j F e hg
    by_cases hb : b = n
    · subst hb; exact absurd e (fromN _)
    · have hg' : Guards P h b F := by simpa [Guards, alloc_old b hb] using hg
      have hl : b < n := by obtain ⟨o', e', _⟩ := hg'; exact H.lt b o' e'
      exact g.own b j F (alloc_up H _ b _ hl e) hg'
  · intro q j hq e
    rcases hB q hq with rfl | ⟨q1, q2⟩
    · exact fromN j e
    · exact g.fresh q j q1 (alloc_up H j q _ q2 e)

end Alloc

/-! ### Every step keeps it true -/

theorem setEnv_cases {env : Var → Option Val} {x y : Var} {w : Option Val} {v : Val}
    (e : setEnv env x w y = some v) : (y = x ∧ w = some v) ∨ env y = some v := by
  unfold setEnv at e
  split at e
  · exact .inl ⟨by assumption, e⟩
  · exact .inr e

theorem bindArgs_some {env : Var → Option Val} {args : List Var} {i : Var} {v : Val}
    (e : bindArgs env args i = some v) : ∃ y, args[i]? = some y ∧ env y = some v := by
  cases h : args[i]? with
  | none => simp [bindArgs, h] at e
  | some y => exact ⟨y, rfl, by simpa [bindArgs, h] using e⟩

theorem initFields_some {env : Var → Option Val} {init : Nat → Option Var} {f : Nat} {v : Val}
    (e : initFields env init f = some v) : ∃ y, init f = some y ∧ env y = some v := by
  cases h : init f with
  | none => simp [initFields, h] at e
  | some y => exact ⟨y, rfl, by simpa [initFields, h] using e⟩

theorem args_has {P N M h T fr m' args} (A : Accepted P N M) (f : FrameOk P N M h T fr)
    (a : ArgsT P fr.m args m') : ∀ i v, bindArgs fr.env args i = some v →
      Has h v.addr ((P.meth m').vars i) := by
  intro i v e
  obtain ⟨y, e1, e2⟩ := bindArgs_some e
  have : (P.meth m').params[i]? = some ((P.meth fr.m).vars y) := by rw [← a]; simp [e1]
  rw [A.params _ _ _ this]
  exact f.env y v e2

/-- The top frame, and a way to put another in its place. -/
theorem StackOk.top {P N M h T fr rest} (g : StackOk P N M h T (fr :: rest)) : FrameOk P N M h T fr := by
  cases g <;> assumption

theorem StackOk.swap {P N M h T T' fr fr' rest} (g : StackOk P N M h T (fr :: rest)) (f : FrameOk P N M h T' fr')
    (hm : fr'.m = fr.m) (hd : fr'.dst = fr.dst) : StackOk P N M h T' (fr' :: rest) := by
  cases g with
  | one _ => exact .one f
  | more _ l r => exact .more f (by rw [hm, hd]; exact l) r

theorem enter_ok {P N M h T fr m' p args self d} (A : Accepted P N M) (f : FrameOk P N M h T fr)
    (hp : (P.meth m').paths p) (a : ArgsT P fr.m args m')
    (s : ∀ v, self = some v → ∃ K, (P.meth m').owner = some K ∧ Has h v.addr K) :
    FrameOk P N M h none (enter m' p (bindArgs fr.env args) self d) :=
  ⟨A.ok m' p hp, args_has A f a, s, fun q e => by simp [enter] at e⟩

theorem enter_refs {P N h A fr m' p args self d} (g : FrameRefs P N h A fr)
    (s : ¬ N m' → ∀ v, self = some v → Good P h A v) :
    FrameRefs P N h A (enter m' p (bindArgs fr.env args) self d) :=
  ⟨fun _ v e => let ⟨y, _, e2⟩ := bindArgs_some e; g.env y v e2, s⟩

theorem StackOk.mem {P N M h T fs} (g : StackOk P N M h T fs) : ∀ fr ∈ fs, ∃ T', FrameOk P N M h T' fr := by
  induction g with
  | one f => intro fr m; simp at m; subst m; exact ⟨_, f⟩
  | more f _ _ ih =>
      intro fr m
      rcases List.mem_cons.1 m with rfl | m
      · exact ⟨_, f⟩
      · exact ih fr m

theorem mem_accs {q : Addr} {fs : List Frame} (m : q ∈ accs fs) : ∃ fr ∈ fs, fr.acc = some q := by
  simpa [accs] using m

/-- A step that leaves the heap alone. -/
theorem Inv.same {P N M h n s T s'} (I : Inv P N M ⟨h, n, s⟩) (st : StackOk P N M h T s')
    (sub : (accs s').Sublist (accs s)) (r : ∀ fr ∈ s', FrameRefs P N h (accs s') fr) :
    Inv P N M ⟨h, n, s'⟩ :=
  ⟨I.heap, ⟨T, st⟩, I.nodup.sublist sub, fun a p e m => I.root a p e (sub.subset m), r,
    fun a o f v e1 e2 => (I.flds a o f v e1 e2).sub (fun _ m => sub.subset m)⟩

theorem accs_top {fr fr' : Frame} {rest : List Frame} (e : fr'.acc = fr.acc) :
    accs (fr' :: rest) = accs (fr :: rest) := by simp [accs, List.filterMap_cons, e]

theorem accs_none {fr : Frame} {rest : List Frame} (e : fr.acc = none) : accs (fr :: rest) = accs rest := by
  simp [accs, List.filterMap_cons, e]

theorem accs_some {fr : Frame} {rest : List Frame} {q : Addr} (e : fr.acc = some q) :
    accs (fr :: rest) = q :: accs rest := by simp [accs, List.filterMap_cons, e]

theorem accs_tail (fr : Frame) (rest : List Frame) : (accs rest).Sublist (accs (fr :: rest)) := by
  cases e : fr.acc with
  | none => rw [accs_none e]; exact List.Sublist.refl _
  | some q => rw [accs_some e]; exact List.sublist_cons_self _ _

/-- Only the top frame's code and variables change. -/
theorem Inv.top {P N M h n fr rest T T' fr'} (I : Inv P N M ⟨h, n, fr :: rest⟩)
    (st : StackOk P N M h T (fr :: rest)) (f : FrameOk P N M h T' fr') (hm : fr'.m = fr.m)
    (hd : fr'.dst = fr.dst) (ha : fr'.acc = fr.acc) (r : FrameRefs P N h (accs (fr :: rest)) fr') :
    Inv P N M ⟨h, n, fr' :: rest⟩ := by
  refine I.same (st.swap f hm hd) (by rw [accs_top ha]; exact List.Sublist.refl _) ?_
  rw [accs_top ha]
  intro g hg
  rcases List.mem_cons.1 hg with rfl | hg
  · exact r
  · exact I.refs g (List.mem_cons_of_mem _ hg)

/-- A call. -/
theorem Inv.push {P N M h n fr c rest T U e} (I : Inv P N M ⟨h, n, fr :: rest⟩)
    (st : StackOk P N M h T (fr :: rest)) (fc : FrameOk P N M h U { fr with code := c })
    (f : FrameOk P N M h none e) (ha : e.acc = none) (l : Link P M e.m e.dst fr.m U)
    (r : FrameRefs P N h (accs (fr :: rest)) e) : Inv P N M ⟨h, n, e :: { fr with code := c } :: rest⟩ := by
  have hA : accs (e :: { fr with code := c } :: rest) = accs (fr :: rest) := by
    rw [accs_none ha]; exact accs_top rfl
  refine I.same (.more f l (st.swap fc rfl rfl)) (by rw [hA]; exact List.Sublist.refl _) ?_
  rw [hA]
  intro x hx
  rcases List.mem_cons.1 hx with rfl | hx
  · exact r
  · rcases List.mem_cons.1 hx with rfl | hx
    · have q := I.refs fr (List.mem_cons_self ..)
      exact ⟨q.env, q.self⟩
    · exact I.refs x (List.mem_cons_of_mem _ hx)

/-- A value without a name may be given one, once it is no longer without. -/
theorem free_good {P : Program} {h : Heap} {A B : List Addr} {q : Addr}
    (rt : ∀ a p, par h a = some p → p ∉ A) (hq : q ∈ A) (hB : q ∉ B) : Good P h B ⟨q, []⟩ := by
  constructor
  · intro b j F e _
    obtain ⟨m, _, e2⟩ := up_last e
    exact absurd hq (rt _ _ e2)
  · intro q' j m e
    cases j with
    | zero => simp [up] at e; subst e; exact hB m
    | succ j => obtain ⟨m', _, e2⟩ := up_last e; exact rt _ _ e2 hq

/-- A return. -/
theorem Inv.pop {P N M h n fr g rest T} {v : Option Val} (I : Inv P N M ⟨h, n, fr :: g :: rest⟩)
    (st : StackOk P N M h T (fr :: g :: rest))
    (ty : ∀ w, v = some w → ∃ K, (P.meth fr.m).result = some K ∧ Has h w.addr K)
    (un : fr.dst = .unnamed → ∀ w, v = some w → fr.acc = some w.addr)
    (gd : ∀ w, v = some w → Good P h (accs (g :: rest)) w) :
    Inv P N M ⟨h, n, receive g v fr.dst :: rest⟩ := by
  cases st with
  | more f l sr =>
      have fg := sr.top
      have rg := (I.refs g (by simp)).sub (B := accs (g :: rest)) (fun _ m => (accs_tail fr _).subset m)
      have rr : ∀ x ∈ rest, FrameRefs P N h (accs (g :: rest)) x := fun x m =>
        (I.refs x (by simp [m])).sub (fun _ m => (accs_tail fr _).subset m)
      cases hd : fr.dst with
      | drop =>
          refine I.same sr (accs_tail fr _) ?_
          intro x hx
          rcases List.mem_cons.1 hx with rfl | hx
          · exact rg
          · exact rr x hx
      | var x =>
          rw [hd] at l
          have hA : accs (receive g v (.var x) :: rest) = accs (g :: rest) := accs_top rfl
          refine I.same (sr.swap (fr' := receive g v (.var x)) ⟨fg.ok, ?_, fg.self, fg.acc⟩ rfl rfl)
            (by rw [hA]; exact accs_tail fr _) ?_
          · intro y w e
            rcases setEnv_cases e with ⟨rfl, e'⟩ | e
            · obtain ⟨K, k1, k2⟩ := ty w e'
              have l' : (P.meth fr.m).result = some ((P.meth g.m).vars y) := l
              rw [l'] at k1; cases k1; exact k2
            · exact fg.env y w e
          · rw [hA]
            intro z hz
            rcases List.mem_cons.1 hz with rfl | hz
            · refine ⟨?_, rg.self⟩
              intro y w e
              rcases setEnv_cases e with ⟨rfl, e'⟩ | e
              · exact gd w e'
              · exact rg.env y w e
            · exact rr z hz
      | unnamed =>
          rw [hd] at l
          obtain ⟨_, l2⟩ := l
          have sub : (accs (receive g v .unnamed :: rest)).Sublist (accs (fr :: g :: rest)) := by
            cases v with
            | none => rw [accs_none rfl]; exact (accs_tail g _).trans (accs_tail fr _)
            | some w =>
                rw [accs_some (q := w.addr) rfl, accs_some (un hd w rfl)]
                exact (accs_tail g _).cons₂ _
          refine I.same (sr.swap (fr' := receive g v .unnamed) ⟨fg.ok, fg.env, fg.self, ?_⟩ rfl rfl) sub ?_
          · intro q e
            cases v with
            | none => simp [receive] at e
            | some w =>
                simp [receive] at e
                subst e
                obtain ⟨K, k1, k2⟩ := ty w rfl
                exact ⟨K, by rw [l2]; exact k1, k2⟩
          · intro z hz
            rcases List.mem_cons.1 hz with rfl | hz
            · have q := (I.refs g (by simp)).sub (fun _ m => sub.subset m)
              exact ⟨q.env, q.self⟩
            · exact (I.refs z (by simp [hz])).sub (fun _ m => sub.subset m)

/-- A new object, with the unnamed value as its parent or without one. -/
theorem Inv.alloc {P N M h n fr rest T k init r} {q : Option Addr} (I : Inv P N M ⟨h, n, fr :: rest⟩)
    (st : StackOk P N M h T (fr :: rest)) (ok : Ok P N M fr.m (some k) r) (it : InitT P fr.m k init)
    (hq : ∀ p, q = some p → fr.acc = some p ∧ ∃ Q, (P.cls k).parent = some Q ∧ Has h p Q) :
    Inv P N M ⟨write h n ⟨k, q, initFields fr.env init⟩, n + 1, { fr with code := r, acc := some n } :: rest⟩ := by
  have H : HeapOk P h n := I.heap
  have f := st.top
  have rf : FrameRefs P N h (accs (fr :: rest)) fr := I.refs fr (by simp)
  have ltA : ∀ p ∈ accs (fr :: rest), p < n := by
    intro p m
    obtain ⟨g, g1, g2⟩ := mem_accs m
    obtain ⟨T', ft⟩ := st.mem g g1
    obtain ⟨K, _, k2⟩ := ft.acc p g2
    exact has_lt H k2
  have hA : accs ({ fr with code := r, acc := some n } :: rest) = n :: accs rest := accs_some rfl
  have qA : ∀ p, q = some p → p ∈ accs (fr :: rest) ∧ p < n := fun p e => by
    have m : p ∈ accs (fr :: rest) := by rw [accs_some (hq p e).1]; simp
    exact ⟨m, ltA p m⟩
  have qR : ∀ p, q = some p → p ∉ accs rest := fun p e => by
    have := I.nodup
    simp only [accs_some (hq p e).1] at this
    exact (List.nodup_cons.1 this).1
  have hB : ∀ p ∈ n :: accs rest, p = n ∨ (p ∈ accs (fr :: rest) ∧ p < n) := by
    intro p m
    rcases List.mem_cons.1 m with rfl | m
    · exact .inl rfl
    · have := (accs_tail fr rest).subset m
      exact .inr ⟨this, ltA p this⟩
  have lift := fun a K => alloc_has (o := ⟨k, q, initFields fr.env init⟩) H a K
  have gd : ∀ {v K}, Good P h (accs (fr :: rest)) v → Has h v.addr K →
      Good P (write h n ⟨k, q, initFields fr.env init⟩) (n :: accs rest) v := fun g t => alloc_good H g t qA hB
  have pn : par (write h n ⟨k, q, initFields fr.env init⟩) n = q := by simp [par, write]
  have po : ∀ a, a ≠ n → par (write h n ⟨k, q, initFields fr.env init⟩) a = par h a := by
    intro a ha; simp [par, write, ha]
  have parlt : ∀ a p, par h a = some p → p < n := by
    intro a p e
    cases ho : h a with
    | none => simp [par, ho] at e
    | some o =>
        obtain ⟨Q, _, h2⟩ := H.par a o p ho (by simpa [par, ho] using e)
        exact has_lt H h2
  constructor
  · dsimp only
    constructor
    · intro a o e
      by_cases ha : a = n
      · subst ha; exact Nat.lt_succ_self _
      · rw [alloc_old a ha] at e; exact Nat.lt_succ_of_lt (H.lt a o e)
    · intro a o p e ep
      by_cases ha : a = n
      · subst ha
        simp [write] at e
        subst e
        obtain ⟨_, Q, q1, q2⟩ := hq p ep
        exact ⟨Q, q1, lift _ _ q2⟩
      · rw [alloc_old a ha] at e
        obtain ⟨Q, q1, q2⟩ := H.par a o p e ep
        exact ⟨Q, q1, lift _ _ q2⟩
    · intro a o fl v e ef
      by_cases ha : a = n
      · subst ha
        simp [write] at e
        subst e
        obtain ⟨y, y1, y2⟩ := initFields_some ef
        exact ⟨_, it fl y y1, lift _ _ (f.env y v y2)⟩
      · rw [alloc_old a ha] at e
        obtain ⟨K, q1, q2⟩ := H.fld a o fl v e ef
        exact ⟨K, q1, lift _ _ q2⟩
    · intro a b p ea eb
      by_cases ha : a = n <;> by_cases hb : b = n
      · rw [ha, hb]
      · subst ha
        rw [pn] at ea; rw [po b hb] at eb
        exact absurd (qA p ea).1 (I.root b p eb)
      · subst hb
        rw [pn] at eb; rw [po a ha] at ea
        exact absurd (qA p eb).1 (I.root a p ea)
      · rw [po a ha] at ea; rw [po b hb] at eb
        exact H.inj a b p ea eb
  · refine ⟨some k, (st.lift lift).swap ⟨ok, ?_, ?_, ?_⟩ rfl rfl⟩
    · exact (f.lift lift).env
    · exact (f.lift lift).self
    · intro p e
      simp at e
      subst e
      exact ⟨k, rfl, ⟨k, q, initFields fr.env init⟩, by simp [write], rfl⟩
  · simp only [hA]
    refine List.nodup_cons.2 ⟨fun m => ?_, I.nodup.sublist (accs_tail fr rest)⟩
    exact Nat.lt_irrefl _ (ltA n ((accs_tail fr rest).subset m))
  · intro a p e m
    simp only [hA] at m
    by_cases ha : a = n
    · subst ha
      simp only [pn] at e
      rcases List.mem_cons.1 m with rfl | m
      · exact Nat.lt_irrefl _ (qA _ e).2
      · exact qR p e m
    · simp only [po a ha] at e
      rcases List.mem_cons.1 m with rfl | m
      · exact Nat.lt_irrefl _ (parlt _ _ e)
      · exact I.root a p e ((accs_tail fr rest).subset m)
  · simp only [hA]
    intro g hg
    rcases List.mem_cons.1 hg with rfl | hg
    · refine ⟨fun x v e => gd (rf.env x v e) (f.env x v e), fun hn v e => ?_⟩
      obtain ⟨K, _, k2⟩ := f.self v e
      exact gd (rf.self hn v e) k2
    · obtain ⟨T', ft⟩ := st.mem g (List.mem_cons_of_mem _ hg)
      have rg := I.refs g (List.mem_cons_of_mem _ hg)
      refine ⟨fun x v e => gd (rg.env x v e) (ft.env x v e), fun hn v e => ?_⟩
      obtain ⟨K, _, k2⟩ := ft.self v e
      exact gd (rg.self hn v e) k2
  · simp only [hA]
    intro a o fl v e ef
    by_cases ha : a = n
    · subst ha
      simp [write] at e
      subst e
      obtain ⟨y, y1, y2⟩ := initFields_some ef
      exact gd (rf.env y v y2) (f.env y v y2)
    · simp only [alloc_old a ha] at e
      obtain ⟨K, _, q2⟩ := H.fld a o fl v e ef
      exact gd (I.flds a o fl v e ef) q2

theorem Inv.step {P N M s t} (A : Accepted P N M) (I : Inv P N M s) (e : Step P s t) : Inv P N M t := by
  cases e with
  | @copy h n fr rest x pl r v hc hv =>
      obtain ⟨T, st⟩ := I.stack
      have f := st.top
      have rf := I.refs fr (by simp)
      have ok := f.ok
      rw [hc] at ok
      obtain ⟨o1, o2, o3⟩ := ok
      refine I.top st (T' := T) ⟨o3, ?_, f.self, f.acc⟩ rfl rfl rfl ⟨?_, rf.self⟩
      · intro y w e
        rcases setEnv_cases e with ⟨rfl, e'⟩ | e
        · cases e'; exact place_has I.heap f hv o1
        · exact f.env y w e
      · intro y w e
        rcases setEnv_cases e with ⟨rfl, e'⟩ | e
        · cases e'; exact place_good I.heap f I.root rf hv o2
        · exact rf.env y w e
  | @get h n fr rest x pl fl r v o hc hv ho =>
      obtain ⟨T, st⟩ := I.stack
      have f := st.top
      have rf := I.refs fr (by simp)
      have ok := f.ok
      rw [hc] at ok
      obtain ⟨⟨K, o1, o2⟩, o3⟩ := ok
      refine I.top st (T' := T) ⟨o3, ?_, f.self, f.acc⟩ rfl rfl rfl ⟨?_, rf.self⟩
      · intro y w e
        rcases setEnv_cases e with ⟨rfl, e'⟩ | e
        · obtain ⟨o', ho', hK⟩ := place_has I.heap f hv o1
          have ho2 : h v.addr = some o' := ho'
          rw [ho] at ho2; cases ho2
          obtain ⟨K', k1, k2⟩ := I.heap.fld _ _ _ _ ho e'
          rw [hK, o2] at k1; cases k1; exact k2
        · exact f.env y w e
      · intro y w e
        rcases setEnv_cases e with ⟨rfl, e'⟩ | e
        · exact I.flds _ _ _ _ ho e'
        · exact rf.env y w e
  | @set h n fr rest pl fl y r v o hc hv ho =>
      obtain ⟨T, st⟩ := I.stack
      have f := st.top
      have rf : FrameRefs P N h (accs (fr :: rest)) fr := I.refs fr (by simp)
      have H : HeapOk P h n := I.heap
      have ok := f.ok
      rw [hc] at ok
      obtain ⟨⟨K, o1, o2⟩, o3⟩ := ok
      have hK : o.cls = K := by
        obtain ⟨o', ho', hK⟩ := place_has H f hv o1
        rw [ho] at ho'; cases ho'; exact hK
      obtain ⟨w1, w2, w3⟩ := write_same (P := P) (fl := fun g => if g = fl then fr.env y else o.fld g) ho
      have hA : accs ({ fr with code := r } :: rest) = accs (fr :: rest) := accs_top rfl
      constructor
      · dsimp only
        constructor
        · intro a o' e
          by_cases ha : a = v.addr
          · subst ha; exact H.lt _ _ ho
          · exact H.lt a o' (by simpa [write, ha] using e)
        · intro a o' p e ep
          by_cases ha : a = v.addr
          · subst ha
            simp [write] at e
            subst e
            obtain ⟨Q, q1, q2⟩ := H.par _ _ _ ho ep
            exact ⟨Q, q1, (w2 _ _).1 q2⟩
          · obtain ⟨Q, q1, q2⟩ := H.par a o' p (by simpa [write, ha] using e) ep
            exact ⟨Q, q1, (w2 _ _).1 q2⟩
        · intro a o' g w e ef
          by_cases ha : a = v.addr
          · subst ha
            simp [write] at e
            subst e
            dsimp only at ef ⊢
            by_cases hg : g = fl
            · subst hg
              rw [if_pos rfl] at ef
              exact ⟨_, by rw [hK]; exact o2, (w2 _ _).1 (f.env y w ef)⟩
            · rw [if_neg hg] at ef
              obtain ⟨Q, q1, q2⟩ := H.fld _ _ _ _ ho ef
              exact ⟨Q, q1, (w2 _ _).1 q2⟩
          · obtain ⟨Q, q1, q2⟩ := H.fld a o' g w (by simpa [write, ha] using e) ef
            exact ⟨Q, q1, (w2 _ _).1 q2⟩
        · intro a b p ea eb
          rw [w1] at ea eb
          exact H.inj a b p ea eb
      · exact ⟨T, (st.lift fun a K g => (w2 a K).1 g).swap
          ⟨o3, (f.lift fun a K g => (w2 a K).1 g).env, (f.lift fun a K g => (w2 a K).1 g).self,
            (f.lift fun a K g => (w2 a K).1 g).acc⟩ rfl rfl⟩
      · dsimp only; rw [hA]; exact I.nodup
      · dsimp only; intro a p e; rw [w1] at e; rw [hA]; exact I.root a p e
      · dsimp only
        rw [hA]
        intro g hg
        have : ∃ g' ∈ fr :: rest, g'.m = g.m ∧ g'.env = g.env ∧ g'.self = g.self := by
          rcases List.mem_cons.1 hg with rfl | hg
          · exact ⟨fr, by simp, rfl, rfl, rfl⟩
          · exact ⟨g, by simp [hg], rfl, rfl, rfl⟩
        obtain ⟨g', m, e1, e2, e3⟩ := this
        have q := I.refs g' m
        exact ⟨fun x w e => (q.env x w (by rw [e2]; exact e)).congr w1 w3,
          fun hn w e => (q.self (by rw [e1]; exact hn) w (by rw [e3]; exact e)).congr w1 w3⟩
      · dsimp only
        rw [hA]
        intro a o' g w e ef
        by_cases ha : a = v.addr
        · subst ha
          simp [write] at e
          subst e
          dsimp only at ef
          by_cases hg : g = fl
          · rw [if_pos hg] at ef
            exact (rf.env y w ef).congr w1 w3
          · rw [if_neg hg] at ef
            exact (I.flds _ _ _ _ ho ef).congr w1 w3
        · exact (I.flds a o' g w (by simpa [write, ha] using e) ef).congr w1 w3
  | @setParent h n fr rest pl y r v w o hc _ _ _ =>
      obtain ⟨T, st⟩ := I.stack
      have ok := st.top.ok
      rw [hc] at ok
      exact ok.elim
  | @call h n fr rest x pl m' args r v p hc hv hp =>
      obtain ⟨T, st⟩ := I.stack
      have f := st.top
      have rf := I.refs fr (by simp)
      have ok := f.ok
      rw [hc] at ok
      obtain ⟨⟨K, o1, o2⟩, o3, o4, o5, _, o7⟩ := ok
      refine I.push st (U := T) ⟨o7, f.env, f.self, f.acc⟩ (enter_ok A f hp o3 ?_) rfl ?_ (enter_refs rf ?_)
      · intro w e; cases e; exact ⟨K, o2, place_has I.heap f hv o1⟩
      · cases x with
        | none => trivial
        | some x => exact o4 x rfl
      · intro hn w e
        cases e
        exact place_good I.heap f I.root rf hv (o5.resolve_left hn)
  | @callFn h n fr rest x m' args r p hc hp =>
      obtain ⟨T, st⟩ := I.stack
      have f := st.top
      have rf := I.refs fr (by simp)
      have ok := f.ok
      rw [hc] at ok
      obtain ⟨_, o3, o4, o7⟩ := ok
      refine I.push st (U := T) ⟨o7, f.env, f.self, f.acc⟩ (enter_ok A f hp o3 ?_) rfl ?_ (enter_refs rf ?_)
      · intro w e; cases e
      · cases x with
        | none => trivial
        | some x => exact o4 x rfl
      · intro _ w e; cases e
  | @new h n fr rest k init r hc =>
      obtain ⟨T, st⟩ := I.stack
      have ok := st.top.ok
      rw [hc] at ok
      obtain ⟨_, _, o3, o4⟩ := ok
      exact I.alloc st o4 o3 (fun p e => by cases e)
  | @extend h n fr rest k init r q hc hq =>
      obtain ⟨T, st⟩ := I.stack
      have f := st.top
      have ok := f.ok
      rw [hc] at ok
      obtain ⟨⟨Q, o1, o2⟩, o3, o4⟩ := ok
      refine I.alloc st o4 o3 (fun p e => ?_)
      cases e
      obtain ⟨K, k1, k2⟩ := f.acc q hq
      rw [o1] at k1; cases k1
      exact ⟨hq, Q, o2, k2⟩
  | @extendNamed h n fr rest k init y r w hc _ =>
      obtain ⟨T, st⟩ := I.stack
      have ok := st.top.ok
      rw [hc] at ok
      exact ok.elim
  | @make h n fr rest m' args r p hc hp =>
      obtain ⟨T, st⟩ := I.stack
      have f := st.top
      have rf := I.refs fr (by simp)
      have ok := f.ok
      rw [hc] at ok
      obtain ⟨o1, _, o3, o4, K, o5, o6⟩ := ok
      have hn : ∀ q, fr.acc = some q → False := fun q e => by
        obtain ⟨K', k1, _⟩ := f.acc q e
        rw [o1] at k1; cases k1
      refine I.push st (U := some K) ⟨o6, f.env, f.self, fun q e => (hn q e).elim⟩ (enter_ok A f hp o4 ?_) rfl
        ⟨o3, o5.symm⟩ (enter_refs rf ?_)
      · intro w e; cases e
      · intro _ w e; cases e
  | @build h n fr rest k m' args r p q t hc hq ht hp =>
      obtain ⟨T, st⟩ := I.stack
      have f := st.top
      have rf := I.refs fr (by simp)
      have ok := f.ok
      rw [hc] at ok
      obtain ⟨⟨Q, K, o1, o2, o3⟩, o4, o5, o6⟩ := ok
      refine I.push st (U := T) ⟨o6, f.env, f.self, f.acc⟩ (enter_ok A f hp o5 ?_) rfl trivial (enter_refs rf ?_)
      · intro w e
        cases e
        obtain ⟨K', k1, k2⟩ := f.acc q hq
        rw [o1] at k1; cases k1
        obtain ⟨K'', k3, k4⟩ := has_up I.heap k2 ht
        rw [o2] at k3; cases k3
        exact ⟨K, o3, k4⟩
      · intro hn; exact absurd o4 hn
  | @name h n fr rest x r q hc hq =>
      obtain ⟨T, st⟩ := I.stack
      have f := st.top
      have rf := I.refs fr (by simp)
      have ok := f.ok
      rw [hc] at ok
      obtain ⟨o1, o2⟩ := ok
      have nd := I.nodup
      dsimp only at nd
      rw [accs_some hq] at nd
      have hA : accs ({ fr with code := r, env := setEnv fr.env x (some ⟨q, []⟩), acc := none } :: rest) =
        accs rest := accs_none rfl
      have hs := accs_tail fr rest
      refine I.same (T := none) (st.swap ⟨o2, ?_, f.self, fun q e => by cases e⟩ rfl rfl) (by rw [hA]; exact hs) ?_
      · intro y w e
        rcases setEnv_cases e with ⟨rfl, e'⟩ | e
        · cases e'
          obtain ⟨K', k1, k2⟩ := f.acc q hq
          rw [o1] at k1; cases k1; exact k2
        · exact f.env y w e
      · rw [hA]
        intro g hg
        rcases List.mem_cons.1 hg with rfl | hg
        · have rf' := rf.sub (fun _ m => hs.subset m)
          refine ⟨?_, rf'.self⟩
          intro y w e
          rcases setEnv_cases e with ⟨rfl, e'⟩ | e
          · cases e'
            exact free_good I.root (by dsimp only; rw [accs_some hq]; simp) (List.nodup_cons.1 nd).1
          · exact rf'.env y w e
        · exact (I.refs g (by simp [hg])).sub (fun _ m => hs.subset m)
  | @ret h n fr g rest pl r v hc hv =>
      obtain ⟨T, st⟩ := I.stack
      have f := st.top
      have rf := I.refs fr (by simp)
      have ok := f.ok
      rw [hc] at ok
      obtain ⟨⟨K, o1, o2⟩, o3, o4⟩ := ok
      refine I.pop st ?_ ?_ ?_
      · intro w e; cases e; exact ⟨K, o2, place_has I.heap f hv o1⟩
      · intro hd
        cases st with
        | more _ l _ => rw [hd] at l; exact absurd l.1 o4
      · intro w e; cases e
        exact (place_good I.heap f I.root rf hv o3).sub (fun _ m => (accs_tail fr _).subset m)
  | @retNew h n fr g rest r q hc hq =>
      obtain ⟨T, st⟩ := I.stack
      have f := st.top
      have ok := f.ok
      rw [hc] at ok
      obtain ⟨K, o1, o2⟩ := ok
      have nd := I.nodup
      dsimp only at nd
      rw [accs_some hq] at nd
      refine I.pop st ?_ ?_ ?_
      · intro w e; cases e
        obtain ⟨K', k1, k2⟩ := f.acc q hq
        rw [o1] at k1; cases k1; exact ⟨K, o2, k2⟩
      · intro _ w e; cases e; exact hq
      · intro w e; cases e
        exact free_good I.root (by dsimp only; rw [accs_some hq]; simp) (List.nodup_cons.1 nd).1
  | @retNone h n fr g rest r hc =>
      obtain ⟨T, st⟩ := I.stack
      exact I.pop st (fun w e => by cases e) (fun _ w e => by cases e) (fun w e => by cases e)

theorem reach_inv {P N M main s} (A : Accepted P N M) (f : (P.meth main).owner = none)
    (r : Reach P main s) : Inv P N M s := by
  induction r with
  | @start p hp =>
      refine ⟨⟨?_, ?_, ?_, ?_⟩, ⟨none, .one ⟨A.ok main p hp, ?_, ?_, ?_⟩⟩, ?_, ?_, ?_, ?_⟩ <;>
        simp_all [enter, accs, par]
      exact ⟨fun x v e => by simp [enter] at e, fun _ v e => by simp [enter] at e⟩
  | step _ e ih => exact ih.step A e

/-! ### The statements -/

/-- `v` is held somewhere: in a variable of a running function, in a field of an object, or as the `self` of a
running method other than one that does not keep it. -/
inductive Held (N : Nat → Prop) (s : State) (v : Val) : Prop where
  | var {fr x} : fr ∈ s.stack → fr.env x = some v → Held N s v
  | self {fr} : fr ∈ s.stack → ¬ N fr.m → fr.self = some v → Held N s v
  | field {a o f} : s.heap a = some o → o.fld f = some v → Held N s v

/-- **The parent inside a guarding child is the child's own.** Take a guarding child `b` and any object `j + 1`
levels up from it. Then nobody has that object as a value without a name, `b` and the objects between them are its
only children, and every held reference to it went past `b` in the file that declares `b`. The one reference left out
of `Held` is the `self` of a running method that does not keep `self`. -/
theorem parent_is_private {P N M main s b F j a} (A : Accepted P N M) (f : (P.meth main).owner = none)
    (r : Reach P main s) (g : Guards P s.heap b F) (u : up s.heap b (j + 1) = some a) :
    (∀ v, Held N s v → v.addr = a → (F, b) ∈ v.handed) ∧
    (∀ fr ∈ s.stack, fr.acc ≠ some a) ∧
    (∀ c, up s.heap c (j + 1) = some a → c = b) := by
  have I := reach_inv A f r
  refine ⟨?_, ?_, ?_⟩
  · intro v hv e
    subst e
    cases hv with
    | var m e => exact ((I.refs _ m).env _ _ e).own b j F u g
    | self m hn e => exact ((I.refs _ m).self hn _ e).own b j F u g
    | field e1 e2 => exact (I.flds _ _ _ _ e1 e2).own b j F u g
  · intro fr m e
    obtain ⟨p, _, e2⟩ := up_last u
    exact I.root _ _ e2 (by simp only [accs, List.mem_filterMap]; exact ⟨fr, m, e⟩)
  · intro c hc
    have := up_meet I.heap.inj (d := 0) (j := j + 1) (by rw [Nat.zero_add]; exact hc) u
    simpa [up] using this

/-- **Nothing turns a `P` into a `C`.** Every variable, field, `self` and parent holds an object made as exactly the
class it is declared with. -/
theorem types_are_exact {P N M main s} (A : Accepted P N M) (f : (P.meth main).owner = none)
    (r : Reach P main s) :
    (∀ fr ∈ s.stack, ∀ x v, fr.env x = some v → Has s.heap v.addr ((P.meth fr.m).vars x)) ∧
    (∀ fr ∈ s.stack, ∀ v, fr.self = some v → ∃ K, (P.meth fr.m).owner = some K ∧ Has s.heap v.addr K) ∧
    (∀ a o fl v, s.heap a = some o → o.fld fl = some v →
      ∃ K, (P.cls o.cls).fields fl = some K ∧ Has s.heap v.addr K) ∧
    (∀ a o p, s.heap a = some o → o.parent = some p → ∃ Q, (P.cls o.cls).parent = some Q ∧ Has s.heap p Q) := by
  have I := reach_inv A f r
  obtain ⟨T, st⟩ := I.stack
  exact ⟨fun fr m => let ⟨_, g⟩ := st.mem fr m; g.env, fun fr m => let ⟨_, g⟩ := st.mem fr m; g.self,
    I.heap.fld, I.heap.par⟩

/-! ### The statements say something, and each rule is needed

A `Person` (class 0, file 0) and an `Athlete` (class 1, file 1) that guards something and extends it. Function 0
starts the program and is in file 0, so not in the athlete's. Function 1 is a method of `Person`. In every one of
these programs variable 1 is the athlete and the rest are people. -/

namespace Example

def noFields : Nat → Option Var := fun _ => none

def program (main person other : List Instr) (otherFile : File := 0) : Program where
  cls
    | 1 => ⟨some 0, true, 1, fun _ => none⟩
    | _ => ⟨none, false, 0, fun _ => some 0⟩
  meth
    | 0 => ⟨none, 0, [], none, fun x => if x = 1 then 1 else 0, (· = main)⟩
    | 1 => ⟨some 0, 0, [], none, fun _ => 0, (· = person)⟩
    | _ => ⟨none, otherFile, [], some 0, fun x => if x = 1 then 1 else 0, (· = other)⟩

/-- Somebody holds the parent inside a guarding child without having it from the child's file. -/
def Exposed (P : Program) (N : Nat → Prop) (s : State) : Prop :=
  ∃ b F j a v, Guards P s.heap b F ∧ up s.heap b (j + 1) = some a ∧ Held N s v ∧ v.addr = a ∧ (F, b) ∉ v.handed

theorem not_exposed {P N M main s} (A : Accepted P N M) (f : (P.meth main).owner = none) (r : Reach P main s) :
    ¬ Exposed P N s := by
  rintro ⟨b, F, j, a, v, g, u, hv, e, no⟩
  exact no ((parent_is_private A f r g u).1 v hv e)

/-- `new Athlete{Person: make().grow()}`, then `athlete.grow()`, where `grow` sets a field of `self`. -/
def good : Program := program
  [.make 2 [], .build 0 1 [], .extend 1 noFields, .name 1, .call none ⟨.var 1, 1⟩ 1 [], .retNone]
  [.set ⟨.self, 0⟩ 0 0, .retNone]
  [.new 0 noFields, .retNew]

theorem good_accepted : Accepted good (· = 1) (· = 2) := by
  constructor
  · intro m p hp
    match m, hp with
    | 0, hp =>
        cases hp
        refine ⟨rfl, rfl, rfl, rfl, 0, rfl, ⟨0, 0, rfl, rfl, rfl⟩, rfl, rfl, ⟨0, rfl, rfl⟩, ?_, rfl,
          ⟨0, ⟨1, rfl, rfl⟩, rfl⟩, rfl, ?_, .inl rfl, ?_, ?_⟩
        · intro f x e; cases e
        · intro y e; cases e
        · intro e; cases e
        · intro e; cases e
    | 1, hp => cases hp; exact ⟨⟨0, ⟨0, rfl, rfl⟩, rfl⟩, by intro e; cases e⟩
    | m + 2, hp => cases hp; exact ⟨rfl, rfl, (by intro f x e; cases e), 0, rfl, rfl⟩
  · intro m i K e
    match m with
    | 0 => cases i <;> cases e
    | 1 => cases i <;> cases e
    | m + 2 => cases i <;> cases e

/-- An accepted program does make a guarding child with a parent inside, and runs the parent's method on it. -/
theorem good_runs : ∃ s, Reach good 0 s ∧ Guards good s.heap 1 1 ∧ up s.heap 1 1 = some 0 ∧
    ∃ fr ∈ s.stack, fr.self.map Val.addr = some 0 :=
  ⟨_, .step (.step (.step (.step (.step (.step (.step (.step (.step (.start rfl) (.make rfl rfl)) (.new rfl))
      (.retNew rfl rfl)) (.build rfl rfl rfl rfl)) (.set rfl rfl rfl)) (.retNone rfl)) (.extend rfl rfl))
      (.name rfl rfl)) (.call rfl rfl rfl),
    ⟨_, rfl, rfl, rfl⟩, rfl, _, List.mem_cons_self .., rfl⟩

/-- Without "the parent is new": `p = new Person{}; new Athlete{Person: p}`. -/
theorem needs_new_parent : ∃ s, Reach (program [.new 0 noFields, .name 2, .extendNamed 1 noFields 2] [] []) 0 s ∧
    ∀ N, Exposed (program [.new 0 noFields, .name 2, .extendNamed 1 noFields 2] [] []) N s :=
  ⟨_, .step (.step (.step (.start rfl) (.new rfl)) (.name rfl rfl)) (.extendNamed rfl rfl),
    fun _ => ⟨1, 1, 0, 0, ⟨0, []⟩, ⟨_, rfl, rfl, rfl⟩, rfl, .var (x := 2) (List.mem_cons_self ..) rfl, rfl,
      by decide⟩⟩

/-- Without "assigning to the parent inside is refused": `(athlete as Person) = p`. -/
theorem needs_fixed_parent :
    let P := program [.new 0 noFields, .name 2, .new 0 noFields, .extend 1 noFields, .name 1,
      .setParent ⟨.var 1, 0⟩ 2] [] []
    ∃ s, Reach P 0 s ∧ ∀ N, Exposed P N s :=
  ⟨_, .step (.step (.step (.step (.step (.step (.start rfl) (.new rfl)) (.name rfl rfl)) (.new rfl))
      (.extend rfl rfl)) (.name rfl rfl)) (.setParent rfl rfl rfl rfl),
    fun _ => ⟨2, 1, 0, 0, ⟨0, []⟩, ⟨_, rfl, rfl, rfl⟩, rfl, .var (x := 2) (List.mem_cons_self ..) rfl, rfl,
      by decide⟩⟩

/-- Without "only the child's file may write `c as P`": `p = athlete as Person` in file 0. -/
theorem needs_hidden_parent :
    let P := program [.new 0 noFields, .extend 1 noFields, .name 1, .copy 2 ⟨.var 1, 1⟩] [] []
    ∃ s, Reach P 0 s ∧ ∀ N, Exposed P N s :=
  ⟨_, .step (.step (.step (.step (.start rfl) (.new rfl)) (.extend rfl rfl)) (.name rfl rfl)) (.copy rfl rfl),
    fun _ => ⟨1, 1, 0, 0, ⟨0, [(0, 1)]⟩, ⟨_, rfl, rfl, rfl⟩, rfl, .var (x := 2) (List.mem_cons_self ..) rfl, rfl,
      by decide⟩⟩

/-- Without "a method that keeps `self` is refused": `new Person{}.keep()` stores itself in its own field, and the
result becomes the parent of an athlete. -/
theorem needs_self_not_kept :
    let P := program [.new 0 noFields, .build 0 1 [], .extend 1 noFields]
      [.copy 2 ⟨.self, 0⟩, .set ⟨.self, 0⟩ 0 2, .retNone] []
    ∃ s, Reach P 0 s ∧ ∀ N, Exposed P N s :=
  ⟨_, .step (.step (.step (.step (.step (.step (.start rfl) (.new rfl)) (.build rfl rfl rfl rfl)) (.copy rfl rfl))
      (.set rfl rfl rfl)) (.retNone rfl)) (.extend rfl rfl),
    fun _ => ⟨1, 1, 0, 0, ⟨0, []⟩, ⟨_, rfl, rfl, rfl⟩, rfl, .field (a := 0) (f := 0) rfl rfl, rfl, by decide⟩⟩

/-- Without "a maker returns only new values": a function keeps a second reference to what it returns. Here the
returned object holds itself. -/
theorem needs_honest_maker :
    let P := program [.make 2 [], .extend 1 noFields] []
      [.new 0 noFields, .name 2, .set ⟨.var 2, 0⟩ 0 2, .ret ⟨.var 2, 0⟩]
    ∃ s, Reach P 0 s ∧ ∀ N, Exposed P N s :=
  ⟨_, .step (.step (.step (.step (.step (.step (.start rfl) (.make rfl rfl)) (.new rfl)) (.name rfl rfl))
      (.set rfl rfl rfl)) (.ret rfl rfl)) (.extend rfl rfl),
    fun _ => ⟨1, 1, 0, 0, ⟨0, []⟩, ⟨_, rfl, rfl, rfl⟩, rfl, .field (a := 0) (f := 0) rfl rfl, rfl, by decide⟩⟩

/-- What the child's own file hands on is marked so: the rules allow it, and it is the one way out. -/
theorem handed_on :
    let P := program [] [] [.new 0 noFields, .extend 1 noFields, .name 1, .copy 2 ⟨.var 1, 1⟩] 1
    ∃ s, Reach P 2 s ∧ ∃ fr ∈ s.stack, fr.env 2 = some ⟨0, [(1, 1)]⟩ :=
  ⟨_, .step (.step (.step (.step (.start rfl) (.new rfl)) (.extend rfl rfl)) (.name rfl rfl)) (.copy rfl rfl),
    _, List.mem_cons_self .., rfl⟩

end Example

end CapstanVerification.Inheritance
