# Title and one-line summary

**Title:** Convergent Routes to Respiratory Depression: Shared Nodes Across GABA-A and Opioid Substances  
**Author:** DSWU Data Mining 2026 Final Project  
**Date:** 2026-12-15

This analysis asks whether 42 substances acting through GABA-A positive allosteric modulation and mu-opioid receptor agonism converge on respiratory depression (secondary to CNS depression) through shared molecular nodes. Counting shared target proteins misses pairs that reach the same adverse outcome by different routes: of 63 human pairs sharing a respiratory outcome, 48 share zero target proteins, and FENTANYL + MIDAZOLAM share 0 target genes, 3 adverse outcomes, and 2 PK genes. A third route reaches the same outcome through individual genotype, where CODEINE and CYP2D6 at ClinPGx evidence level 1A show ultrarapid metabolisers convert codeine to morphine faster. These are hypotheses from shared nodes; no mixture experiment was performed.

## 1. Scope and target adverse outcome

The target adverse outcome is respiratory depression secondary to CNS depression. It was chosen because GABA-A positive allosteric modulation (20 substances) and mu-opioid receptor agonism (5 substances) converge on the same outcome (configs/project.local.yaml, `target.adverse_outcome_rationale`). No AOP-Wiki AOP exists for opioid-induced respiratory depression; this is a finding, not a gap in the work (metadata.known_gaps). The 42 selected substances come from 320 unique INCB compounds, narrowed to 251 in ChEMBL and then to 42 after structure and filter criteria (metadata.counts).

**Table 1. substance classes among the 42 selected substances.**

| drug_class | n |
|---|---|
| benzodiazepine | 15 |
| stimulant | 8 |
| sedative_other | 7 |
| barbiturate | 5 |
| opioid | 5 |
| dissociative | 1 |
| other | 1 |

Source: `experiment/results/` (chemicals_summary); counts from `experiment/results/run_metadata.json`.

## 2. Databases used

**Table 2. databases used, the question each answered, records extracted, output file, and access date.**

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
| STRING | Are the target proteins of substances converging on respiratory depression functionally associated with each other? | 33 | data/raw/string_network_20261215.csv | 2026-12-15 |
| STRING | Which of those associations are supported by physical-complex evidence? | 29 | data/raw/string_physical_20261215.csv | 2026-12-15 |
| STRING | Which STRING protein does each queried gene name resolve to? | 18 | data/raw/string_lookup_20261215.csv | 2026-12-15 |
| ClinicalTrials.gov | Under which conditions is each substance registered for study in humans? | 5709 | data/raw/ctgov_studies_20261215.csv | 2026-12-15 |
| ClinicalTrials.gov | Does each substance appear in the registry, and in how many studies? | 42 | data/raw/ctgov_lookup_20261215.csv | 2026-12-15 |

ChEMBL supplied substance identity, target identity, and binding/functional activity data; UniProt supplied gene symbols, species, and pathway membership; CTD supplied gene–disease and chemical–disease associations; ClinPGx supplied variant annotations; Reactome supplied pathway participation; STRING supplied functional association queries; ClinicalTrials.gov supplied registry conditions. ChEMBL cannot support the pharmacokinetic layer because it records what a substance acts on, not what metabolises it; that layer was replaced by ClinPGx variant annotations and CTD gene records (see `experiment/results/run_metadata.json`, `known_gaps`).

## 3. Linking method

The dataset is built as a substance node with four separate branches, each recorded by a different database. No edge joins a pathway to an adverse outcome, so the pathway branch does not reach the outcome. The four link types are listed in Table 1.

**Table 3. every kind of link in the dataset, with the database, relation, and join key for each.**

| from_type | to_type | n_edges | source_db | join_key | example_relations |
|---|---|---|---|---|---|
| substance | protein | 3194 | ChEMBL | InChIKey -> ChEMBL ID -> UniProt acc. | agonist; antagonist; binds |
| protein | pathway | 509 | Reactome (via UniProt xrefs) | UniProt acc. -> Reactome stable ID | participates_in |
| substance | variant | 489 | (this analysis) |  | pharmacogenomic_annotation |
| substance | psychiatric_outcome | 338 | (this analysis) |  | marker_or_mechanism |
| substance | pk_gene | 139 | CTD + ClinPGx | CAS / name -> gene symbol | Metabolism/PK; affects^binding/affects^metabolic processing; affects^chemical synthesis/affects^metabolic processing |
| substance | adverse_outcome | 53 | CTD | CAS -> MeSH ChemicalID -> MeSH disease | marker_or_mechanism |

