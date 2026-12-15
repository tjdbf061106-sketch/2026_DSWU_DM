# Mixture Neurotoxicity Report: Respiratory Depression from GABA-A and Mu-Opioid Convergence

**DSWU Data Mining 2026 Final Project**  
**Date:** 2026-12-15

This report asks whether 42 sedative and opioid substances, drawn from ChEMBL, CTD, UniProt, Reactome, and ClinPGx, converge on the adverse outcome of respiratory depression (secondary to CNS depression) through shared molecular targets, shared adverse outcomes, or shared pharmacokinetic genes. Counting shared target proteins misses pairs that reach the same adverse outcome by different routes: of the 63 human substance pairs that share at least one respiratory adverse outcome in CTD, 48 (76%) share zero target proteins at either the specific or the group level under this analysis's filters, and the example pair FENTANYL + MIDAZOLAM shows 0 shared target genes, 3 shared adverse outcomes, and 2 shared PK genes. A third route reaches the same outcome through individual genotype: CODEINE and CYP2D6 carry a ClinPGx annotation at evidence level 1A, where ultrarapid metabolisers convert codeine to morphine faster. These are hypotheses from shared nodes; no mixture experiment was performed, and layer scores are reported separately and never summed.

## 1. Scope and target adverse outcome

The target adverse outcome is respiratory depression secondary to CNS depression. It was chosen from the data because two pharmacologically distinct initiating events converge on the same outcome in the available databases: GABA-A positive allosteric modulation (20 substances) and mu-opioid receptor agonism (5 substances). The convergence is recorded in the source data, not imposed from an external adverse outcome framework.

The 42 selected substances come from 320 unique INCB compounds, of which 251 are present in ChEMBL. After excluding 33 substances with no structure and applying the filters in `configs/project.local.yaml` (pChEMBL ≥ 6.0, assay types B and F, UniProt-mapped proteins, CTD DirectEvidence == marker/mechanism), 42 substances remained. The substance-class breakdown is given in `experiment/results/chemicals_summary.csv` (benzodiazepine 15, stimulant 8, sedative_other 7, barbiturate 5, opioid 5, dissociative 1, other 1).

No AOP-Wiki AOP exists for opioid-induced respiratory depression. This is recorded as a finding in `experiment/results/run_metadata.json` (`known_gaps`), not as a gap in the work: KE 1425 belongs to AOPs whose outcome is Analgesia (therapeutic). The absence of an AOP-Wiki entry is therefore part of the result and is reported in Section 8, not used as a basis for selecting the outcome.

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

ChEMBL supplied the substance-to-target binding layer (which INCB substances are present and how much assay data exists, and which protein and gene each ChEMBL target corresponds to). UniProt resolved each protein to a gene symbol, species, and pathway membership. ClinPGx contributed variant-level annotations on metabolism, toxicity, and efficacy, plus a substance lookup. CTD supplied the gene-interaction, disease-association, and chemical-map layers that carry the adverse-outcome signal. Reactome contributed pathway participation for the proteins.

ChEMBL could not support the pharmacokinetic layer because it records what a substance acts on, not what metabolises it; that layer was instead built from ClinPGx variant annotations and CTD gene records (see `experiment/results/run_metadata.json`, `known_gaps`).

## 3. Linking method

The dataset is built around a substance node with four separate branches, each recorded by a different database. There is no edge that joins a pathway to an adverse outcome, so the pathway branch does not reach the outcome layer. The four link types are listed in Table 1.

**Table 1. Relation types in the dataset (source: `experiment/results/`, relation_types_table).**

| from_type | to_type | n_edges | source_db | join_key | example_relations |
|---|---|---|---|---|---|
| substance | protein | 3194 | ChEMBL | InChIKey -> ChEMBL ID -> UniProt acc. | agonist; antagonist; binds |
| protein | pathway | 509 | Reactome (via UniProt xrefs) | UniProt acc. -> Reactome stable ID | participates_in |
| substance | variant | 489 | (this analysis) |  | pharmacogenomic_annotation |
| substance | psychiatric_outcome | 338 | (this analysis) |  | marker_or_mechanism |
| substance | pk_gene | 139 | CTD + ClinPGx | CAS / name -> gene symbol | Metabolism/PK; affects^binding/affects^metabolic processing; affects^chemical synthesis/affects^metabolic processing |
| substance | adverse_outcome | 53 | CTD | CAS -> MeSH ChemicalID -> MeSH disease | marker_or_mechanism |

