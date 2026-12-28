import CapstanVerification.Source.Args

/-! Calling a function refines the model. -/

namespace CapstanVerification.Source

open Evaluator Compiler.Ccam

theorem Grows.later {h h' : Heap} (G : Grows h h') (M) : Later h h' M := by
  refine ⟨?_, fun a ha _ => ?_⟩
  · by_cases h0 : h.length = 0
    · omega
    · have := lt_of_holds (G (h.length - 1) h[h.length - 1] (by simp)); omega
  · rw [List.getElem?_eq_getElem ha]; exact G a _ (List.getElem?_eq_getElem ha)

theorem Grows.trans {h h' h'' : Heap} (G : Grows h h') (G' : Grows h' h'') : Grows h h'' :=
  fun a o ha => G' a o (G a o ha)

theorem grows_append (h l : Heap) : Grows h (h ++ l) := fun _ _ ha => holds_append ha l

theorem FrameIds.grow {h h' : Heap} {fl d : Nat} (H : FrameIds h fl d) (G : Grows h h') :
    FrameIds h' fl d := by
  obtain ⟨xs, h1, h2, h3⟩ := H
  refine ⟨xs, G _ _ h1, h2, fun k hk => ?_⟩
  obtain ⟨a, fs, id, e1, e2, e3⟩ := h3 k hk
  exact ⟨a, fs, id, e1, G _ _ e2, e3⟩

theorem MemAt.grow {h h' a rl next maxR maxC} (H : MemAt h a rl next maxR maxC) (G : Grows h h') :
    MemAt h' a rl next maxR maxC := ⟨G _ _ H.manager, G _ _ H.regions, H.limits⟩

