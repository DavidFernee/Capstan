import CapstanVerification.Compiler.Division

/-!
Calls and returns: argument passing, the callee's prologue, the depth limit, and the return to the
caller's frame.
-/

namespace CapstanVerification.Compiler

open X64 (Reg Operand Alu Cond Stop Word Glob Env State Flags upd okAddr slotAddr evalCond)
open Ccam (Program Func Limits Frame Outcome TrapCode Next RegFile ValOk InRange Valid Reach DstOk)

variable {P : Program} {lim : Limits} {E : Env} {frame : Nat} {f : Func} {b : Nat}
  {cs : Ccam.State} {s : State}

theorem argReg_ne : ∀ k, argReg k ≠ .rax ∧ argReg k ≠ .rbp ∧ argReg k ≠ .rsp
  | 0 | 1 | 2 | 3 | 4 | _ + 5 => by simp [argReg]

theorem argReg_inj {j k : Nat} (hj : j < 6) (hk : k < 6) (h : argReg j = argReg k) : j = k := by
  have : ∀ j : Fin 6, ∀ k : Fin 6, argReg j = argReg k → j = k := by decide
  exact Fin.val_eq_of_eq (this ⟨j, hj⟩ ⟨k, hk⟩ h)

/-! ### Loading the arguments -/

theorem loadArgs_length (n : Nat) : ∀ (as : List Nat) (k : Nat),
    (loadArgs n k as).length = 3 * as.length
  | [], _ => rfl
  | a :: as, k => by
      simp only [loadArgs, List.length_append, List.length_cons, loadArgs_length n as]
      simp only [check, List.length_cons, List.length_nil]; omega

/-- The argument registers `k`, `k + 1`, … hold `vs`; those below `k` are as in `s`. -/
structure Loaded (s : State) (k : Nat) (vs : List Val) (pc : Nat) (t : State) : Prop where
  pc : t.pc = pc
  mem : t.mem = s.mem
  glob : t.glob = s.glob
  bp : t.regs .rbp = s.regs .rbp
  sp : t.regs .rsp = s.regs .rsp
  old : ∀ j, j < k → t.regs (argReg j) = s.regs (argReg j)
  new : ∀ j v, vs[j]? = some v → t.regs (argReg (k + j)) = enc v

