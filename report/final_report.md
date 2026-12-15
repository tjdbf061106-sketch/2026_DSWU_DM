# Mixture Neurotoxicity Report: Respiratory Depression from CNS-Active Substances

**DSWU Data Mining 2026 Final Project** · 2026-12-15

This report asks whether shared molecular targets can identify combinations of CNS-active substances that converge on respiratory depression secondary to CNS depression. The most dangerous combination is invisible to shared-target counting: benzodiazepines and opioids share zero target proteins, and counting shared nodes ranks them last (FENTANYL + MIDAZOLAM: shared target genes = 0, shared adverse outcomes = 3, shared PK genes = 2). A third route reaches the same outcome through individual genotype, where CODEINE and CYP2D6 at ClinPGx evidence level 1A show that ultrarapid metabolisers convert codeine to morphine faster. These are hypotheses from shared nodes; no mixture experiment was performed.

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
| CTD | Which genes and diseases is each substance associated with? | 2753 | data/raw/ctd_gene_ixns_20261215.csv | 2026-12-15 |
| CTD | Which genes and diseases is each substance associated with? | 3506 | data/raw/ctd_diseases_20261215.csv | 2026-12-15 |
| Reactome | Which biological pathways does each protein participate in? | 255 | data/raw/uniprot_proteins_20261215.csv | 2026-12-15 |

ChEMBL supplied substance coverage and target-to-protein/gene mappings; UniProt supplied gene symbols, species and pathway membership; ClinPGx supplied variant-level metabolism, toxicity and efficacy annotations; CTD supplied gene and disease associations; Reactome supplied pathway participation. ChEMBL could not support the pharmacokinetic layer because it records what a substance acts on, not what metabolises it (known_gaps, run_metadata.json); the pharmacokinetic layer was instead built from ClinPGx variant annotations and CTD gene associations.

## 3. Linking method

The identifier chain runs from a substance to a protein, then to a gene, a pathway, and finally to an adverse outcome. For ChEMBL, the INCB table rows were cleaned to unique compounds by InChIKey, then looked up by InChIKey to a ChEMBL molecule ID. ChEMBL target IDs were mapped to UniProt accessions through `chembl_uniprot_mapping.txt`, and UniProt accessions were carried forward to gene symbols and Reactome pathways. For CTD, CAS numbers were matched to MeSH ChemicalIDs (37 by CAS, 5 by a name alias), and CTD disease association rows were reduced to marker/mechanism rows by the `DirectEvidence` field. ClinPGx used substance name matching through an alias table. The full chain is recorded in `experiment/results/mapping_audit.csv`.

**Table 1. Mapping audit (reproduced from `experiment/results/mapping_audit.csv`).**

| stage | from | to | join key | unit | n_in | n_out | n_lost | reason |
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

The filters in `configs/project.local.yaml` (recorded in `experiment/results/run_metadata.json`) each remove a specific class of weak or misleading record. The `pchembl_min` of 6.0 drops low-potency activity rows; only assay types B (binding) and F (functional) are kept, and PUBCHEM_BIOASSAY qHTS mass screens are excluded because they are not target-specific. The protein test requires a UniProt mapping in `chembl_uniprot_mapping.txt`, so targets without a mapped protein are not carried into the network. For the adverse outcome layer, only CTD rows with `DirectEvidence == marker/mechanism` are kept, because therapeutic rows would invert the direction of the claim.

The species policy keeps human records as the primary layer and keeps rat, mouse, and guinea pig records separately rather than merging them. Species names were normalised by lowercasing and stripping parentheses, so that `'human'` and `'Homo sapiens (Human)'` were treated as one species. No species conversion was performed; a record from rat cortical neurons stays labelled as rat.

**Figure 1. Bipartite target network (`experiment/figures/fig1_target_network.png`, generated by `experiment/make_figures.py`).** Twenty-nine substances are shown in a left column grouped and coloured by drug class; 24 proteins are shown in a right column ordered by how many drug classes touch them, with that count in brackets. Cream-filled squares are proteins touched by two or more drug classes (15 of them); white squares are touched by one. Edges to a cross-class protein are drawn in the substance's class colour, edges within one class in pale grey. CYP3A4 and CYP2C19 each touch four drug classes and sit at the top. The figure does not show pathways or adverse outcomes and has no dashed edges.

## 4. Results: network and candidate combinations

The network contains 539 nodes and 3,895 edges (generated 2026-12-15; `experiment/build_network.py`). The node breakdown is 40 substance, 211 protein, 255 pathway (Reactome), 20 pk_gene, and 13 adverse_outcome. Of the edges, 2,887 carry a measured activity (`db_recorded_quantitative`) and 1,008 are mechanism or pathway records (`db_recorded_qualitative`). Among human substance pairs, 351 share at least one node, 55 share at least one specific target gene, 209 cross a drug-class boundary, and 8 of those cross-class pairs also share a specific target.

**Filtering removed records for the following reasons:** 351 for pChEMBL < 6.0 (weak non-specific binding); 218 where the target is not a protein (no UniProt mapping); 42 where `assay_type` is neither binding nor functional; 11 from qHTS mass screening (not a pharmacological target relation); 5 CTD respiratory-disease records marked therapeutic rather than adverse outcome; and 3 mechanism records whose target is not a protein. These counts come from `experiment/results/run_metadata.json` and the network summary.

**Table 2. Top human substance pairs by shared specific target genes (sample of 15 of 351).** Source: `experiment/results/pair_scores.csv`. This is a sample, not the full set.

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

