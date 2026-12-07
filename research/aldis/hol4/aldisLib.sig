signature aldisLib =
sig
  include Abbrev
  val dest_ex : term -> term * term
  val bring : term -> conv
  val EXEQ_TAC : tactic
  val EXEQL_TAC : tactic
  val EXS_TAC : tactic -> tactic
  val EXLE_TAC : thm list -> tactic
end
