import CapstanVerification.Source.DirectBody

/-!
The direct backend's own source, sixth part: the loop over the functions. It writes `Direct.items`, and the place
of every label.
-/

set_option maxHeartbeats 1600000

namespace CapstanVerification.Source

open Evaluator Compiler
open Compiler.Direct (Byte bytes le16 le32 le64 n32 le64n)

attribute [local irreducible] execs exec Ok callN

theorem size_flat (id : Direct.Lab → Nat) : ∀ l : List Direct.Item, (zeroed (flat id l)).length = Direct.size l
  | [] => rfl
  | .raw bs :: r => by simp [flat, zeroed_append, zeroed_toks, size_flat id r, Direct.size, Direct.Item.size]
  | .rel l :: r => by
    have := size_flat id r
    simp only [flat, zeroed, List.length_append, this, Direct.size, List.map_cons, List.sum_cons, Direct.Item.size,
      show (n32 0).length = 4 from rfl]

theorem size_app (a b : List Direct.Item) : Direct.size (a ++ b) = Direct.size a + Direct.size b := by
  simp [Direct.size, Compiler.sum_append]

/-- The labels of function `k`, in the order in which the source writes them. -/
def funcLabs (k : Nat) (f : Ccam.Func) : List Direct.Lab :=
  (List.range f.code.length).map (.instr k) ++ (List.finRange 4).map (.trap k)

/-- The labels with their numbers and places. -/
def Setting.syms (S : Setting) (l : List Direct.Lab) : List (Nat × Nat) :=
  l.map fun l => (labId S.fs l, Direct.labelPos S.P S.o l)

/-- The code `its` is written, and the places of the labels `ls`. -/
def Put (S : Setting) (its : List Direct.Item) (ls : List Direct.Lab) (h : Heap) : Prop :=
  Em S.C (flat (labId S.fs) its) (S.syms ls) h

section
variable {S : Setting} {k a : Nat} {q : Places} {f : RawFunc}

