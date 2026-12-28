/-
Schooner's phone exchange, proved over a symbolic model
(docs/schooner/RFC-schooner-phone-signin.md section 4.5; the code is lib/schooner/phone.cap).

The attacker sees every message, can stop, repeat, change and invent them, owns any number of
machines and phones of its own, and reads any code that is marked as seen. There is no limit on the
number of machines, phones, codes or approvals. Cryptography is ideal: signing needs the key, opening
needs the session key, and digests do not collide.

The model lets the machines and phones do more than the code does, so what holds here holds with the
code's extra checks: a code never runs out, and showing a new one does not close the last one.

What this does not show: that lib/schooner/phone.cap does what the model does, that the phone is
near, or that six decimal digits are as good as the whole digest they are cut from.
-/
namespace CapstanVerification.PhoneSignin

/-- Signing keys, of machines and phones alike. -/
abbrev Key := Nat

/-- Random values, by who drew them and for what. `offer` numbers are fresh for each code. -/
inductive Name where
  | challenge (offer : Nat)
  | secret (offer : Nat)
  | reveal (offer : Nat)
  | sealing (approval : Nat)
  | attacker (n : Nat)
  deriving DecidableEq

/-- Key-establishment keys: one for each code, and the attacker's own. -/
inductive Kem where
  | offer (offer : Nat)
  | attacker (n : Nat)
  deriving DecidableEq

inductive Msg where
  | tag (n : Nat)
  | name (n : Name)
  | kemPublic (e : Kem)
  | kemPrivate (e : Kem)
  | publicKey (k : Key)
  | secretKey (k : Key)
  | pair (a b : Msg)
  | digest (a : Msg)
  | sign (k : Key) (m : Msg)
  | cipher (e : Kem) (r : Name)
  | shared (e : Kem) (r : Name)
  | kdf (a b : Msg)
  | sealed (k aad plain : Msg)

open Msg

/-- What an attacker can make from the messages in `H`, with `bad` the signing keys it holds. -/
inductive Derive (bad : Key → Prop) (H : Msg → Prop) : Msg → Prop where
  | seen : H m → Derive bad H m
  | tag : Derive bad H (tag n)
  | name : Derive bad H (name (.attacker n))
  | kemPublic : Derive bad H (kemPublic e)
  | kemPrivate : Derive bad H (kemPrivate (.attacker n))
  | publicKey : Derive bad H (publicKey k)
  | secretKey : bad k → Derive bad H (secretKey k)
  | pair : Derive bad H a → Derive bad H b → Derive bad H (pair a b)
  | left : Derive bad H (pair a b) → Derive bad H a
  | right : Derive bad H (pair a b) → Derive bad H b
  | digest : Derive bad H a → Derive bad H (digest a)
  | sign : Derive bad H (secretKey k) → Derive bad H m → Derive bad H (sign k m)
  | signed : Derive bad H (sign k m) → Derive bad H m
  | cipher : Derive bad H (Msg.name r) → Derive bad H (cipher e r)
  | sharedByMaker : Derive bad H (Msg.name r) → Derive bad H (shared e r)
  | sharedByOwner : Derive bad H (Msg.kemPrivate e) → Derive bad H (cipher e r) → Derive bad H (shared e r)
  | kdf : Derive bad H a → Derive bad H b → Derive bad H (kdf a b)
  | makeSealed : Derive bad H k → Derive bad H a → Derive bad H p → Derive bad H (sealed k a p)
  | openSealed : Derive bad H k → Derive bad H (sealed k a p) → Derive bad H p
  | aad : Derive bad H (sealed k a p) → Derive bad H a

/-! ### The messages -/

/-- The kind of request, which is all that a code says of it. -/
inductive Kind where
  | signIn
  | enrol
  | openSite

def Kind.msg : Kind → Msg
  | .signIn => tag 1
  | .enrol => tag 2
  | .openSite => tag 3

/-- What a machine asks for. A site is a number here: one for each name. -/
inductive Request where
  | signIn
  | enrol
  | openSite (site : Nat)

def Request.kind : Request → Kind
  | .signIn => .signIn
  | .enrol => .enrol
  | .openSite _ => .openSite

/-- A code: the kind of request, the machine's key, the challenge and the one-time secret. -/
structure Code where
  request : Kind
  machine : Key
  challenge : Msg
  secret : Msg

def Code.msg (c : Code) : Msg :=
  pair c.request.msg (pair (digest (publicKey c.machine)) (pair c.challenge c.secret))

/-- What the machine signs, and the message that carries it. -/
def machineStatement (c : Code) (kem : Kem) (commitment : Msg) : Msg :=
  pair (tag 10) (pair c.request.msg (pair (digest (publicKey c.machine))
    (pair c.challenge (pair (digest (kemPublic kem)) commitment))))