theorem load_args : ∀ (as : List Nat) (ts : List Ty) (k : Nat) (s : State),
    Inv P lim E frame f b cs s → k + as.length ≤ 6 →
    as.map (fun a => f.regTypes[a]?) = ts.map some →
    At E.code s.pc (loadArgs f.regTypes.length k as) →
    match Ccam.readArgs f cs.top.regs as ts with
    | .error e => stopOf e = some .uninitialised ∧ Reaches E s fun t => t.pc = pcUninitialised
    | .ok vs => vs.length = as.length ∧ (∀ (j : Nat) (v : Val), vs[j]? = some v → ∃ t, ts[j]? = some t ∧ ValOk v t) ∧
        Reaches E s (Loaded s k vs (s.pc + 3 * as.length)) := by
  intro as
  induction as with
  | nil =>
      intro ts k s h hk hts hc
      cases ts with
      | cons t ts => simp at hts
      | nil =>
          refine ⟨rfl, ?_, .here ⟨rfl, rfl, rfl, rfl, rfl, fun _ _ => rfl, ?_⟩⟩ <;>
            (intro j v hv; simp at hv)
  | cons a as ih =>
      intro ts k s h hk hts hc
      cases ts with
      | nil => simp at hts
      | cons t ts =>
          simp only [List.map_cons, List.cons.injEq] at hts
          simp only [List.length_cons] at hk
          obtain ⟨hat, hts⟩ := hts
          have han := lt_of_get hat
          have hcl : At E.code (s.pc + 2) (.mov (.reg (argReg k)) (valSlot a) ::
            loadArgs f.regTypes.length (k + 1) as) := hc.right
          cases hv : cs.top.regs a with
          | none =>
              simp only [Ccam.readArgs, readReg_none hat hv]
              exact ⟨rfl, x_check_none h.top han hv hc.left fun fl => .here rfl⟩
          | some v =>
              obtain ⟨t', ht', hok⟩ := h.wt a v hv
              rw [hat] at ht'; cases ht'
              have hne := argReg_ne k
              have step : ∀ Q, (∀ fl, Reaches E { s with
                  regs := upd s.regs (argReg k) (enc v), flags := fl, pc := s.pc + 1 + 1 + 1 } Q) →
                  Reaches E s Q := fun Q hq =>
                x_check h.top han hv hc.left fun fl =>
                  x_load (h.regs fl _ rfl rfl) hv han hcl.head (hq fl)
              have hinv : ∀ fl, Inv P lim E frame f b cs { s with
                  regs := upd s.regs (argReg k) (enc v), flags := fl, pc := s.pc + 1 + 1 + 1 } :=
                fun fl => h.regs fl _ (by simp [upd, hne.2.1.symm]) (by simp [upd, hne.2.2.symm])
              have ih := fun fl => ih ts (k + 1) _ (hinv fl) (by omega) hts hcl.tail
              simp only [Ccam.readArgs, readReg_some hat hv, hok, if_true]
              cases hr : Ccam.readArgs f cs.top.regs as ts with
              | error e =>
                  simp only [hr] at ih
                  exact ⟨(ih X64.undef).1, step _ fun fl => (ih fl).2⟩
              | ok vs =>
                  simp only [hr] at ih
                  refine ⟨by simp [(ih X64.undef).1], ?_, step _ fun fl => ?_⟩
                  · intro j w hw
                    cases j with
                    | zero => simp at hw; subst hw; exact ⟨t, rfl, hok⟩
                    | succ j => exact (ih X64.undef).2.1 j w (by simpa using hw)
                  · refine (ih fl).2.2.bind fun u hu => .here ?_
                    refine ⟨?_, hu.mem, hu.glob, ?_, ?_, ?_, ?_⟩
                    · rw [hu.pc]; simp only [List.length_cons]; omega
                    · rw [hu.bp]; simp [upd, hne.2.1.symm]
                    · rw [hu.sp]; simp [upd, hne.2.2.symm]
                    · intro j hj
                      rw [hu.old j (by omega)]
                      have : argReg j ≠ argReg k := fun he => by
                        have := argReg_inj (by omega) (by omega) he
                        omega
                      simp [upd, this]
                    · intro j w hw
                      cases j with
                      | zero =>
                          simp at hw; subst hw
                          rw [Nat.add_zero, hu.old k (by omega)]
                          simp [upd]
                      | succ j =>
                          rw [show k + (j + 1) = k + 1 + j by omega]
                          exact hu.new j w (by simpa using hw)

/-! ### The prologue -/

theorem clearFlags_length (n : Nat) : ∀ (m r : Nat), (clearFlags n r m).length = m
  | 0, _ => rfl
  | m + 1, r => by simp [clearFlags, clearFlags_length n m]

