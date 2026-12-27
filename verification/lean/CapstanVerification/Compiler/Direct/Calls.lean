import CapstanVerification.Compiler.Direct.Arith

/-!
Calls and returns: the depth limit, copying the arguments, the return address, and the end of the
entry function.
-/

namespace CapstanVerification.Compiler.Direct

open X64 (Word Flags Cond upd evalCond)
open Ccam (Program Func Limits Frame Outcome TrapCode Next RegFile ValOk InRange Valid Reach DstOk)

variable {P : Program} {o : Options} {E : Env} {f : Func} {b : Nat} {cs : Ccam.State} {s : State}
  {Q : State → Prop}

theorem ofNat_sub8 {a : Nat} (h : 8 ≤ a) : BitVec.ofNat 64 a - 8 = BitVec.ofNat 64 (a - 8) :=
  ofNat_sub (d := 8) h

theorem Setup.low (H : Setup P o E) {a : Nat} {b : Byte} {r : List Byte} (h : Here E a (b :: r)) :
    a < 2 ^ 29 := by
  have := h.inside.2
  have hc := H.taken.code
  rw [H.image, H.base, elf, List.length_append, header_length] at this
  omega

/-! ### Arguments -/

theorem passArgs_length : ∀ (as : List Nat) (i : Nat), (passArgs P i as).length = 16 * as.length := by
  intro as
  induction as with
  | nil => intro i; rfl
  | cons a as ih =>
      intro i
      have h : ∀ x r n, (slot x r n).length = 8 := fun _ _ _ => rfl
      simp only [passArgs, List.length_append, ih, h, List.length_cons]
      omega

/-- Every argument register has a value of its type. -/
theorem read_args {regs : RegFile} : ∀ {as : List Nat} {ts : List Ty},
    as.map (fun a => f.regTypes[a]?) = ts.map some →
    (∀ a ∈ as, ∀ t, f.regTypes[a]? = some t → ∃ v, regs a = some v ∧ ValOk v t) →
    ∃ vs, Ccam.readArgs f regs as ts = .ok vs ∧ as.map regs = vs.map some ∧
      ∀ (j : Nat) (v : Val), vs[j]? = some v → ∃ t, ts[j]? = some t ∧ ValOk v t := by
  intro as
  induction as with
  | nil =>
      intro ts h _
      cases ts with
      | nil => exact ⟨[], rfl, rfl, fun j v h => by simp at h⟩
      | cons t ts => simp at h
  | cons a as ih =>
      intro ts h hr
      cases ts with
      | nil => simp at h
      | cons t ts =>
          simp only [List.map_cons, List.cons.injEq] at h
          obtain ⟨vs, h1, h2, h3⟩ := ih h.2 fun a ha => hr a (by simp [ha])
          obtain ⟨v, hv, hok⟩ := hr a (by simp) t h.1
          refine ⟨v :: vs, ?_, by simp [hv, h2], ?_⟩
          · simp only [Ccam.readArgs, readReg_some h.1 hv, hok, if_true, h1]
          · intro j w hw
            cases j with
            | zero => simp at hw; subst hw; exact ⟨t, rfl, hok⟩
            | succ j => simpa using h3 j w (by simpa using hw)