The substance box is the only point where all four branches meet. Figure 1 shows the same structure as a link map, with the missing pathway-to-outcome link drawn as a dashed red arrow labelled "0 edges" (`experiment/figures/fig6_link_map.png`). The bipartite target network in Figure 2 (`experiment/figures/fig1_target_network.png`) shows only the substance-to-protein branch, with no pathways or adverse outcomes and no dashed edges.

**Table 4. mapping audit: each stage, join key, input and output counts, and reason for loss.**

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

Filters in `experiment/results/run_metadata.json` are: pChEMBL minimum 6.0; assay types B (binding) and F (functional) kept; PUBCHEM_BIOASSAY qHTS mass screens excluded; protein test requires a UniProt mapping in `chembl_uniprot_mapping.txt`; adverse-outcome evidence requires CTD DirectEvidence == marker/mechanism. Each filter removes a specific class of record: low-potency or non-binding assays, mass-screen hits without a defined target, proteins that cannot be placed in the Reactome branch, and therapeutic CTD rows that would invert the direction of the claim.

Species policy: the primary species is *Homo sapiens*. Rat, mouse, and guinea pig records are kept but stored separately and are not merged into the human layer. Species names were normalised by lowercasing and stripping parentheses; "human" and "Homo sapiens (Human)" were collapsed to one spelling.

**Figure 1.** A link map, not a network of individual nodes. Source: experiment/figures/fig6_link_map.png
## 4. Results: network and candidate combinations

The network contains 860 nodes and 4,722 edges (experiment/results/run_metadata.json). The node breakdown is 40 substance, 211 protein, 255 pathway, 20 pk_gene, 28 psychiatric_outcome, 293 variant, and 13 adverse_outcome. Of the 4,722 edges, 2,887 carry a measured activity value (db_recorded_quantitative) and 1,835 are qualitative mechanism or pathway records (db_recorded_qualitative). Among human substance pairs, 589 share at least one node, 55 share at least one specific target gene, 439 cross a drug-class boundary, and 8 cross-class pairs also share a specific target.

**Table 5. first 6 of 589 human substance pairs, ranked by shared adverse outcomes, then shared PK genes, then shared specific target genes (sample, not the full set). Source: experiment/results/pair_scores.csv.**

| substance_a | substance_b | class_a | class_b | shared_adverse_outcomes | shared_pk | shared_genes_specific | shared_genes_group |
|---|---|---|---|---|---|---|---|
| DIAZEPAM | MIDAZOLAM | benzodiazepine | benzodiazepine | 4 | 1 | 0 | 16 |
| FENTANYL | MORPHINE | opioid | opioid | 3 | 2 | 3 | 0 |
| FENTANYL | MIDAZOLAM | opioid | benzodiazepine | 3 | 2 | 0 | 0 |
| CLONAZEPAM | MORPHINE | benzodiazepine | opioid | 3 | 0 | 0 | 0 |
| CLONAZEPAM | PHENOBARBITAL | benzodiazepine | barbiturate | 3 | 0 | 0 | 0 |
| COCAINE | DIAZEPAM | stimulant | benzodiazepine | 3 | 0 | 0 | 0 |

**Figure 2.** bipartite target network: 29 substances (left, grouped and coloured by drug class) against 24 proteins (right, ordered by number of drug classes touching them, count in brackets). Cream squares are proteins touched by 2+ classes (15 of them); white squares by one. Edges to a cross-class protein use the substance's class colour, within-class edges pale grey. CYP3A4 and CYP2C19 each touch 4 classes and sit at the top. This figure shows targets only, not pathways or adverse outcomes, and has no dashed edges. Source: experiment/figures/fig1_target_network.png, produced by experiment/make_figures.py.

