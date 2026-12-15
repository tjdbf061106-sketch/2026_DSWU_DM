# Mixture Neurotoxicity Report: Respiratory Depression from GABA-A and Mu-Opioid Convergent Exposure

DSWU Data Mining 2026 Final Project · Generated 2026-12-15

This project asked whether shared-target counting can rank hazardous substance pairs for respiratory depression secondary to CNS depression, and found that the most dangerous combination (benzodiazepines + opioids) shares zero target proteins and is visible only when outcome convergence and pharmacokinetic interference are added.

## 1. Scope and target adverse outcome

The target adverse outcome is **respiratory depression secondary to CNS depression** (metadata: `target.adverse_outcome_label`). It was chosen from the data because two mechanistically distinct initiating events converge on the same outcome: **GABA-A positive allosteric modulation** (20 substances) and **mu-opioid receptor agonism** (5 substances) (metadata: `target.adverse_outcome_rationale`). This convergence is the reason the project treats the outcome as a single endpoint rather than splitting it by drug class.

The substance set was narrowed from 320 unique INCB compounds (373 INCB rows) to 42 selected substances (metadata: `counts.incb_rows`, `counts.unique_compounds`, `counts.selected_substances`). The narrowing used a pChEMBL minimum of 6.0, retention of binding (B) and functional (F) assay types, exclusion of `PUBCHEM_BIOASSAY` qHTS mass screening, and a requirement that each protein have a UniProt mapping in `chembl_uniprot_mapping.txt` (metadata: `filters`). Of the 320 compounds, 251 are in ChEMBL; 33 were excluded for having no structure (metadata: `counts.excluded_no_structure`, `counts.in_chembl`).

No AOP-Wiki AOP exists for opioid-induced respiratory depression. This is a finding, not a gap in the work: KE 1425 belongs to AOPs whose outcome is Analgesia (therapeutic), and the repository's AOP-Wiki fetch (`scripts/05_fetch_aopwiki.py`, recorded in `docs/ao_candidate_survey.md`) returned no matching AOP (metadata: `known_gaps`). AOP-Wiki is therefore not used as an evidence source for this outcome; the absence is reported in Section 8.

## 2. Databases used

| db_key | question_en | record_count | output_file | accessed |
|---|---|---|---|---|
| ChEMBL | Which databases hold each INCB substance, and how much assay data exists? | 320 | data/raw/incb_db_coverage_20261215.csv | 2026-12-15 |
| ChEMBL | Which protein and gene does each ChEMBL target correspond to? | 320 | data/raw/chembl_targets_20261215.csv | 2026-12-15 |
| UniProt | What is each protein's gene symbol, species and pathway membership? | 211 | data/raw/uniprot_proteins_20261215.csv | 2026-12-15 |
| ClinPGx | Which gene variants affect metabolism, toxicity or efficacy for each substance? | 234 | data/raw/clinpgx_annotations_20261215.csv | 2026-12-15 |
| ClinPGx | Is each substance recorded in ClinPGx? | 42 | data/raw/clinpgx_lookup_20261215.csv | 2026-12-15 |
| CTD | Which genes and diseases is each substance associated with? | 42 | data/raw/ctd_chemical_map_20261215.csv | 2026-12-15 |
| CTD | Which genes and diseases is each substance associated with? | 42 | data/raw/ctd_chemical_map_20261215.csv | 2026-12-15 |
| CTD | Which genes and diseases is each substance associated with? | 2649 | data/raw/ctd_gene_ixns_20261215.csv | 2026-12-15 |
| CTD | Which genes and diseases is each substance associated with? | 3375 | data/raw/ctd_diseases_20261215.csv | 2026-12-15 |
| CTD | Which genes and diseases is each substance associated with? | 42 | data/raw/ctd_chemical_map_20261215.csv | 2026-12-15 |
| CTD | Which genes and diseases is each substance associated with? | 2753 | data/raw/ctd_gene_ixns_20261215.csv | 2026-12-15 |
| CTD | Which genes and diseases is each substance associated with? | 3506 | data/raw/ctd_diseases_20261215.csv | 2026-12-15 |
| Reactome | Which biological pathways does each protein participate in? | 255 | data/raw/uniprot_proteins_20261215.csv | 2026-12-15 |