Each branch is a separate annotation on the substance, not one continuous path running substance -> protein -> gene -> pathway -> adverse outcome. The protein-to-pathway link (Reactome) stops at the pathway layer. The adverse-outcome link is attached directly to the substance by CTD. The pharmacokinetic-gene and psychiatric-outcome links are also attached directly to the substance. Figure 1 shows this structure as a link map.

**Figure 1.** Link map of the dataset (source: `experiment/figures/fig6_link_map.png`).** Five boxes, one per node type, each with its identifier and node count. Four solid black arrows are the four kinds of link that exist, each labelled with the database, the relation and the join key. One dashed red arrow runs from Pathway to Adverse outcome and is labelled "0 edges": it marks a link the project does not have. The substance box is the only point where all four branches meet.

The substance-to-protein branch is the only one that passes through an intermediate identifier chain (InChIKey -> ChEMBL ID -> UniProt accession). The other three branches attach the substance directly to a variant, a psychiatric outcome, a pharmacokinetic gene, or an adverse outcome. The target network in Figure 1 shows the substance-to-protein branch in detail; it is bipartite and does not include pathways or adverse outcomes.


**Table 2. Mapping audit (source: `experiment/results/mapping_audit.csv`).**

| stage_en | from_en | to_en | join_key_en | unit_en | n_in | n_out | n_lost | reason_en |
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

The filters in `configs/project.local.yaml` and `experiment/results/run_metadata.json` are: pChEMBL >= 6.0, assay types B (binding) and F (functional) only, exclusion of PUBCHEM_BIOASSAY qHTS mass screens, a requirement that each protein has a UniProt mapping in `chembl_uniprot_mapping.txt`, and CTD records restricted to DirectEvidence == marker/mechanism. The pChEMBL and assay-type filters keep only records with a numeric potency value and a binding or functional assay, so a row without a value is not treated as evidence of inactivity. The PUBCHEM_BIOASSAY exclusion removes high-throughput mass screens that do not resolve a single target. The UniProt-mapping requirement ensures each ChEMBL target can be placed on the protein layer. The CTD DirectEvidence filter keeps marker/mechanism rows and drops therapeutic rows, because keeping therapeutic associations would invert the direction of the claim.

The species policy is to keep human records as the primary layer and to keep rat, mouse, and guinea pig records separately rather than merging them into human. Species names were normalised by lowercasing and stripping parentheses, so "human" and "Homo sapiens (Human)" were treated as the same species.

## 4. Results: network and candidate combinations

The network contains 860 nodes and 4,722 edges (source: `experiment/results/run_metadata.json`, generated 2026-12-15). The node breakdown is 40 substance, 211 protein, 255 pathway, 20 pk_gene, 28 psychiatric_outcome, 293 variant, and 13 adverse_outcome. Of the 4,722 edges, 2,887 carry a measured activity value (`db_recorded_quantitative`) and 1,835 are qualitative mechanism or pathway links (`db_recorded_qualitative`). Among human substance pairs, 589 share at least one node, 55 share at least one specific target gene, 439 cross a drug-class boundary, and 8 cross-class pairs also share a specific target.

**Figure 2.** Bipartite target network: 29 substances (left, grouped and coloured by drug class) against 24 proteins (right, ordered by number of drug classes touching them, with that count in brackets). Cream-filled squares are proteins touched by two or more drug classes (15 of them); white squares are touched by one. Edges to a cross-class protein are drawn in the substance's class colour, edges within one class in pale grey. CYP3A4 and CYP2C19 each touch 4 drug classes and sit at the top. This figure shows only substances and proteins; it does not show pathways or adverse outcomes, and has no dashed edges. Source: `experiment/figures/fig1_target_network.png`, produced by `experiment/make_figures.py`.

**Figure 3.** Substance × substance heatmap of shared target genes among the 20 substances that have any. Rows and columns are substances, not proteins. Source: `experiment/figures/fig2_pair_heatmap.png`, produced by `experiment/make_figures.py`.

The 42 selected substances were drawn from an initial 320 unique compounds after structure and ChEMBL availability checks (source: `experiment/results/run_metadata.json`, filters block). Activities below pChEMBL 6.0 were excluded (351 rows), targets without a UniProt mapping were excluded (218 rows), and therapeutic disease annotations in CTD were excluded (117 psychiatric, 5 respiratory). The full filter log is in `experiment/results/mapping_audit.csv`.