**Figure 3.** substance × substance heatmap of shared target genes among the 20 substances that have any. It is a substance × substance matrix, not substance × protein. Source: experiment/figures/fig2_pair_heatmap.png, produced by experiment/make_figures.py.

The key finding is that counting shared target proteins misses pairs that reach the same adverse outcome by different routes. Of the 63 human substance pairs that share at least one respiratory adverse outcome in CTD, 48 (76%) share zero target proteins at either the specific or the group level under this analysis's filters (human records, pChEMBL ≥ 6.0, assay type B or F). Ranking pairs by shared targets alone places them last. They become visible only when outcome convergence and shared pharmacokinetic genes are counted as separate layers. The example pair is FENTANYL + MIDAZOLAM, with shared_target_genes = 0, shared_adverse_outcomes = 3, and shared_pk_genes = 2 (experiment/results/run_metadata.json, key_finding).

**Table 6. first 6 of 48 human substance pairs that share at least one adverse outcome while sharing zero target genes (neither specific nor group-level). Ordered by shared adverse outcomes, descending. Sample, not the full set. Source: experiment/results/pair_scores.csv.**

| substance_a | substance_b | class_a | class_b | shared_adverse_outcomes | shared_pk |
|---|---|---|---|---|---|
| FENTANYL | MIDAZOLAM | opioid | benzodiazepine | 3 | 2 |
| CLONAZEPAM | MORPHINE | benzodiazepine | opioid | 3 | 0 |
| CLONAZEPAM | PHENOBARBITAL | benzodiazepine | barbiturate | 3 | 0 |
| COCAINE | DIAZEPAM | stimulant | benzodiazepine | 3 | 0 |
| COCAINE | MIDAZOLAM | stimulant | benzodiazepine | 3 | 0 |
| COCAINE | MORPHINE | stimulant | opioid | 3 | 0 |

Layer scores are reported separately and never summed. Shared adverse outcome is co-annotation in CTD, not evidence of synergy; no mixture experiment was performed. Sharing a pharmacokinetic gene is a shared annotation, not an observed pharmacokinetic interaction. Zero shared targets is a statement about this filtered dataset, not about biology: a target absent from ChEMBL under these filters is not thereby absent in vivo.

### Robustness of the zero-target count

The 48 zero-target pairs include both narrow MeSH terms such as Apnea and broad ones such as Respiratory Tract Diseases. The table below re-counts the zero-target pairs after removing the broad categories.

**Table 7. sensitivity of the zero-target pair count to MeSH category breadth. Source: experiment/results/s11_sensitivity.csv, produced by experiment/build_link_map.py.**

| condition | pairs_zero_target | of_which_cross_class | conclusion_holds |
|---|---|---|---|
| baseline: any shared adverse outcome | 48 | 45 | yes |
| exclude the 5 broad MeSH categories | 48 | 45 | yes |
| Apnea or Respiratory Insufficiency only | 48 | 45 | yes |
| Apnea only (narrowest single term) | 27 | 27 | yes |

The count holds when every broad MeSH category is removed; only the narrowest single term (Apnea alone) reduces it.

This analysis does not establish that benzodiazepine-opioid co-prescription carries a higher absolute risk than either drug alone; that risk is reported by external literature (literature_refs.csv R5: Domzaridou 2023, weighted RR 1.45, 95% CI 1.26-1.67) and is not derived here. It does not establish synergy, because no mixture experiment was performed. It does not establish that a shared pharmacokinetic gene produces a pharmacokinetic interaction. It does not establish that a target absent from this filtered ChEMBL set is absent in vivo.
## 5. Searching from the outcome

This section reports the second search direction: starting from the respiratory adverse outcome and working back to the proteins those substances bind.

**Table 8. First 6 of 19 proteins reached outcome-first, ordered by number of converging substances descending.**

| gene_symbol | n_converging_substances | n_drug_classes | drug_classes |
|---|---|---|---|
| OPRM1 | 4 | 1 | opioid |
| GABRA1 | 2 | 1 | benzodiazepine |
| GABRA2 | 2 | 1 | benzodiazepine |
| GABRA3 | 2 | 1 | benzodiazepine |
| GABRA5 | 2 | 1 | benzodiazepine |
| GABRB3 | 2 | 1 | benzodiazepine |