theorem step_label {n : Nat} {env : Env} {h : Heap} {rest : List Stmt} {Q : Flow × Env × Heap → Prop} {its ls} {e : Expr}
    (l : Direct.Lab) (D : Put S its ls h) (hp : Direct.size its = Direct.labelPos S.P S.o l)
    (h1 : get env "code" = some (.ref S.C.c)) (h2 : get env "symbols" = some (.ref S.C.s))
    (he : evalE (globVal program n) (callN program n) env e h = .ok (.int (labId S.fs l), h))
    (H : ∀ h', Put S its (ls ++ [l]) h' → Ok (execs (globVal program n) (callN program n) n rest env h') Q) :
    Ok (execs (globVal program n) (callN program n) n
      (.expr (.push (.var "symbols") (.new "NativeSymbol" [("id", e), ("offset", (.len (.var "code")))])) :: rest) env h) Q := by
  refine step_sym (labId S.fs l) D h1 h2 he fun h' E => H h' ?_
  rw [size_flat, hp] at E
  simpa [Put, Setting.syms] using E

/-- What is written before function `k`. -/
def before (S : Setting) (k : Nat) : List Direct.Item :=
  Direct.startItems S.P S.o ++ (S.P.funcs.zipIdx.take k).flatMap fun (f, k) => Direct.funcItems S.P S.o k f

def labsBefore (S : Setting) (k : Nat) : List Direct.Lab := (S.P.funcs.zipIdx.take k).flatMap fun (f, k) => funcLabs k f

/-- The code of the first `pc` instructions of a function. -/
def codeItems (S : Setting) (k : Nat) (f : Ccam.Func) (pc : Nat) : List Direct.Item :=
  (f.code.zipIdx.take pc).flatMap fun (i, pc) => Direct.instrItems S.P S.o k f pc i

theorem funcs_at (h : S.fs[k]? = some f) : S.P.funcs[k]? = some (decodeFunc f) := by simp [Setting.P, decode, h]

theorem pos_instr (h : S.fs[k]? = some f) (pc : Nat) :
    Direct.labelPos S.P S.o (.instr k pc) = Direct.size (before S k ++ codeItems S k (decodeFunc f) pc) := by
  simp only [Direct.labelPos, funcs_at h, Direct.instrPos, Direct.funcPos, before, codeItems, size_app]

theorem pos_trap (h : S.fs[k]? = some f) (t : Fin 4) :
    Direct.labelPos S.P S.o (.trap k t) = Direct.size (before S k ++ codeItems S k (decodeFunc f) (decodeFunc f).code.length ++
      ((List.finRange 4).take t).flatMap (Direct.exitItems S.o k (decodeFunc f))) := by
  simp only [Direct.labelPos, funcs_at h, Direct.exitPos, Direct.instrPos, Direct.funcPos, before, codeItems, size_app]

theorem four {α : Type} (X : Fin 4 → List α) :
    ((List.finRange 4).take (0 : Fin 4)).flatMap X = [] ∧ ((List.finRange 4).take (1 : Fin 4)).flatMap X = X 0 ∧
      ((List.finRange 4).take (2 : Fin 4)).flatMap X = X 0 ++ X 1 ∧
      ((List.finRange 4).take (3 : Fin 4)).flatMap X = X 0 ++ X 1 ++ X 2 := by
  refine ⟨rfl, ?_, ?_, ?_⟩
  · simp [List.finRange, List.ofFn_succ]
  · simp [List.finRange, List.ofFn_succ]
  · show List.flatMap X (List.take 3 (List.finRange 4)) = _
    simp [List.finRange, List.ofFn_succ]

/-- **One round of the loop over the functions.** -/
theorem func_ok (G : S.Good) (hk : S.fs[k]? = some f) {n : Nat} (hn : 1 ≤ n) {h : Heap} (D : Put S (before S k) (labsBefore S k) h) :
    Ok (execs (globVal program n) (callN program n) n funcStmts (("function_index", .int k) :: S.env) h)
      (Left (("function_index", .int k) :: S.env).length fun y => y.1 = .next ∧ y.2.1 = ("function_index", .int k) :: S.env ∧
        Put S (before S (k + 1)) (labsBefore S (k + 1)) y.2.2) := by
  have hk1 := (List.getElem?_eq_some_iff.1 hk).1
  have hl : base S.fs k + f.code.length + 4 ≤ 256 := by
    have h1 := base_succ hk
    have h2 := base_le S.fs (Nat.succ_le_of_lt hk1)
    have := G.total
    rw [Nat.succ_eq_add_one] at h2
    omega
  obtain ⟨f', q, hf', F⟩ := G.prog.at (i := k) ⟨by omega, by have := G.prog.length; omega⟩
  rw [Int.toNat_ofNat] at hf' F
  rw [hk] at hf'; cases hf'
  generalize ha : S.as.getD k 0 = a at F
  have hx : ∀ {h}, Grows S.C.h0 h → getIndex h (.ref S.fl) (.int k) = .ok (.ref a) := fun G' => by
    rw [index_map .ref 0 (G'.list G.prog.list), if_pos ⟨by omega, by have := G.prog.length; omega⟩, Int.toNat_ofNat, ha]
  have hc : (decodeFunc f).code.length = f.code.length := by simp [decodeFunc]
  have ht : ∀ t : Fin 4, labId S.fs (.trap k t) = base S.fs k + f.code.length + t := fun t => by simp only [labId, hk]
  have hlat := G.name f (List.mem_of_getElem? hk)
  have hk6 : k < 2 ^ 32 := by have := base_ge S.fs _ (Nat.le_refl _); have := G.total; omega
  have hko : ∀ c < 8, KindOk (.trap c k f.name "") := fun c hc =>
    ⟨by omega, hk6, hlat.1, by decide, hlat.2, by decide⟩
  have hbud := G.budget
  have E : Grows S.C.h0 h := D.grows
  have hi : instrStmts = nthInside (nthInside funcStmts 6) 1 := rfl
  simp only [funcStmts, nthInside, Stmt.inside, ccam_direct_elf_with_record, List.getD_cons_succ, List.getD_cons_zero, Setting.env] at hi ⊢
  refine step_decl (by ev [hx E]) ?_
  refine step_decl (by ev [G.base_at E hk1]) ?_
  refine step_decl (by ev [(F.grow E).il, (F.grow E).code.list, List.length_map, F.code.length, add_fit (a := base S.fs k) (b := f.code.length) (by omega)]) ?_
  have h1 : fit (((base S.fs k + f.code.length : Nat) : Int) + 1) = .ok (.int ((base S.fs k + f.code.length + 1 : Nat) : Int)) :=
    add_fit (b := 1) (by omega)
  have h2 : fit (((base S.fs k + f.code.length : Nat) : Int) + 2) = .ok (.int ((base S.fs k + f.code.length + 2 : Nat) : Int)) :=
    add_fit (b := 2) (by omega)
  have h3 : fit (((base S.fs k + f.code.length : Nat) : Int) + 3) = .ok (.int ((base S.fs k + f.code.length + 3 : Nat) : Int)) :=
    add_fit (b := 3) (by omega)
  refine step_decl (by ev [h1]) ?_
  refine step_decl (by ev [h2]) ?_
  refine step_decl (by ev [h3]) ?_
  rw [← hi]
  refine step_for f.code.length (fun pc h' => Put S (before S k ++ codeItems S k (decodeFunc f) pc)
      (labsBefore S k ++ (List.range pc).map (.instr k)) h')
    (by simpa [codeItems] using D) (fun i h' hi E => ?_) (fun i h' hi E => ?_) (fun h' E => ?_)
  · ev [(F.grow E.grows).il, (F.grow E.grows).code.list, List.length_map, F.code.length]
    simp
  · have hr := List.getElem?_eq_getElem hi
    refine (round_ok ⟨G, hk, F, hr⟩ hn E).mono ?_
    rintro ⟨fl, e, h2⟩ ⟨w1, w2, w3⟩
    refine .inr ⟨w1, w2, ?_⟩
    rw [size_flat, ← pos_instr hk] at w3
    have h5 : (decodeFunc f).code[i]? = some (decodeInstr f.sites i f.code[i]) := by
      simp only [decodeFunc, List.getElem?_mapIdx, hr, Option.map_some']
    have h6 : codeItems S k (decodeFunc f) (i + 1) = codeItems S k (decodeFunc f) i ++
        Direct.instrItems S.P S.o k (decodeFunc f) i (decodeInstr f.sites i f.code[i]) := by
      simp [codeItems, List.take_succ, List.getElem?_zipIdx, h5]
    simpa [Put, h6, flat_append, Setting.syms, List.range_succ] using w3
  · replace E : Put S _ _ h' := E
    have tr : ∀ (code st : Nat), code < 8 → st < 256 → Writes "ccam_direct_terminal_trap" S.C.c
        [.bool S.o.record, .int S.o.budget, .int code, .int k, .str f.name, .int st] (Direct.trapEnd S.o code k st f.name "") :=
      fun code st h1 h2 => terminal_trap_ok (by omega) (hko code h1) h2
    have done : ∀ {its ls l h}, Em S.C (flat (labId S.fs) its ++ toks l) (S.syms ls) h → Put S (its ++ [.raw l]) ls h :=
      fun E => by simpa [Put, flat, flat_append] using E
    have n0 : labId S.fs (.trap k 0) = base S.fs k + f.code.length := ht 0
    have n1 : labId S.fs (.trap k 1) = base S.fs k + f.code.length + 1 := ht 1
    have n2 : labId S.fs (.trap k 2) = base S.fs k + f.code.length + 2 := ht 2
    have n3 : labId S.fs (.trap k 3) = base S.fs k + f.code.length + 3 := ht 3
    have X := four (Direct.exitItems S.o k (decodeFunc f))
    have p0 := (pos_trap hk 0).symm
    have p1 := (pos_trap hk 1).symm
    have p2 := (pos_trap hk 2).symm
    have p3 := (pos_trap hk 3).symm
    rw [hc] at p0 p1 p2 p3
    rw [X.1, List.append_nil] at p0
    rw [X.2.1] at p1
    rw [X.2.2.1, ← List.append_assoc] at p2
    rw [X.2.2.2, ← List.append_assoc, ← List.append_assoc] at p3
    simp only [Direct.exitItems] at p1 p2 p3
    replace p1 : Direct.size (_ ++ [.raw (Direct.trapEnd S.o 1 k 70 f.name "")]) = _ := p1
    replace p2 : Direct.size (_ ++ [.raw (Direct.trapEnd S.o 1 k 70 f.name "")] ++ [.raw (Direct.trapEnd S.o 2 k 71 f.name "")]) = _ := p2
    replace p3 : Direct.size (_ ++ [.raw (Direct.trapEnd S.o 1 k 70 f.name "")] ++ [.raw (Direct.trapEnd S.o 2 k 71 f.name "")] ++
      [.raw (Direct.trapEnd S.o 6 k 73 f.name "")]) = _ := p3
    refine step_label (.trap k 0) E p0 rfl rfl (by rw [n0]; ev []) fun _ E => ?_
    refine em_call (tr 1 70 (by decide) (by decide)) E (by ev [(F.grow E.grows).name]) fun _ E => ?_
    refine step_label (.trap k 1) (done E) p1 rfl rfl (by rw [n1]; ev []) fun _ E => ?_
    refine em_call (tr 2 71 (by decide) (by decide)) E (by ev [(F.grow E.grows).name]) fun _ E => ?_
    refine step_label (.trap k 2) (done E) p2 rfl rfl (by rw [n2]; ev []) fun _ E => ?_
    refine em_call (tr 6 73 (by decide) (by decide)) E (by ev [(F.grow E.grows).name]) fun _ E => ?_
    refine step_label (.trap k 3) (done E) p3 rfl rfl (by rw [n3]; ev []) fun _ E => ?_
    refine em_call (tr 7 74 (by decide) (by decide)) E (by ev [(F.grow E.grows).name]) fun _ E => ?_
    replace E := done E
    fin'
    refine ⟨trivial, trivial, ?_⟩
    have h7 : before S (k + 1) = before S k ++ Direct.funcItems S.P S.o k (decodeFunc f) := by
      simp [before, List.take_succ, List.getElem?_zipIdx, funcs_at hk]
    have h8 : labsBefore S (k + 1) = labsBefore S k ++ funcLabs k (decodeFunc f) := by
      simp [labsBefore, List.take_succ, List.getElem?_zipIdx, funcs_at hk]
    have h9 : codeItems S k (decodeFunc f) f.code.length = (decodeFunc f).code.zipIdx.flatMap fun (i, pc) =>
        Direct.instrItems S.P S.o k (decodeFunc f) pc i := by
      rw [codeItems, List.take_of_length_le (by simp [hc])]
    rw [h7, h8, Direct.funcItems, ← h9, funcLabs, hc]
    have h10 : (List.finRange 4).map (Direct.Lab.trap k) = [.trap k 0, .trap k 1, .trap k 2, .trap k 3] := by simp [List.finRange, List.ofFn_succ]
    rw [h10]
    simp only [Direct.exitItems, ← List.append_assoc]
    simpa only [List.append_assoc, List.cons_append, List.nil_append] using E

end

end CapstanVerification.Source
