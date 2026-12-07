---
id: backdoor-criterion
label: Backdoor criterion
aliases:
- back-door criterion
- backdoor adjustment
- adjustment formula
- confounder adjustment
parents:
- do-operator
related:
- confounding
- front-door-criterion
topics:
- identification/adjustment
---

# Backdoor criterion

A set Z satisfies the backdoor criterion relative to (X, Y) if it blocks all backdoor paths into X and contains no descendant of X; then P(y|do(x)) = sum_z P(y|x,z)P(z).

<!-- BEGIN GENERATED: resources (build.py) -->

**Broader:** [do-operator and do-calculus](do-operator.md)  
**Related:** [Confounding](confounding.md), [Front-door criterion](front-door-criterion.md)  

## Resources (0)

*No resources yet.*

<!-- END GENERATED -->