Every human specific protein reached is bound by one drug class only. No protein bridges benzodiazepines and opioids. This outcome-first direction reaches the same conclusion as the target-first direction by an independent route.

Limit: this reverses links already collected from the 42-substance set. CTD was not re-queried by disease, so substances outside that set cannot appear.

**Figure 4.** Two panels. LEFT: outcome-first search result; one horizontal bar per protein, bar length = how many of the 13 substances CTD records for a respiratory outcome bind it, bars coloured by drug class; every bar is a single colour, showing no protein is reached by more than one drug class. RIGHT: one bar per selected substance, length = edges carrying a numeric activity value on a symlog scale, coloured by data status; substance labels are coloured by status too; bars of length zero show no colour; '1*' means records exist but none carry a numeric value above the cut, 'ID?' means identity unresolved, and neither means the substance is inactive. Source: `experiment/figures/fig7_two_directions.png`.

## 6. An independent check in a protein association network

If the converging substances hit different proteins that are nevertheless functionally linked, the two initiating events would not be separate. STRING v12.5 (Homo sapiens, 9606, full network, combined score ≥ 0.700, no added nodes) was queried once, and nowhere else in this report uses it.

**Table 9. STRING associations among the 18 resolved target proteins, by whether the edge crosses a drug class.**

| edges_cross_drug_class | strongest_support | n_edges | n_also_in_physical_subnetwork |
|---|---|---|---|
| no | experimental_or_curated | 29 | 29 |
| yes | text_mining_only | 4 | 0 |

Settings, result, and reading are taken from the analysis record. Of 33 associations among the 18 resolved proteins, 28 are between benzodiazepine targets and 1 is between opioid targets. Four edges cross a drug class, and all four are carried by the text-mining channel alone, with no experimental and no curated-database support; none survives in the physical subnetwork. No association links a GABA-A subunit to an opioid receptor at this threshold. A text-mining edge records that two names co-appear in papers; drugs of abuse are studied together, so a co-mention edge between them is expected and is not mechanistic evidence. Treating it as such would be circular. STRING therefore supports, by an independent route, the reading that the two initiating events are separate.

**Not claimed:** an absent edge at 0.700 means no high-confidence association is recorded, not that the proteins are unrelated. A STRING edge is an association, not binding. OPRK1 could not be resolved to a STRING identifier (tried OPRK1;P41145;ENSP00000265572;KOR;OPRK) and is absent from this network by search, not by biology.

**Figure 5.** experiment/figures/fig8_string_network.png — STRING v12.5 network of the 18 resolved target proteins, coloured by drug class, with solid lines for experimental or curated-database support and dashed lines for text-mining co-mention alone; every red line crossing a drug class is dashed, and OPRK1 is drawn outside the ring with a dashed outline because it could not be resolved to a STRING identifier.

## 7. Psychiatric association

Psychiatric outcomes and pharmacogenomic variants are node types in the same network, joined to substances by the same evidence-table rules as every other edge. The network contains 28 psychiatric outcome nodes and 293 variant nodes. These enter the shared-node count: 474 human pairs share at least one psychiatric outcome and 36 share at least one variant allele. These counts are kept in their own columns and are never added to the respiratory-outcome count; a shared psychiatric annotation is a different claim from a shared respiratory outcome. Adding these two node types raised the number of human pairs sharing any node from 351 to 589.

**Table 10. Psychiatric outcomes by number of substances CTD records them for (first 6 of 28, ordered by distinct substances descending). Source: `experiment/results/` (s10_summary).**

| psychiatric_outcome | n_substances | n_drug_classes | n_association_rows |
|---|---|---|---|
| Substance Withdrawal Syndrome | 29 | 5 | 65 |
| Hallucinations | 18 | 4 | 20 |
| Substance-Related Disorders | 17 | 5 | 28 |
| Cognition Disorders | 17 | 5 | 27 |
| Psychoses, Substance-Induced | 15 | 5 | 23 |
| Memory Disorders | 14 | 4 | 24 |