/-- What a valid call instruction says about its arguments. -/
theorem call_types {f g : Compiler.Ccam.Func} {args : List Nat}
    (hg : g.paramCount ≤ g.regTypes.length)
    (h : args.map (fun a => f.regTypes[a]?) = (g.regTypes.take g.paramCount).map some) :
    args.length = (g.regTypes.take g.paramCount).length ∧ args.length ≤ g.regTypes.length ∧
    ∀ (i a : Nat), args[i]? = some a → ∃ t : Ty, g.regTypes[i]? = some t ∧ f.regTypes[a]? = some t ∧
      (g.regTypes.take g.paramCount)[i]? = some t := by
  have hl := congrArg List.length h
  simp at hl
  refine ⟨by simp; omega, by omega, fun i a ha => ?_⟩
  have := congrArg (·[i]?) h
  have hi := (List.getElem?_eq_some_iff.1 ha).1
  simp only [List.getElem?_map, ha, Option.map_some'] at this
  have hi' : i < g.regTypes.length := by omega
  rw [List.getElem?_take_of_lt (by omega), List.getElem?_eq_getElem hi'] at this
  rw [List.getElem?_take_of_lt (by omega)]
  exact ⟨g.regTypes[i], List.getElem?_eq_getElem hi', by simpa using this, List.getElem?_eq_getElem hi'⟩

/-- The parts of `ccam_call_machine_step`'s call between and around the loops. -/
def callMid : List Stmt := (callBody.drop 7).take 4

theorem callBody_split : callBody = callBody.take 6 ++ .block [.decl "i" (.int 0),
    .loop readLoop.1 readLoop.2.1 readLoop.2.2] :: callMid ++
    .block [.decl "i" (.int 0), .loop writeLoop.1 writeLoop.2.1 writeLoop.2.2] :: callBody.drop 12 := rfl

theorem setIndex_at {h : Heap} {l : Nat} {xs : List Val} {k : Nat} (v : Val)
    (hl : h[l]? = some (.list xs)) (hk : k < xs.length) :
    setIndex h (.ref l) (.int k) v = .ok (h.set l (.list (xs.set k v))) := by
  simp only [setIndex, getList_ref, setList_ref, hl, listOf_list, ok_bind, position]
  rw [if_pos ⟨by omega, by omega⟩]
  simp only [ok_bind, Int.toNat_ofNat]

/-- The list of frames after a new one is stored above the first `d`. -/
def pushed (A : List Nat) (d a : Nat) : List Nat := if d < A.length then A.set d a else A ++ [a]

theorem pushed_old {A : List Nat} {d a k : Nat} (hd : d ≤ A.length) (hk : k < d) :
    (pushed A d a)[k]? = A[k]? := by
  unfold pushed; split
  · exact List.getElem?_set_ne (by omega)
  · exact List.getElem?_append_left (by omega)

theorem pushed_new {A : List Nat} {d a : Nat} (hd : d ≤ A.length) : (pushed A d a)[d]? = some a := by
  unfold pushed; split
  · rename_i h; simp [h]
  · obtain rfl : d = A.length := by omega
    simp

theorem pushed_length {A : List Nat} {d a : Nat} (hd : d ≤ A.length) : d + 1 ≤ (pushed A d a).length :=
  (List.getElem?_eq_some_iff.1 (pushed_new (a := a) hd)).1

theorem Linked.snoc {P : Compiler.Ccam.Program} {L : List Frame} {x y : Frame} (H : Linked P (L ++ [x]))
    {g f} (hg : P.funcs[x.fn]? = some g) (hf : P.funcs[y.fn]? = some f) (hd : DstOk g y.dst f.retType) :
    Linked P (L ++ [x] ++ [y]) := by
  intro k c fr hc hfr
  by_cases h : k + 1 < (L ++ [x]).length
  · rw [List.getElem?_append_left (by omega)] at hc
    rw [List.getElem?_append_left h] at hfr
    exact H k c fr hc hfr
  · have hk : k = L.length := by
      have := (List.getElem?_eq_some_iff.1 hfr).1; simp at this h; omega
    subst hk
    obtain rfl : x = c := by simpa using hc
    rw [last_at (by simp) y] at hfr
    obtain rfl := Option.some.inj hfr
    exact ⟨g, f, hg, hf, hd⟩

/-- Entering the callee: the caller moves on, and a new frame goes on the stack. `h` is the heap before
the step, `h5` the heap once the callee's registers hold the arguments. -/
theorem enter_run {h h5 : Heap} {m : Nat} {M : MachineRec} {P : Compiler.Ccam.Program} {lim : Limits}
    {s : State} {A as rl next maxR maxC} (R : Rep h m M P lim s A as rl next maxR maxC)
    {aa id r dd fa lk rt ci cs pcn lks ss f}
    (T : Active h M P s A as aa id r dd fa lk rt ci cs pcn lks ss f)
    (hpc : s.top.pc < f.code.length) (hst : s.steps < lim.maxSteps)
    (hdep : s.rest.length + 1 < lim.maxDepth)
    {dst : Option Nat} {callee : Nat} {args : List Nat} {g : Compiler.Ccam.Func}
    (hg : P.funcs[callee]? = some g) (hds : DstOk f dst g.retType) {sa : Nat}
    (L5 : Later h h5 (· = m)) (hM : h5[m]? = some M.count.obj)
    (site : SiteAt h5 M.frames sa dst callee args)
    {nr : Nat} {as5 : List Nat} {regs : RegFile} (H5 : RegsAt h5 nr as5 g.regTypes regs)
    (hnew : ∀ x ∈ as5, h.length ≤ x) (hnr : h.length ≤ nr) (F : Nat) (hF : 1 ≤ F) (cr av ga : Nat)
    (k : Int) (ia : Nat) :
    ∃ h' env', execs (globVal program F) (callN program F) F (callBody.drop 12)
        (("new_registers", .ref nr) :: ("callee_registers", .ref cr) :: ("argument_values", .ref av) ::
          ("callee", .ref ga) :: ("site", .ref sa) :: ("call_site_index", .int k) ::
          fetchEnv s.top.pc ia fa aa m) h5 = .ok (.ret .unit, env', h') ∧
      Leaves h' m P lim (.cont { s with
        steps := s.steps + 1
        top := { fn := callee, pc := 0, regs, dst }
        rest := { s.top with pc := s.top.pc + 1 } :: s.rest }) := by
  obtain ⟨n, rfl⟩ : ∃ n, F = n + 1 := ⟨F - 1, by omega⟩
  obtain ⟨ii, dd', ar, hsi, hdd, -, -⟩ := site
  have b := R.bounds
  have sl := stackOf_length s
  have hdp := R.depth
  have hids := R.ids
  have hsteps := R.steps
  have hM0 := R.machine
  have hfr0 := T.frame.obj
  have hlen := R.len
  have nm : ∀ {b : Nat} {o : Obj}, h[b]? = some o → (∀ fs, o ≠ .struct "CCAMCallMachine" fs) → b ≠ m := by
    rintro b o hb hn rfl; rw [hM0] at hb; exact hn _ (Option.some.inj hb).symm
  have old : ∀ {b : Nat} {o : Obj}, h[b]? = some o → (∀ fs, o ≠ .struct "CCAMCallMachine" fs) → h5[b]? = some o := by
    intro b o hb hn; rw [L5.2 b (lt_of_holds hb) (nm hb hn), hb]
  have hfr := old hfr0 (by simp [frameObj])
  have hl := old R.list (by simp)
  have hne : aa ≠ m := nm hfr0 (by simp [frameObj])
  have hnl : M.frames ≠ m := nm R.list (by simp)
  have hal : aa ≠ M.frames := by intro e; have := R.list; rw [← e, hfr0] at this; simp [frameObj] at this
  have hidx : (A.map Val.ref)[s.rest.length]? = some (.ref aa) := by simp [T.addr]
  have hlt1 := lt_of_holds hM
  have G5 := T.frame.regs.keep hM0 L5
  -- the caller moves on
  let top' : Frame := { s.top with pc := s.top.pc + 1 }
  have e1 : fit ((s.top.pc : Int) + 1) = .ok (.int ((s.top.pc + 1 : Nat) : Int)) :=
    fit_succ hpc T.func.small.1
  have e2 : fit (M.depth - 1) = .ok (.int ((s.rest.length : Nat) : Int)) := by
    rw [show M.depth - 1 = ((s.rest.length : Nat) : Int) by omega]
    exact fit_ok (by unfold intMin; omega) (by omega)
  have p1 := holds_set hfr (frameObj id top' r dd)
  have p2 := holds_set_ne (o' := frameObj id top' r dd) hM hne
  have p3 := holds_set_ne (o' := frameObj id top' r dd) hl hal
  have p4 := holds_set_ne (b := aa) (o' := frameObj id top' r dd) hsi
    (by intro e; rw [e, hsi] at hfr; simp [frameObj] at hfr)
  have a1 := H5.ne_of_struct hfr (by decide)
  have a2 := G5.ne_of_struct hfr (by decide)
  have p5 := H5.set (frameObj id top' r dd) a1.1 a1.2
  have p6 := G5.set (frameObj id top' r dd) a2.1 a2.2
  have L6 : Later h (h5.set aa (frameObj id top' r dd)) (Touched m M.frames aa (as s.rest.length)) :=
    (L5.mono fun _ e => .inl e).trans (later_set _ _ (.inr (.inr (.inl rfl))))
  obtain ⟨h6, hh6⟩ := name_heap (h5.set aa (frameObj id top' r dd))
  rw [hh6] at p1 p2 p3 p4 p5 p6 L6
  have p7 := setIndex_same p3 hidx
  -- the new frame
  let fr' : Frame := { fn := callee, pc := 0, regs, dst }
  let o7 : Obj := frameObj M.nextId fr' nr dd'
  have q0 := holds_new h6 o7 []
  have q1 := holds_append p1 [o7]
  have q2 := holds_append p2 [o7]
  have q3 := holds_append p3 [o7]
  have q5 := p5.append [o7]
  have q6 := p6.append [o7]
  have L7 : Later h (h6 ++ [o7]) (Touched m M.frames aa (as s.rest.length)) := L6.trans (later_append _ _ _)
  have hn6 : h.length ≤ h6.length := L6.1
  have hmn : m ≠ h6.length := by have := lt_of_holds p2; omega
  have hfn : M.frames ≠ h6.length := by have := lt_of_holds p3; omega
  obtain ⟨h7, hh7⟩ := name_heap (h6 ++ [o7])
  rw [hh7] at q0 q1 q2 q3 q5 q6 L7
  -- the machine
  let M8 : MachineRec := { M.count with nextId := M.nextId + 1 }
  let M' : MachineRec := { M with depth := M.depth + 1, nextId := M.nextId + 1, steps := M.steps + 1 }
  let l' : Obj := .list ((pushed A (s.rest.length + 1) h6.length).map .ref)
  have r2 := holds_set q2 M8.obj
  have r3 := holds_set_ne (o' := M8.obj) q3 hnl.symm
  have t2 := holds_set_ne (o' := l') r2 hnl
  have t3 := holds_set r3 l'
  have u3 := holds_set_ne (o' := M'.obj) t3 hnl.symm
  have u2 := holds_set t2 M'.obj
  have u0 := holds_set_ne (o' := M'.obj) (holds_set_ne (o' := l') (holds_set_ne (o' := M8.obj) q0 hmn) hfn) hmn
  have u1 := holds_set_ne (o' := M'.obj) (holds_set_ne (o' := l') (holds_set_ne (o' := M8.obj) q1 hne.symm) hal.symm) hne.symm
  have L10 : Later h (((h7.set m M8.obj).set M.frames l').set m M'.obj)
      (Touched m M.frames aa (as s.rest.length)) :=
    ((L7.trans (later_set _ _ (.inl rfl))).trans (later_set _ _ (.inr (.inl rfl)))).trans
      (later_set _ _ (.inl rfl))
  have carry : ∀ {x as' ts regs'}, RegsAt h7 x as' ts regs' → x ≠ M.frames →
      RegsAt (((h7.set m M8.obj).set M.frames l').set m M'.obj) x as' ts regs' := by
    intro x as' ts regs' H hx
    have a := H.ne_of_struct q2 (by decide)
    have c : M.frames ∉ as' := fun hm => by obtain ⟨fs, e⟩ := H.kind hm; rw [q3] at e; simp at e
    exact ((H.set _ a.1 a.2).set _ hx.symm c).set _ a.1 a.2
  have u5 := carry q5 (by have := lt_of_holds R.list; omega)
  have u6 := carry q6 T.frame.other
  have e3 : fit (M.nextId + 1) = .ok (.int (M.nextId + 1)) :=
    fit_ok (by unfold intMin; omega) (by omega)
  have e4 : fit (M.depth + 1) = .ok (.int (M.depth + 1)) :=
    fit_ok (by unfold intMin; omega) (by omega)
  have e5 : ¬M.nextId ≤ 0 := by omega
  have e6 : ¬M.nextId = intMax := by omega
  refine ⟨((h7.set m M8.obj).set M.frames l').set m M'.obj, ("next", .ref h6.length) :: ("new_registers", .ref nr) :: ("callee_registers", .ref cr) :: ("argument_values", .ref av) :: ("callee", .ref ga) :: ("site", .ref sa) :: ("call_site_index", .int k) :: fetchEnv s.top.pc ia fa aa m, ?_, ?_⟩
  · have e7 : M.depth = ((s.rest.length + 1 : Nat) : Int) := by omega
    by_cases hA : s.rest.length + 1 < A.length
    · have c1 : ((s.rest.length + 1 : Nat) : Int) < A.length := by omega
      have w := setIndex_at (.ref h6.length) r3 (k := s.rest.length + 1) (by simpa using hA)
      have hl' : l' = .list ((A.map Val.ref).set (s.rest.length + 1) (.ref h6.length)) := by
        simp only [l', pushed, if_pos hA, List.map_set]
      rw [← hl'] at w
      simp only [callBody, thenOf, callDispatch, ccam_call_machine_step, List.drop_succ_cons, List.drop_zero,
        MachineRec.obj, frameObj, MachineRec.count, fetchEnv, M8, M', o7, fr', top', e7, zero_cast] at *
      run_source [hfr, e1, e2, e3, e4, e5, e6, hh6, p1, p2, p3, p4, p7, hh7, q0, q1, q2, q3, r2, r3, w, t2, t3, max_val, List.length_map, c1]
    · have c1 : ¬((s.rest.length + 1 : Nat) : Int) < A.length := by omega
      have hl' : l' = .list (A.map Val.ref ++ [.ref h6.length]) := by
        simp only [l', pushed, if_neg hA, List.map_append, List.map_cons, List.map_nil]
      rw [hl'] at t2 t3 ⊢
      simp only [callBody, thenOf, callDispatch, ccam_call_machine_step, List.drop_succ_cons, List.drop_zero,
        MachineRec.obj, frameObj, MachineRec.count, fetchEnv, M8, M', o7, fr', top', e7, zero_cast] at *
      run_source [hfr, e1, e2, e3, e4, e5, e6, hh6, p1, p2, p3, p4, p7, hh7, q0, q1, q2, q3, r2, r3, t2, t3, max_val, List.length_map, c1]
  · obtain ⟨h10, hh10⟩ := name_heap (((h7.set m M8.obj).set M.frames l').set m M'.obj)
    rw [hh10] at u0 u1 u2 u3 u5 u6 L10 ⊢
    have hlA : s.rest.length + 1 ≤ A.length := by omega
    let as' : Nat → List Nat := fun j => if j = s.rest.length + 1 then as5 else as j
    have hs1 : stackOf s = s.rest.reverse ++ [s.top] := rfl
    have hsk := R.stack
    have hlk := R.linked
    rw [hs1] at hsk hlk
    refine ⟨M', pushed A (s.rest.length + 1) h6.length, as', _, _, _, _,
      R.next (keeps_touched hM0 hfr0 (fun x hx => T.frame.regs.kind hx) ⟨_, R.list⟩ L10) u2 u3
        (by simpa [stackOf] using pushed_length hlA) ?_ ?_ (by simp [stackOf]; omega)
        (by simp; omega) (by simp; omega) (by simp [stackOf]; omega)⟩
    · have hs2 := hsk.replace hM0 ⟨_, R.list⟩ (by simpa using T.addr) (by simpa using L10)
        (fr' := top') (f' := f) (id' := id) (r' := r) (dd' := dd)
        (by simpa using ⟨T.frame.func, u1, u6, T.frame.dest, T.frame.other, T.frame.pos⟩)
      have hlen2 : (s.rest.reverse ++ [top']).length = s.rest.length + 1 := by simp
      have := hs2.snoc (A' := pushed A (s.rest.length + 1) h6.length) (as' := as') (a := h6.length)
        (fr := fr') (f := g) (id := M.nextId) (r := nr) (dd := dd')
        (fun j hj => pushed_old hlA (by rw [hlen2] at hj; exact hj))
        (fun j hj => by rw [hlen2] at hj; simp only [as']; rw [if_neg (by omega)])
        (by rw [hlen2]; exact pushed_new hlA)
        (by rw [hlen2]; simp only [as', if_true]
            exact ⟨hg, u0, u5, hdd, by have := lt_of_holds R.list; omega, hids.1⟩)
        (fun j b hj hb => by
          rw [hlen2] at hj ⊢
          obtain ⟨fr, hfrj⟩ : ∃ fr, (s.rest.reverse ++ [s.top])[j]? = some fr :=
            ⟨_, List.getElem?_eq_getElem (by simp; omega)⟩
          obtain ⟨b', _, _, _, _, hb', FF⟩ := hsk.frames j fr hfrj
          obtain rfl : b = b' := by simpa [hb] using hb'
          refine ⟨by have := lt_of_holds FF.obj; omega, fun x hx => ?_⟩
          obtain ⟨_, e⟩ := FF.regs.kind hx
          simp only [as', if_true]
          intro hm; have := hnew x hm; have := lt_of_holds e; omega)
      simpa [stackOf] using this
    · have := (hlk.retop (y := top') rfl rfl).snoc (y := fr') T.frame.func hg hds
      simpa [stackOf] using this

/-- The first loop, when every argument has a value. -/
theorem read_all {h : Heap} {m aa fa ga sa ar rt r : Nat} {as f g regs args}
    (C : CallSite h m aa fa ga sa ar rt r as f g regs args)
    (hv : ∀ (i a : Nat), args[i]? = some a → ∃ v, regs a = some v) (F : Nat)
    (hF : args.length + 4 ≤ F) (k pc : Int) (ia : Nat) : ∃ h', ArgsRead h h' g regs args args.length ∧
      loopN (globVal program F) (callN program F) F readLoop.1 readLoop.2.1 readLoop.2.2 F
        (callEnv 0 h.length ga sa k (fetchEnv pc ia fa aa m)) (h ++ [.list []]) =
      .ok (.next, callEnv (args.length : Nat) h.length ga sa k (fetchEnv pc ia fa aa m), h') := by
  obtain ⟨h', I, H⟩ := loop_inv (glob := globVal program F) (call := callN program F) (fuel := F)
    (c := readLoop.1) (body := readLoop.2.1) (step := readLoop.2.2)
    (fun i => callEnv (i : Nat) h.length ga sa k (fetchEnv pc ia fa aa m))
    (fun i h' => ArgsRead h h' g regs args i) args.length (env0 := callEnv 0 h.length ga sa k (fetchEnv pc ia fa aa m))
    (h0 := h ++ [.list []]) rfl
    ⟨grows_append _ _, [], holds_new _ _ _, rfl, by simp⟩ (fun i hi h' I => by
      obtain ⟨a, ha⟩ : ∃ a, args[i]? = some a := ⟨_, List.getElem?_eq_getElem hi⟩
      obtain ⟨v, hv⟩ := hv i a ha
      exact read_step C ha hv I F (by omega) k pc ia)
  refine ⟨h', I, ?_⟩
  have := H (F - args.length - 1 + 1)
  rw [show F - args.length - 1 + 1 + args.length = F by omega] at this
  rw [this]
  refine loop_done ?_ _
  obtain ⟨-, ⟨fs2, p3, p4⟩, p5, -⟩ := C
  simp only [readLoop, loopOf, callBody, thenOf, callDispatch, ccam_call_machine_step,
    List.drop_succ_cons, List.drop_zero, callEnv, fetchEnv]
  run_source [I.keep _ _ p3, p4, I.keep _ _ p5, List.length_map, Int.lt_irrefl, decide_false]

/-- The first loop, when the argument at `i` is the first without a value. -/
theorem read_some {h : Heap} {m aa fa ga sa ar rt r : Nat} {as f g regs args}
    (C : CallSite h m aa fa ga sa ar rt r as f g regs args) {i a : Nat}
    (hv : ∀ (j b : Nat), j < i → args[j]? = some b → ∃ v, regs b = some v)
    (ha : args[i]? = some a) (hn : regs a = none) (F : Nat)
    (hF : args.length + 4 ≤ F) (k pc : Int) (ia : Nat) (hfo : ∃ fs, h[fa]? = some (.struct "CCAMFunction" fs) ∧
      get fs "name" = some (.str f.name)) {Q : Heap → Prop}
    (trap : ∀ h2, Grows h h2 → ∃ h3, callN program F "ccam_call_machine_trap" [.ref m,
      .str "uninitialised_register", .str f.name, .int pc, .str ""] h2 = .ok (.ref m, h3) ∧ Q h3) :
    ∃ h3 env, Q h3 ∧
      loopN (globVal program F) (callN program F) F readLoop.1 readLoop.2.1 readLoop.2.2 F
        (callEnv 0 h.length ga sa k (fetchEnv pc ia fa aa m)) (h ++ [.list []]) = .ok (.ret .unit, env, h3) := by
  have hil := (List.getElem?_eq_some_iff.1 ha).1
  obtain ⟨h', I, H⟩ := loop_inv (glob := globVal program F) (call := callN program F) (fuel := F)
    (c := readLoop.1) (body := readLoop.2.1) (step := readLoop.2.2)
    (fun i => callEnv (i : Nat) h.length ga sa k (fetchEnv pc ia fa aa m))
    (fun i h' => ArgsRead h h' g regs args i) i (env0 := callEnv 0 h.length ga sa k (fetchEnv pc ia fa aa m))
    (h0 := h ++ [.list []]) rfl
    ⟨grows_append _ _, [], holds_new _ _ _, rfl, by simp⟩ (fun j hj h' I => by
      obtain ⟨b, hb⟩ : ∃ b, args[j]? = some b := ⟨_, List.getElem?_eq_getElem (by omega)⟩
      obtain ⟨v, hv⟩ := hv j b hj hb
      exact read_step C hb hv I F (by omega) k pc ia)
  obtain ⟨h3, env, hQ, E⟩ := read_fail C ha hn I F (by omega) k pc ia hfo trap
  refine ⟨h3, env, hQ, ?_⟩
  have := H (F - i - 1 + 1)
  rw [show F - i - 1 + 1 + i = F by omega] at this
  rw [this, E]

/-- The second loop. -/
theorem write_all {h h0 : Heap} {av nr : Nat} {ls as : List Nat} {g : Compiler.Ccam.Func}
    {vs : List CapstanVerification.Val} (hav : h[av]? = some (.list (ls.map .ref)))
    (hsm : (ls.length : Int) ≤ intMax) (hl : vs.length = ls.length)
    (hvs : ∀ (j b : Nat), ls[j]? = some b → ∃ t v, g.regTypes[j]? = some t ∧ vs[j]? = some v ∧
      ValOk v t ∧ h[b]? = some (regObj t (some v)))
    (hnew : ∀ x ∈ as, h.length ≤ x) (G : Grows h h0)
    (H : RegsAt h0 nr as g.regTypes fun _ => none) (F : Nat) (hF : ls.length + 4 ≤ F) (cr : Nat)
    (env : Env) : ∃ h', Grows h h' ∧ RegsAt h' nr as g.regTypes (fun r => vs[r]?) ∧
      loopN (globVal program F) (callN program F) F writeLoop.1 writeLoop.2.1 writeLoop.2.2 F
        (writeEnv 0 nr cr (("argument_values", .ref av) :: env)) h0 =
      .ok (.next, writeEnv (ls.length : Nat) nr cr (("argument_values", .ref av) :: env), h') := by
  obtain ⟨h', ⟨I1, I2⟩, L⟩ := loop_inv (glob := globVal program F) (call := callN program F) (fuel := F)
    (c := writeLoop.1) (body := writeLoop.2.1) (step := writeLoop.2.2)
    (fun i => writeEnv (i : Nat) nr cr (("argument_values", .ref av) :: env))
    (fun i h' => Grows h h' ∧ RegsAt h' nr as g.regTypes (argRegs vs i)) ls.length
    (env0 := writeEnv 0 nr cr (("argument_values", .ref av) :: env)) (h0 := h0) rfl
    ⟨G, by have : argRegs vs 0 = fun _ => none := by funext r; simp [argRegs]
           rw [this]; exact H⟩ (fun i hi h' I => by
      obtain ⟨h'', ⟨a, b, -⟩, e⟩ := write_step hav hsm hvs hnew hi I.1 I.2 F (by omega) cr env
      exact ⟨h'', ⟨a, b⟩, e⟩)
  refine ⟨h', I1, by rw [← argRegs_all, hl]; exact I2, ?_⟩
  have := L (F - ls.length - 1 + 1)
  rw [show F - ls.length - 1 + 1 + ls.length = F by omega] at this
  rw [this]
  refine loop_done ?_ _
  simp only [writeLoop, loopOf, callBody, thenOf, callDispatch, ccam_call_machine_step,
    List.drop_succ_cons, List.drop_zero, writeEnv]
  run_source [I1 _ _ hav, List.length_map, Int.lt_irrefl, decide_false]

theorem call_run {h m M P lim s A as rl next maxR maxC} (R : Rep h m M P lim s A as rl next maxR maxC)
    {aa id r dd fa lk rt ci cs pcn lks ss f}
    (T : Active h M P s A as aa id r dd fa lk rt ci cs pcn lks ss f) {ia fs dst callee args}
    (hia : h[ia]? = some (.struct "CCAMInstruction" fs)) (hf : InstrFields fs (.call dst callee args))
    (hi : f.code[s.top.pc]? = some (.call dst callee args)) {g : Compiler.Ccam.Func}
    (hg : P.funcs[callee]? = some g) (hgp : g.paramCount ≤ g.regTypes.length)
    (ok : InstrOk P f (.call dst callee args)) (hst : s.steps < lim.maxSteps) (F : Nat)
    (hF : s.rest.length + 5 ≤ F) (hF' : g.regTypes.length + 5 ≤ F) :
    ∃ h', Runs' F m aa fa ia s.top.pc h h' ∧ Leaves h' m P lim (step P lim s) := by
  obtain ⟨h1, C⟩ := count_step R T hia hst
  have f1 : get fs "op" = some (.int 17) := hf
  obtain ⟨g', hg', hds, hty⟩ := ok
  obtain rfl : g = g' := by simpa [hg] using hg'
  obtain ⟨t1, t2, t3⟩ := call_types hgp hty
  have b := R.bounds
  have sl := stackOf_length s
  have hdep := R.depth
  have hM := R.machine
  have hfr := T.frame.obj
  have C0 := C
  obtain ⟨h1s, hL1, hK1, h1f, hM1, hfr1, hfo1, hia1, hmem, hne⟩ := C0
  have FA := T.func.keep hK1
  obtain ⟨k, sa, hk, hsa, SA⟩ := FA.call _ _ _ _ hi
  obtain ⟨ga, glk, grt, gci, gcs, gpc, glks, gss, GA, hgi, -⟩ := (R.prog.keep hK1).func hg
  have SA0 := SA
  obtain ⟨ii, dd', ar, hsi, hdd, -, har⟩ := SA0
  have hrow : getIndex h1 (.ref M.lookup) (.int s.top.fn) = .ok (.ref lk) := by
    obtain ⟨⟨fas, las, _, e2, e3⟩, -⟩ := R.prog.keep hK1
    obtain ⟨⟨fas', las', _, e2', e3'⟩, hn⟩ := R.prog
    have h2 : h1[M.lookup]? = h[M.lookup]? := by rw [hK1 _ _ e2' hn.2, e2']
    have := T.row_at
    simpa only [getIndex, getList_ref, h2] using this
  have x1 := index_at FA.row hk
  have x2 := index_at FA.sites hsa
  have hG := T.frame.regs.keep hM C.later
  have CS : CallSite h1 m aa fa ga sa ar grt r (as s.rest.length) f g s.top.regs args :=
    ⟨⟨_, hfr1, rfl⟩, ⟨_, hsi, rfl⟩, har, ⟨_, GA.obj, rfl⟩, GA.types, hG,
      fun i a ha => by obtain ⟨t, e1, e2, -⟩ := t3 i a ha; exact ⟨t, e1, e2⟩,
      by have := GA.small.2; omega⟩
  have e0 : ¬(k : Int) < 0 := by omega
  -- a trap once the heap has only grown since the step was counted
  have trap : ∀ (t : TrapCode) h2, Grows h1 h2 → ∃ h3, callN program F "ccam_call_machine_trap" [.ref m,
      .str (trapText t), .str f.name, .int s.top.pc, .str (trapDetail t)] h2 = .ok (.ref m, h3) ∧
        Ends h3 m P (.trap t s.top.fn s.top.pc) := fun t h2 G =>
    trap_ends (P := P) (G _ _ hM1) (by exact hdep) (by omega)
      (((R.stack.ids R.list R.len).keep hM hL1).grow G) (hmem.grow G) T.frame.func t F hF
  have hn := holds_new h1 (.list []) []
  -- the part before the first loop
  have start : ∀ (rest : List Stmt), execs (globVal program F) (callN program F) F (callBody.take 6 ++ rest)
      (fetchEnv s.top.pc ia fa aa m) h =
      execs (globVal program F) (callN program F) F rest
        (("argument_values", .ref h1.length) :: ("callee", .ref ga) :: ("site", .ref sa) ::
          ("call_site_index", .int k) :: fetchEnv s.top.pc ia fa aa m) (h1 ++ [.list []]) := by
    intro rest
    simp only [callBody, thenOf, callDispatch, ccam_call_machine_step, List.drop_succ_cons, List.drop_zero,
      List.take_succ_cons, List.take_zero, List.cons_append, List.nil_append, fetchEnv, MachineRec.obj, frameObj, MachineRec.count] at *
    run_source [hM, h1f, h1s, hM1, hfr1, hrow, x1, e0, hfo1, x2, hsi, hgi]
  have finish : ∀ h', (∃ env', execs (globVal program F) (callN program F) F callBody
      (fetchEnv s.top.pc ia fa aa m) h = .ok (.ret .unit, env', h')) → Runs' F m aa fa ia s.top.pc h h' := by
    intro h' ⟨env', H⟩
    obtain ⟨n, rfl⟩ : ∃ n, F = n + 1 := ⟨F - 1, by omega⟩
    have hd : callDispatch = .ite (.bin .eq (.field (.var "instruction") "op") (.glob "CCAM_OP_CALL"))
      callBody [] :: callDispatch.drop 1 := rfl
    simp only [Runs', fetchEnv] at H ⊢
    rw [hd]
    generalize callDispatch.drop 1 = rest
    generalize callBody = cb at H ⊢
    run_source [hia, f1, op_call, decide_true, H]
  have hi1 : ∀ (i a : Nat), args[i]? = some a → s.top.regs a = none ∨ ∃ v, s.top.regs a = some v := by
    intro i a _; cases s.top.regs a <;> simp
  rw [callBody_split] at finish
  simp only [List.append_assoc, List.cons_append] at finish
  rcases first_failure (fun i => ∀ a, args[i]? = some a → ∃ v, s.top.regs a = some v) args.length with
    hall | ⟨i, hil, hbefore, hbad⟩
  rotate_left
  · -- an argument was never written
    obtain ⟨a, ha⟩ : ∃ a, args[i]? = some a := ⟨_, List.getElem?_eq_getElem hil⟩
    have hnone : s.top.regs a = none := by
      cases e : s.top.regs a with
      | none => rfl
      | some v => exact absurd (fun b hb => by
          obtain rfl : a = b := by simpa [ha] using hb
          exact ⟨v, e⟩) hbad
    obtain ⟨h3, env, hQ, E⟩ := read_some CS (fun j b hj hb => hbefore j hj b hb) ha hnone F (by omega) k
      s.top.pc ia ⟨_, hfo1, rfl⟩ (trap .uninitialisedRegister)
    refine ⟨h3, finish h3 ?_, ?_⟩
    · rw [start]
      simp only [callEnv, fetchEnv] at E ⊢
      run_source [E]
      exact ⟨_, rfl⟩
    · have hr := readArgs_unset (f := f) (regs := s.top.regs) args (g.regTypes.take g.paramCount) i t1
        (fun j b t hj hb ht => by
          obtain ⟨t', e1, e2, e3⟩ := t3 j b hb
          obtain rfl : t = t' := by simpa [e3] using ht.symm
          obtain ⟨v, hv⟩ := hbefore j hj b hb
          exact ⟨(List.getElem?_eq_some_iff.1 e2).1, v, hv, T.frame.regs.typed _ _ _ e2 hv⟩)
        ⟨a, ha, by obtain ⟨t', _, e2, _⟩ := t3 i a ha; exact (List.getElem?_eq_some_iff.1 e2).1, hnone⟩
      have : step P lim s = .done (.trap .uninitialisedRegister s.top.fn s.top.pc) := by
        simp [step, hst, T.frame.func, hi, Compiler.Ccam.exec, hg, hr]
      rw [this]; exact hQ
  obtain ⟨vs, hr, hvl, hvs⟩ := readArgs_ok (f := f) (regs := s.top.regs) args (g.regTypes.take g.paramCount) t1
    (fun j b t hb ht => by
      obtain ⟨t', e1, e2, e3⟩ := t3 j b hb
      obtain rfl : t = t' := by simpa [e3] using ht.symm
      obtain ⟨v, hv⟩ := hall j (List.getElem?_eq_some_iff.1 hb).1 b hb
      exact ⟨(List.getElem?_eq_some_iff.1 e2).1, v, hv, T.frame.regs.typed _ _ _ e2 hv⟩)
  obtain ⟨h3, I, E⟩ := read_all CS (fun j b hb => hall j (List.getElem?_eq_some_iff.1 hb).1 b hb) F (by omega) k
    s.top.pc ia
  obtain ⟨G3, ls, hls, hll, hlv⟩ := I
  have G3 : Grows h1 h3 := G3
  have hM3 := G3 _ _ hM1
  by_cases hd : s.rest.length + 1 < lim.maxDepth
  rotate_left
  · obtain ⟨h4, hr4, hQ⟩ := trap .callDepthExceeded h3 G3
    refine ⟨h4, finish h4 ?_, ?_⟩
    · rw [start]
      simp only [callEnv, fetchEnv] at E ⊢
      have hfo3 := G3 _ _ hfo1
      have hmx := R.maxDepth
      have c : M.maxDepth ≤ M.depth := by omega
      simp only [trapDetail, trapText] at hr4
      generalize callBody.drop 12 = r5
      simp only [callMid, callBody, thenOf, callDispatch, ccam_call_machine_step, List.drop_succ_cons, List.drop_zero,
        List.take_succ_cons, List.take_zero, List.cons_append, List.nil_append, MachineRec.obj,
        MachineRec.count] at *
      run_source [E, hM3, c, hfo3, hr4]
      exact ⟨_, rfl⟩
    · have : step P lim s = .done (.trap .callDepthExceeded s.top.fn s.top.pc) := by
        simp [step, hst, T.frame.func, hi, Compiler.Ccam.exec, hg, hr, hd]
      rw [this]; exact hQ
  -- the callee's registers
  have GA3 := G3 _ _ GA.types
  obtain ⟨m', rfl⟩ : ∃ m', F = m' + 1 := ⟨F - 1, by omega⟩
  have hc := registers_create_run g.regTypes grt h3 GA3 GA.small.2 m' (by omega)
  have hnl := newRegs_length h3 g.regTypes g.regTypes.length (Nat.le_refl _)
  have hN := newRegs_regsAt h3 g.regTypes [.struct "CCAMRegisterFileResult"
    [("ok", .bool true), ("registers", .ref h3.length), ("error", .str "")]]
  have hres := holds_new (newRegs h3 g.regTypes g.regTypes.length) (.struct "CCAMRegisterFileResult"
    [("ok", .bool true), ("registers", .ref h3.length), ("error", .str "")]) []
  rw [hnl] at hres
  have G4 : Grows h3 (newRegs h3 g.regTypes g.regTypes.length ++ [.struct "CCAMRegisterFileResult"
      [("ok", .bool true), ("registers", .ref h3.length), ("error", .str "")]]) :=
    (grows_append h3 _).trans (grows_append _ _)
  obtain ⟨h4, hh4⟩ := name_heap (newRegs h3 g.regTypes g.regTypes.length ++
    [.struct "CCAMRegisterFileResult" [("ok", .bool true), ("registers", .ref h3.length), ("error", .str "")]])
  rw [hh4] at hc hN hres G4
  obtain ⟨h5, G5, H5, E2⟩ := write_all (vs := vs) hls (by have := CS.small; omega) (by omega)
    (fun j b hb => by
      have hj : j < args.length := hll ▸ (List.getElem?_eq_some_iff.1 hb).1
      obtain ⟨-, t, v, e1, e2, e3, e4⟩ := hlv j _ b (List.getElem?_eq_getElem hj) hb
      exact ⟨t, v, e1, by rw [hvs, List.getElem?_eq_getElem hj]; exact e2, e3, e4⟩)
    (fun x hx => by simp at hx; omega) G4 hN (m' + 1) (by omega) (h3.length + 1 + g.regTypes.length)
    (("callee", .ref ga) :: ("site", .ref sa) :: ("call_site_index", .int k) :: fetchEnv s.top.pc ia fa aa m)
  have G15 := G3.trans G5
  have hl3 := (G3.later (fun _ => False)).1
  have hl1 := hL1.1
  obtain ⟨h', env', hx, hQ⟩ := enter_run R T (List.getElem?_eq_some_iff.1 hi).1 hst hd hg hds
    (hL1.trans (G15.later _)) (G15 _ _ hM1) (SA.keep fun a o e _ => G15 _ _ e) H5
    (fun x hx => by simp at hx; omega) (by omega) (m' + 1) (by omega) (h3.length + 1 + g.regTypes.length)
    h1.length ga k ia
  refine ⟨h', finish h' ?_, ?_⟩
  · rw [start]
    have hmx := R.maxDepth
    have c : ¬M.maxDepth ≤ M.depth := by omega
    have GO := G3 _ _ GA.obj
    simp only [callEnv, writeEnv, fetchEnv] at E E2 hx ⊢
    generalize callBody.drop 12 = r5 at hx ⊢
    simp only [callMid, callBody, thenOf, callDispatch, ccam_call_machine_step, List.drop_succ_cons, List.drop_zero,
      List.take_succ_cons, List.take_zero, List.cons_append, List.nil_append, MachineRec.obj,
      MachineRec.count] at *
    run_source [E, hM3, c, GO, hc, hres, E2, hx]
    exact ⟨_, rfl⟩
  · have : step P lim s = .cont { s with
        steps := s.steps + 1
        top := { fn := callee, pc := 0, regs := fun r => vs[r]?, dst }
        rest := { s.top with pc := s.top.pc + 1 } :: s.rest } := by
      simp [step, hst, T.frame.func, hi, Compiler.Ccam.exec, hg, hr, hd]
    rw [this]; exact hQ

end CapstanVerification.Source