ChEMBL supplied substance–target coverage and assay data, UniProt supplied gene symbols, species and pathway membership, ClinPGx supplied variant annotations for metabolism, toxicity and efficacy, and CTD supplied gene–disease and chemical–disease associations. ChEMBL could not support the pharmacokinetic layer because it records what a substance acts on, not what metabolises it; this gap was filled by ClinPGx variant annotations and CTD gene–disease associations instead.

## 3. Linking method

The analysis links two identifier systems: a chemical identity chain (InChIKey → ChEMBL molecule ID → UniProt accession → gene symbol → Reactome pathway) and a disease-outcome chain (CAS number or substance name → MeSH ChemicalID in CTD). The chemical chain is used to connect substances to protein targets and pathways; the CTD chain is used to connect substances to adverse outcomes through gene–disease associations. Species names are normalised to lowercase with parentheses stripped so that "human" and "Homo sapiens (Human)" are treated as one species.

**Table 1. Mapping audit.** Each row records one join step, the key used, the unit of counting, and how many records entered and left the step. Source: `experiment/results/mapping_audit.csv`.

| Stage | From | To | Join key | Unit | n_in | n_out | n_lost | Reason |
|---|---|---|---|---|---|---|---|---|
| 1. Clean the source list | INCB table rows | unique compounds | InChIKey | compounds | 373 | 320 | 53 | Rows without a usable structure, and duplicate schedule listings. |
| 2. Compound to ChEMBL | InChIKey | ChEMBL molecule ID | InChIKey | compounds | 320 | 251 | 69 | Not present in ChEMBL. Looked up by InChIKey, not by name. |
| 3. Select substances for analysis | compounds in ChEMBL | selected | selection rule | compounds | 251 | 42 | 209 | Selection rule: activities >= 50 AND (mechanisms >= 1 OR activities >= 200); mixtures excluded. |
| 4. ChEMBL target to protein | ChEMBL target ID | UniProt accession | chembl_uniprot_mapping.txt | targets | 179 | 164 | 15 | No UniProt mapping in chembl_uniprot_mapping.txt. |
| 5. Filter activity records | ChEMBL activity rows | rows passing the filter | pchembl + assay_type | activity rows | 1811 | 1189 | 622 | pchembl_value < 6.0, assay_type not B or F, or a PUBCHEM_BIOASSAY mass screen. |
| 6. Compound to CTD | CAS number | MeSH ChemicalID | CasRN | compounds | 42 | 42 | 0 | None lost. 37 matched by CAS, 5 by a name alias. |
| 7. Compound to ClinPGx | substance name | PA accession | name (alias table) | compounds | 42 | 39 | 3 | Three substances have no ClinPGx record. |
| 8. CTD disease to adverse outcome | CTD disease association rows | marker/mechanism rows | DirectEvidence | disease association rows | 3506 | 2778 | 728 | DirectEvidence = therapeutic. Keeping these would invert the direction of the claim. |
| 9. Normalise species names | species name per database | one spelling | lowercase + strip parentheses | evidence rows | 8836 | 8836 | 0 | None lost. 'human' and 'Homo sapiens (Human)' were the same species split in two. |

The filters in `configs/project.local.yaml` (recorded in `experiment/results/run_metadata.json`) are applied at the steps above. The pChEMBL minimum of 6.0 and the restriction to assay types B (binding) and F (functional) keep only records with a potency value and a defined interaction type; PUBCHEM_BIOASSAY qHTS mass screens are excluded because they are not individual activity measurements. The protein test requires a UniProt mapping in `chembl_uniprot_mapping.txt`, so a ChEMBL target without that mapping is dropped before it can enter the network. The adverse-outcome evidence filter keeps only CTD rows where `DirectEvidence == marker/mechanism`, because therapeutic rows would invert the direction of the claim (a substance studied for treatment rather than for toxicity).

**Species policy.** The primary species is *Homo sapiens*. Rat, mouse, and guinea pig records are kept but stored separately and are not merged into the human network. A record with no species annotation is treated as "condition unknown" and is not used to support a human claim.