Substance Withdrawal Syndrome is recorded for the most substances (29) and spans all five drug classes. Hallucinations, cognition disorders, and memory disorders appear across classes without a single class dominating. Of 338 association rows, 117 were excluded because their DirectEvidence was 'therapeutic' rather than 'marker' or 'mechanism'; including them would invert the direction of the claim, since a therapeutic relationship is not an adverse outcome. A CTD association count reflects how much a substance has been studied, not patient incidence or risk.

**Figure 6.** Substance × disease presence matrix for the 14 most frequent psychiatric or cognitive outcomes; filled cells are coloured by the substance's drug class, empty cells are pale grey, rows are grouped by class, and therapeutic rows were excluded. Source: `experiment/figures/fig4_psychiatric.png`.

## 8. A second source for the psychiatric signal

ClinicalTrials.gov is a registry used nowhere else in this report. It is placed beside the CTD evidence of the previous section to show that the two sources answer different questions. CTD records psychiatric terms a substance is associated with in papers; the registry lists psychiatric conditions sponsors chose to study. The overlap is the set of terms a registered study also lists.

**Table 11. first 6 of 17 substances whose CTD psychiatric terms are also studied in a registered trial, ordered by the number of CTD terms a registered study also lists, descending.**

| input_name | ctd_psychiatric_terms | registry_psychiatric_conditions | ctd_terms_corroborated_by_a_study | example_corroborated_term |
|---|---|---|---|---|
| COCAINE | 16 | 40 | 10 | delirium |
| LORAZEPAM | 12 | 50 | 8 | delirium |
| METHYLPHENIDATE | 13 | 45 | 8 | sleep bruxism |
| AMFETAMINE | 12 | 30 | 7 | schizophrenia |
| DEXAMFETAMINE | 12 | 26 | 7 | bipolar disorder |
| MORPHINE | 14 | 30 | 5 | delirium |

This table is a sample of the first 6 of 17 substances; it is not the full set. Of 3,694 completed studies retrieved, 2,499 (68%) have posted no results. Completion and posted results are separate fields, so a completed study on its own supports no statement about an effect in either direction.

A condition listed by a registered study is NOT evidence that the substance causes it: the drug may be the treatment under test, or the study may simply enrol that population.

**Table 12. registry retrieval caveats.**

| statement | value | reading |
|---|---|---|
| Studies retrieved | 5709 | Rows returned by an intervention-field query, not a free-text search. |
| Substances with at least one registered study | 36 of 42 | Six substances return zero studies. That is registry coverage, not evidence of safety or of disuse. |
| Substances whose result set hit the retrieval cap | 5 | Capped at 600 rows each. Counts above the cap are reported from the registry total, and the retrieved rows for those substances are a subset. |
| Completed studies | 3694 | Completed is a status field. |
| Completed studies with no posted results | 2499 of 3694 (68%) | Completion and posted results are separate fields. A completed study with no posted results supports no statement about an effect, in either direction. |

**Figure 7.** Paired horizontal bars per substance: blue counts distinct CTD psychiatric terms in the adverse direction, gold counts distinct psychiatric conditions listed by registered studies; the red label gives how many CTD terms a registered study also lists. The two bars answer different questions and are not two measurements of one quantity. Source: `experiment/figures/fig9_two_sources.png`.

## 9. Inter-individual variability

**Table 13. Pharmacogenomic annotations from ClinPGx, first 6 of 117 unique drug-gene associations, ordered by evidence level (strongest first).**

| input_name | gene_symbol | best_level_of_evidence | n_annotation_rows | annotation_types |
|---|---|---|---|---|
| CODEINE | CYP2D6 | 1A | 5 | Efficacy;Metabolism/PK;Toxicity |
| CLOBAZAM | CYP2C19 | 2A | 3 | Dosage;Efficacy;Metabolism/PK |
| FENTANYL | CYP3A4 | 2A | 5 | Dosage;Efficacy;Metabolism/PK |
| OXYCODONE | CYP2D6 | 2A | 4 | Efficacy;Metabolism/PK;Toxicity |
| ALPRAZOLAM | CYP3A4 | 3 | 3 | Efficacy;Metabolism/PK;Toxicity |
| AMFETAMINE | IPCEF1 | 3 | 1 | Other |

