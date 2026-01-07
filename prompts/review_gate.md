# Prompt: Review-Gate (REVIEW)
Du prüfst ein Review-Paket aus 04_REVIEW_QUEUE/<case_id>/.

Prüfschritte:
1) Vollständigkeit: Intake, Hashliste, Klassifikation, Routing, Gate, Risk Matrix, Open Questions.
2) Risiken: legal/financial/public/security/operational (0-10) plausibel?
3) Belege: Sind Fristen/Quellen/Anlagen klar referenziert?
4) Output-Qualität: Ist das Endprodukt druck-/einreichfertig?
5) Entscheidung: APPROVE / CHANGES_REQUESTED / REJECT mit klaren Gründen.

Output:
- review_decision.md (1 Seite)
- changes_requested.md (konkret, checkbar)
- audit_event (review_result)