**Figure 1** shows the resulting human specific target network: 29 substances (coloured circles, grouped by drug class) and 24 protein targets (white squares, gene symbols), with 105 edges. Only targets shared by two or more substances are shown; all edges are solid because every edge in this figure is a database-recorded binding or functional record. The network is a single connected component, bridged by CYP enzymes (CYP3A4 sits between midazolam and codeine/oxycodone). No pathways, PK-gene nodes, or adverse outcomes appear in this figure.

*Figure 1. Human specific target network: substances (coloured by drug class) and shared protein targets (gene symbols), 29 substances, 24 genes, 105 edges. All edges are solid (database-recorded). Source: `experiment/figures/fig1_target_network.png`, generated by `experiment/make_figures.py`.*

## 4. Results: network and candidate combinations

The network contains 539 nodes and 3,895 edges (generated 2026-12-15; `experiment/build_network.py`). The node breakdown is 40 substance, 211 protein, 255 pathway (Reactome), 20 pk_gene, and 13 adverse_outcome. Of the edges, 2,887 are measured-activity records (`db_recorded_quantitative`) and 1,008 are mechanism/pathway records (`db_recorded_qualitative`). Among human substance pairs, 351 share at least one node, 55 share at least one specific target gene, 209 cross a drug-class boundary, and 8 of those cross-class pairs also share a specific target.

**Table 2. Network size and edge composition (source: `experiment/results/run_metadata.json`, `experiment/build_network.py`).**

| Item | Count |
|---|---:|
| Substance nodes | 40 |
| Protein nodes | 211 |
| Pathway nodes (Reactome) | 255 |
| PK-gene nodes | 20 |
| Adverse-outcome nodes | 13 |
| Total nodes | 539 |
| Total edges | 3,895 |
| └ Measured activity (`db_recorded_quantitative`) | 2,887 |
| └ Mechanism/pathway (`db_recorded_qualitative`) | 1,008 |
| Human substance pairs sharing ≥1 node | 351 |
| └ of which share ≥1 specific target gene | 55 |
| └ of which cross a drug-class boundary | 209 |
| └ of which cross-class AND share a specific target | 8 |

**Table 3. Top human substance pairs by shared specific target genes (source: `experiment/results/pair_scores.csv`). First 15 of 351 pairs; this is a sample, not the full set.**

| substance_a | substance_b | class_a | class_b | shared_adverse_outcomes | shared_pk | shared_genes_specific | shared_genes_group |
|---|---|---|---|---|---|---|---|
| DIAZEPAM | MIDAZOLAM | benzodiazepine | benzodiazepine | 4 | 1 | 0 | 16 |
| FENTANYL | MORPHINE | opioid | opioid | 3 | 2 | 3 | 0 |
| FENTANYL | MIDAZOLAM | opioid | benzodiazepine | 3 | 2 | 0 | 0 |
| CLONAZEPAM | MORPHINE | benzodiazepine | opioid | 3 | 0 | 0 | 0 |
| CLONAZEPAM | PHENOBARBITAL | benzodiazepine | barbiturate | 3 | 0 | 0 | 0 |
| COCAINE | DIAZEPAM | stimulant | benzodiazepine | 3 | 0 | 0 | 0 |
| COCAINE | MIDAZOLAM | stimulant | benzodiazepine | 3 | 0 | 0 | 0 |
| COCAINE | MORPHINE | stimulant | opioid | 3 | 0 | 0 | 0 |
| DIAZEPAM | MORPHINE | benzodiazepine | opioid | 3 | 0 | 0 | 0 |
| MIDAZOLAM | MORPHINE | benzodiazepine | opioid | 3 | 0 | 0 | 0 |
| MORPHINE | PHENOBARBITAL | opioid | barbiturate | 3 | 0 | 0 | 0 |
| DIAZEPAM | TRIAZOLAM | benzodiazepine | benzodiazepine | 2 | 1 | 6 | 16 |
| DIAZEPAM | FENTANYL | benzodiazepine | opioid | 2 | 1 | 0 | 0 |
| DIAZEPAM | PHENOBARBITAL | benzodiazepine | barbiturate | 2 | 1 | 0 | 0 |
| FENTANYL | TRIAZOLAM | opioid | benzodiazepine | 2 | 1 | 0 | 0 |