**Table 3. Top human substance pairs by shared adverse outcomes, then shared PK genes, then shared specific target genes. This table shows the first 10 of 589 human substance pairs, ranked. It is a sample, not the full set. Do not write that these are the only ones. Source: `experiment/results/pair_scores.csv`.**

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

The top-ranked pair by shared adverse outcomes is DIAZEPAM + MIDAZOLAM (4 shared adverse outcomes, 1 shared PK gene, 0 shared specific target genes, 16 shared group-level targets). The only pair that shares specific target genes in this sample is FENTANYL + MORPHINE (OPRD1; OPRK1; OPRM1), and DIAZEPAM + TRIAZOLAM (GABRA1; GABRA2; GABRA3; GABRA5; GABRB3; GABRG2) when group-level counts are included.

**Table 4. First 8 of 439 cross-class pairs, ranked by shared adverse outcomes, then shared PK genes, then shared specific target genes. This table shows the first 8 of 439 cross-class pairs. It is a sample, not the full set. Source: `experiment/results/pair_scores.csv`.**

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

The key finding is that counting shared target proteins misses pairs that reach the same adverse outcome by different routes. Of the 63 human substance pairs that share at least one respiratory adverse outcome in CTD, 48 (76%) share zero target proteins, at either the specific or the group level, under this analysis's filters (human records, pChEMBL ≥ 6.0, assay type B or F). Ranking pairs by shared targets alone places them last. They become visible only when outcome convergence and shared pharmacokinetic genes are counted as separate layers. The example pair is FENTANYL + MIDAZOLAM, with shared_target_genes = 0, shared_adverse_outcomes = 3, and shared_pk_genes = 2 (source: `experiment/results/run_metadata.json`, key_finding block).

**Table 5. First 8 of 48 pairs with zero shared targets but at least one shared adverse outcome, ranked by shared adverse outcomes descending. This table shows the first 8 of 48 pairs with zero shared targets. It is a sample, not the full set. Source: `experiment/results/pair_scores.csv`.**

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

Layer scores are reported separately and never summed. The reason is structural: the network has three layers with different evidence types — specific target genes (ChEMBL binding/functional, db_recorded), shared adverse outcomes (CTD co-annotation, db_recorded), and shared pharmacokinetic genes (ClinPGx annotation, db_recorded). Summing them would treat a shared protein-binding record, a shared disease annotation, and a shared metabolising-enzyme annotation as interchangeable, which they are not. A pair can share an adverse outcome while sharing zero targets, and a pair can share a PK gene without sharing any target. These are separate signals, and the analysis keeps them separate.

### Robustness of the zero-target count

The shared adverse outcomes include both narrow MeSH terms such as Apnea and broad ones such as Respiratory Tract Diseases. The table below re-counts the zero-target pairs after removing the broad categories, to test whether the 48-pair count depends on broad terms.

**Table 6. Sensitivity of the zero-target pair count to MeSH term breadth. Source: `experiment/results/s11_sensitivity.csv`, produced by `experiment/build_link_map.py`.**

| condition | pairs_zero_target | of_which_cross_class | conclusion_holds |
|---|---|---|---|
| baseline: any shared adverse outcome | 48 | 45 | yes |
| exclude the 5 broad MeSH categories | 48 | 45 | yes |
| Apnea or Respiratory Insufficiency only | 48 | 45 | yes |
| Apnea only (narrowest single term) | 27 | 27 | yes |

The count holds when all five broad MeSH categories are removed, and it holds when the outcome is restricted to Apnea or Respiratory Insufficiency. Only the narrowest single term (Apnea alone) reduces the count, to 27. The conclusion that many outcome-sharing pairs have zero shared targets is not an artefact of broad term inclusion.

This analysis does not establish the following. It did not compare absolute risk between combinations. Sharing a pharmacokinetic gene is a shared annotation, not an observed pharmacokinetic interaction. Sharing an adverse outcome is co-annotation in CTD, not evidence of synergy; no mixture experiment was performed. Zero shared targets is a statement about this filtered dataset, not about biology: a target absent from ChEMBL under these filters is not thereby absent in vivo. The benzodiazepine-opioid combination's documented clinical risk is reported by external literature (literature_refs.csv R5: Domzaridou 2023, weighted RR 1.45, 95% CI 1.26–1.67) and is not derived from this analysis (source: `experiment/results/run_metadata.json`, key_finding.not_claimed).
## 5. Searching from the outcome

