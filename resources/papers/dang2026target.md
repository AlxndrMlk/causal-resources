---
id: dang2026target
type: paper
title: 'Target-Weighted Neyman Allocation: Experimental Design for Heterogeneous Treatment Effects under Population Shift'
authors:
- Dang, Hoang
- Pham, Luan
- Nguyen, Minh
year: 2026
arxiv: '2608.06512'
url: https://arxiv.org/abs/2608.06512
pdf_url: https://arxiv.org/pdf/2608.06512
open_access: true
topics: [experiments/rcts, identification/transportability, estimation/heterogeneous-effects]
concepts: [experimental-design, cate, transportability]
keywords: [Neyman allocation, GATE, pilot study, stratified design, population shift, deployment]
level: advanced
role: method
prerequisites: [potential-outcomes, cate]
summary_source: abstract
added: 2026-12-08
---

# Target-Weighted Neyman Allocation: Experimental Design for Heterogeneous Treatment Effects under Population Shift

## Summary

Proposes Target-Weighted Neyman Allocation (TWNA), a design for randomized experiments run in one population but meant to guide decisions in another (deployment) population. Allocating samples by experimental proportions wastes budget on groups that rarely appear at deployment, while allocating by deployment proportions under-samples groups that are hard to measure. TWNA is a two-stage stratified design: a pilot estimates group-by-arm outcome variances, and the final stage sets per-group sample sizes and treatment probabilities to maximize the precision of the target-weighted group average treatment effect (GATE). Useful when planning experiments whose results must transfer to a population with a different composition.

## Key points

- The oracle allocation has a closed form that trades off deployment importance against statistical difficulty (outcome variance); the plug-in rule converges to it as pilot variance estimates stabilize.
- Extension for uncertain deployment composition: remains robust whether the target mix is roughly known or entirely unknown.
- Separates this weight robustness from a pilot-robust variant for skewed, rare-event or contaminated outcomes.
- Simulations and real-covariate benchmarks show the largest gains for groups that are both important at deployment and hard to measure.
- Accepted at the CALE-AI Workshop at AAAI 2027 (per the authors' announcement).

## Notes

## My take

<!-- Owner only. Agents never write here. -->