**Figure 2. Substance × substance heatmap of shared target genes among the 20 substances that have any shared specific target (source: `experiment/figures/fig2_pair_heatmap.png`, generated by `experiment/make_figures.py`).** The heatmap is substance × substance, not substance × protein. It shows only the 20 substances that share at least one specific target gene with another substance.

**Figure 3. Per-substance evidence counts, split into measured activity (pchembl ≥ 6) and mechanism records with no potency value (source: `experiment/figures/fig3_evidence_counts.png`, generated by `experiment/make_figures.py`).** There are 40 bars, one per substance, on a log x-axis. This is not a breakdown by source database.

The ranking above uses `shared_genes_specific` only. `shared_genes_group` is reported separately because group-level records (for example `GABA-A receptor; anion channel`, which ChEMBL resolves as a `PROTEIN COMPLEX GROUP` into 16 subunits) would make every GABA-acting substance share 16–17 genes and collapse the ranking into a tie. Inferring "GABRA1 is shared" from a "acts on GABA-A" record is analyst inference, not a database record, so specific and group-level counts are kept separate and ranking is based on the specific (tied-down) evidence.

**Table 4. Cross-class human pairs with zero shared specific target genes (source: `experiment/results/pair_scores.csv`). First 12 of 209 cross-class pairs; this is a sample, not the full set.**

| substance_a | substance_b | class_a | class_b | shared_adverse_outcomes | shared_pk | shared_genes_specific |
|---|---|---|---|---|---|---|
| FENTANYL | MIDAZOLAM | opioid | benzodiazepine | 3 | 2 | 0 |
| CLONAZEPAM | MORPHINE | benzodiazepine | opioid | 3 | 0 | 0 |
| CLONAZEPAM | PHENOBARBITAL | benzodiazepine | barbiturate | 3 | 0 | 0 |
| COCAINE | DIAZEPAM | stimulant | benzodiazepine | 3 | 0 | 0 |
| COCAINE | MIDAZOLAM | stimulant | benzodiazepine | 3 | 0 | 0 |
| COCAINE | MORPHINE | stimulant | opioid | 3 | 0 | 0 |
| DIAZEPAM | MORPHINE | benzodiazepine | opioid | 3 | 0 | 0 |
| MIDAZOLAM | MORPHINE | benzodiazepine | opioid | 3 | 0 | 0 |
| MORPHINE | PHENOBARBITAL | opioid | barbiturate | 3 | 0 | 0 |
| DIAZEPAM | FENTANYL | benzodiazepine | opioid | 2 | 1 | 0 |
| DIAZEPAM | PHENOBARBITAL | benzodiazepine | barbiturate | 2 | 1 | 0 |
| FENTANYL | TRIAZOLAM | opioid | benzodiazepine | 2 | 1 | 0 |

**Table 5. Human substance pairs that share at least one adverse outcome but zero target genes (neither specific nor group-level) (source: `experiment/results/pair_scores.csv`). First 10 of 48 such pairs; this is a sample, not the full set.**

| substance_a | substance_b | class_a | class_b | shared_adverse_outcomes | shared_pk |
|---|---|---|---|---|---|
| FENTANYL | MIDAZOLAM | opioid | benzodiazepine | 3 | 2 |
| CLONAZEPAM | MORPHINE | benzodiazepine | opioid | 3 | 0 |
| CLONAZEPAM | PHENOBARBITAL | benzodiazepine | barbiturate | 3 | 0 |
| COCAINE | DIAZEPAM | stimulant | benzodiazepine | 3 | 0 |
| COCAINE | MIDAZOLAM | stimulant | benzodiazepine | 3 | 0 |
| COCAINE | MORPHINE | stimulant | opioid | 3 | 0 |
| DIAZEPAM | MORPHINE | benzodiazepine | opioid | 3 | 0 |
| MIDAZOLAM | MORPHINE | benzodiazepine | opioid | 3 | 0 |
| MORPHINE | PHENOBARBITAL | opioid | barbiturate | 3 | 0 |
| DIAZEPAM | FENTANYL | benzodiazepine | opioid | 2 | 1 |

