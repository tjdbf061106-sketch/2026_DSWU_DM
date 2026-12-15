# External literature references

Sources outside the mined databases, required by the report specification
(author, year, URL for each). Retrieved from PubMed on 2026-12-15.

Machine-readable copy: `data/literature_refs.csv`.

---

## 1. Method precedent — AOP networks and mixtures

**R1.** Knapen, D., Angrish, M. M., Fortin, M. C., *et al.* (2018).
Adverse outcome pathway networks I: Development and applications.
*Environmental Toxicology and Chemistry*, 37(6), 1723-1733.
https://doi.org/10.1002/etc.4125

> Establishes that an AOP **network** — not a single linear AOP — is the
> appropriate unit when several chemicals converge on one adverse outcome, and
> names mixture toxicity assessment as a motivating use case. Supports this
> project's decision to build a network rather than instantiate one AOP.

**R2.** Wang, Y., Qiao, M., Yang, H., *et al.* (2024).
Investigating the relationship of co-exposure to multiple metals with chronic
kidney disease: An integrated perspective from epidemiology and adverse outcome
pathways. *Journal of Hazardous Materials*, 480, 135844.
https://doi.org/10.1016/j.jhazmat.2024.135844

> Closest methodological precedent for this project. Builds a
> chemical-gene-phenotype-disease network from CTD and related resources, links
> it to key events from AOP-Wiki and PubMed, and uses the result to reason about
> **co-exposure to multiple substances**. Confirms that the identifier-linkage
> approach used here is an established design, and that CTD is an accepted
> source for the chemical-gene and chemical-disease layers.

## 2. The target adverse outcome — respiratory depression

**R3.** Baldo, B. A., & Rose, M. A. (2022).
Mechanisms of opioid-induced respiratory depression.
*Archives of Toxicology*, 96(8), 2247-2260.
https://doi.org/10.1007/s00204-022-03300-7

> Review of the mu-opioid arm of the target AO. Locates the effect in the
> preBotzinger complex and the Kolliker-Fuse/parabrachial nuclei, and states
> explicitly that concurrent administration of other drugs adds to the risk.
> Supports treating mu-opioid receptor agonism as a molecular initiating event
> for respiratory depression — a link that AOP-Wiki does not contain.

**R4.** Dahan, A., van der Schrier, R., Smith, T., Aarts, L., van Velzen, M., &
Niesters, M. (2018). Averting opioid-induced respiratory depression without
affecting analgesia. *Anesthesiology*, 128(5), 1027-1037.
https://doi.org/10.1097/ALN.0000000000002184

> States that respiratory depression is "a potentially lethal complication that
> may occur when opioids are overdosed **or consumed in combination with other
> depressants such as sleep medication or alcohol**." Direct support for the
> central hypothesis of this project.

## 3. The benzodiazepine-opioid combination

**R5.** Domzaridou, E., Carr, M. J., Millar, T., Webb, R. T., & Ashcroft, D. M.
(2023). Non-fatal overdose risk associated with prescribing opioid agonists concurrently with other medication:
Cohort study conducted using linked primary care, secondary care and mortality records. *Addiction*, 118(12), 2374-2383.
https://doi.org/10.1111/add.16306

> Cohort of 20,898 patients over 83,856 person-years. Co-prescription of opioid
> agonist treatment with benzodiazepines raised hospitalised overdose risk
> (weighted rate ratio 1.45, 95% CI 1.26-1.67); Z-drugs 1.60 (1.31-1.96).
> Quantitative, population-level confirmation of the pair that this project's
> shared-target metric ranks **last** (zero shared proteins).

**R6.** Nielsen, M. K. K., Johansen, S. S., & Linnet, K. (2015).
Evaluation of poly-drug use in methadone-related fatalities using segmental hair
analysis. *Forensic Science International*, 248, 134-139.
https://doi.org/10.1016/j.forsciint.2015.01.004

> 99 methadone-related deaths. Blood methadone was mostly within the range seen
> in living users, while co-ingested CNS depressants — benzodiazepines most
> often — were highly prevalent. Concludes that drug-drug interaction, not
> methadone concentration or lost tolerance, was the more important risk factor.