This section reports the second search direction: it starts from the respiratory adverse outcome and works back to the proteins, rather than starting from substances.

**Table 7. Proteins reached outcome-first (first 10 of 19, ordered by number of converging substances, descending).**

| gene_symbol | n_converging_substances | n_drug_classes | drug_classes |
|---|---|---|---|
| OPRM1 | 4 | 1 | opioid |
| GABRA1 | 2 | 1 | benzodiazepine |
| GABRA2 | 2 | 1 | benzodiazepine |
| GABRA3 | 2 | 1 | benzodiazepine |
| GABRA5 | 2 | 1 | benzodiazepine |
| GABRB3 | 2 | 1 | benzodiazepine |
| GABRG2 | 2 | 1 | benzodiazepine |
| OPRD1 | 2 | 1 | opioid |
| OPRK1 | 2 | 1 | opioid |
| SLC6A2 | 2 | 1 | stimulant |

The outcome-first direction reaches the same conclusion as the target-first direction by an independent route. Among the 13 substances CTD records for a respiratory outcome, every human specific protein reached is bound by one drug class only. No protein bridges benzodiazepines and opioids.

Limit: This reverses links already collected from the 42-substance set. CTD was not re-queried by disease, so substances outside that set cannot appear.

**Figure 4.** Two panels. LEFT: the result of searching outcome-first. A horizontal bar per protein, bar length = how many of the 13 substances CTD records for a respiratory outcome bind it, bars coloured by drug class. Every bar is a single colour, which is the point: no protein is reached by more than one drug class. RIGHT: one bar per selected substance, length = edges carrying a numeric activity value, on a symlog scale, coloured by data status. Substance labels are coloured by status too, because bars of length zero show no colour. '1*' means records exist but none carry a numeric value above the cut; 'ID?' means identity unresolved. Neither means the substance is inactive. Source: `experiment/figures/fig7_two_directions.png`.

## 6. Psychiatric association

Psychiatric outcomes and pharmacogenomic variants are not a separate study. They are node types in the same network: 28 psychiatric outcome nodes and 293 variant nodes, joined to substances by the same evidence-table rules as every other edge. Because they are nodes, they enter the shared-node count: 474 human pairs share at least one psychiatric outcome and 36 share at least one variant allele. These counts are kept in their own columns and are never added to the respiratory-outcome count: a shared psychiatric annotation is a different claim from a shared respiratory outcome. Adding these two node types raised the number of human pairs sharing any node from 351 to 589.

The psychiatric associations come from CTD. After excluding 117 rows whose DirectEvidence was `therapeutic` rather than `marker/mechanism`, 338 association rows remain, covering 28 diseases and 33 substances. Mixing therapeutic rows would invert the direction of the claim: a therapeutic relationship means the substance is used to treat the condition, not that it contributes to it. The excluded rows are therefore not evidence of harm and are not counted.

A CTD association count reflects how much a substance has been studied, not patient incidence or risk. Substance Withdrawal Syndrome is the broadest (65 rows, 29 substances); Substance-Related Disorders, Cognition Disorders, Memory Disorders, Psychoses Substance-Induced, Amnesia, Anxiety Disorders, Hallucinations, Depressive Disorder, Delirium, Bipolar Disorder, Sleep Wake Disorders, Sleep Initiation and Maintenance Disorders, and Schizophrenia follow. Hallucinations, cognition disorders, and memory disorders appear across drug classes rather than being confined to one.

**Figure 5.** Substance × disease presence matrix for the 14 most frequent psychiatric or cognitive outcomes. Each filled cell is coloured by the substance's drug class so class patterns are visible; empty cells are pale grey. Rows are substances grouped by class, columns are outcomes; therapeutic rows were excluded. Source: `experiment/figures/fig4_psychiatric.png`, generated by `experiment/make_figures.py`.

## 7. Inter-individual variability

Variant alleles are node types in the same network as the pharmacodynamic and pharmacokinetic layers, not a separate study. The pharmacogenomic layer contains 209 ClinPGx annotation rows across 79 genes, and 293 variant nodes join substances to these annotations by the same evidence-table rules used for every other edge. Because they are nodes, they enter the shared-node count: 36 human pairs share at least one variant allele. These counts are kept in their own columns and are never added to the respiratory-outcome count; a shared pharmacogenomic annotation is a different claim from a shared adverse outcome. Adding the psychiatric and pharmacogenomic node types raised the number of human pairs sharing any node from 351 to 589.