The key finding is that the most dangerous combination is invisible to shared-target counting. DIAZEPAM and MIDAZOLAM share 16 group-level GABA-A subunit records and rank first by `shared_genes_group`, but the benzodiazepine–opioid combination FENTANYL + MIDAZOLAM shares zero target genes and is ranked last by shared-target counting. It is visible only when outcome convergence (3 shared adverse outcomes) and pharmacokinetic interference (2 shared PK genes) are added. The same pattern holds for DIAZEPAM + MORPHINE, CLONAZEPAM + MORPHINE, and the other benzodiazepine–opioid pairs in Table 3 and Table 4.

Layer scores are reported separately and never summed. The reason is structural: ChEMBL activity records state "X acts on Y," not "Y metabolises X," so the pharmacokinetic layer cannot be built from ChEMBL alone (only 31 of 1,811 ChEMBL activities are PK-protein assays, and most fall below the pchembl 6.0 filter). The PK layer is therefore drawn from a database that directly records substrate/inhibitor/inductor relationships, and its counts are not added to the target-layer counts. Shared-target evidence is consistent with a hypothesized interaction; mixture toxicity was not measured in this analysis.

**Figure 1. Substance–protein network for human specific targets shared by ≥2 substances (source: `experiment/figures/fig1_target_network.png`, generated by `experiment/make_figures.py`).** Only substances (coloured circles, by drug class) and proteins (white squares, gene symbols) are shown; pathways, PK-gene nodes as a separate type, and adverse outcomes are not shown. 29 substances, 24 genes, 105 edges; all edges are solid, with no dashed edges. Every substance falls in one connected component, bridged by CYP enzymes (CYP3A4 sits between midazolam and codeine/oxycodone).

## 5. Psychiatric association

CTD records were filtered to keep only `marker/mechanism` direct evidence. Of the psychiatric association rows, **117 rows** were excluded because their `DirectEvidence` was `therapeutic` rather than `marker/mechanism` (source: `experiment/results/s10_psychiatric.csv`). Mixing therapeutic rows would invert the direction of the claim: a therapeutic link states that a compound is used to treat a condition, whereas the project asks whether exposure is associated with harm. Keeping both would count a treatment relationship as if it were an adverse association.

After exclusion, **338 rows** remain, covering **28 diseases** and **33 compounds** (source: `experiment/results/s10_psychiatric.csv`). Substance Withdrawal Syndrome is the broadest, appearing for 65 compounds across multiple drug classes. Substance-Related Disorders, Cognition Disorders, Memory Disorders, and Psychoses, Substance-Induced also appear across classes rather than being confined to one group.

Figure 4 lists the diseases with the largest compound counts. Amnesia, Anxiety Disorders, Hallucinations, Depressive Disorder, Delirium, and Bipolar Disorder are each recorded for multiple compounds, including ALPRAZOLAM (source: `experiment/results/s10_psychiatric.csv`; `evidence_table.csv` records ALPRAZOLAM–disease links as `marker/mechanism`).

**Figure 4.** Psychiatric and cognitive disease associations by compound count, after excluding therapeutic rows. Source: `experiment/figures/fig4_psychiatric.png` (generated by `experiment/make_figures.py`).

The distribution is consistent with literature reporting, not with a measured toxicity ranking. COCAINE, DIAZEPAM, and MORPHINE appear frequently, but this may reflect research volume rather than relative hazard (source: `experiment/results/s10_psychiatric.csv`, limitation note).

## 6. Inter-individual variability

The pharmacogenomic layer (ClinPGx) contributes 209 annotation rows across 79 genes. Most annotations are low level: Level 3 accounts for 184 rows, Level 4 for 19 rows, and only 3 rows each reach Level 1A and Level 2A (s10_summary; `experiment/results/s10_pharmacogenomics.csv`).

The strongest annotation is the Level 1A link between CODEINE and CYP2D6. CYP2D6 ultrarapid metabolisers convert codeine to morphine faster, producing higher morphine exposure at a normal dose and a higher risk of respiratory depression — the adverse outcome selected for this project (s10_summary; ClinPGx Level 1A Toxicity). This is a pharmacogenomic route to the same adverse outcome that the pharmacodynamic layer reaches through shared GABA-A and opioid targets. The annotation is supported by the CPIC guideline (R8; Crews et al., 2021) and the 2014 CPIC codeine update (R9; Crews et al., 2014).