def machineMessage (c : Code) (kem : Kem) (commitment : Msg) : Msg :=
  pair (publicKey c.machine) (pair (kemPublic kem) (pair commitment
    (sign c.machine (machineStatement c kem commitment))))

def transcript (c : Code) (message ct : Msg) : Msg :=
  digest (pair (tag 12) (pair c.msg (pair (digest message) ct)))

/-- What is approved: the site for a request to open one, and nothing for the others. -/
def about : Kind → Msg → Msg
  | .openSite, extra => digest extra
  | _, _ => digest (tag 0)

/-- What the phone signs (RFC section 4.4). `extra` is the part of the machine's message that only this
kind of request has. -/
def phoneStatement (c : Code) (phone : Key) (extra message ct : Msg) : Msg :=
  pair (tag 11) (pair c.request.msg (pair (digest (publicKey c.machine)) (pair (digest (publicKey phone))
    (pair c.challenge (pair (about c.request extra) (transcript c message ct))))))

def answerSealed (c : Code) (phone : Key) (extra message : Msg) (kem : Kem) (r : Name) : Msg :=
  sealed (kdf (shared kem r) c.msg) message
    (pair (publicKey phone) (sign phone (phoneStatement c phone extra message (cipher kem r))))

def answer (c : Code) (phone : Key) (extra message : Msg) (kem : Kem) (r : Name) : Msg :=
  pair (cipher kem r) (answerSealed c phone extra message kem r)

/-- What the six digits are cut from. -/
def digits (statement reveal : Msg) : Msg := digest (pair (tag 13) (pair statement reveal))

/-- What machine `m` shows and sends for its code number `o`. -/
def codeOf (o : Nat) (m : Key) (q : Request) : Code :=
  { request := q.kind, machine := m, challenge := name (.challenge o), secret := name (.secret o) }

/-- The part of the message that only this kind of request has: the commitment behind the digits, or the site. -/
def commitmentOf (o : Nat) : Request → Msg
  | .signIn => tag 0
  | .enrol => digest (name (.reveal o))
  | .openSite site => tag site

def messageOf (o : Nat) (m : Key) (q : Request) : Msg :=
  machineMessage (codeOf o m q) (.offer o) (commitmentOf o q)

/-! ### Runs -/

inductive Event where
  /-- Honest machine `m` shows code number `o`. -/
  | offer (o : Nat) (m : Key) (q : Request)
  /-- The attacker reads code number `o` from the screen. -/
  | codeSeen (o : Nat) (m : Key) (q : Request)
  /-- The holder of honest phone key `k` approves what the phone shows: `c.request` at `c.machine`. -/
  | approve (a : Nat) (k : Key) (c : Code) (kem : Kem) (commitment : Msg)
  /-- Machine `m` takes phone `k`'s answer to code `o`: a sign-in, or a phone waiting to be added. -/
  | accept (o : Nat) (m : Key) (q : Request) (k : Key) (r : Name)
  /-- An answer opened but its contents were wrong: the code is used up. -/
  | spoil (o : Nat)
  /-- The person compared the digits with approval `a` on their own phone, and machine `m` added `k`. -/
  | confirm (o : Nat) (m : Key) (k : Key) (a : Nat)

abbrev Run := List Event

/-- What each event puts where the attacker can read it. -/
def Event.sent : Event → Msg → Prop
  | .offer o m q, x => x = messageOf o m q
  | .codeSeen o m q, x => x = (codeOf o m q).msg
  | .approve a k c kem commitment, x => x = answer c k commitment (machineMessage c kem commitment) kem (.sealing a)
  | .accept o _ .enrol _ _, x => x = name (.reveal o)
  | _, _ => False

def Sent (t : Run) (x : Msg) : Prop := ∃ e ∈ t, e.sent x

/-- Code `o` has been used. -/
def Used (t : Run) (o : Nat) : Prop :=
  .spoil o ∈ t ∨ ∃ m q k r, .accept o m q k r ∈ t