The strongest annotation in this layer is the ClinPGx Level 1A record linking CODEINE to CYP2D6. Crews et al. (2021) and Crews et al. (2014) are the primary sources behind that annotation. CYP2D6 ultrarapid metabolisers convert codeine to morphine faster, so a normal codeine dose produces higher morphine exposure. The recorded consequence is respiratory depression, which is the same adverse outcome selected for this project. This is one more route to the same outcome: a pharmacodynamic combination of several substances acting on GABA-A, a pharmacokinetic overlap of ALPRAZOLAM and FENTANYL on CYP3A4, and now a substance-by-genotype combination of CODEINE in a CYP2D6 ultrarapid metaboliser.

Most annotations are not high-level. Of the 209 rows, 184 are Level 3 and 19 are Level 4; only 3 are Level 1A and 3 are Level 2A. The same association is often split across phenotype categories: CODEINE and CYP2D6 appear as Metabolism/PK, Toxicity and Efficacy rows at Level 1A, which is one association recorded three ways, not three independent observations. A low-level annotation is a ClinPGx record, not a clinical conclusion, and the report relies on the Level 1A/2A rows for the strongest claims.

Figure 6 shows the genes with ClinPGx annotations as stacked bars by evidence level, sorted so that genes with high-level (1A/2A) annotations come first.

**Figure 6.** Genes with ClinPGx pharmacogenomic annotations, stacked by evidence level and sorted with high-level (1A/2A) genes first. Original file: `experiment/figures/fig5_pharmacogenomics.png`; generated by `experiment/make_figures.py`.

Several genes carry annotations across multiple substances. ABCB1 and OPRM1 each appear for 6 substances; CYP2C19, COMT, UGT2B7, CYP3A4, CYP3A5 and CYP2D6 each appear for 4. These are recorded associations, not measured outcomes in any individual.

The distinction between record and interpretation matters here. ClinPGx recorded that CYP2D6 genotype is annotated for codeine at Level 1A. The interpretation—that an ultrarapid metaboliser taking codeine reaches higher morphine exposure and the same respiratory-depression outcome—is consistent with that record and with the project's chosen adverse outcome, but it is not a measured result of this analysis.

## 8. Attempts, mistakes and improvements

**Table 8. Selected attempts, mistakes, and improvements (from `experiment/attempt_log.md`).**

| What was tried | What happened | What it taught | What changed |
|---|---|---|---|
| Count shared target proteins to rank substance pairs (no filter) | Benzodiazepines 9종 were reported to share the κ-opioid receptor; the source was a single broad screening hit with AC50 1.2–20 µM, weak non-specific binding | Counting common nodes alone creates false links; measurement strength and assay type must be checked | Applied `pchembl >= 6` (1 µM 이하) + `assay_type in (B, F)`; recorded the rationale in `docs/analysis_decisions.md` |
| Use `target_pref_name` values directly as nodes | The field contained `Unchecked` (162건), `Rattus norvegicus` (39건), `Albumin`, `Prelamin-A/C` — values that are not targets | A DB field name does not guarantee its content; inspect the distribution before using values as nodes | Built an exclusion list with reasons; `Unchecked` 162건 were later found to be GABA-A measurements and were to be recovered via `target_chembl_id` (then found unrecoverable) |
| Treat `Unchecked` 162건 as recoverable via `target_chembl_id` | All 162건 were `CHEMBL612545`, an ID that denotes "target not assigned" — there was nothing to recover | A plan must be checked for recoverability before it is written down; reading `assay_description` to call it GABA-A is analyst inference, not a DB record | Concluded unrecoverable; excluded from the main analysis and recorded the reason in `analysis_decisions.md` |
| Identify pharmacokinetic proteins with regex `SLC[0-9]*A` | `SLC6A2/3/4` were classified as PK; these are norepinephrine/dopamine/serotonin transporters — pharmacological targets of stimulants, not clearance pathways | A gene family name does not guarantee function; SLC has hundreds of subfamilies with unrelated roles | Restricted PK proteins to `SLCO` and `SLC22A` only |
| Build PK regex as `^(CYP[0-9]\|...)$` | `CYP3A4` was not matched; `CYP[0-9]` matches only "CYP3" and `$` requires end-of-string, so PK pairs came out as 0 | When anchoring with `$`, the pattern must cover the entire string | Changed to `CYP\d+[A-Z]*\d*` and verified against 8 representative genes |
| Count ClinPGx annotation rows only for inter-individual variability | `OPRM1` ranked first with 29 rows, all Level 3 (low); `CYP2D6` had 13 rows but 3 were Level 1A | Annotation count and evidence strength are different; ranking by count puts weak evidence on top | Drew the figure as a stacked bar by evidence level and sorted by high-level (1A/2A) count first |
| Use CTD disease associations as adverse-outcome evidence without separating direction | `DirectEvidence=therapeutic` rows were mixed in; `FENTANYL + Apnea` was also recorded as a therapeutic relationship (neonatal care context) | The same substance–disease pair can have opposite relationship directions, the same class of trap as the GABA-A direction issue in AOP 10 | Used only `marker/mechanism`; excluded 728 rows overall and recorded the count in the figure title |
| Define blind pairs as "shared specific targets = 0" | 57 pairs emerged, conflicting with the 48 in `run_metadata.json`; the 9 extra pairs were benzo–benzo and benzo–barbiturate pairs sharing 16 GABA-A group targets | Group targets are still targets; "shares no targets at all" requires both specific and group counts to be 0 | Redefined blind as specific = 0 AND group = 0, unifying the count at 48 and aligning the report with metadata |

