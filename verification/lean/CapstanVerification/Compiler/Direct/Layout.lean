import CapstanVerification.Compiler.Direct.Exec
import CapstanVerification.Compiler.Direct.Spec

/-!
Each instruction's bytes are where the labels say, and every label is inside the code.
-/

namespace CapstanVerification.Compiler.Direct

open X64 (Word)
open Ccam (Program Func)

/-! ### `place` -/

theorem size_append (a b : List Item) : size (a ++ b) = size a + size b := by
  simp only [size, List.map_append, sum_append]

theorem place_length (L : Lab → Nat) : ∀ (l : List Item) (p : Nat), (place L p l).length = size l := by
  intro l
  induction l with
  | nil => intro p; rfl
  | cons x l ih =>
      intro p
      cases x with
      | raw bs => simp only [place, List.length_append, ih, size, List.map_cons, List.sum_cons, Item.size]
      | rel l => simp only [place, List.length_append, ih, size, List.map_cons, List.sum_cons, Item.size]; rfl

theorem place_append (L : Lab → Nat) : ∀ (a b : List Item) (p : Nat),
    place L p (a ++ b) = place L p a ++ place L (p + size a) b := by
  intro a
  induction a with
  | nil => intro b p; rfl
  | cons x a ih =>
      intro b p
      cases x with
      | raw bs =>
          simp only [List.cons_append, place, ih, List.append_assoc, size, List.map_cons, List.sum_cons,
            Item.size, Nat.add_assoc]
      | rel l =>
          simp only [List.cons_append, place, ih, List.append_assoc, size, List.map_cons, List.sum_cons,
            Item.size, Nat.add_assoc]

/-- A distance does not change when everything moves together. -/
theorem place_shift (L : Lab → Nat) (o : Nat) : ∀ (l : List Item) (p : Nat),
    place (fun x => o + L x) (o + p) l = place L p l := by
  intro l
  induction l with
  | nil => intro p; rfl
  | cons x l ih =>
      intro p
      cases x with
      | raw bs => simp only [place, Nat.add_assoc, ih]
      | rel l =>
          simp only [place, Nat.add_assoc, ih, rel32]
          congr 3; omega

/-! ### Splitting the code -/

theorem flat_split {α β : Type} (g : α → List β) : ∀ {l : List α} {k : Nat} {a : α}, l[k]? = some a →
    l.flatMap g = (l.take k).flatMap g ++ (g a ++ (l.drop (k + 1)).flatMap g) := by
  intro l
  induction l with
  | nil => intro k a h; simp at h
  | cons x l ih =>
      intro k a h
      cases k with
      | zero => simp at h; subst h; simp
      | succ k => simp at h; simp [ih h]

theorem zipIdx_get {α : Type} {l : List α} {k : Nat} {a : α} (h : l[k]? = some a) :
    l.zipIdx[k]? = some (a, k) := by
  rw [List.getElem?_zipIdx, h]; simp

/-- The address of the first byte of code. -/
def origin : Nat := 4194304 + 176

/-- The address of a label. -/
def addr (P : Program) (o : Options) (l : Lab) : Nat := origin + labelPos P o l

/-- The items `l` are at address `a`. -/
def At (P : Program) (o : Options) (E : Env) (a : Nat) (l : List Item) : Prop :=
  Here E a (place (addr P o) a l)

theorem At.right {P o E a x y} (h : At P o E a (x ++ y)) : At P o E (a + size x) y := by
  unfold At at h ⊢
  rw [place_append] at h
  have := h.drop
  rwa [place_length] at this

theorem At.left {P o E a x y} (h : At P o E a (x ++ y)) : At P o E a x := by
  unfold At at h ⊢
  rw [place_append] at h
  exact h.take

theorem bytes_length (l : List Nat) : (bytes l).length = l.length := List.length_map ..

theorem header_length (n : Nat) : (header n).length = 176 := by
  simp only [header, le64n, le16, List.length_append, bytes_length, n32_length, le64_length,
    List.length_cons, List.length_nil]

variable {P : Program} {o : Options} {E : Env}

theorem at_items (hb : E.base = 4194304) (hi : E.image = elf P o) : At P o E origin (items P o) := by
  unfold At
  rw [show origin = origin + 0 from rfl, show addr P o = fun l => origin + labelPos P o l from rfl,
    place_shift]
  refine ⟨by rw [hb]; decide, [], ?_⟩
  rw [hi, hb, show origin + 0 - 4194304 = (header (code P o).length).length by rw [header_length]; rfl]
  simp only [elf, List.drop_left, List.append_nil]
  rfl

theorem at_start (hb : E.base = 4194304) (hi : E.image = elf P o) :
    At P o E origin (startItems P o) := (at_items hb hi).left

