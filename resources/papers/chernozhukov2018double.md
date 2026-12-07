---
id: chernozhukov2018double
type: paper
title: Double/debiased machine learning for treatment and structural parameters
authors:
- Chernozhukov, Victor
- Chetverikov, Denis
- Demirer, Mert
- Duflo, Esther
- Hansen, Christian
- Newey, Whitney
- Robins, James
year: 2018
venue: The Econometrics Journal
volume: '21'
issue: '1'
pages: C1-C68
doi: 10.1111/ectj.12097
arxiv: '1608.00060'
url: https://doi.org/10.1111/ectj.12097
pdf_url: https://arxiv.org/pdf/1608.00060
open_access: true
topics: [estimation/ml-based, estimation/doubly-robust]
concepts: [double-machine-learning, neyman-orthogonality, cross-fitting, ate, instrumental-variables]
keywords: [partially linear model, regularization bias, nuisance parameters, root-n inference]
level: advanced
role: foundational
prerequisites: [potential-outcomes, ignorability, influence-function]
summary_source: abstract
added: 2026-12-07
---

# Double/debiased machine learning for treatment and structural parameters

## Summary

The paper that introduced double/debiased machine learning (DML). It shows that plugging ML estimates of high-dimensional nuisance functions into estimating equations biases the causal parameter through regularization and overfitting. Two ingredients remove that bias: Neyman-orthogonal scores, which are insensitive to small nuisance errors, and cross-fitting, a form of sample splitting. Together they give root-N consistent, approximately normal estimators with valid confidence intervals while letting almost any ML learner (lasso, forests, boosting, neural nets) estimate the nuisances. It is the canonical reference for DML theory and the partially linear model.

## Key points

- Naive plug-in of ML nuisance estimates fails to be N^(-1/2)-consistent because of regularization bias and overfitting.
- Fix = Neyman-orthogonal moments/scores + cross-fitting; theory needs only weak conditions on nuisance convergence rates.
- Worked applications: partially linear regression, partially linear IV, ATE and ATT under unconfoundedness, LATE.
- Includes three empirical examples.
- The arXiv preprint (1608.00060, 2016) carries the earlier title "Double/Debiased Machine Learning for Treatment and Causal Parameters".

## Notes

## My take

<!-- Owner only. Agents never write here. -->