These eight entries show a recurring pattern: a plausible step produced a wrong or misleading result, and the correction came from checking the data rather than trusting a field name, a count, or a regex. The same lesson appears in different forms — assay type matters, a field's name is not its meaning, count is not strength, relationship direction must be separated, and a definition must match the unit being counted.

## 9. Limitations and what is not shown

- **No AOP exists for the target adverse outcome.** AOP-Wiki has no AOP for opioid-induced respiratory depression; KE 1425 belongs to AOPs whose outcome is Analgesia (therapeutic). AOP-Wiki was surveyed (`docs/ao_candidate_survey.md`, `scripts/05_fetch_aopwiki.py`) but contributed no evidence records. It is not cited as a source of evidence here.

- **ChEMBL cannot support the pharmacokinetic layer.** ChEMBL records what a substance acts on, not what metabolises it. Shared pharmacokinetic genes are co-annotations, not observed pharmacokinetic interactions.

- **Quantitative coverage is thin for older sedatives.** 11 of 42 substances (AMOBARBITAL, BUTALBITAL, PHENOBARBITAL, PENTOBARBITAL, METHAQUALONE, GLUTETHIMIDE, MEPROBAMATE, METHYPRYLON, CARISOPRODOL, NIMETAZEPAM, PHENTERMINE) have records but no numeric activity above the pChEMBL cut. Two substances (ETHINAMATE, CHEMBL1576; SECOBARBITAL) failed to collect or have no surviving edge and are marked ID?. This is a gap in ChEMBL coverage of older drugs, not evidence that they do not act on these targets. The GABA-A side of the quantitative network is therefore represented mainly by benzodiazepines.

- **Species mismatch.** The primary species is *Homo sapiens*. Rat, mouse, and guinea pig records were kept separately and are not merged into the human network. Any statement about a non-human record names the species as recorded in the evidence table; it is not restated as "in humans."

- **Binding-only measurements are not inhibition.** Where only binding is recorded, the relation is written as "binds," not "inhibits" or "activates." Functional (assay type F) records are kept alongside binding (assay type B), but a binding record alone does not support an activation or inhibition claim.

- **CTD association counts reflect study volume, not hazard.** CTD disease associations reflect how much a substance has been studied, not how dangerous it is. Sharing an adverse outcome in CTD is co-annotation, not evidence of synergy.

- **Mixture toxicity was never measured.** No mixture experiment was performed in this project. Shared-target evidence is consistent with a hypothesized interaction; it does not demonstrate synergy. Layer scores (targets, adverse outcomes, pharmacokinetics) are reported separately and never summed.

- **ClinPGx annotations are not independent observations.** 209 annotation rows collapse to 117 unique drug-gene associations because the same association is split across phenotype categories (for example, CODEINE × CYP2D6 appears as Metabolism/PK, Toxicity, and Efficacy). Most ClinPGx annotations are Level 3 (low); the conclusion does not rely on low-level links.