theorem at_func (hb : E.base = 4194304) (hi : E.image = elf P o) {k f} (h : P.funcs[k]? = some f) :
    At P o E (origin + funcPos P o k) (funcItems P o k f) := by
  have h1 := (at_items hb hi).right
  rw [flat_split (fun (f, k) => funcItems P o k f) (zipIdx_get h)] at h1
  have := h1.right.left
  rwa [Nat.add_assoc] at this

theorem addr_instr {k f} (h : P.funcs[k]? = some f) (pc : Nat) :
    addr P o (.instr k pc) = origin + instrPos P o k f pc := by simp only [addr, labelPos, h]

theorem at_instr (hb : E.base = 4194304) (hi : E.image = elf P o) {k f pc i}
    (h : P.funcs[k]? = some f) (hp : f.code[pc]? = some i) :
    At P o E (addr P o (.instr k pc)) (instrItems P o k f pc i) := by
  have h1 := (at_func hb hi h).left
  rw [flat_split (fun (i, pc) => instrItems P o k f pc i) (zipIdx_get hp)] at h1
  have := h1.right.left
  rw [addr_instr h, instrPos]
  rwa [Nat.add_assoc] at this

theorem addr_succ {k f pc i} (h : P.funcs[k]? = some f) (hp : f.code[pc]? = some i) :
    addr P o (.instr k (pc + 1)) = addr P o (.instr k pc) + size (instrItems P o k f pc i) := by
  rw [addr_instr h, addr_instr h, instrPos, instrPos, List.take_succ, zipIdx_get hp]
  simp only [Option.toList_some, List.flatMap_append, List.flatMap_cons, List.flatMap_nil,
    List.append_nil, size_append, Nat.add_assoc]

theorem at_exit (hb : E.base = 4194304) (hi : E.image = elf P o) {k f}
    (h : P.funcs[k]? = some f) (t : Fin 4) :
    At P o E (addr P o (.trap k t)) (exitItems o k f t) := by
  have h1 := (at_func hb hi h).right
  have e : addr P o (.trap k t) = origin + funcPos P o k +
      size (f.code.zipIdx.flatMap fun (i, pc) => instrItems P o k f pc i) +
      size (((List.finRange 4).take t).flatMap (exitItems o k f)) := by
    simp only [addr, labelPos, h, exitPos, instrPos, Nat.add_assoc]
    rw [List.take_of_length_le (by simp)]
  rw [e]
  match t with
  | 0 => exact h1.left
  | 1 => exact h1.right.left
  | 2 =>
      have := h1.right.right.left
      rw [Nat.add_assoc, ← size_append] at this
      simpa [List.finRange, size_append] using this
  | 3 =>
      have := h1.right.right.right
      rw [Nat.add_assoc, Nat.add_assoc, ← size_append, ← size_append] at this
      simpa [List.finRange, size_append] using this

/-! ### Labels are low addresses -/

theorem At.lt {a : Nat} {l : List Item} (h : At P o E a l) (hl : 0 < size l) :
    a < E.base + E.image.length := by
  obtain ⟨h1, t, ht⟩ := h
  have := congrArg List.length ht
  rw [List.length_drop, List.length_append, place_length] at this
  omega

theorem addr_lt (hb : E.base = 4194304) (hi : E.image = elf P o) (hl : (code P o).length ≤ 1048576)
    {k f pc} (h : P.funcs[k]? = some f) (hp : pc < f.code.length) :
    addr P o (.instr k pc) < 2 ^ 29 := by
  have := (at_instr hb hi h (List.getElem?_eq_getElem hp)).lt (by
    simp only [instrItems, charge, size, List.map_append, List.map_cons, List.cons_append, sum_append,
      List.sum_cons, Item.size, List.length_append, bytes_length, List.length_cons]
    omega)
  rw [hi, hb, elf, List.length_append, header_length] at this
  omega

theorem trap_lt (hb : E.base = 4194304) (hi : E.image = elf P o) (hl : (code P o).length ≤ 1048576)
    {k f} (h : P.funcs[k]? = some f) (t : Fin 4) : addr P o (.trap k t) < 2 ^ 29 := by
  have h1 : ∀ c k s n d, 0 < (trapEnd o c k s n d).length := by
    intro c k s n d
    unfold trapEnd writeRecord exit
    split <;> simp only [List.length_append, bytes_length, List.length_cons] <;> omega
  have := (at_exit hb hi h t).lt (by
    match t with
    | 0 | 1 | 2 | 3 =>
      simp only [exitItems, size, List.map_cons, List.sum_cons, Item.size]
      exact Nat.lt_of_lt_of_le (h1 _ _ _ _ _) (Nat.le_add_right _ _))
  rw [hi, hb, elf, List.length_append, header_length] at this
  omega

end CapstanVerification.Compiler.Direct