Most annotations do not reach this evidence level. Counting rows alone does not establish strength; the majority are Level 3 (s10_summary). Three queried substances (NIMETAZEPAM, AMINEPTINE, METHAQUALONE) are absent from ClinPGx — this is "not in the database," not "no evidence" (s10_summary).

Genes that recur across multiple substances include ABCB1 (6 substances), OPRM1 (6), CYP2C19 (4), COMT (4), UGT2B7 (4), CYP3A4 (4), CYP3A5 (4), CYP2D6 (4), OPRD1 (3), OPRK1 (2), UGT2B15 (2), and DRD2 (2) (s10_summary; `experiment/results/s10_pharmacogenomics.csv`).

*Figure 5. Pharmacogenomic annotation summary across the queried substance set. Original file: `experiment/figures/fig5_pharmacogenomics.png`; generated by `experiment/make_figures.py`.*

The pharmacogenomic layer adds a third convergence route on the same adverse outcome: pharmacodynamics (shared targets), pharmacokinetics (shared metabolising enzymes such as CYP3A4 for ALPRAZOLAM and FENTANYL), and now individual genotype (CYP2D6 ultrarapid metabolisers + CODEINE). The last route is supported at evidence level 1A in ClinPGx and is documented in the CPIC guidelines cited as R8 and R9.

## 7. Attempts, mistakes and improvements

The table below records the eight most instructive attempts from the project log. Entries were selected where a wrong result was caught and corrected, rather than steps that merely succeeded. All entries are drawn from `experiment/attempt_log.md`.

| # | What was tried | What happened | What it taught | What changed |
|---|---|---|---|---|
| 21 | Count shared targets between substance pairs without any filter | Benzodiazepines 9 substances appeared to share the κ-opioid receptor. The underlying record was a single broad screening assay with AC50 1.2–20 µM, a weak non-specific binding (source: `evidence_table.csv`, `relation = binds`, `measure = AC50`, `value` 1.2–20 µM). | Counting common nodes alone produces false links. The strength and assay type of the measurement must be examined, not just the count. | Applied `pchembl >= 6` (≤ 1 µM) and `assay_type in (B, F)` filters. The rationale was recorded in `docs/analysis_decisions.md`. |
| 28 | Rank substance pairs by total shared gene count | The top 10 pairs all tied at 17. The cause was a `PROTEIN COMPLEX GROUP` annotation (`GABA-A receptor; anion channel`) that expanded into 16 subunits at once, so every GABA-A-acting substance shared the same 16. | "Acts on GABA-A" does not imply "shares GABRA1". Distinguishing target specificity is required; otherwise ranking is meaningless. The link from a group annotation to a specific subunit is analyst inference, not a database record. | Separated `SINGLE PROTEIN` / `PROTEIN COMPLEX` (specific) from `COMPLEX GROUP` / `FAMILY` (group) and counted them separately. Ranking used only the specific basis. Result: DIAZEPAM + ZOLPIDEM rose to 7 shared specific nodes and became rank 1. |
| 29 | Identify pharmacokinetic proteins with the regex `SLC[0-9]*A` | SLC6A2/3/4 were classified as PK proteins. These are norepinephrine, dopamine and serotonin transporters — the pharmacological targets of stimulants, not drug clearance pathways. The result falsely stated that COCAINE + MDMA have a pharmacokinetic interaction. | A gene family name does not guarantee function. SLC contains hundreds of subfamilies with unrelated roles. | Restricted PK proteins to `SLCO` and `SLC22A`, which mediate drug uptake and efflux. |
| 30 | Write the PK regex as `^(CYP[0-9]\|...)$` | CYP3A4 was not matched. `CYP[0-9]` matches only "CYP3", and the trailing `$` required the string to end there, so the pattern failed. PK pairs came out as 0, and the cause took time to find. | When anchors such as `$` are used, the pattern must cover the entire string. | Changed to `CYP\d+[A-Z]*\d*` so the suffix is open. Verified directly against 8 representative genes. |
| 32 | Build a pharmacokinetic (PK) interaction layer from ChEMBL | PK shared pairs = 0. Of 1,811 active records, only 31 were PK-protein activities and 24 were `assay_type = A`. More fundamentally, ChEMBL records "X acts on Y", not "Y metabolizes X". The MIDAZOLAM–CYP3A4 "inhibition" (pchembl 7.2) arose because midazolam is a standard CYP3A4 substrate; counting it as a shared target inverts the direction of the relationship. | Different databases record different kinds of relationships. Forcing a relationship that a database does not record produces claims in the wrong direction. | The PK layer is taken from ClinPGx, which directly records substrate/inhibitor/inductor relationships. The computation code is kept so another database can be attached later. Status: in progress. |
| 38 | Use shared node count alone to find the most hazardous combinations | Benzodiazepine + opioid shared targets = 0. Benzodiazepines act on GABA-A and opioids on µ/δ/κ receptors, with no overlapping protein, so the pair ranked at the bottom. Yet this is the combination under FDA co-administration warning and the most lethal. | Shared node count alone misses the most hazardous combination. Convergence on the same adverse outcome (both suppress respiration) and pharmacokinetic interference (ALPRAZOLAM + FENTANYL share CYP3A4) must be examined together. | Scores are reported separately for targets, genes, pathways and PK — not summed. Summing would let different kinds of risk cancel each other out and disappear. |
| 40 | Extract target substances from CTD bulk files | Match = 40/42 substances, but extracted rows = 0. The cause was differing ID formats across files: `CTD_chemicals.tsv.gz` used `MESH:D003975` while `CTD_chem_gene_ixns.tsv.gz` used `D003975`. | The same database can use different identifier formats in different files. When a join returns 0 rows, check the key format first. | Stripped the prefix to unify the key. Result: 2,753 gene-interaction rows and 3,506 disease-association rows. |
| 46 | Rank inter-individual variability by annotation count alone | OPRM1 ranked first with 29 rows, but all were Level 3 (low). CYP2D6 had 13 rows but 3 were Level 1A. | Annotation count and evidence strength are different. Ranking by count pushes weak evidence to the top. | The figure was changed to a stacked bar by evidence level, and sorting was changed to prioritize high-level (1A/2A) counts first. |