- **Zero shared targets is a statement about this filtered dataset, not about biology.** A target absent from ChEMBL under these filters (human records, pChEMBL ≥ 6.0, assay type B or F) is not thereby absent in vivo. Pairs that share an adverse outcome but no target protein (48 of 63 human pairs sharing a respiratory outcome) become visible only when outcome convergence and shared pharmacokinetic genes are counted as separate layers; ranking by shared targets alone places them last.

- **Collection gaps and unresolved identities.** ETHINAMATE (CHEMBL1576) failed to collect during a ChEMBL outage; SECOBARBITAL also has no surviving edge. Both are marked ID?. These are recorded in `experiment/results/run_metadata.json` (`known_gaps`) and in `experiment/results/coverage_table.csv`.

## 10. References

### Database citations

1. Zdrazil B, Felix E, Hunter F, et al. (2024). The ChEMBL Database in 2023: a drug discovery platform spanning multiple bioactivity data types and time periods. *Nucleic Acids Research*. PMID 37933841. https://doi.org/10.1093/nar/gkad1004

2. Davis AP, Wiegers TC, Sciaky D, et al. (2025). Comparative Toxicogenomics Database's 20th anniversary: update 2025. *Nucleic Acids Research*. PMID 39385618. https://doi.org/10.1093/nar/gkae883

### Methodological references

3. Knapen D, Angrish MM, Fortin MC, et al. (2018). Adverse outcome pathway networks I: Development and applications. *Environmental Toxicology and Chemistry*. PMID 29488651. https://doi.org/10.1002/etc.4125

4. Wang Y, Qiao M, Yang H, et al. (2024). Investigating the relationship of co-exposure to multiple metals with chronic kidney disease: An integrated perspective from epidemiology and adverse outcome pathways. *Journal of Hazardous Materials*. PMID 39357351. https://doi.org/10.1016/j.jhazmat.2024.135844

### Mechanism of the adverse outcome

5. Baldo BA, Rose MA (2022). Mechanisms of opioid-induced respiratory depression. *Archives of Toxicology*. PMID 35471232. https://doi.org/10.1007/s00204-022-03300-7

6. Dahan A, van der Schrier R, Smith T, et al. (2018). Averting Opioid-induced Respiratory Depression without Affecting Analgesia. *Anesthesiology*. PMID 29553984. https://doi.org/10.1097/ALN.0000000000002184

### Shared-target pharmacology

7. Althaus AL, Ackley MA, Belfort GM, et al. (2020). Preclinical characterization of zuranolone (SAGE-217), a selective neuroactive steroid GABA_A_ receptor positive allosteric modulator. *Neuropharmacology*. PMID 32976892. https://doi.org/10.1016/j.neuropharm.2020.108333

### Clinical and forensic evidence on co-exposure

8. Domzaridou E, Carr MJ, Millar T, Webb RT, Ashcroft DM (2023). Non-fatal overdose risk associated with prescribing opioid agonists concurrently with other medication: Cohort study conducted using linked primary care, secondary care and mortality records. *Addiction*. PMID 37536685. https://doi.org/10.1111/add.16306

9. Nielsen MKK, Johansen SS, Linnet K (2015). Evaluation of poly-drug use in methadone-related fatalities using segmental hair analysis. *Forensic Science International*. PMID 25622032. https://doi.org/10.1016/j.forsciint.2015.01.004

10. Krotulski AJ, Chapman BP, Marks SJ, et al. (2022). Sentanyl: a comparison of blood fentanyl concentrations and naloxone dosing after non-fatal overdose. *Clinical Toxicology*. PMID 34278904. https://doi.org/10.1080/15563650.2021.1948558

### Pharmacogenomics

11. Crews KR, Monte AA, Huddart R, et al. (2021). Clinical Pharmacogenetics Implementation Consortium Guideline for CYP2D6, OPRM1, and COMT Genotypes and Select Opioid Therapy. *Clinical Pharmacology and Therapeutics*. PMID 33387367. https://doi.org/10.1002/cpt.2149

12. Crews KR, Gaedigk A, Dunnenberger HM, et al. (2014). Clinical Pharmacogenetics Implementation Consortium guidelines for cytochrome P450 2D6 genotype and codeine therapy: 2014 update. *Clinical Pharmacology and Therapeutics*. PMID 24458010. https://doi.org/10.1038/clpt.2013.254


All 12 references were verified against PubMed on 2026-12-15 by `skill/evidence-report/scripts/check_provenance.py`, which compares every title, journal, DOI and PMID in this list against `data/literature_refs.csv`. No citation was written from memory.