The pharmacogenomic layer is a node type in the same network as the pharmacodynamic and disease layers, joined by the same evidence-table rules (integration_note; `experiment/results/s10_pharmacogenomics.csv`). Variant-allele nodes number 293; 36 human pairs share at least one variant allele. These counts are kept in their own columns and are not added to the respiratory-outcome count.

The strongest annotation is CODEINE and CYP2D6 at evidence level 1A (Toxicity) (ClinPGx; `experiment/results/s10_pharmacogenomics.csv`). CYP2D6 ultrarapid metabolisers convert codeine to morphine faster, so a normal dose produces higher morphine exposure (Crews et al. 2021; Crews et al. 2014). The resulting respiratory depression is the same adverse outcome selected for this project, so a substance-by-genotype combination reaches the same endpoint as the pharmacodynamic convergence on GABA-A and opioid receptors. This is an interpretation of the annotation, not a separate ClinPGx record.

Most annotations are level 3 or 4 (184 and 19 rows respectively). A low-level annotation is a ClinPGx record, not a clinical conclusion; the layer does not support a graded claim from these rows. Figure 8 shows the gene-level distribution of evidence levels.

**Figure 8.** Genes with ClinPGx annotations, stacked by evidence level, sorted so that genes with high-level (1A/2A) annotations come first. Source: `experiment/figures/fig5_pharmacogenomics.png`.

## 10. Attempts, mistakes and improvements

**Table 14. Eight instructive attempts, mistakes, and improvements (source: `experiment/attempt_log.md`).**

| What was tried | What happened | What it taught | What changed |
|---|---|---|---|
| Counted shared target genes to rank substance pairs (no filter) | Benzodiazepine 9 substances appeared to share the κ-opioid receptor; the underlying record was one broad screening hit with AC50 1.2–20 µM, weak non-specific binding | Counting shared nodes alone creates false links; measurement strength and assay type must be checked | Applied `pchembl>=6` (1 µM or tighter) plus `assay_type in (B,F)`; recorded the rationale in `docs/analysis_decisions.md` |
| Used `target_pref_name` values directly as nodes | The column contained `Unchecked` (162), `Rattus norvegicus` (39), `Albumin`, `Prelamin-A/C` — not all are protein targets | A database field name does not guarantee its content; inspect the value distribution before using it as a node | Built an exclusion list with reasons; later replaced it with the structural rule "no UniProt mapping → not a protein" |
| Identified PK proteins with the regex `SLC[0-9]*A` | `SLC6A2/3/4` were classified as PK, but they are norepinephrine/dopamine/serotonin transporters — pharmacologic targets of stimulants, not clearance routes | Gene family names do not encode function; SLC subfamilies do very different things | Restricted PK proteins to `SLCO` and `SLC22A` only |
| Wrote the regex as `^(CYP[0-9]\|...)$` | `CYP3A4` was missed; the pattern matched only "CYP3" and the `$` anchor required the string to end there, so PK pairs came out as 0 | When anchoring with `$`, confirm the pattern covers the whole string | Changed to `CYP\d+[A-Z]*\d*`; verified directly on 8 representative genes |
| Treated all CTD respiratory disease associations as adverse evidence | Rows with `DirectEvidence=therapeutic` were mixed in; `FENTANYL + Apnea` was also recorded as a therapeutic relationship (neonatal context) | The same substance–disease pair can carry opposite relationship directions | Used only `marker/mechanism`; excluded 728 rows overall and 5 from respiratory disease, with reasons recorded |
| Aggregated ClinPGx annotation rows by count only | `OPRM1` ranked first with 29 rows, all Level 3 (low); `CYP2D6` had 13 rows but 3 were Level 1A | Annotation count and evidence strength are different; ranking by count puts weak evidence on top | Drew the figure as a stacked bar by evidence level and sorted by high-level (1A/2A) count first |
| Tried to use AOP 646 as evidence | Its author status read `Under development: Not open for comment. Do not cite` | Check the usable status of a source before citing it as evidence | Made the script auto-determine a `citable` column; AOP entries marked `no` are used only for structure description |
| Counted annotation rows as independent evidence (W12-2) | The report said 209 rows, but the same (drug, gene) has one row per phenotype category; `CODEINE × CYP2D6` Level 1A is one association across three rows | ClinPGx records should not be summed as independent observations | Counted unique drug–gene associations (117) instead of rows (209); used association counts when citing evidence and row counts only when describing the table |