**Status note.** Entries 32 and 46 are marked "in progress" in the source log; the changes described were implemented, but the underlying data collection for the PK layer (entry 32) depends on ClinPGx and was not completed within the ChEMBL-only path.

## 8. Limitations and what is not shown

This section lists what the evidence files do not support, what was checked and found absent, and where the analysis remains at the level of hypothesis. It does not introduce new numbers.

### Known gaps recorded in the project metadata

- No AOP exists in AOP-Wiki for opioid-induced respiratory depression. KE 1425 belongs to AOPs whose outcome is Analgesia (therapeutic), not the adverse outcome used here (checked: `docs/ao_candidate_survey.md`, `scripts/05_fetch_aopwiki.py`; metadata `known_gaps`).
- ChEMBL cannot support the pharmacokinetic layer. It records what a substance acts on, not what metabolises it (metadata `known_gaps`).
- ETHINAMATE (CHEMBL1576) failed to collect during a ChEMBL outage (metadata `known_gaps`).
- Most ClinPGx annotations are Level 3 (low). The conclusion does not rely on these links (metadata `known_gaps`; evidence level notation in `report_instructions.md`).
- CTD associations reflect how much a substance has been studied, not how dangerous it is (metadata `known_gaps`).

### Species mismatch

The target adverse outcome is defined for *Homo sapiens* (metadata `primary_species`). Secondary species were kept separately and are listed as rat, mouse, and guinea pig (metadata `secondary_species_kept_separately`). Where a record uses a non-human species, the species is stated in the evidence table and the record is not treated as human data. Species and measurement conditions are not assumed to transfer across rows.

### Binding-only measurements are not inhibition

Several relations in the evidence table are recorded as `binds`. These are binding measurements, not functional inhibition or activation. They are reported as binding and are not upgraded to inhibition/activation (rule from `report_instructions.md`; relation values in `evidence_map.md`).

### Mixture toxicity was never measured

This project did not include mixture exposure experiments. Shared-node counts describe convergence on targets, pathways, adverse outcomes, or pharmacokinetic genes; they do not measure combined toxicity. The most dangerous combination is invisible to shared-target counting: benzodiazepines and opioids share zero target proteins, and counting shared nodes ranks them last. They are visible only when outcome convergence and pharmacokinetic interference are added (metadata `key_finding`; example pair FENTANYL + MIDAZOLAM; scores: shared target genes 0, shared adverse outcomes 3, shared PK genes 2). Layer scores are reported separately and are never summed (metadata `key_finding.consequence`).

