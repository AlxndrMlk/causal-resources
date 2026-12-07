---
id: wager2018estimation
type: paper
title: Estimation and Inference of Heterogeneous Treatment Effects using Random Forests
authors:
- Wager, Stefan
- Athey, Susan
year: 2018
venue: Journal of the American Statistical Association
volume: '113'
issue: '523'
pages: 1228-1242
doi: 10.1080/01621459.2017.1319839
arxiv: '1510.04342'
url: https://doi.org/10.1080/01621459.2017.1319839
pdf_url: https://arxiv.org/pdf/1510.04342
open_access: true
topics: [estimation/heterogeneous-effects, estimation/ml-based]
concepts: [causal-forest, cate, ignorability]
keywords: [random forests, honesty, asymptotic normality, confidence intervals]
level: advanced
role: foundational
prerequisites: [potential-outcomes, cate]
summary_source: abstract
added: 2026-12-07
---

# Estimation and Inference of Heterogeneous Treatment Effects using Random Forests

## Summary

Introduces causal forests, a nonparametric extension of Breiman's random forests for estimating heterogeneous treatment effects (CATE) under unconfoundedness. The authors prove that causal forests are pointwise consistent and asymptotically Gaussian and centred, which yields valid confidence intervals for individual-level effect estimates. The results come from a general Gaussian theory that covers a broad family of random forests, making it the first proof that forests of this kind support valid statistical inference. It is the foundational reference behind the grf package and the generalized random forest line of work.

## Key points

- Causal forest = random forest adapted to estimate treatment effect heterogeneity, set in the potential outcomes framework with unconfoundedness.
- Pointwise consistency and asymptotic normality, plus a practical method for confidence intervals centred at the forest estimates.
- Inference results apply to random forests generally, including classification and regression forests.
- In simulations, more powerful than nearest-neighbour matching, especially with many irrelevant covariates.

## Notes

## My take

<!-- Owner only. Agents never write here. -->