/-- Copy arguments `i`, `i + 1`, … into the new frame at `c`, which ends where the old one starts. -/
theorem x_args {b c : Nat} {regs : RegFile} (hb : b = c + slots P * 8) (hlo : E.lo ≤ c)
    (hhi : b + frameBytes P + 8 * off P ≤ E.hi) (hsm : E.hi < 2 ^ 64) (hslots : slots P ≤ 256) :
    ∀ (as : List Nat) (vs : List Val) (i : Nat) (s : State) (r : List Byte),
    as.map regs = vs.map some → (∀ a ∈ as, a < slots P) → i + as.length ≤ slots P →
    s.regs .rsp = BitVec.ofNat 64 c → InFrame P (slots P) regs s.mem b →
    Here E s.rip (passArgs P i as ++ r) →
    (∀ regs' m, (∀ q, q ≠ .rax → regs' q = s.regs q) →
      (∀ a, a < c + i * 8 ∨ b ≤ a → m a = s.mem a) →
      (∀ (j : Nat) (v : Val), vs[j]? = some v → rd64 m (c + (i + j) * 8) = enc v) →
      Here E (s.rip + 16 * as.length) r →
      Reaches E Q { s with regs := regs', mem := m, rip := s.rip + 16 * as.length }) →
    Reaches E Q s := by
  have ho := off_le (P := P)
  unfold frameBytes at hhi
  intro as
  induction as with
  | nil =>
      intro vs i s r hv _ _ _ _ hc hq
      cases vs with
      | cons v vs => simp at hv
      | nil => exact hq s.regs s.mem (fun _ _ => rfl) (fun _ _ => rfl) (fun j v h => by simp at h) hc
  | cons a as ih =>
      intro vs i s r hv ha hi hsp hf hc hq
      cases vs with
      | nil => simp at hv
      | cons v vs =>
          simp only [List.map_cons, List.cons.injEq] at hv
          have ha' := ha a (by simp)
          simp only [List.length_cons] at hi
          simp only [passArgs, List.append_assoc] at hc
          refine x_load (.inl rfl) (by omega) hc (spAddr_ofNat hsp (by omega)) ⟨by omega, by omega⟩ fun hc => ?_
          have hval : rd64 s.mem (c + (slots P + off P + a) * 8) = enc v := by
            rw [show c + (slots P + off P + a) * 8 = b + (off P + a) * 8 by omega]
            exact hf a v hv.1 ha'
          refine x_store (a := c + i * 8) (by omega) hc (spAddr_ofNat hsp (by omega))
            ⟨by omega, by omega⟩ fun hc => ?_
          refine ih vs (i + 1) _ r hv.2 (fun a h => ha a (by simp [h])) (by omega) hsp ?_ hc ?_
          · exact hf.same (Nat.le_refl _) fun x hx => wr_out (by omega)
          intro regs' m h1 h2 h3 hc
          have e : s.rip + 8 + 8 + 16 * as.length = s.rip + 16 * (a :: as).length := by
            simp only [List.length_cons]; omega
          have hq := hq regs' m (fun q hq => (h1 q hq).trans (if_neg hq)) ?_ ?_ (e ▸ hc)
          · rw [← e] at hq; exact hq
          · intro x hx
            rw [h2 x (by omega)]
            exact wr_out (by omega)
          · intro j w hw
            cases j with
            | zero =>
                simp only [List.getElem?_cons_zero, Option.some.injEq] at hw
                subst hw
                rw [rd64_congr fun x h4 h5 => h2 x (by omega)]
                show rd64 (wr s.mem (c + i * 8) 8 (rd64 s.mem (c + (slots P + off P + a) * 8))) _ = _
                rw [hval]; exact rd64_same
            | succ j =>
                rw [show i + (j + 1) = i + 1 + j by omega]
                exact h3 j w (by simpa using hw)

/-! ### `call` -/

theorem follow2 {ι : Type} {s : State} {t : ι → State} {p q : ι → Prop} {n fn pc : Nat}
    {r : Except TrapCode Next} (h : ∀ Q, (∀ i, p i → q i → Reaches E Q (t i)) → Reaches E Q s)
    (ht : ∀ i, p i → q i → FollowsE P o E n fn pc (t i) r) : FollowsE P o E n fn pc s r := by
  cases r with
  | error e => exact h _ ht
  | ok n => cases n <;> exact h _ ht


theorem calls_of {k : Nat} {g : Func} (H : Setup P o E) (hg : P.funcs[k]? = some g) (hk : k ≠ P.entry) :
    calls P = true := by
  obtain ⟨e, he, _⟩ := H.valid.entry
  have h1 := lt_of_get hg
  have h2 := lt_of_get he
  simp only [calls, decide_eq_true_eq]
  omega

theorem call_sim {dst : Option Nat} {callee : Nat} {args : List Nat} {g : Func} (H : Setup P o E)
    (h : Ready P o E f b cs s (.call dst callee args))
    (hg : P.funcs[callee]? = some g) (hdst : DstOk f dst g.retType)
    (hargs : args.map (fun a => f.regTypes[a]?) = (g.regTypes.take g.paramCount).map some)
    (hc : At P o E s.rip (body P o cs.top.fn f (.call dst callee args))) :
    FollowsE P o E cs.steps cs.top.fn cs.top.pc s
      (Ccam.exec P (limits o) f cs (.call dst callee args)) := by
  have hne : callee ≠ P.entry := fun e => H.taken.noEntryCall f (List.mem_of_getElem? h.inv.func) _
    (List.mem_of_getElem? h.code) dst args (by rw [e])
  have hcalls := calls_of H hg hne
  have hoff : off P = 1 := by simp [off, hcalls]
  have hn := h.next
  have hlow := h.low
  have hlive := h.inv.live
  have hhi := h.inv.hi
  have hsl := H.slots'
  have hsm := H.small
  have hgs := le_slots hg
  have hfs := le_slots h.inv.func
  have hgok := H.valid.funcs g (List.mem_of_getElem? hg)
  have hp := hgok.params
  have hlen : args.length = g.paramCount := by
    have := congrArg List.length hargs
    simp only [List.length_map, List.length_take] at this
    omega
  have hreg : ∀ a ∈ args, a < f.regTypes.length := by
    intro a ha
    have : f.regTypes[a]? ∈ (g.regTypes.take g.paramCount).map some := by
      rw [← hargs]; exact List.mem_map.mpr ⟨a, ha, rfl⟩
    obtain ⟨t, _, ht⟩ := List.mem_map.mp this
    exact lt_of_get ht.symm
  obtain ⟨vs, hr, hvs, hvt⟩ := read_args (regs := cs.top.regs) hargs fun a ha t ht =>
    h.read H (by simpa [reads] using ha) ht
  have hvl : vs.length = args.length := by simpa using (congrArg List.length hvs).symm
  have hlt := trap_lt H.base H.image H.taken.code h.inv.func codeDepth
  have hge := addr_lt H.base H.image H.taken.code hg (hgok.flow 0 .entry)
  simp only [Ccam.exec, hg, hr]
  simp only [At, body, jcc, call, place, List.cons_append, List.nil_append, List.append_assoc] at hc
  refine follow2 (fun Q hq => x_cmp_r8 (h.inv.depth hcalls) (by omega) hc hq) fun fl hfl hc => ?_
  refine follow1 (fun Q hq => x_jcc (.inr (.inl ⟨rfl, rfl⟩)) hc rfl
    (by show s.rip + 4 < _; omega) (by omega) hfl hq) fun hc => ?_
  by_cases hd : cs.rest.length + 1 < 16
  case neg =>
    have : 16 ≤ cs.rest.length + 1 := by omega
    simp only [show ¬ cs.rest.length + 1 < (limits o).maxDepth from hd, if_false, this, decide_true, if_true]
    refine Inv.trap (f := f) (b := b) H ?_ 3 (fun e => h.noted e) (.inr (.inr (.inr ⟨rfl, rfl⟩))) rfl
    exact h.inv.keep rfl rfl rfl rfl rfl
  have hnd : ¬ 16 ≤ cs.rest.length + 1 := by omega
  simp only [show cs.rest.length + 1 < (limits o).maxDepth from hd, if_true, hnd, decide_false,
    Bool.false_eq_true, if_false]
  -- the new frame
  have hfl := h.inv.floor
  have hfloor : Floor P E (cs.rest.length + 1 + 1) (b - frameBytes P - 8) ∧
      E.lo + 1136 + frameBytes P + 8 ≤ b := by
    unfold Floor at hfl ⊢
    rw [hcalls, if_pos rfl] at hfl ⊢
    rw [show 16 - (cs.rest.length + 1) = 16 - (cs.rest.length + 1 + 1) + 1 by omega, Nat.succ_mul] at hfl
    omega
  have hF : frameBytes P = slots P * 8 := rfl
  refine follow' (fun Q hq => x_adjust (by omega) hc hq) fun fl hc => ?_
  simp only [if_true]
  have hsp : s.regs .rsp - BitVec.ofNat 64 (slots P * 8) = BitVec.ofNat 64 (b - frameBytes P) := by
    rw [h.inv.sp, ofNat_sub (by omega), hF]
  refine x_args (P := P) (b := b) (c := b - frameBytes P) (regs := cs.top.regs) (by omega) (by omega)
    hhi hsm hsl args vs 0 _ _ hvs (fun a ha => Nat.lt_of_lt_of_le (hreg a ha) hfs) (by omega)
    hsp ?_ hc ?_
  · intro r v hv _
    obtain ⟨t, ht, _⟩ := h.inv.wt r v hv
    exact h.inv.regs r v hv (lt_of_get ht)
  intro regs' m h1 h2 h3 hc
  refine x_inc (n := cs.rest.length + 1) ?_ (by omega) hc fun fl hc => ?_
  · show regs' .r8 = _
    rw [h1 _ (by decide)]; exact h.inv.depth hcalls
  have hsp' : regs' .rsp = BitVec.ofNat 64 (b - frameBytes P) := by
    rw [h1 _ (by decide)]; exact hsp
  have hsp8 : regs' .rsp - 8 = BitVec.ofNat 64 (b - frameBytes P - 8) := by
    rw [hsp']; exact ofNat_sub8 (by omega)
  refine x_call (a := b - frameBytes P - 8) hc (by
      show s.rip + 4 + 2 + 4 + (adjust true (slots P * 8) ++ (passArgs P 0 args ++
        bytes [65, 255, 192])).length + 1 + 4 = s.rip + 4 + 6 + 7 + 16 * args.length + 3 + 5
      rw [List.length_append, List.length_append, passArgs_length]
      show s.rip + 4 + 2 + 4 + (7 + (16 * args.length + 3)) + 1 + 4 = _
      omega)
    (by show s.rip + 4 + 6 + 7 + 16 * args.length + 3 < _; omega) (by omega) ?_
    ⟨by omega, by omega⟩ fun hc => ?_
  · show (regs' .rsp - 8).toNat = _
    rw [hsp8]; exact toNat_ofNat (by omega)
  -- the callee's state
  have hra : s.rip + 4 + 6 + 7 + 16 * args.length + 3 + 5 < 2 ^ 29 :=
    H.low (b := 65) (r := [255#8, 200#8] ++ _) hc
  have hsame : SameAbove b s.mem (wr m (b - frameBytes P - 8) 8
      (BitVec.ofNat 64 (s.rip + 4 + 6 + 7 + 16 * args.length + 3 + 5))) := by
    intro x hx
    rw [wr_out (by omega)]
    exact h2 x (.inr hx)
  refine .here ⟨g, b - frameBytes P - 8, ⟨hg, hsp8, ?_, ?_, ?_, 
    by show cs.rest.length + 1 + 1 ≤ 16; omega, hfloor.1,
    by simp [hne], fun _ => hcalls, h.inv.used, ?_, fun _ => ?_, h.inv.fresh⟩, .entry, ?_, rfl⟩
  · intro r v hv _
    have := h3 r v hv
    rw [hoff]
    show rd64 (wr m _ 8 _) _ = _
    rw [rd64_other (by omega), show b - frameBytes P - 8 + (1 + r) * 8 = b - frameBytes P + (0 + r) * 8 by omega]
    exact this
  · intro r v hv
    obtain ⟨ty, hty, hok⟩ := hvt r v hv
    refine ⟨ty, ?_, hok⟩
    rw [List.getElem?_take] at hty
    split at hty
    · exact hty
    · simp at hty
  · refine ⟨f, s.rip + 4 + 6 + 7 + 16 * args.length + 3 + 5, [], h.inv.func, rd64_same,
      hra, ?_, ?_,
      hdst, h.inv.wt, .next h.reach h.code (by simp [Ccam.succs]), ?_, ?_, h.inv.entry, ?_⟩
    · simp only [afterCall, List.append_assoc]; exact hc
    · rw [← hn]
      simp only [body, size, jcc, call, afterCall, List.map_cons, List.map_nil, List.cons_append,
        List.nil_append, List.sum_cons, List.sum_nil, Item.size, List.length_append, bytes_length,
        List.length_cons, List.length_nil, passArgs_length]
      have : ∀ r n, (adjust r n).length = 7 := fun _ _ => rfl
      have hsz : ∀ x r n, (slot x r n).length = 8 := fun _ _ _ => rfl
      simp only [this]
      cases dst <;> simp only [List.length_nil, hsz] <;> omega
    · intro r hr hnone hd
      obtain ⟨p1, p2⟩ := h.blank r hr hnone (by simp)
      exact ⟨p1, .next p2 h.code hd (by simp [Ccam.succs])⟩
    · rw [show b - frameBytes P - 8 + 8 + frameBytes P = b by omega]
      exact h.inv.regs.same (Nat.le_refl _) hsame
    · rw [show b - frameBytes P - 8 + 8 + frameBytes P = b by omega]
      exact h.inv.stk.same hsame
  · exact (h1 .r9 (by decide)).trans h.inv.fuel
  · rfl
  · intro r hr hnone _
    have : vs.length ≤ r := by simpa using hnone
    exact ⟨by omega, .entry⟩

/-! ### Returns -/

/-- What `rax` holds for a returned value. -/
def RetOk (f : Func) : Option Val → Word → Prop
  | some v, w => ∃ t, f.retType = some t ∧ ValOk v t ∧ w = enc v
  | none, _ => f.retType = none

/-- `ret` in a function that was called. -/
theorem return_sim {n pc : Nat} {v : Option Val} {l : List Byte} (H : Setup P o E)
    (h : Inv P o E f b cs s) (hrest : cs.rest ≠ []) (hv : RetOk f v (s.regs .rax))
    (hc : Here E s.rip (bytes [195] ++ l)) :
    FollowsE P o E cs.steps n pc s (Ccam.doReturn P cs v) := by
  have hcalls := h.calls hrest
  have hoff : off P = 1 := by simp [off, hcalls]
  have hhi := h.hi
  have hlo := h.lo
  have hsl := H.slots'
  have hsm := H.small
  have hlive := h.live
  have hstk := h.stk
  have hdep := h.depth hcalls
  have hF : frameBytes P = slots P * 8 := rfl
  have hfl := h.floor
  cases hr : cs.rest with
  | nil => exact absurd hr hrest
  | cons caller rest =>
  rw [hr] at hstk hlive hdep hfl
  simp only [List.length_cons] at hlive hdep hfl
  obtain ⟨gf, ra, r, h1, h2, h3, h4, h5, h6, h7, h8, h9, h10, h11, h12⟩ := hstk
  have hhi' := h12.hi fun _ => hcalls
  refine follow (fun Q => x_ret (a := b) (t := ra) hc (by rw [h.sp]; exact toNat_ofNat (by omega))
    ⟨by omega, by omega⟩ h2 (by omega)) ?_
  simp only [afterCall, List.append_assoc] at h4
  refine follow' (fun Q hq => x_dec (d := .r8) (n := rest.length + 1 + 1) hdep (by omega) (by omega)
    (.inr ⟨rfl, rfl⟩) h4 hq) fun fl hc => ?_
  refine follow' (fun Q hq => x_adjust (by omega) hc hq) fun fl hc => ?_
  simp only [Bool.false_eq_true, if_false]
  have hsp : s.regs .rsp + 8 + BitVec.ofNat 64 (frameBytes P) = BitVec.ofNat 64 (b + 8 + frameBytes P) := by
    rw [h.sp, show (8 : Word) = BitVec.ofNat 64 8 from rfl, ← BitVec.ofNat_add, ← BitVec.ofNat_add]
  have hinv : ∀ (regs : Reg → Word) (fl : Flags) (rip : Nat),
      regs .rsp = s.regs .rsp + 8 + BitVec.ofNat 64 (frameBytes P) →
      regs .r8 = BitVec.ofNat 64 (rest.length + 1) → regs .r9 = s.regs .r9 →
      Inv P o E gf (b + 8 + frameBytes P) { cs with top := caller, rest := rest }
        { s with regs := regs, flags := fl, rip := rip } := by
    intro regs fl rip e1 e2 e3
    refine ⟨h1, e1.trans hsp, h10, h7, h12, by show rest.length + 1 ≤ 16; omega, ?_, h11, fun _ => hcalls,
      h.used, e3.trans h.fuel, fun _ => e2, h.fresh⟩
    show Floor P E (rest.length + 1) _
    unfold Floor at hfl ⊢
    rw [hcalls, if_pos rfl] at hfl ⊢
    rw [show 16 - (rest.length + 1) = 16 - (rest.length + 1 + 1) + 1 by omega, Nat.succ_mul]
    omega
  simp only [Ccam.doReturn, hr]
  cases hdst : cs.top.dst with
  | none =>
      rw [hdst] at h5 h6 h9
      cases v with
      | some v => obtain ⟨t, ht, _⟩ := hv; rw [ht] at h6; exact h6.elim
      | none => exact .here ⟨gf, _, hinv _ _ _ rfl rfl rfl, h8, h9, h5⟩
  | some d =>
      rw [hdst] at h5 h6 h9 hc
      cases v with
      | none => rw [show f.retType = none from hv] at h6; exact h6.elim
      | some v =>
          obtain ⟨t, ht, hok, hw⟩ := hv
          rw [ht] at h6
          have h6 : gf.regTypes[d]? = some t := h6
          simp only [h1, writeReg_ok h6 hok]
          have hd' := Nat.lt_of_lt_of_le (lt_of_get h6) (le_slots h1)
          have hi := hinv (upd (upd (upd s.regs .rsp (s.regs .rsp + 8)) .r8
            (BitVec.ofNat 64 (rest.length + 1))) .rsp (s.regs .rsp + 8 + BitVec.ofNat 64 (frameBytes P)))
            fl (ra + 3 + 7) rfl rfl rfl
          obtain ⟨q1, q2, q3⟩ := slot_in H hd' (by omega) hi.hi hi.sp
          have hset : InFrame P gf.regTypes.length (Ccam.setReg caller.regs d v)
              (wr s.mem (b + 8 + frameBytes P + (off P + d) * 8) 8 (s.regs .rax)) (b + 8 + frameBytes P) := by
            rw [hw]; exact h10.set v
          refine x_store q1 hc q2 q3 fun _ => .here ⟨gf, b + 8 + frameBytes P, ?_, h8, ?_, h5⟩
          · exact ⟨h1, hi.sp, hset, h7.set h6 hok,
              h12.slot (fun _ => hcalls) hd', hi.live, hi.floor, hi.entry, hi.calls, hi.used, hi.fuel,
              hi.depth, hi.fresh⟩
          · intro r hr hnone _
            simp only [Ccam.setReg] at hnone
            split at hnone
            · cases hnone
            · rename_i hne
              exact h9 r hr hnone (by simpa using fun e => hne e.symm)

theorem holds_wr {m : Nat → Byte} {a : Nat} {w : Word} : Holds (wr m a 8 w) a (le64 w) := by
  have h : Holds m a ([] ++ (List.range 8).map (fun i => m (a + i)) ++ []) := by
    intro i x h
    simp only [List.nil_append, List.append_nil, List.getElem?_map, Option.map_eq_some'] at h
    obtain ⟨j, hj, rfl⟩ := h
    rw [List.getElem?_range (by simpa using lt_of_get hj)] at hj
    cases hj; rfl
  have := h.wr (n := 8) (p := a) (w := w) (by simp) rfl
  simpa [low8_64] using this

/-- The entry function returns a value. -/
theorem halt_sim {n : Nat} {v : Val} {l : List Byte} (H : Setup P o E) (h : Inv P o E f b cs s)
    (hv : s.regs .rax = enc v)
    (hc : Here E s.rip ((if o.record then writeRecord o.budget .value else bytes [80] ++ writeResult 8 77)
      ++ l)) (hn : n = cs.steps) :
    Reaches E (EndsAs P o E (.halt v) n) s := by
  subst hn
  have hlo := h.lo
  have hhi := h.hi
  have hsm := H.small
  cases hr : o.record with
  | true =>
      rw [hr, if_pos rfl] at hc
      refine record_sim (v := enc v) (pc := 0) H h.sp hlo (by omega) h.fuel h.used (by decide)
        (fun _ => hv) (fun ⟨_, _, _, _, e⟩ => by cases e) (H.low (b := 72) hc) h.fresh hr ?_ hc
      simp only [shown, hr, filled]
  | false =>
      rw [hr, if_neg (by simp), List.append_assoc] at hc
      have hsp8 : s.regs .rsp - 8 = BitVec.ofNat 64 (b - 8) := by
        rw [h.sp]; exact ofNat_sub8 (by omega)
      refine x_push (a := b - 8) hc (by rw [hsp8]; exact toNat_ofNat (by omega))
        ⟨by omega, by omega⟩ fun hc => ?_
      refine (x_write (s := { s with
          regs := upd s.regs .rsp (s.regs .rsp - 8), mem := wr s.mem (b - 8) 8 (s.regs .rax)
          rip := s.rip + 1 }) (l := le64 (enc v)) (n := 8)
        (fail := 77) (a := b - 8) rfl hsp8 (by
        show Holds (wr s.mem (b - 8) 8 (s.regs .rax)) _ _; rw [hv]; exact holds_wr) (by omega) (by omega)
        hsm H.apart (by decide) (by decide) h.fresh hc).bind fun t ⟨st, w, h1, h2⟩ =>
          .here ⟨st, w, h1, le64 (enc v), 0, by simp only [shown, hr], ?_⟩
      rcases h2 with ⟨h2, h3, h4⟩ | ⟨h2, h3⟩
      · exact .inl ⟨.inr h2, h3, h4⟩
      · exact .inr ⟨⟨by simp [le64], h2⟩, by rw [h3, failure, hr]; rfl⟩

theorem ret_sim {r : Nat} {t : Ty} (H : Setup P o E) (h : Ready P o E f b cs s (.ret r))
    (ht : f.retType = some t) (hr : f.regTypes[r]? = some t)
    (hc : At P o E s.rip (body P o cs.top.fn f (.ret r))) :
    FollowsE P o E cs.steps cs.top.fn cs.top.pc s (Ccam.exec P (limits o) f cs (.ret r)) := by
  obtain ⟨v, hv, hok⟩ := h.read H (r := r) (by simp [reads]) hr
  have hlow := h.low
  have hc := raw_code hc
  rw [List.append_assoc] at hc
  simp only [Ccam.exec, readReg_some hr hv]
  refine follow1 (fun Q hq => x_get H h.inv hv (lt_of_get hr) (.inl rfl) hc hq) fun hc => ?_
  have hi : Inv P o E f b cs { s with regs := upd s.regs (reg 0) (enc v), rip := s.rip + 8 } :=
    h.inv.keep rfl rfl rfl rfl rfl
  by_cases he : cs.top.fn = P.entry
  · have hrest := h.inv.entry.mp he
    rw [if_neg (by simp [he])] at hc
    simp only [Ccam.doReturn, hrest]
    exact halt_sim H hi rfl hc rfl
  · rw [if_pos he] at hc
    exact return_sim H hi (fun e => he (h.inv.entry.mpr e)) ⟨t, ht, hok, rfl⟩ hc

theorem retVoid_sim (H : Setup P o E) (h : Ready P o E f b cs s .retVoid) (ht : f.retType = none)
    (hc : At P o E s.rip (body P o cs.top.fn f .retVoid)) :
    FollowsE P o E cs.steps cs.top.fn cs.top.pc s (Ccam.exec P (limits o) f cs .retVoid) := by
  have hc := raw_code hc
  have hlo := h.inv.lo
  have hhi := h.inv.hi
  simp only [Ccam.exec]
  by_cases he : cs.top.fn = P.entry
  · have hrest := h.inv.entry.mp he
    rw [if_neg (by simp [he])] at hc
    simp only [Ccam.doReturn, hrest]
    have hrec := H.taken.ret f (he ▸ h.inv.func) ht
    refine record_sim (v := 0) (pc := 0) H h.inv.sp hlo (by omega) h.inv.fuel h.inv.used (by decide)
      (fun e => by cases e) (fun ⟨_, _, _, _, e⟩ => by cases e) h.low h.inv.fresh hrec ?_ hc
    simp only [shown, hrec, filled]
  · rw [if_pos he] at hc
    exact return_sim H h.inv (fun e => he (h.inv.entry.mpr e)) ht hc

end CapstanVerification.Compiler.Direct