**R7.** Krotulski, A. J., Chapman, B. P., Marks, S. J., *et al.* (2022).
Sentanyl: a comparison of blood fentanyl concentrations and naloxone dosing
after non-fatal overdose. *Clinical Toxicology*, 60(2), 197-204.
https://doi.org/10.1080/15563650.2021.1948558

> Among overdose survivors, those with a concomitant sedative-hypnotic exposure
> had **lower** blood fentanyl concentrations. Less opioid was needed to produce
> the same outcome when a sedative was present — the clinical signature of the
> FENTANYL + MIDAZOLAM pair identified in this analysis.

## 4. Individual variation (pharmacogenomic layer)

**R8.** Crews, K. R., Monte, A. A., Huddart, R., *et al.* (2021).
Clinical Pharmacogenetics Implementation Consortium guideline for CYP2D6,
OPRM1, and COMT genotypes and select opioid therapy.
*Clinical Pharmacology & Therapeutics*, 110(4), 888-896.
https://doi.org/10.1002/cpt.2149

**R9.** Crews, K. R., Gaedigk, A., Dunnenberger, H. M., *et al.* (2014).
Clinical Pharmacogenetics Implementation Consortium guidelines for cytochrome
P450 2D6 genotype and codeine therapy: 2014 update.
*Clinical Pharmacology & Therapeutics*, 95(4), 376-382.
https://doi.org/10.1038/clpt.2013.254

> R8/R9 are the primary sources behind the ClinPGx Level 1A annotation for
> CODEINE x CYP2D6 used in this analysis. Codeine is bioactivated to morphine by
> CYP2D6, so ultrarapid metabolisers reach higher morphine exposure at a normal
> dose. This routes individual genetic variation into the **same** adverse
> outcome (respiratory depression) reached by the pharmacodynamic layer.

## 5. Shared-receptor pharmacology

**R10.** Althaus, A. L., Ackley, M. A., Belfort, G. M., *et al.* (2020).
Preclinical characterization of zuranolone (SAGE-217), a selective neuroactive
steroid GABA-A receptor positive allosteric modulator.
*Neuropharmacology*, 181, 108333.
https://doi.org/10.1016/j.neuropharm.2020.108333

> Shows that two positive allosteric modulators binding **distinct sites on the
> same GABA-A receptor** potentiate GABA current synergistically (zuranolone
> with diazepam at alpha1-beta2-gamma2). Mechanistic basis for why a shared
> receptor complex is a meaningful interaction signal — while also showing that
> the effect depends on binding site, which shared-node counting cannot see.

## 6. Database citations

**R11.** Zdrazil, B., Felix, E., Hunter, F., *et al.* (2024).
The ChEMBL database in 2023: a drug discovery platform spanning multiple
bioactivity data types and time periods.
*Nucleic Acids Research*, 52(D1), D1180-D1192.
https://doi.org/10.1093/nar/gkad1004

**R12.** Davis, A. P., Wiegers, T. C., Sciaky, D., *et al.* (2025).
Comparative Toxicogenomics Database's 20th anniversary: update 2025.
*Nucleic Acids Research*, 53(D1), D1328-D1334.
https://doi.org/10.1093/nar/gkae883

---

## How these were found

All twelve were retrieved from **PubMed** through its public search interface on
2026-12-15. Search terms are recorded in `experiment/attempt_log.md`. Each entry
above carries the DOI resolved by PubMed; no citation was written from memory.

Two further records returned by the PMID search (28520350, 28520365) were book
chapters rather than journal articles and could not be resolved to a DOI, so
they were replaced by R8 and R9, which carry the same CPIC guidance.

---

12편 모두 PubMed eutils 로 서지정보를 대조했다 (2026-12-15). 제목·저널·DOI·PMID 가 `data/literature_refs.csv` 와 일치하는지는 `skill/evidence-report/scripts/check_provenance.py` 가 매 실행 시 확인한다.
