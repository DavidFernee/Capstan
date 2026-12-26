import CapstanVerification.SB2

namespace CapstanVerification.SeverityBound.SB34

open SB1 (Triple maximum)

-- Each entry is a minimum over the same 144 Base assignments as SB1.
-- Indexed as in SB1, low seven bits first. Checked by check-sb1.cjs.
def packedMin : Nat := 823265300468752823289161453745576430661743026313144126209215025526614620674603990812580625230821846815945106393270042250908033062270463668364462300641959786890634752079342297351904080918228809096727095869073229091996302552142635489448746652434409097713804163877309393760863556160938110340113429135622699358977162973436329811135905262361928054764895632099656435107726630394638569989330130882413077884457110602268426467240971903107830667588830600550209040255602328550784202904218846927084752650930871514470882141726354275563518212083987676462867225579288825821192306411434031380680192319470968428770185687228949016818839836582138164355905010468907657190786512224954753329542375903650869536025155284354484743330776999748679062173473805409166429368509952369041294785934073281482590229949432548005626086853171855160441321072655384818161461478048226439164622472703990314658681670742154210778996805785446239957440543919368598849900126290609747170860260581190962682184131508985485342232726844917698640966919919692186361611075016317009176704480915524444103978048018929833678777686993029498380671888512906604309043637100604754961152964713510483147434222788119813792668954932368308750833058710041391970845000687437815943266720678615103297932484544134489225093063399281561726986065981794694647965513702693708739413405591669441927836615341343826291974538193623035334115683061967965242156536351909153045144030985677941189515617798933162227926427233531619467242493503772155500142747800912374303584026277585516871658001575381295093342023365118470161664

def minimum (v s : Triple) : Nat :=
  (packedMin >>> (7 * (v.val * 27 + s.val))) % 128

def noImpact (v s : Triple) : Prop := v.val = 0 ∧ s.val = 0

instance (v s : Triple) : Decidable (noImpact v s) := by
  unfold noImpact
  infer_instance

-- Uniform SB-3 and SB-4 coincide. No assertion about an unmeasured impact.
set_option maxRecDepth 4096 in
set_option maxHeartbeats 4000000 in
theorem uniform : ∀ v s : Triple,
    (maximum v s < 40 ↔ noImpact v s) ∧
    (maximum v s = 0 ↔ noImpact v s) ∧
    (¬ noImpact v s → 69 ≤ maximum v s) := by
  decide +kernel

-- Existence of a qualifying assignment is weaker than uniform coverage.
set_option maxRecDepth 4096 in
set_option maxHeartbeats 4000000 in
theorem attainable : ∀ v s : Triple,
    minimum v s ≤ maximum v s ∧
    (minimum v s < 40 ↔ SB2.bounded v) ∧
    (minimum v s = 0 ↔ noImpact v s) := by
  decide +kernel

theorem distinct : minimum 0 1 = 10 ∧ maximum 0 1 = 69 := by decide

variable {C P : Type}

def Zero (m : Model C P) : Prop :=
  ∀ c, m.scope c → m.possible c →
    (∃ score, m.rating c score) ∧ ∀ score, m.rating c score → score.val = 0

theorem sb4 (m : Model C P) (v s : C → Triple)
    (rated : ∀ c, m.scope c → m.possible c → ∃ score, m.rating c score)
    (faithful : ∀ c score, m.scope c → m.possible c → m.rating c score →
      score.val ≤ maximum (v c) (s c))
    (impact : ∀ c, m.scope c → m.possible c → noImpact (v c) (s c)) : Zero m := by
  intro c hs hp
  refine ⟨rated c hs hp, ?_⟩
  intro score hr
  have bound := faithful c score hs hp hr
  rw [((uniform (v c) (s c)).2.1.mpr (impact c hs hp))] at bound
  exact Nat.eq_zero_of_le_zero bound

theorem sb4_implies_sb3 (m : Model C P) (h : Zero m) : Ceiling m := by
  intro c hs hp
  refine ⟨(h c hs hp).1, ?_⟩
  intro score hr
  unfold lowOrNone
  rw [(h c hs hp).2 score hr]
  decide

theorem sb3_implies_sb2 (m : Model C P) (h : Ceiling m) : SB2.BelowHigh m := by
  intro c hs hp
  exact ⟨(h c hs hp).1, fun score hr =>
    Nat.lt_trans ((h c hs hp).2 score hr) (show 40 < 70 by decide)⟩

-- Only when the profile maximum is attainable for each case.
theorem sb3_requires_none_if_attained (m : Model C P) (v s : C → Triple)
    (attained : ∀ c, m.scope c → m.possible c →
      ∃ score, m.rating c score ∧ score.val = maximum (v c) (s c))
    (h : Ceiling m) (c : C) (hs : m.scope c) (hp : m.possible c) :
    noImpact (v c) (s c) := by
  obtain ⟨score, hr, eq⟩ := attained c hs hp
  apply (uniform (v c) (s c)).1.mp
  rw [← eq]
  exact (h c hs hp).2 score hr

-- A restricted case can meet SB-3 and fail SB-4. Use the actual table minimum.
def restricted : Model Unit Unit where
  scope := fun _ => True
  possible := fun _ => True
  rating := fun _ score => score.val = minimum 0 1
  violated := fun _ _ => False

theorem restricted_separation : Ceiling restricted ∧ ¬ Zero restricted := by
  have rated : restricted.rating () 10 := distinct.1.symm
  constructor
  · intro c _ _
    cases c
    refine ⟨⟨10, rated⟩, ?_⟩
    intro score hr
    have eq : score.val = minimum 0 1 := hr
    unfold lowOrNone
    rw [eq, distinct.1]
    decide
  · intro h
    exact (by decide : (10 : Score).val ≠ 0) ((h () True.intro True.intro).2 10 rated)

end CapstanVerification.SeverityBound.SB34
