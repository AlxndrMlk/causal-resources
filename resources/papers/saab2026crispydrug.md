---
id: saab2026crispydrug
type: paper
title: 'CrispyDrug: A Causal Framework for Learning Shared Representations of Genetic and Chemical Perturbations'
authors:
- Saab, Frederic
- Melnychuk, Valentyn
- Schweisthal, Jonas
- Feuerriegel, Stefan
- Saur, Dieter
year: 2026
arxiv: '2612.06605'
url: https://arxiv.org/abs/2612.06605
pdf_url: https://arxiv.org/pdf/2612.06605
open_access: true
topics: [causal-ml/representation-learning, applications/health]
concepts: [causal-representation-learning]
keywords: [single-cell, scRNA-seq, perturbation modelling, CRISPR, drug response, representation balancing, Perturb-seq]
level: advanced
role: method
prerequisites: [potential-outcomes]
summary_source: abstract
added: 2026-12-08
---

# CrispyDrug: A Causal Framework for Learning Shared Representations of Genetic and Chemical Perturbations

## Summary

Introduces CrispyDrug, a causal framework that learns joint representations of genetic (CRISPR) and chemical (drug) perturbations from single-cell RNA-seq data. It treats both kinds of perturbation as interventions on a shared cellular outcome. In a first stage it learns perturbation representations by predicting post-treatment gene expression while balancing the representations with respect to perturbation type; in a second stage it trains type-specific decoders back to genetic or chemical perturbations. In large-scale K562 experiments it outperforms existing perturbation models, and its latent space links genetic and chemical perturbations with similar transcriptional effects. A good example of causal representation learning applied to drug discovery and functional genomics.

## Key points

- Claims to be the first framework to model genetic and chemical perturbations jointly with an explicit causal interpretation.
- Two stages: (1) representations learned by predicting post-treatment expression, balanced across perturbation type; (2) perturbation-type-specific decoders.
- Evaluated on large-scale K562 leukemia cell-line data: captures heterogeneous transcriptional responses and beats existing perturbation models.
- Supports cross-perturbation retrieval, e.g. finding drugs whose effects resemble a gene knockout.

## Notes

## My take

<!-- Owner only. Agents never write here. -->