/-- Every run of any number of honest machines and phones with the attacker. The newest event is at
the front. -/
inductive Reach (bad : Key → Prop) : Run → Prop where
  | start : Reach bad []
  | offer : Reach bad t → (∀ m' q', .offer o m' q' ∉ t) → Reach bad (.offer o m q :: t)
  | codeSeen : Reach bad t → .offer o m q ∈ t → Reach bad (.codeSeen o m q :: t)
  /-- The phone takes any message signed by the machine that the code names. The code is on that
  machine's screen, or is one the attacker made. -/
  | approve {t a k c kem commitment} : Reach bad t → ¬ bad k → (∀ k' c' e' m', .approve a k' c' e' m' ∉ t) →
      ((∃ o m q, .offer o m q ∈ t ∧ c = codeOf o m q) ∨ Derive bad (Sent t) c.msg) →
      Derive bad (Sent t) (machineMessage c kem commitment) →
      Reach bad (.approve a k c kem commitment :: t)
  /-- The machine opens the answer, checks the phone's signature, and unless it is adding a phone finds the phone in
  its list. -/
  | accept {t o m q k r} : Reach bad t → .offer o m q ∈ t → ¬ Used t o →
      Derive bad (Sent t) (answer (codeOf o m q) k (commitmentOf o q) (messageOf o m q) (.offer o) r) →
      (q ≠ .enrol → ∃ o' a, .confirm o' m k a ∈ t) →
      Reach bad (.accept o m q k r :: t)
  | spoil : Reach bad t → .offer o m q ∈ t → ¬ Used t o → Reach bad (.spoil o :: t)
  /-- The person says that the digits on the machine and on their phone are the same. -/
  | confirm {t o m k r a k' c kem commitment n} : Reach bad t → .accept o m .enrol k r ∈ t → .approve a k' c kem commitment ∈ t →
      c.request = .enrol → commitment = digest (name n) →
      digits (phoneStatement (codeOf o m .enrol) k (commitmentOf o .enrol) (messageOf o m .enrol) (cipher (.offer o) r)) (name (.reveal o))
        = digits (phoneStatement c k' commitment (machineMessage c kem commitment) (cipher kem (.sealing a))) (name n) →
      Reach bad (.confirm o m k a :: t)

/-! ### Every honest signature was made by its owner -/

/-- `P` holds of every signature anywhere inside a message, readable or not. -/
def Signatures (bad : Key → Prop) (P : Key → Msg → Prop) : Msg → Prop
  | .secretKey k => bad k
  | .pair a b => Signatures bad P a ∧ Signatures bad P b
  | .digest a => Signatures bad P a
  | .sign k m => P k m ∧ Signatures bad P m
  | .kdf a b => Signatures bad P a ∧ Signatures bad P b
  | .sealed k a p => Signatures bad P k ∧ Signatures bad P a ∧ Signatures bad P p
  | _ => True

theorem Signatures.mono (h : ∀ k m, P k m → Q k m) : ∀ {x}, Signatures bad P x → Signatures bad Q x := by
  intro x
  induction x with
  | pair a b iha ihb => exact fun ⟨p, q⟩ => ⟨iha p, ihb q⟩
  | digest a ih => exact ih
  | sign k m ih => exact fun ⟨p, q⟩ => ⟨h _ _ p, ih q⟩
  | kdf a b iha ihb => exact fun ⟨p, q⟩ => ⟨iha p, ihb q⟩
  | sealed k a p ihk iha ihp => exact fun ⟨x, y, z⟩ => ⟨ihk x, iha y, ihp z⟩
  | _ => exact id

theorem Derive.signatures (hbad : ∀ k m, bad k → P k m) (hH : ∀ x, H x → Signatures bad P x)
    (d : Derive bad H x) : Signatures bad P x := by
  induction d with
  | seen h => exact hH _ h
  | secretKey h => exact h
  | pair _ _ a b => exact ⟨a, b⟩
  | left _ h => exact h.1
  | right _ h => exact h.2
  | digest _ h => exact h
  | sign _ _ a b => exact ⟨hbad _ _ a, b⟩
  | signed _ h => exact h.2
  | kdf _ _ a b => exact ⟨a, b⟩
  | makeSealed _ _ _ a b c => exact ⟨a, b, c⟩
  | openSealed _ _ _ h => exact h.2.2
  | aad _ h => exact h.2.1
  | _ => trivial

/-- Who made a signature: the attacker, a machine showing a code, or a phone whose holder approved. -/
def Made (bad : Key → Prop) (t : Run) (k : Key) (x : Msg) : Prop :=
  bad k ∨ (∃ o m q, .offer o m q ∈ t ∧ k = m ∧ x = machineStatement (codeOf o m q) (.offer o) (commitmentOf o q)) ∨
  (∃ a c kem commitment, .approve a k c kem commitment ∈ t ∧
    x = phoneStatement c k commitment (machineMessage c kem commitment) (cipher kem (.sealing a)))

theorem Made.cons (h : Made bad t k x) : Made bad (e :: t) k x := by
  rcases h with h | ⟨o, m, q, h, r⟩ | ⟨a, c, kem, com, h, r⟩
  · exact .inl h
  · exact .inr (.inl ⟨o, m, q, List.mem_cons_of_mem _ h, r⟩)
  · exact .inr (.inr ⟨a, c, kem, com, List.mem_cons_of_mem _ h, r⟩)

theorem sent_cons {e : Event} : Sent (e :: t) x ↔ e.sent x ∨ Sent t x := by
  simp [Sent]

theorem signatures_request (q : Kind) : Signatures bad P q.msg := by cases q <;> trivial

theorem signatures_about (q : Kind) (h : Signatures bad P x) : Signatures bad P (about q x) := by
  cases q <;> first | exact h | trivial

theorem reach_signatures (h : Reach bad t) : ∀ x, Sent t x → Signatures bad (Made bad t) x := by
  induction h with
  | start => rintro x ⟨e, he, _⟩; cases he
  | @offer t o m q _ _ ih =>
    intro x hx
    rcases sent_cons.1 hx with hx | hx
    · subst hx
      have hc : Signatures bad (Made bad (.offer o m q :: t)) (commitmentOf o q) := by cases q <;> trivial
      exact ⟨trivial, trivial, hc, .inr (.inl ⟨o, m, q, List.mem_cons_self .., rfl, rfl⟩),
        trivial, signatures_request q.kind, trivial, trivial, trivial, hc⟩
    · exact (ih x hx).mono fun _ _ => Made.cons
  | @codeSeen t o m q _ _ ih =>
    intro x hx
    rcases sent_cons.1 hx with hx | hx
    · subst hx; exact ⟨signatures_request q.kind, trivial, trivial, trivial⟩
    · exact (ih x hx).mono fun _ _ => Made.cons
  | @approve t a k c kem com _ _ _ hcode hmsg ih =>
    intro x hx
    rcases sent_cons.1 hx with hx | hx
    · subst hx
      have up : ∀ {y}, Derive bad (Sent t) y → Signatures bad (Made bad (.approve a k c kem com :: t)) y :=
        fun d => (d.signatures (fun _ _ h => Or.inl h) ih).mono fun _ _ => Made.cons
      have hm := up hmsg
      have hc : Signatures bad (Made bad (.approve a k c kem com :: t)) c.msg := by
        rcases hcode with ⟨o, m, q, _, rfl⟩ | d
        · exact ⟨signatures_request q.kind, trivial, trivial, trivial⟩
        · exact up d
      exact ⟨trivial, ⟨trivial, hc⟩, hm, trivial,
        .inr (.inr ⟨a, c, kem, com, List.mem_cons_self .., rfl⟩),
        trivial, hc.1, trivial, trivial, hc.2.2.1,
        signatures_about _ hm.2.2.1, trivial, hc, hm, trivial⟩
    · exact (ih x hx).mono fun _ _ => Made.cons
  | @accept t o m q k r _ _ _ _ _ ih =>
    intro x hx
    rcases sent_cons.1 hx with hx | hx
    · cases q
      · exact hx.elim
      · cases hx; trivial
      · exact hx.elim
    · exact (ih x hx).mono fun _ _ => Made.cons
  | spoil _ _ _ ih | confirm _ _ _ _ _ _ ih =>
    intro x hx
    rcases sent_cons.1 hx with hx | hx
    · exact hx.elim
    · exact (ih x hx).mono fun _ _ => Made.cons

theorem kind_inj {q q' : Kind} (h : q.msg = q'.msg) : q = q' := by
  cases q <;> cases q' <;> first | rfl | (injection h with h; cases h)

theorem code_inj {c d : Code} (h : c.msg = d.msg) : c = d := by
  cases c; cases d
  simp only [Code.msg, pair.injEq, digest.injEq, publicKey.injEq] at h
  obtain ⟨h1, h2, h3, h4⟩ := h
  cases kind_inj h1; subst h2 h3 h4; rfl

theorem reach_mem_accept (h : Reach bad t) (ha : .accept o m q k r ∈ t) :
    ∃ s, Reach bad s ∧ (∀ e ∈ s, e ∈ t) ∧ .offer o m q ∈ s ∧ ¬ Used s o ∧
      Derive bad (Sent s) (answer (codeOf o m q) k (commitmentOf o q) (messageOf o m q) (.offer o) r) ∧
      (q ≠ .enrol → ∃ o' a, .confirm o' m k a ∈ s) := by
  induction h with
  | start => cases ha
  | @accept t o' m' q' k' r' hr ho hu hd hc ih =>
    rcases List.mem_cons.1 ha with ha | ha
    · cases ha; exact ⟨t, hr, fun _ => List.mem_cons_of_mem _, ho, hu, hd, hc⟩
    · obtain ⟨s, a, b, c⟩ := ih ha; exact ⟨s, a, fun e he => List.mem_cons_of_mem _ (b e he), c⟩
  | offer _ _ ih | codeSeen _ _ ih | approve _ _ _ _ _ ih | spoil _ _ _ ih | confirm _ _ _ _ _ _ ih =>
    rcases List.mem_cons.1 ha with ha | ha
    · cases ha
    · obtain ⟨s, a, b, c⟩ := ih ha; exact ⟨s, a, fun e he => List.mem_cons_of_mem _ (b e he), c⟩

/-- **PH-O1.** If a machine takes an honest phone's answer to a code, then the phone's holder approved
that request, at that machine, for that very code and the machine's own message. In particular a
sign-in is only ever taken from an approval of "sign in", and an approval at one machine is never
taken at another. -/
theorem accepted_was_approved (h : Reach bad t) (ha : .accept o m q k r ∈ t) (hk : ¬ bad k) :
    ∃ a, .approve a k (codeOf o m q) (.offer o) (commitmentOf o q) ∈ t ∧ r = .sealing a := by
  obtain ⟨s, hs, sub, _, _, hd, _⟩ := reach_mem_accept h ha
  have hsig := hd.signatures (fun _ _ h => Or.inl h) (reach_signatures hs)
  rcases hsig.2.2.2.2.1 with hb | ⟨_, _, _, _, _, hx⟩ | ⟨a, c, kem, com, hm, hx⟩
  · exact absurd hb hk
  · simp [phoneStatement, machineStatement] at hx
  · simp only [phoneStatement, transcript, pair.injEq, digest.injEq, cipher.injEq] at hx
    obtain ⟨_, _, _, _, _, _, _, hc, hmsg, hkem, hr⟩ := hx
    cases code_inj hc
    simp only [messageOf, machineMessage, pair.injEq] at hmsg
    obtain ⟨_, _, hcom, _⟩ := hmsg
    subst hkem hcom
    exact ⟨a, sub _ hm, hr⟩

/-! ### One answer for each code, one code for each approval -/

def Event.takes (o : Nat) : Event → Bool
  | .accept o' _ _ _ _ => o' == o
  | _ => false

/-- **PH-O2.** A machine takes at most one answer to a code, however many arrive. -/
theorem code_taken_once (h : Reach bad t) (o : Nat) : (t.filter (Event.takes o)).length ≤ 1 := by
  induction h with
  | start => simp
  | @accept t o' m q k r _ _ hu _ _ ih =>
    by_cases ho : o' = o
    · subst ho
      have : t.filter (Event.takes o') = [] := by
        rw [List.filter_eq_nil_iff]
        intro e he
        cases e <;> simp [Event.takes]
        rintro rfl
        exact hu (.inr ⟨_, _, _, _, he⟩)
      simp [Event.takes, this]
    · simpa [Event.takes, ho] using ih
  | _ => simpa [Event.takes] using ‹_›

theorem approval_unique (h : Reach bad t) (h1 : .approve a k c e m ∈ t) (h2 : .approve a k' c' e' m' ∈ t) :
    k = k' ∧ c = c' ∧ e = e' ∧ m = m' := by
  induction h with
  | start => cases h1
  | approve _ _ fresh _ _ ih =>
    rcases List.mem_cons.1 h1 with h1 | h1 <;> rcases List.mem_cons.1 h2 with h2 | h2
    · cases h1; cases h2; exact ⟨rfl, rfl, rfl, rfl⟩
    · cases h1; exact absurd ‹_› (fresh _ _ _ _)
    · cases h2; exact absurd ‹_› (fresh _ _ _ _)
    · exact ih h1 h2
  | offer _ _ ih | codeSeen _ _ ih | accept _ _ _ _ _ ih | spoil _ _ _ ih | confirm _ _ _ _ _ _ ih =>
    rcases List.mem_cons.1 h1 with h1 | h1
    · cases h1
    · rcases List.mem_cons.1 h2 with h2 | h2
      · cases h2
      · exact ih h1 h2

/-- A request is settled by its kind and the part of the message that only this kind has. -/
theorem request_inj {q q' : Request} (hk : q.kind = q'.kind) (hc : commitmentOf o q = commitmentOf o q') : q = q' := by
  cases q <;> cases q' <;> simp_all [Request.kind, commitmentOf]

/-- **PH-O2, PH-O3.** One approval is never used for two codes: repeating it elsewhere gains nothing. -/
theorem approval_taken_once (h : Reach bad t) (h1 : .accept o m q k r ∈ t) (h2 : .accept o' m' q' k' r ∈ t)
    (hk : ¬ bad k) (hk' : ¬ bad k') : o = o' ∧ m = m' ∧ q = q' ∧ k = k' := by
  obtain ⟨a, ha, rfl⟩ := accepted_was_approved h h1 hk
  obtain ⟨b, hb, hr⟩ := accepted_was_approved h h2 hk'
  cases hr
  obtain ⟨e1, e2, _, e4⟩ := approval_unique h ha hb
  simp only [codeOf, Code.mk.injEq, name.injEq, Name.challenge.injEq] at e2
  obtain ⟨hq, hm, ho, _⟩ := e2
  subst ho
  exact ⟨rfl, hm, request_inj hq e4, e1⟩

/-! ### What the attacker cannot learn -/

/-- `n` is nowhere in the message that an attacker could reach, and any answer sealed with a key made
from it was sealed by a phone whose holder approved. -/
def Hidden (t : Run) (n : Name) : Msg → Prop
  | .name m => m ≠ n
  | .pair a b => Hidden t n a ∧ Hidden t n b
  | .sign _ m => Hidden t n m
  | .kdf a b => Hidden t n a ∧ Hidden t n b
  | .sealed k a p => Hidden t n a ∧ Hidden t n p ∧ (Hidden t n k ∨
      ∃ i k' c kem commitment, .approve i k' c kem commitment ∈ t ∧
        Msg.sealed k a p = answerSealed c k' commitment (machineMessage c kem commitment) kem (.sealing i))
  | _ => True

theorem Hidden.cons : ∀ {x}, Hidden t n x → Hidden (e :: t) n x := by
  intro x
  induction x with
  | pair a b iha ihb | kdf a b iha ihb => exact fun ⟨p, q⟩ => ⟨iha p, ihb q⟩
  | sign k m ih => exact ih
  | sealed k a p ihk iha ihp =>
    rintro ⟨x, y, z | ⟨i, k', c, kem, com, hm, hx⟩⟩
    · exact ⟨iha x, ihp y, .inl (ihk z)⟩
    · exact ⟨iha x, ihp y, .inr ⟨i, k', c, kem, com, List.mem_cons_of_mem _ hm, hx⟩⟩
  | _ => exact id

theorem Derive.hidden (hn : ∀ i, n ≠ .attacker i) (hH : ∀ x, H x → Hidden t n x)
    (d : Derive bad H x) : Hidden t n x := by
  induction d with
  | seen h => exact hH _ h
  | name => exact fun h => hn _ h.symm
  | pair _ _ a b | kdf _ _ a b => exact ⟨a, b⟩
  | left _ h => exact h.1
  | right _ h => exact h.2
  | sign _ _ _ b => exact b
  | signed _ h => exact h
  | makeSealed _ _ _ a b c => exact ⟨b, c, .inl a⟩
  | openSealed _ _ _ h => exact h.2.1
  | aad _ h => exact h.1
  | _ => trivial

/-- The random values a run has not given away: the secret of a code nobody else read, and the number
a machine has committed to while adding a phone and not yet revealed. -/
def Kept (t : Run) (n : Name) : Prop :=
  (∃ o, n = .secret o ∧ ∀ m q, .codeSeen o m q ∉ t) ∨
  (∃ o, n = .reveal o ∧ ∀ m k r, .accept o m .enrol k r ∉ t)

theorem Kept.tail (h : Kept (e :: t) n) : Kept t n := by
  rcases h with ⟨o, h, g⟩ | ⟨o, h, g⟩
  · exact .inl ⟨o, h, fun m q x => g m q (List.mem_cons_of_mem _ x)⟩
  · exact .inr ⟨o, h, fun m k r x => g m k r (List.mem_cons_of_mem _ x)⟩

theorem Kept.not_attacker (h : Kept t n) : ∀ i, n ≠ .attacker i := by
  rcases h with ⟨o, rfl, _⟩ | ⟨o, rfl, _⟩ <;> intro i h <;> cases h

theorem Kept.not_challenge (h : Kept t n) : ∀ i, .challenge i ≠ n := by
  rcases h with ⟨o, rfl, _⟩ | ⟨o, rfl, _⟩ <;> intro i h <;> cases h

theorem hidden_request (q : Kind) : Hidden t n q.msg := by cases q <;> trivial

theorem hidden_about (q : Kind) : Hidden t n (about q x) := by cases q <;> trivial

theorem reach_hidden (h : Reach bad t) : Kept t n → ∀ x, Sent t x → Hidden t n x := by
  induction h with
  | start => rintro _ x ⟨e, he, _⟩; cases he
  | @offer t o m q _ _ ih =>
    intro hk x hx
    rcases sent_cons.1 hx with hx | hx
    · subst hx
      have hc : Hidden (.offer o m q :: t) n (commitmentOf o q) := by cases q <;> trivial
      exact ⟨trivial, trivial, hc, trivial, hidden_request q.kind, trivial, hk.not_challenge o, trivial, hc⟩
    · exact (ih hk.tail x hx).cons
  | @codeSeen t o m q _ _ ih =>
    intro hk x hx
    rcases sent_cons.1 hx with hx | hx
    · subst hx
      refine ⟨hidden_request q.kind, trivial, hk.not_challenge o, ?_⟩
      rcases hk with ⟨o', rfl, g⟩ | ⟨o', rfl, _⟩
      · intro h; cases h; exact g m q (List.mem_cons_self ..)
      · intro h; cases h
    · exact (ih hk.tail x hx).cons
  | @approve t a k c kem com _ _ _ hcode hmsg ih =>
    intro hk x hx
    rcases sent_cons.1 hx with hx | hx
    · subst hx
      have up : ∀ {y}, Derive bad (Sent t) y → Hidden (.approve a k c kem com :: t) n y :=
        fun d => (d.hidden hk.not_attacker (ih hk.tail)).cons
      have hc : Hidden (.approve a k c kem com :: t) n c.challenge := by
        rcases hcode with ⟨o, m, q, _, rfl⟩ | d
        · exact hk.not_challenge o
        · exact (up d).2.2.1
      exact ⟨trivial, up hmsg, ⟨trivial, trivial, hidden_request _, trivial, trivial, hc, hidden_about _, trivial⟩,
        .inr ⟨a, k, c, kem, com, List.mem_cons_self .., rfl⟩⟩
    · exact (ih hk.tail x hx).cons
  | @accept t o m q k r _ _ _ _ _ ih =>
    intro hk x hx
    rcases sent_cons.1 hx with hx | hx
    · cases q
      · exact hx.elim
      · cases hx
        rcases hk with ⟨o', rfl, _⟩ | ⟨o', rfl, g⟩
        · intro h; cases h
        · intro h; cases h; exact g _ _ _ (List.mem_cons_self ..)
      · exact hx.elim
    · exact (ih hk.tail x hx).cons
  | spoil _ _ _ ih | confirm _ _ _ _ _ _ ih =>
    intro hk x hx
    rcases sent_cons.1 hx with hx | hx
    · exact hx.elim
    · exact (ih hk.tail x hx).cons

/-- **PH-O3.** If nobody but the person read a code, the machine takes no answer to it, for signing in or
for adding a phone, except from an honest phone whose holder approved exactly that. -/
theorem unread_code_is_safe (h : Reach bad t) (ha : .accept o m q k r ∈ t)
    (unread : ∀ m' q', .codeSeen o m' q' ∉ t) :
    ∃ a, .approve a k (codeOf o m q) (.offer o) (commitmentOf o q) ∈ t := by
  obtain ⟨s, hs, sub, _, _, hd, _⟩ := reach_mem_accept h ha
  have hk : Kept s (.secret o) := .inl ⟨o, rfl, fun m' q' x => unread m' q' (sub _ x)⟩
  rcases (hd.hidden hk.not_attacker (reach_hidden hs hk)).2.2.2 with hx | ⟨a, k', c, kem, com, hm, hx⟩
  · exact absurd rfl hx.2.2.2.2
  · simp only [answerSealed, sealed.injEq, kdf.injEq, shared.injEq, pair.injEq, publicKey.injEq] at hx
    obtain ⟨⟨⟨hkem, _⟩, hc⟩, hmsg, hkey, _⟩ := hx
    cases code_inj hc
    simp only [messageOf, machineMessage, pair.injEq] at hmsg
    obtain ⟨_, _, hcom, _⟩ := hmsg
    subst hkem hcom hkey
    exact ⟨a, sub _ hm⟩

/-- **PH-O5, first part.** Until the machine has taken an answer, the attacker cannot work out the number
behind the digits. So it cannot search for an answer that gives the digits it wants. -/
theorem reveal_unknown (h : Reach bad t) (waiting : ∀ m k r, .accept o m .enrol k r ∉ t) :
    ¬ Derive bad (Sent t) (name (.reveal o)) := fun d =>
  have hk : Kept t (.reveal o) := .inr ⟨o, rfl, waiting⟩
  d.hidden hk.not_attacker (reach_hidden h hk) rfl

/-! ### Adding a phone -/

theorem reach_mem_confirm (h : Reach bad t) (hc : .confirm o m k a ∈ t) :
    ∃ c kem com, .approve a k c kem com ∈ t ∧ c = codeOf o m .enrol := by
  induction h with
  | start => cases hc
  | @confirm t o' m' k' r' a' k2 c kem com n _ _ hap _ _ hd ih =>
    rcases List.mem_cons.1 hc with hc | hc
    · cases hc
      simp only [digits, phoneStatement, transcript, pair.injEq, digest.injEq, publicKey.injEq] at hd
      obtain ⟨_, ⟨_, _, _, hkey, _, _, _, hcode, _⟩, _⟩ := hd
      subst hkey
      exact ⟨c, kem, com, List.mem_cons_of_mem _ hap, (code_inj hcode).symm⟩
    · obtain ⟨c, kem, com, h1, h2⟩ := ih hc
      exact ⟨c, kem, com, List.mem_cons_of_mem _ h1, h2⟩
  | offer _ _ ih | codeSeen _ _ ih | approve _ _ _ _ _ ih | accept _ _ _ _ _ ih | spoil _ _ _ ih =>
    rcases List.mem_cons.1 hc with hc | hc
    · cases hc
    · obtain ⟨c, kem, com, h1, h2⟩ := ih hc
      exact ⟨c, kem, com, List.mem_cons_of_mem _ h1, h2⟩

theorem approver_honest (h : Reach bad t) (ha : .approve a k c e m ∈ t) : ¬ bad k := by
  induction h with
  | start => cases ha
  | approve _ hk _ _ _ ih =>
    rcases List.mem_cons.1 ha with ha | ha
    · cases ha; exact hk
    · exact ih ha
  | offer _ _ ih | codeSeen _ _ ih | accept _ _ _ _ _ ih | spoil _ _ _ ih | confirm _ _ _ _ _ _ ih =>
    rcases List.mem_cons.1 ha with ha | ha
    · cases ha
    · exact ih ha

/-- **PH-O5.** When the person says the digits are the same, the phone the machine adds is the one in
their hand, and they approved adding it to that machine. This holds even if others read the code. -/
theorem added_phone_is_own (h : Reach bad t) (hc : .confirm o m k a ∈ t) :
    ¬ bad k ∧ ∃ kem com, .approve a k (codeOf o m .enrol) kem com ∈ t := by
  obtain ⟨c, kem, com, ha, rfl⟩ := reach_mem_confirm h hc
  exact ⟨approver_honest h ha, kem, com, ha⟩

/-- **The whole of it.** Unless it is adding a phone, a machine takes an answer only when the holder of a
phone that was added to it, with the digits compared, has approved that request at that machine, for the very
code it showed. Nothing is assumed about who read the codes or which other phones and machines the
attacker owns. -/
theorem taken_was_approved (h : Reach bad t) (ha : .accept o m q k r ∈ t) (hq : q ≠ .enrol) :
    ∃ a, .approve a k (codeOf o m q) (.offer o) (commitmentOf o q) ∈ t := by
  obtain ⟨s, hs, _, _, _, _, hc⟩ := reach_mem_accept h ha
  obtain ⟨o', a, hc⟩ := hc hq
  obtain ⟨b, hb, _⟩ := accepted_was_approved h ha (added_phone_is_own hs hc).1
  exact ⟨b, hb⟩

/-- Signing in. -/
theorem signed_in_was_approved (h : Reach bad t) (ha : .accept o m .signIn k r ∈ t) :
    ∃ a, .approve a k (codeOf o m .signIn) (.offer o) (commitmentOf o .signIn) ∈ t :=
  taken_was_approved h ha (by intro h; cases h)

/-- **PH-O6.** A machine opens a site only when the holder of an added phone approved opening a site at that
machine, for that code, and was shown that very site. -/
theorem opened_was_approved (h : Reach bad t) (ha : .accept o m (.openSite site) k r ∈ t) :
    ∃ a, .approve a k { request := .openSite, machine := m, challenge := name (.challenge o), secret := name (.secret o) }
      (.offer o) (tag site) ∈ t :=
  taken_was_approved h ha (by intro h; cases h)

/-! ### The model is not empty: a phone can be added, then sign in or open a site -/

theorem request_happens (m k : Key) (hk : ¬ bad k) (q : Request) :
    ∃ t r, Reach bad t ∧ .accept 1 m q k r ∈ t := by
  have step : ∀ {t : Run} (o : Nat) (q : Request), Reach bad t → (∀ m' q', .offer o m' q' ∉ t) →
      (∀ k' c' e' m', .approve o k' c' e' m' ∉ t) → ¬ Used t o →
      (q ≠ .enrol → ∃ o' a, .confirm o' m k a ∈ t) →
      Reach bad (.accept o m q k (.sealing o) ::
        .approve o k (codeOf o m q) (.offer o) (commitmentOf o q) :: .offer o m q :: t) := by
    intro t o q h f1 f2 f3 hc
    refine .accept (.approve (.offer h f1) hk ?_ (.inl ⟨o, m, q, List.mem_cons_self .., rfl⟩)
      (.seen ⟨_, List.mem_cons_self .., rfl⟩)) (by simp) ?_ (.seen ⟨_, List.mem_cons_self .., rfl⟩) ?_
    · intro k' c' e' m' x
      rcases List.mem_cons.1 x with x | x
      · cases x
      · exact f2 _ _ _ _ x
    · rintro (x | ⟨a, b, c, d, x⟩)
      · exact f3 (.inl (by simpa using x))
      · exact f3 (.inr ⟨a, b, c, d, by simpa using x⟩)
    · intro hq
      obtain ⟨o', a, x⟩ := hc hq
      exact ⟨o', a, by simp [x]⟩
  have h1 := step 0 .enrol .start (by simp) (by simp) (by simp [Used]) (fun h => absurd rfl h)
  have h2 := Reach.confirm (n := .reveal 0) h1 (List.mem_cons_self ..)
    (List.mem_cons_of_mem _ (List.mem_cons_self ..)) rfl rfl rfl
  have h3 := step 1 q h2 (by simp) (by simp) (by simp [Used]) (fun _ => ⟨0, 0, List.mem_cons_self ..⟩)
  exact ⟨_, _, h3, List.mem_cons_self ..⟩

theorem sign_in_happens (m k : Key) (hk : ¬ bad k) : ∃ t r, Reach bad t ∧ .accept 1 m .signIn k r ∈ t :=
  request_happens m k hk _

theorem opening_happens (m k : Key) (hk : ¬ bad k) (site : Nat) :
    ∃ t r, Reach bad t ∧ .accept 1 m (.openSite site) k r ∈ t :=
  request_happens m k hk _

end CapstanVerification.PhoneSignin