/-- The flags of registers `r` to `n - 1` are cleared. -/
theorem clear_flags {n : Nat} (hroom : Room E b n) : ∀ (m r : Nat) (s : State), r + m = n →
    s.regs .rbp = BitVec.ofNat 64 b → At E.code s.pc (clearFlags n r m) →
    (∀ q, q < r → s.mem (b - flagDisp n q) = 0#64) →
    Reaches E s fun t => t.pc = s.pc + m ∧ t.regs = s.regs ∧ t.glob = s.glob ∧
      SameAbove b s.mem t.mem ∧ ∀ q, q < n → t.mem (b - flagDisp n q) = 0#64 := by
  intro m
  induction m with
  | zero =>
      intro r s hr _ _ h0
      exact .here ⟨rfl, rfl, rfl, fun _ _ => rfl, fun q hq => h0 q (by omega)⟩
  | succ m ih =>
      intro r s hr hbp hc h0
      have hrn : r < n := by omega
      have hlo := hroom.lo
      refine x_mov_si hc.head (hroom.flagAddr hbp hrn) (hroom.flag hrn) ?_
      refine Reaches.bind (ih (r + 1) _ (by omega) hbp hc.tail ?_) fun t ⟨h1, h2, h3, h4, h5⟩ => .here ?_
      · intro q hq
        by_cases hqr : q = r
        · subst hqr; simp [upd]
        · have : b - flagDisp n q ≠ b - flagDisp n r := by unfold flagDisp; omega
          simpa [upd, this] using h0 q (by omega)
      · refine ⟨by rw [h1]; simp only; omega, h2, h3, ?_, h5⟩
        intro a ha
        rw [h4 a ha]
        have : a ≠ b - flagDisp n r := by unfold flagDisp; omega
        simp [upd, this]

theorem storeParams_length (n : Nat) : ∀ (m k : Nat), (storeParams n k m).length = 3 * m
  | 0, _ => rfl
  | m + 1, k => by
      simp only [storeParams, List.length_append, List.length_cons, storeParams_length n m]
      simp only [finish, List.length_cons, List.length_nil]; omega

/-- The registers after `k` arguments have been stored. -/
def firstArgs (vs : List Val) (k : Nat) : RegFile := fun r => if r < k then vs[r]? else none

theorem store_params {n : Nat} {vs : List Val} (hn : vs.length ≤ n) :
    ∀ (m k : Nat) (s : State), k + m = vs.length → Top E s b n (firstArgs vs k) →
    At E.code s.pc (storeParams n k m) →
    (∀ j v, vs[j]? = some v → s.regs (argReg j) = enc v) →
    Reaches E s fun t => t.pc = s.pc + 3 * m ∧ t.glob = s.glob ∧ SameAbove b s.mem t.mem ∧
      Top E t b n (fun r => vs[r]?) := by
  intro m
  induction m with
  | zero =>
      intro k s hk ht _ _
      refine .here ⟨rfl, rfl, fun _ _ => rfl, ?_⟩
      have : firstArgs vs k = fun r => vs[r]? := by
        funext r
        unfold firstArgs
        split
        · rfl
        · rw [List.getElem?_eq_none (by omega)]
      rw [← this]; exact ht
  | succ m ih =>
      intro k s hk ht hc hargs
      have hkl : k < vs.length := by omega
      have hv : vs[k]? = some vs[k] := List.getElem?_eq_getElem hkl
      have hc' : At E.code (s.pc + 1) (finish n k ++ storeParams n (k + 1) m) := hc.tail
      refine x_mov_rr hc.head ?_
      refine x_finish (regs := firstArgs vs k) (d := k) (v := vs[k])
        ⟨ht.room, ht.bp, ht.sp, ht.rel⟩ (by omega) (hargs k _ hv) hc'.left fun mem ht' hs => ?_
      have hset : Ccam.setReg (firstArgs vs k) k vs[k] = firstArgs vs (k + 1) := by
        funext r
        unfold Ccam.setReg firstArgs
        by_cases hrk : r = k
        · subst hrk; simp [hv]
        · by_cases hlt : r < k
          · simp [hrk, hlt, Nat.lt_succ_of_lt hlt]
          · have : ¬ r < k + 1 := by omega
            simp [hrk, hlt, this]
      rw [hset] at ht'
      refine (ih (k + 1) _ (by omega) ht' hc'.right ?_).bind fun t ⟨h1, h2, h3, h4⟩ => .here
        ⟨by rw [h1]; simp only; omega, h2, fun a ha => (h3 a ha).trans (hs a ha), h4⟩
      intro j v hj
      have := hargs j v hj
      simpa [upd, (argReg_ne j).1] using this

theorem prologue_length (f : Func) : (prologue f).length =
    2 + (if 0 < 16 * f.regTypes.length then 1 else 0) + f.regTypes.length + 3 * f.paramCount := by
  unfold prologue
  simp only [List.length_append, clearFlags_length, storeParams_length, List.length_cons, List.length_nil]
  split <;> rfl

/-- Entering `g`: from just after the call, with the return address at `b + 8`, to `g`'s first
instruction, in a new frame that holds the arguments. -/
theorem enter {g : Func} {vs : List Val} {bp : Nat} (hroom : Room E b g.regTypes.length)
    (hp : g.paramCount ≤ g.regTypes.length) (hvs : vs.length = g.paramCount)
    (hc : At E.code s.pc (prologue g)) (hsp : s.regs .rsp = BitVec.ofNat 64 (b + 8))
    (hbp : s.regs .rbp = BitVec.ofNat 64 bp)
    (hargs : ∀ j v, vs[j]? = some v → s.regs (argReg j) = enc v) :
    Reaches E s fun t => t.pc = s.pc + (prologue g).length ∧ t.glob = s.glob ∧
      t.mem b = BitVec.ofNat 64 bp ∧ SameAbove (b + 8) s.mem t.mem ∧
      Top E t b g.regTypes.length (fun r => vs[r]?) := by
  have hlo := hroom.lo
  have hhi := hroom.hi
  have hsm := hroom.small
  have hal := hroom.align
  rw [prologue_length]
  unfold prologue at hc
  have hsp8 : s.regs .rsp - 8 = BitVec.ofNat 64 b := by
    rw [hsp, show (8 : Word) = BitVec.ofNat 64 8 from rfl, ofNat_sub_ofNat (by omega) (by omega)]
    congr 1
  have hok : okAddr E b = true := by simp only [okAddr, decide_eq_true_eq]; omega
  refine x_push (hc.left.left.left 0 _ rfl) (a := b) ?_ hok ?_
  · rw [hsp8]; exact toNat_small (by omega)
  refine x_mov_rr (hc.left.left.left 1 _ rfl) ?_
  -- the frame, whether or not it needs a `sub`
  have mid : ∀ s' : State, s'.regs .rbp = BitVec.ofNat 64 b →
      s'.regs .rsp = BitVec.ofNat 64 (b - 16 * g.regTypes.length) →
      s'.glob = s.glob → s'.mem = upd s.mem b (s.regs .rbp) →
      (∀ j, s'.regs (argReg j) = s.regs (argReg j)) →
      At E.code s'.pc (clearFlags g.regTypes.length 0 g.regTypes.length ++
        storeParams g.regTypes.length 0 g.paramCount) →
      Reaches E s' fun t => t.pc = s'.pc + g.regTypes.length + 3 * g.paramCount ∧ t.glob = s.glob ∧
        t.mem b = BitVec.ofNat 64 bp ∧ SameAbove (b + 8) s.mem t.mem ∧
        Top E t b g.regTypes.length (fun r => vs[r]?) := by
    intro s' h1 h2 h3 h4 h5 h6'
    refine (clear_flags hroom _ 0 s' (by omega) h1 h6'.left (fun q hq => by omega)).bind
      fun u ⟨u1, u2, u3, u4, u5⟩ => ?_
    have hcs := h6'.right
    rw [clearFlags_length, ← u1] at hcs
    have hfa : firstArgs vs 0 = fun _ => none := by funext r; simp [firstArgs]
    refine (store_params (b := b) (by omega) g.paramCount 0 u (by omega)
      ⟨hroom, by rw [u2]; exact h1, by rw [u2]; exact h2, ?_⟩ hcs ?_).bind
      fun t ⟨t1, t2, t3, t4⟩ => .here ⟨by rw [t1, u1], t2.trans (u3.trans h3), ?_, ?_, t4⟩
    · rw [hfa]; intro r hr; exact u5 r hr
    · intro j v hj; rw [u2, h5]; exact hargs j v hj
    · rw [t3 b (Nat.le_refl _), u4 b (Nat.le_refl _), h4, ← hbp]; simp [upd]
    · intro a ha
      rw [t3 a (by omega), u4 a (by omega), h4]
      have : a ≠ b := by omega
      simp [upd, this]
  by_cases hn : 0 < 16 * g.regTypes.length
  · simp only [hn, if_true] at hc ⊢
    refine x_alu_r (op := .sub) (hc.left.left.right 0 _ rfl) rfl rfl ?_
    refine Reaches.bind (mid _ hsp8 ?_ rfl rfl ?_ ?_) fun t ⟨h1, h⟩ => .here ⟨by rw [h1]; simp only; omega, h⟩
    · show s.regs .rsp - 8 - BitVec.ofNat 64 (16 * g.regTypes.length) = _
      rw [hsp8, ofNat_sub_ofNat (by omega) (by omega)]
    · intro j
      have := argReg_ne j
      simp [upd, this]
    · rw [List.append_assoc] at hc
      exact hc.right
  · simp only [hn, if_false] at hc ⊢
    refine Reaches.bind (mid _ hsp8 ?_ rfl rfl ?_ ?_) fun t ⟨h1, h⟩ => .here ⟨by rw [h1]; simp only; omega, h⟩
    · show s.regs .rsp - 8 = _
      rw [hsp8]; congr 1; omega
    · intro j
      have := argReg_ne j
      simp [upd, this]
    · rw [List.append_assoc] at hc
      exact hc.right

/-! ### `call` -/

theorem Inv.transfer (h : Inv P lim E frame f b cs s) {t : State} (hm : t.mem = s.mem)
    (hg : t.glob = s.glob) (hbp : t.regs .rbp = s.regs .rbp) (hsp : t.regs .rsp = s.regs .rsp) :
    Inv P lim E frame f b cs t :=
  ⟨h.func, ⟨h.top.room, hbp.trans h.top.bp, hsp.trans h.top.sp, by rw [hm]; exact h.top.rel⟩, h.wt,
    by rw [hm]; exact h.stk, h.live, h.floor, h.used, by rw [hg]; exact h.gSteps,
    by rw [hg]; exact h.gMaxSteps, by rw [hg]; exact h.gDepth, by rw [hg]; exact h.gMaxDepth⟩

/-- One more frame fits while the depth limit is not reached. -/
theorem floor_push {n n' depth : Nat} (hd : depth < lim.maxDepth) (hf : 16 * n' + 16 ≤ frame)
    (h : Floor E lim frame depth n b) :
    16 * n + 16 ≤ b ∧ Floor E lim frame (depth + 1) n' (b - 16 * n - 16) := by
  unfold Floor at *
  have : (lim.maxDepth - depth) * frame = (lim.maxDepth - (depth + 1)) * frame + frame := by
    rw [show lim.maxDepth - depth = lim.maxDepth - (depth + 1) + 1 by omega, Nat.succ_mul]
  omega

theorem depth_cmp {a m : Nat} (ha : a < 2 ^ 63 + 1) (hm : m < 2 ^ 63) :
    evalCond (X64.flagsSub (BitVec.ofNat 64 a) (BitVec.ofNat 64 m)) .ae = some (decide (m ≤ a)) := by
  rw [X64.cmp_ae, toNat_small (by omega), toNat_small (by omega)]

theorem call_sim (H : Fits P lim E frame) (hP : Valid P) {dst : Option Nat} {callee : Nat}
    {args : List Nat} {g : Func} (h : Inv P lim E frame f b cs s)
    (hg : P.funcs[callee]? = some g) (hdst : DstOk f dst g.retType)
    (hargs : args.map (fun a => f.regTypes[a]?) = (g.regTypes.take g.paramCount).map some)
    (hc : At E.code s.pc (loadArgs f.regTypes.length 0 args ++
      ([.mov rax (.glob .depth), .alu .cmp rax (.glob .maxDepth), .jcc .ae pcCallDepth,
        .alu .add rax (.imm 1), .mov (.glob .depth) rax, .call (funcPos P callee)] ++
        storeResult f.regTypes.length dst)))
    (hreach : Reach f (cs.top.pc + 1))
    (hpc : s.pc + (3 * args.length + 6 + (storeResult f.regTypes.length dst).length) =
      instrPos P cs.top.fn f (cs.top.pc + 1)) :
    FollowsE P lim E frame s (Ccam.exec P lim f cs (.call dst callee args)) := by
  have hgm : g ∈ P.funcs := List.mem_of_getElem? hg
  have hgok := hP.funcs g hgm
  have hlen : args.length = g.paramCount := by
    have := congrArg List.length hargs
    simp only [List.length_map, List.length_take] at this
    have := hgok.params
    omega
  have hp6 := H.params g hgm
  have hfr := H.frames g hgm
  have hD := H.depth
  have hl := load_args args (g.regTypes.take g.paramCount) 0 s h (by omega) hargs hc.left
  have hcr := hc.right
  rw [loadArgs_length] at hcr
  simp only [Ccam.exec, hg]
  cases hr : Ccam.readArgs f cs.top.regs args (g.regTypes.take g.paramCount) with
  | error e =>
      simp only [hr] at hl
      intro fn pc
      refine hl.2.bind fun t ht => trap_at H ?_ hl.1 fn pc
      rw [ht]; rfl
  | ok vs =>
      simp only [hr] at hl
      obtain ⟨hvl, hvt, hload⟩ := hl
      simp only
      have hgl : ∀ t, Loaded s 0 vs (s.pc + 3 * args.length) t →
          t.glob .depth = BitVec.ofNat 64 (cs.rest.length + 1) ∧
          t.glob .maxDepth = BitVec.ofNat 64 lim.maxDepth := fun t ht =>
        ⟨by rw [ht.glob]; exact h.gDepth, by rw [ht.glob]; exact h.gMaxDepth⟩
      refine follow_all (ι := State) (t := id) (p := Loaded s 0 vs (s.pc + 3 * args.length))
        (fun Q hq => hload.bind hq) fun t ht => ?_
      have hct := hcr
      rw [← ht.pc] at hct
      obtain ⟨hgd, hgm⟩ := hgl t ht
      have hlive := h.live
      refine follow (fun Q => x_mov_rg (s := t) (hct 0 _ rfl)) ?_
      refine follow (fun Q => x_alu_f (hct 1 _ rfl) rfl rfl rfl) ?_
      refine follow (fun Q => x_jcc (b := decide (lim.maxDepth ≤ cs.rest.length + 1)) (hct 2 _ rfl) ?_) ?_
      · show evalCond (X64.flagsSub (t.glob .depth) (t.glob .maxDepth)) .ae = _
        rw [hgd, hgm]; exact depth_cmp (by omega) hD.2
      by_cases hd : cs.rest.length + 1 < lim.maxDepth
      case neg =>
        have : lim.maxDepth ≤ cs.rest.length + 1 := by omega
        simp only [hd, this, decide_true, if_true, if_false]
        exact trap_at H rfl rfl
      have hnot : ¬ lim.maxDepth ≤ cs.rest.length + 1 := by omega
      simp only [hd, hnot, decide_false, if_true]
      obtain ⟨hb16, hfloor⟩ := floor_push hd hfr h.floor
      have hroom := h.top.room
      have hrlo := hroom.lo; have hrhi := hroom.hi; have hrs := hroom.small; have hral := hroom.align
      have hbeq : b = (b - 16 * f.regTypes.length - 16) + 16 + 16 * f.regTypes.length := by omega
      have hfl := hfloor
      unfold Floor at hfl
      generalize hb' : b - 16 * f.regTypes.length - 16 = b' at *
      have hroom' : Room E b' g.regTypes.length := ⟨by omega, by omega, hrs, by omega⟩
      have hsp8 : t.regs .rsp - 8 = BitVec.ofNat 64 (b' + 8) := by
        rw [ht.sp, h.top.sp, show (8 : Word) = BitVec.ofNat 64 8 from rfl,
          ofNat_sub_ofNat (by omega) (by omega)]
        congr 1; omega
      refine follow (fun Q => x_alu_r (op := .add) (hct 3 _ rfl) rfl rfl) ?_
      refine follow (fun Q => x_mov_gr (hct 4 _ rfl)) ?_
      have hcall : E.code[t.pc + 5]? = some (.call (funcPos P callee)) := hct 5 _ rfl
      refine follow (fun Q => x_call (a := b' + 8) hcall ?_ ?_) ?_
      · show (t.regs .rsp - 8).toNat = _
        rw [hsp8]; exact toNat_small (by omega)
      · simp only [okAddr, decide_eq_true_eq]; omega
      have hra : t.pc + 5 + 1 < 2 ^ 64 := by
        have h1 := lt_of_get hcall
        have h2 := H.codeSmall
        rw [H.code] at h1
        omega
      have hent := enter (b := b') (g := g) (vs := vs) (bp := b) (s := { t with
          regs := upd (upd (upd t.regs .rax (t.glob .depth)) .rax (t.glob .depth + 1)) .rsp
            (t.regs .rsp - 8)
          mem := upd t.mem (b' + 8) (BitVec.ofNat 64 (t.pc + 5 + 1))
          glob := upd t.glob .depth (t.glob .depth + 1)
          flags := X64.flagsAdd (t.glob .depth) 1
          pc := funcPos P callee }) hroom' hgok.params (by omega)
        (by rw [H.code]; exact at_prologue hg) hsp8 (by
          show t.regs .rbp = _
          rw [ht.bp]; exact h.top.bp) (by
          intro j v hj
          have h1 := argReg_ne j
          have := ht.new j v hj
          rw [Nat.zero_add] at this
          simpa [upd, h1] using this)
      refine Reaches.bind hent fun u ⟨u1, u2, u3, u4, u5⟩ => .here ⟨g, b', ?_, .entry, ?_⟩
      · have habove : SameAbove (b' + 16) s.mem u.mem := by
          intro a ha
          rw [u4 a (by omega)]
          have : a ≠ b' + 8 := by omega
          simp [upd, this, ht.mem]
        refine ⟨hg, u5, ?_, ?_, by simpa using hd, by simpa using hfloor, h.used, ?_, ?_, ?_, ?_⟩
        · intro r v hv
          obtain ⟨ty, hty, hok⟩ := hvt r v hv
          refine ⟨ty, ?_, hok⟩
          rw [List.getElem?_take] at hty
          split at hty
          · exact hty
          · simp at hty
        · refine ⟨f, t.pc + 5 + 1, b, h.func, hbeq, u3, ?_, hra, hct.right, ?_, hdst, h.wt, hreach,
            h.top.rel.same (c := b' + 16) (by omega) habove, h.floor, h.stk.same ?_⟩
          · rw [u4 _ (Nat.le_refl _)]; simp [upd]
          · rw [ht.pc]
            show s.pc + 3 * args.length + 5 + 1 + (storeResult f.regTypes.length dst).length =
              instrPos P cs.top.fn f (cs.top.pc + 1)
            omega
          · intro a ha; exact habove a (by omega)
        · rw [u2]; simp only [upd]; rw [ht.glob]; exact h.gSteps
        · rw [u2]; simp only [upd]; rw [ht.glob]; exact h.gMaxSteps
        · rw [u2]; simp only [upd, if_true, hgd, List.length_cons]
          exact ofNat_add_ofNat _ 1
        · rw [u2]; simp only [upd]; rw [ht.glob]; exact h.gMaxDepth
      · rw [u1]; exact (instrPos_zero P callee g).symm

/-! ### Returns -/

/-- What `rax` holds for a returned value, or for none. -/
def RetOk (f : Func) : Option Val → Word → Prop
  | some v, w => ∃ t, f.retType = some t ∧ ValOk v t ∧ w = enc v
  | none, w => f.retType = none ∧ w = 0

theorem return_sim (H : Fits P lim E frame) {v : Option Val} (h : Inv P lim E frame f b cs s)
    (hv : RetOk f v (s.regs .rax))
    (hc : At E.code s.pc [.alu .sub (.glob .depth) (.imm 1), .leave, .ret]) :
    FollowsE P lim E frame s (Ccam.doReturn P cs v) := by
  have hroom := h.top.room
  have hrlo := hroom.lo; have hrhi := hroom.hi; have hrs := hroom.small; have hral := hroom.align
  have hlive := h.live
  have hD := H.depth
  have hbp := h.top.bp
  refine follow (fun Q => x_alu_g (op := .sub) (hc 0 _ rfl) rfl rfl) ?_
  refine follow (fun Q => x_leave (a := b) (hc 1 _ rfl) ?_ ?_) ?_
  · show (s.regs .rbp).toNat = b
    rw [hbp]; exact toNat_small (by omega)
  · simp only [okAddr, decide_eq_true_eq]; omega
  have hsp : s.regs .rbp + 8 = BitVec.ofNat 64 (b + 8) := by
    rw [hbp]; exact ofNat_add_ofNat b 8
  refine follow (fun Q => x_ret (a := b + 8) (hc 2 _ rfl) ?_ ?_) ?_
  · show (s.regs .rbp + 8).toNat = b + 8
    rw [hsp]; exact toNat_small (by omega)
  · simp only [okAddr, decide_eq_true_eq]; omega
  have hsp' : s.regs .rbp + 8 + 8 = BitVec.ofNat 64 (b + 16) := by
    rw [hsp]; exact ofNat_add_ofNat (b + 8) 8
  have hdep : s.glob .depth - 1 = BitVec.ofNat 64 cs.rest.length := by
    rw [h.gDepth, show (1 : Word) = BitVec.ofNat 64 1 from rfl, ofNat_sub_ofNat (by omega) (by omega)]
    congr 1
  have hstk := h.stk
  unfold Ccam.doReturn
  cases hrest : cs.rest with
  | nil =>
      rw [hrest] at hstk
      obtain ⟨_, hret, hnb⟩ := hstk
      have hstop : ∀ (o : Outcome) (t : State), t.pc = 1 → Shows o .halt (t.regs .rax) →
          StopsWith E o t := fun o t ht ho =>
        stub H.code (by rw [ht]; rfl) ho
      cases v with
      | some v =>
          obtain ⟨t, ht, hok, hw⟩ := hv
          exact .here (hstop _ _ (by show (s.mem (b + 8)).toNat = 1; rw [hret]; rfl) ⟨rfl, hw⟩)
      | none =>
          exact .here (hstop _ _ (by show (s.mem (b + 8)).toNat = 1; rw [hret]; rfl) ⟨rfl, hv.2⟩)
  | cons caller rest =>
      rw [hrest] at hstk hlive hdep
      obtain ⟨gf, ra, b', h1, h2, h3, h4, h5, h6, h7, h8, h9, h10, h11, h12, h13⟩ := hstk
      have hb'hi := h13.hi
      have hroom' : Room E b' gf.regTypes.length := by
        have := h12
        unfold Floor at this
        exact ⟨by omega, hb'hi, hrs, by omega⟩
      -- the caller's state, just after its call
      have hinv : ∀ (regs : Reg → Word) (fl : Flags) (pc : Nat), regs .rbp = s.mem b →
          regs .rsp = s.regs .rbp + 8 + 8 →
          Inv P lim E frame gf b' { cs with top := caller, rest := rest }
            { regs := regs, mem := s.mem, glob := upd s.glob .depth (s.glob .depth - 1)
              flags := fl, pc := pc } := by
        intro regs fl pc hr1 hr2
        refine ⟨h1, ⟨hroom', hr1.trans h3, ?_, h11⟩, h9, h13, by simp at hlive ⊢; omega, h12, h.used,
          h.gSteps, h.gMaxSteps, ?_, h.gMaxDepth⟩
        · show regs .rsp = _
          rw [hr2, hsp']; congr 1; omega
        · simp only [upd, if_true]; rw [hdep]; rfl
      have hpc : (s.mem (b + 8)).toNat = ra := by rw [h4]; exact toNat_small h5
      cases hdst : cs.top.dst with
      | none =>
          rw [hdst] at h6 h7 h8
          cases v with
          | some v =>
              obtain ⟨t, ht, _, _⟩ := hv
              rw [ht] at h8; exact h8.elim
          | none =>
              refine .here ⟨gf, b', hinv _ _ _ rfl rfl, h10, ?_⟩
              show (s.mem (b + 8)).toNat = _
              rw [hpc]; exact h7
      | some d =>
          rw [hdst] at h6 h7 h8
          cases v with
          | none => rw [hv.1] at h8; exact h8.elim
          | some v =>
              obtain ⟨t, ht, hok, hw⟩ := hv
              rw [ht] at h8
              simp only [h1, writeReg_ok h8 hok]
              have hi := hinv (upd (upd (upd s.regs .rsp (s.regs .rbp + 8)) .rbp (s.mem b)) .rsp
                (s.regs .rbp + 8 + 8)) (X64.flagsSub (s.glob .depth) 1) (s.mem (b + 8)).toNat rfl rfl
              refine x_finish hi.top (lt_of_get h8) (v := v) hw (by
                show At E.code (s.mem (b + 8)).toNat _
                rw [hpc]; exact h6) fun m hm hs => .here ⟨gf, b', ?_, h10, ?_⟩
              · exact ⟨h1, hm, h9.set h8 hok, h13.same hs, hi.live, h12, h.used, hi.gSteps,
                  hi.gMaxSteps, hi.gDepth, hi.gMaxDepth⟩
              · show (s.mem (b + 8)).toNat + 1 + 1 = _
                rw [hpc]; exact h7

end CapstanVerification.Compiler
