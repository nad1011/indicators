# Inside expansion implementation plan

Goal: evaluate four predeclared fixed2.25R inside-expansion source profiles.
Spec: ../specs/2026-10-12-inside-expansion-design.md
Architecture: isolated source scanner and runner; reviewed fixed account unchanged.

1. RED mirrored breakout fixtures and first ambiguity/weak-break consumption,
   three-bar boundary, whole-cluster stop, gap warmup, prefix invariance, filters.
2. Implement inside_expansion.py scan and immutable rule. GREEN fixtures and Ruff.
3. Independent code review before simulation; repair findings with regressions.
4. Fresh read-only integrity/native checks, freeze implementation and declarations;
   run actual S04 plus I01–I04 monthly accounts with sources and dispositions.
5. Audit actual fixedTP, structuralSL, BE, region locks, costs and quality exposure.
6. Publish evidence and update overview without modifying original Pine.