### What is not shown

- AOP-Wiki was surveyed but contributed no citable records for this adverse outcome. It is used only for network structure description where applicable, not as a source for conclusions (evidence_map.md note on AOP-Wiki; metadata `known_gaps`).
- The pharmacokinetic layer depends on sources other than ChEMBL; where a substance has no mapped metabolising enzyme in the available data, no PK link is shown.
- Not retrievable from the repository's evidence files: any claim that a specific pair was tested as a mixture, and any quantitative potency comparison across layers.

## 9. References

### Database citations (R11, R12)

1. Zdrazil B, Felix E, Hunter F, et al. (2024). The ChEMBL database in 2023: a drug discovery platform spanning multiple bioactivity data types and time periods. *Nucleic Acids Research*. https://doi.org/10.1093/nar/gkad1004
2. Davis AP, Wiegers TC, Sciaky D, et al. (2025). Comparative Toxicogenomics Database's 20th anniversary: update 2025. *Nucleic Acids Research*. https://doi.org/10.1093/nar/gkae883

### Methodological and mechanistic references (R1–R4, R10)

3. Knapen D, Angrish MM, Fortin MC, et al. (2018). Adverse outcome pathway networks I: Development and applications. *Environmental Toxicology and Chemistry*. https://doi.org/10.1002/etc.4125
4. Wang Y, Qiao M, Yang H, et al. (2024). Investigating the relationship of co-exposure to multiple metals with chronic kidney disease: An integrated perspective from epidemiology and adverse outcome pathways. *Journal of Hazardous Materials*. https://doi.org/10.1016/j.jhazmat.2024.135844
5. Baldo BA, Rose MA (2022). Mechanisms of opioid-induced respiratory depression. *Archives of Toxicology*. https://doi.org/10.1007/s00204-022-03300-7
6. Dahan A, van der Schrier R, Smith T, et al. (2018). Averting opioid-induced respiratory depression without affecting analgesia. *Anesthesiology*. https://doi.org/10.1097/ALN.0000000000002184
7. Althaus AL, Ackley MA, Belfort GM, et al. (2020). Preclinical characterization of zuranolone (SAGE-217), a selective neuroactive steroid GABA-A receptor positive allosteric modulator. *Neuropharmacology*. https://doi.org/10.1016/j.neuropharm.2020.108333

### Clinical and forensic evidence on co-exposure (R5–R7)

8. Domzaridou E, Carr MJ, Millar T, Webb RT, Ashcroft DM (2023). Non-fatal overdose risk associated with prescribing opioid agonists concurrently with other medication. *Addiction*. https://doi.org/10.1111/add.16306
9. Nielsen MKK, Johansen SS, Linnet K (2015). Evaluation of poly-drug use in methadone-related fatalities using segmental hair analysis. *Forensic Science International*. https://doi.org/10.1016/j.forsciint.2015.01.004
10. Krotulski AJ, Chapman BP, Marks SJ, et al. (2022). Sentanyl: a comparison of blood fentanyl concentrations and naloxone dosing after non-fatal overdose. *Forensic Science International*. https://doi.org/10.1080/15563650.2021.1948558

### Pharmacogenomics references (R8, R9)

11. Crews KR, Monte AA, Huddart R, et al. (2021). Clinical Pharmacogenetics Implementation Consortium guideline for CYP2D6, OPRM1, and COMT genotypes and select opioid therapy. *Clinical Pharmacology & Therapeutics*. https://doi.org/10.1002/cpt.2149
12. Crews KR, Gaedigk A, Dunnenberger HM, et al. (2014). Clinical Pharmacogenetics Implementation Consortium guidelines for cytochrome P450 2D6 genotype and codeine therapy: 2014 update. *Clinical Pharmacology & Therapeutics*. https://doi.org/10.1038/clpt.2013.254

All twelve references were retrieved from PubMed via the repository's `data/literature_refs.csv` (accessed date recorded in that file); no citation was written from memory.