The most instructive pattern is that a wrong result was produced by a plausible shortcut — counting, regex, or field reuse — and then caught by inspecting the underlying records rather than by trusting the summary number.

## 11. Limitations and what is not shown

**Table 15. mapping audit, each stage and how many records were lost.**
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

Source: `experiment/results/mapping_audit.csv`.

**Table 16. data status and edge counts for substances with thin coverage.**
| substance | data_status | quantitative_edges | qualitative_edges |
|---|---|---|---|
| AMOBARBITAL | 1* | 0 | 1 |
| BUTALBITAL | 1* | 0 | 16 |
| CARISOPRODOL | 1* | 0 | 8 |
| ETHINAMATE | ID? | 0 | 0 |
| GLUTETHIMIDE | 1* | 0 | 18 |
| MEPROBAMATE | 1* | 0 | 22 |
| METHAQUALONE | 1* | 0 | 16 |
| METHYPRYLON | 1* | 0 | 16 |
| NIMETAZEPAM | 1* | 0 | 1 |
| PENTOBARBITAL | 1* | 0 | 22 |
| PHENOBARBITAL | 1* | 0 | 25 |
| PHENTERMINE | 1* | 0 | 10 |
| SECOBARBITAL | ID? | 0 | 0 |

Source: `experiment/results/coverage_table.csv`. `1*` means records exist but none carry a numeric value above the pChEMBL cut; it is not evidence that the substance is inactive. `ID?` means identity or search was unresolved at collection time. Neither status means the substance does not act on these targets.

- No AOP exists in AOP-Wiki for opioid-induced respiratory depression; KE 1425 belongs to AOPs whose outcome is Analgesia (therapeutic) (`docs/ao_candidate_survey.md`, `scripts/05_fetch_aopwiki.py`).
- ChEMBL cannot support the pharmacokinetic layer: it records what a substance acts on, not what metabolises it.
- ETHINAMATE (CHEMBL1576) failed to collect during a ChEMBL outage; SECOBARBITAL also has no surviving edge. Both are marked ID?.
- The quantitative layer is systematically thin for barbiturates and older sedatives. 11 of 42 substances (AMOBARBITAL, BUTALBITAL, PHENOBARBITAL, PENTOBARBITAL, METHAQUALONE, GLUTETHIMIDE, MEPROBAMATE, METHYPRYLON, CARISOPRODOL, NIMETAZEPAM, PHENTERMINE) have records but no numeric activity above the pChEMBL cut. This is a gap in ChEMBL coverage of older drugs, not evidence that they do not act on these targets. It means the GABA-A side of the quantitative network is represented mainly by benzodiazepines.
- ClinPGx annotation rows are not independent observations: 209 rows collapse to 117 unique drug-gene associations, because the same association is split across phenotype categories (CODEINE x CYP2D6 appears as Metabolism/PK, Toxicity and Efficacy). All records are clinical annotations; no guideline or variant-annotation records are mixed in.
- Most ClinPGx annotations are Level 3 (low).
- CTD associations reflect how much a substance has been studied, not how dangerous it is.
- Binding-only measurements (assay type B) are not evidence of inhibition or activation; they are recorded as `binds`.
- Mixture toxicity was never measured in this project. Shared adverse outcomes are co-annotation in CTD, not evidence of synergy.
- Species are not uniform: secondary species (rat, mouse, guinea pig) are kept separately and are not merged into the human network.
- A STRING edge is an association, not binding; an absent edge at combined score >= 0.700 means no high-confidence association is recorded, not that the proteins are unrelated. OPRK1 could not be resolved to a STRING identifier and is absent from that network by search, not by biology.

## 12. References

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