**Table 3. Cross-class pairs (sample of 12 of 209).** Source: `experiment/results/pair_scores.csv`. This is a sample, not the full set.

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

**Table 4. Blind spot: pairs sharing an adverse outcome but zero target genes (sample of 10 of 48).** Source: `experiment/results/pair_scores.csv`. This is a sample, not the full set.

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

**Figure 2. Shared-target-gene heatmap among the 20 substances that share at least one target gene.** Rows and columns are substances; cell colour reflects the number of shared specific target genes. Source: `experiment/figures/fig2_pair_heatmap.png`, produced by `experiment/make_figures.py`.

**Figure 3. Per-substance evidence counts.** One bar per substance (40 bars), split into measured activity (pChEMBL ≥ 6) and mechanism records with no potency value. Log x-axis. Source: `experiment/figures/fig3_evidence_counts.png`, produced by `experiment/make_figures.py`. This is not a breakdown by source database.

The ranking above uses `shared_genes_specific` only. Group-level counts (`shared_genes_group`) are reported separately because the GABA-A receptor is recorded in ChEMBL as a `PROTEIN COMPLEX GROUP` that resolves to 16 subunits; counting it as a single shared node would make every GABA-A-acting substance share 16–17 genes and produce a complete tie, with no way to tell which subunit is actually shared. Extracting "GABRA1 is shared" from a "acts on GABA-A" record is an analyst inference, not a database record. Therefore specific (SINGLE PROTEIN, PROTEIN COMPLEX where specified) and group/family/selectivity-group counts are kept separate, and ranking is based on the specific, identified evidence.

**Key finding.** The most dangerous combination is invisible to shared-target counting. Benzodiazepines and opioids share zero target proteins; counting shared nodes ranks them last. They become visible only when outcome convergence and pharmacokinetic interference are added. The example pair is FENTANYL + MIDAZOLAM, with `shared_target_genes = 0`, `shared_adverse_outcomes = 3`, and `shared_pk_genes = 2` (source: `experiment/results/run_metadata.json`, `key_finding`). Forty-eight of 351 human pairs share at least one adverse outcome while sharing zero target genes at any level (Table 3).

**Layer scores are reported separately and never summed.** The target layer, the adverse-outcome layer, and the pharmacokinetic layer answer different questions and are recorded in different databases. ChEMBL cannot support the pharmacokinetic layer: it records what a substance acts on, not what metabolises it. For example, MIDAZOLAM's CYP3A4 "inhibition" pChEMBL 7.1–7.3 arises because midazolam is a standard CYP3A4 substrate; counting CYP3A4 as a shared target would invert the direction of the relationship. The PK layer is therefore drawn from databases that directly record substrate/inhibitor/inductor relations. Summing a target score, an outcome score, and a PK score would mix incomparable measures and is not done here.

**Support and counter-evidence.** The pair FENTANYL + MORPHINE shares three specific target genes (OPRD1; OPRK1; OPRM1) and is the highest-ranked opioid-opioid pair by specific targets. DIAZEPAM + TRIAZOLAM shares six specific GABA-A subunit genes (GABRA1; GABRA2; GABRA3; GABRA5; GABRB3; GABRG2) plus 16 group-level genes. By contrast, every benzodiazepine-opioid pair in the sample (Table 2) shows `shared_genes_specific = 0`. The convergence on the same adverse outcome (respiratory depression secondary to CNS depression) is recorded in CTD, not inferred from shared targets.

## 5. Psychiatric association

CTD psychiatric associations were summarised from `experiment/results/s10_psychiatric.csv` (generated by `experiment/build_s10_analysis.py`, 2026-12-15). After excluding rows whose `DirectEvidence` was `therapeutic`, 338 rows remained, covering 28 diseases and 33 substances. The 117 excluded rows were removed because a therapeutic relationship describes intended treatment, not an adverse outcome; including them would invert the direction of the claim from harm to benefit.

**Figure 4.** Psychiatric and cognitive associations by disease, ranked by number of association rows (CTD, marker/mechanism only). Source: `experiment/figures/fig4_psychiatric.png` (generated by `experiment/make_figures.py`).

| Disease | Association rows | Unique substances |
|---|---:|---:|
| Substance Withdrawal Syndrome | 65 | 29 |
| Substance-Related Disorders | 28 | 17 |
| Cognition Disorders | 27 | 17 |
| Memory Disorders | 24 | 14 |
| Psychoses, Substance-Induced | 23 | 15 |
| Amnesia | 22 | 14 |
| Anxiety Disorders | 20 | 12 |
| Hallucinations | 20 | 18 |
| Depressive Disorder | 17 | 14 |
| Delirium | 15 | 14 |
| Bipolar Disorder | 12 | 11 |
| Sleep Wake Disorders | 12 | 12 |
| Sleep Initiation and Maintenance Disorders | 10 | 10 |
| Schizophrenia | 8 | 4 |

Substance Withdrawal Syndrome is the broadest, with 29 substances across multiple drug classes (65 association rows). Hallucinations, cognition disorders, and memory disorders appear across classes rather than being confined to one. These counts reflect literature reporting in CTD, so heavily studied substances such as COCAINE, DIAZEPAM, and MORPHINE rank high; this is a research-volume pattern, not a ranked toxicity order (see Limitations, §8).

The full set contains 338 rows; the table above shows the 14 diseases with the most rows. No claim is made that the 14 listed are the only psychiatric associations.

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
