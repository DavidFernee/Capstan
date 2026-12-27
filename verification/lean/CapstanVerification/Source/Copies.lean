import CapstanVerification.Source.Decode
import CapstanVerification.Source.Layout

/-!
The copy of the program that `ccam_call_machine_create` makes: the machine does not share a list or a
record with the caller, and the copy has the same contents.
-/

namespace CapstanVerification.Source

open Evaluator Compiler.Ccam

/-- What is past `d` in the heap stays. -/
def Above (d : Nat) (h h' : Heap) : Prop := ∀ (a : Nat) o, d < a → h[a]? = some o → h'[a]? = some o

theorem Grows.above {h h' : Heap} (G : Grows h h') (d : Nat) : Above d h h' := fun a o _ e => G a o e

theorem above_set (d : Nat) (h : Heap) (o : Obj) : Above d h (h.set d o) := fun _ _ hd e =>
  holds_set_ne e (by omega)

/-! ### Copying a list by copying each element -/

/-- The loop that pushes a copy, made by the function `g`, of every element of the list `E` to the empty
list `to`, the newest object. -/
theorem copy_calls {n : Nat} {g : String} {E : Expr} {to : String} {rest : Env} {h0 : Heap} {a : Nat} {as : List Nat}
    {Q : Nat → Heap → Nat → Prop} {P : Flow × Env × Heap → Prop} {env : Env} (he : env = ("i", .int 0) :: rest)
    (hE : ∀ (i : Int) H, Grows h0 H → evalE (globVal program n) (callN program n) (("i", .int i) :: rest) E H = .ok (.ref a, H))
    (ha : listOf h0[a]? = .ok (as.map .ref)) (ht : get rest to = some (.ref h0.length)) (n1 : ¬"i" = to)
    (spec : ∀ (k b : Nat) H, as[k]? = some b → Grows h0 H → h0.length < H.length →
      Ok (callN program n g [.ref b] H) fun x => ∃ c, x.1 = .ref c ∧ Grows H x.2 ∧ Q k x.2 c)
    (keep : ∀ (k b : Nat) H H', Above h0.length H H' → Q k H b → Q k H' b)
    (last : ∀ (i : Int) H (bs : List Nat), Grows h0 H → H[h0.length]? = some (.list (bs.map .ref)) → bs.length = as.length →
      (∀ (k b : Nat), bs[k]? = some b → Q k H b) → P (.next, ("i", .int i) :: rest, H)) (m : Nat) :
    Ok (loopN (globVal program n) (callN program n) n (.bin .lt (.var "i") (.len E))
      [.expr (.push (.var to) (.call g [.index E (.var "i")]))] [.update (.var "i") .add (.int 1)] m env (h0 ++ [.list []])) P := by
  refine ok_loop (fun e H => ∃ (i : Nat) (bs : List Nat), e = ("i", .int i) :: rest ∧ i ≤ as.length ∧ bs.length = i ∧
    Grows h0 H ∧ H[h0.length]? = some (.list (bs.map .ref)) ∧ ∀ (k b : Nat), bs[k]? = some b → Q k H b) ?_ _ _ _
    ⟨0, [], he, by omega, rfl, grows_append _ _, holds_new _ _ _, by simp⟩
  rintro _ H ⟨i, bs, rfl, hi, hb, G, hd, hQ⟩
  run_ok [Val.bool.injEq, decide_eq_false_iff_not, hE _ _ G, G.list ha, List.length_map]
  refine ⟨fun h1 => last i H bs G hd (by omega) hQ, fun h1 => ?_⟩
  have h2 : 0 ≤ (i : Int) ∧ (i : Int) < as.length := by omega
  run_ok [ht, n1, index_map .ref 0 (G.list ha), h2, Int.toNat_ofNat, hE _ _ G]
  rw [ok_seq]
  have hk : as[i]? = some (as.getD i 0) := by
    have : i < as.length := by omega
    simp [this]
  refine (spec i _ H hk G (lt_of_holds hd)).mono ?_
  rintro ⟨_, H1⟩ ⟨c, rfl, G1, hc⟩
  have hd1 := G1 _ _ hd
  simp only at hc
  run_ok [hd1]
  refine fun _ => ⟨i + 1, bs ++ [c], rfl, by omega, by simp [hb], (G.trans G1).set (Nat.le_refl _) _, ?_, fun k b hb' => ?_⟩
  · rw [holds_set hd1]; simp
  · refine keep _ _ _ _ (above_set _ _ _) ?_
    rcases Nat.lt_or_ge k bs.length with hk | hk
    · rw [List.getElem?_append_left hk] at hb'
      exact keep _ _ _ _ (G1.above _) (hQ k b hb')
    · obtain rfl : k = i := by
        have := (List.getElem?_eq_some_iff.1 hb').1; simp at this; omega
      rw [← hb] at hb'; simp at hb'; exact hb' ▸ hc

/-! ### The copies -/

/-- A copy of the instruction `r` at `a`, made after the object `d`. -/
def InstrCopy (d : Nat) (h : Heap) (a : Nat) (r : RawInstr) : Prop := d < a ∧ ∃ b, h[a]? = some (instrObj r b)

def SiteCopy (d : Nat) (h : Heap) (a : Nat) (s : RawSite) : Prop := d < a ∧ ∃ b, d < b ∧
  h[a]? = some (.struct "CCAMCallSite" [("instruction_index", .int s.pc), ("callee_index", .int s.callee),
    ("argument_registers", .ref b), ("destination_register", .int s.dst), ("has_destination", .bool s.has)]) ∧
  h[b]? = some (.list (s.args.map .int))

/-- A copy of the function `f` at `a`; its lists are at `rt`, `ci` and `cs`. -/
structure FuncCopy (d : Nat) (h : Heap) (a rt ci cs : Nat) (is ss : List Nat) (f : RawFunc) : Prop where
  after : d < a ∧ d < rt ∧ d < ci ∧ d < cs
  obj : h[a]? = some (.struct "CCAMFunction" [("name", .str f.name), ("register_types", .ref rt),
    ("parameter_count", .int f.params), ("return_type", .int f.ret), ("instructions", .ref ci), ("call_sites", .ref cs)])
  types : h[rt]? = some (.list (f.types.map .int))
  code : h[ci]? = some (.list (is.map .ref))
  codeLength : is.length = f.code.length
  instr : ∀ (k b : Nat) r, is[k]? = some b → f.code[k]? = some r → InstrCopy d h b r
  sites : h[cs]? = some (.list (ss.map .ref))
  siteLength : ss.length = f.sites.length
  site : ∀ (k b : Nat) s, ss[k]? = some b → f.sites[k]? = some s → SiteCopy d h b s

theorem InstrCopy.keep {d d' h h' a r} (hd : d' ≤ d) (K : Above d h h') : InstrCopy d h a r → InstrCopy d' h' a r
  | ⟨h1, b, h2⟩ => ⟨by omega, b, K _ _ h1 h2⟩

theorem SiteCopy.keep {d d' h h' a s} (hd : d' ≤ d) (K : Above d h h') : SiteCopy d h a s → SiteCopy d' h' a s
  | ⟨h1, b, h2, h3, h4⟩ => ⟨by omega, b, by omega, K _ _ h1 h3, K _ _ h2 h4⟩

theorem FuncCopy.keep {d d' h h' a rt ci cs is ss f} (hd : d' ≤ d) (K : Above d h h')
    (H : FuncCopy d h a rt ci cs is ss f) : FuncCopy d' h' a rt ci cs is ss f where
  after := by have := H.after; omega
  obj := K _ _ H.after.1 H.obj
  types := K _ _ H.after.2.1 H.types
  code := K _ _ H.after.2.2.1 H.code
  codeLength := H.codeLength
  instr := fun k b r h1 h2 => (H.instr k b r h1 h2).keep hd K
  sites := K _ _ H.after.2.2.2 H.sites
  siteLength := H.siteLength
  site := fun k b s h1 h2 => (H.site k b s h1 h2).keep hd K

theorem copy_site_ok {h : Heap} {a d : Nat} {s : RawSite} (hd : d < h.length) (H : SiteIs h a s) (n : Nat) :
    Ok (callN program n "ccam_copy_call_site" [.ref a] h) fun x => ∃ c, x.1 = .ref c ∧ Grows h x.2 ∧ SiteCopy d x.2 c s := by
  refine ok_call (g := ccam_copy_call_site) rfl rfl (fun n => ?_) n
  simp only [ccam_copy_call_site]
  obtain ⟨b, h1, h2⟩ := H.args
  run_ok []
  have hl := lt_of_holds (listOf_ok h2)
  have G : ∀ o, Grows h ((h ++ [Obj.list []]).set h.length o) := fun o => (grows_append _ _).set (Nat.le_refl _) o
  refine copy_ok (rest := [("args", .ref h.length), ("source", .ref a)]) (a := b) (d := h.length) (xs := s.args.map .int) rfl
    (fun i o => by run_source [(G o).field h1]) (by rw [holds_append (listOf_ok h2)]; rfl) (by simp only [holds_new]; rfl)
    (by omega) rfl (by decide) (fun i => ?_) _
  have G := G (.list (s.args.map .int))
  have e : ((h ++ [Obj.list []]).set h.length (.list (s.args.map .int)))[h.length]? = some (.list (s.args.map .int)) :=
    holds_set (holds_new _ _ _) _
  generalize (h ++ [Obj.list []]).set h.length (.list (s.args.map .int)) = h1 at G e ⊢
  have I := H.grow G
  run_ok [I.pc, I.callee, I.dst, I.has]
  have := lt_of_holds e
  exact ⟨_, rfl, G.put _, by omega, h.length, hd, holds_new _ _ _, holds_append e _⟩

attribute [local irreducible] Ok in
theorem copy_function_ok {h : Heap} {a d : Nat} {q : Places} {f : RawFunc} (hd : d < h.length) (H : FuncIs h a q f) (n : Nat) :
    Ok (callN program n "ccam_copy_function" [.ref a] h) fun x => ∃ c, x.1 = .ref c ∧ Grows h x.2 ∧
      ∃ rt ci cs is ss, FuncCopy d x.2 c rt ci cs is ss f := by
  refine ok_call (g := ccam_copy_function) rfl rfl (fun n => ?_) n
  simp only [ccam_copy_function]
  run_ok []
  have hl := lt_of_holds (listOf_ok H.types)
  have G : ∀ o, Grows h ((h ++ [Obj.list []]).set h.length o) := fun o => (grows_append _ _).set (Nat.le_refl _) o
  refine copy_ok (rest := [("types", .ref h.length), ("source", .ref a)]) (a := q.tl) (d := h.length) (xs := f.types.map .int) rfl
    (fun i o => by run_source [(G o).field H.tl]) (by rw [holds_append (listOf_ok H.types)]; rfl) (by simp only [holds_new]; rfl)
    (by omega) rfl (by decide) (fun i => ?_) _
  have G := G (.list (f.types.map .int))
  have e : ((h ++ [Obj.list []]).set h.length (.list (f.types.map .int)))[h.length]? = some (.list (f.types.map .int)) :=
    holds_set (holds_new _ _ _) _
  generalize (h ++ [Obj.list []]).set h.length (.list (f.types.map .int)) = h1 at G e ⊢
  have l1 := lt_of_holds e
  have I := H.grow G
  run_ok []
  refine copy_calls (rest := [("instructions", .ref h1.length), ("types", .ref h.length), ("source", .ref a)])
    (h0 := h1) (a := q.il) (as := q.as) (Q := fun k H b => ∀ r, f.code[k]? = some r → InstrCopy h1.length H b r) rfl
    (fun i H' G' => by run_source [(I.grow G').il]) I.code.list rfl (by decide)
    (fun k b H' hk G' hl => ?_) (fun k b H' H'' K hQ r hr => (hQ r hr).keep (Nat.le_refl _) K)
    (fun i h2 is G2 e2 l2 Q2 => ?_) _
  · obtain ⟨r, hr, -⟩ := I.code.at (i := k) ⟨by omega, by have := (List.getElem?_eq_some_iff.1 hk).1; omega⟩
    rw [Int.toNat_ofNat] at hr
    refine (copy_instruction_ok ((I.code.grow G').holds k b r hk hr) n).mono ?_
    rintro _ rfl
    refine ⟨_, rfl, grows_append _ _, fun r' hr' => ⟨by omega, H'.length, ?_⟩⟩
    rw [hr] at hr'; cases hr'
    exact new_at _ _ 1 rfl
  · have I2 := I.grow G2
    have e1 := G2 _ _ e
    have l3 := lt_of_holds e2
    run_ok []
    refine copy_calls (rest := [("call_sites", .ref h2.length), ("instructions", .ref h1.length), ("types", .ref h.length), ("source", .ref a)])
      (h0 := h2) (a := q.sl) (as := q.ss) (Q := fun k H b => ∀ s, f.sites[k]? = some s → SiteCopy h2.length H b s) rfl
      (fun i H' G' => by run_source [(I2.grow G').sl]) I2.sites rfl (by decide)
      (fun k b H' hk G' hl => ?_) (fun k b H' H'' K hQ s hs => (hQ s hs).keep (Nat.le_refl _) K)
      (fun i h3 ss G3 e3 l4 Q3 => ?_) _
    · obtain ⟨s, hs⟩ : ∃ s, f.sites[k]? = some s := by
        have := (List.getElem?_eq_some_iff.1 hk).1
        exact ⟨_, List.getElem?_eq_getElem (I2.count ▸ this)⟩
      refine (copy_site_ok hl ((I2.grow G').site k b s hk hs) n).mono ?_
      rintro _ ⟨c, h4, h5, h6⟩
      exact ⟨c, h4, h5, fun s' hs' => by rw [hs] at hs'; cases hs'; exact h6⟩
    · have I3 := I2.grow G3
      run_ok [I3.name, I3.params, I3.ret]
      have l5 := lt_of_holds e3
      have K := grows_append h3 [Obj.struct "CCAMFunction" [("name", .str f.name), ("register_types", .ref h.length),
        ("parameter_count", .int f.params), ("return_type", .int f.ret), ("instructions", .ref h1.length), ("call_sites", .ref h2.length)]]
      refine ⟨_, rfl, ((G.trans G2).trans G3).put _, h.length, h1.length, h2.length, is, ss, ?_⟩
      exact {
        after := by omega
        obj := holds_new _ _ _
        types := K _ _ (G3 _ _ e1)
        code := K _ _ (G3 _ _ e2)
        codeLength := l2.trans I.code.length
        instr := fun k b r hb hr => (Q2 k b hb r hr).keep (by omega) ((G3.trans K).above _)
        sites := K _ _ e3
        siteLength := l4.trans I.count
        site := fun k b s hb hs => (Q3 k b hb s hs).keep (by omega) (K.above _) }

end CapstanVerification.Source
