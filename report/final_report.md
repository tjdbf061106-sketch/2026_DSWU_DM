# Mixture Neurotoxicity Report: Respiratory Depression from GABA-A and Mu-Opioid Convergence

DSWU Data Mining 2026 Final Project · 2026-12-15

This report asks whether shared molecular targets alone can rank substance pairs by their potential to converge on respiratory depression secondary to CNS depression. Counting shared target proteins misses pairs that reach the same adverse outcome by different routes: of the 63 human substance pairs that share at least one respiratory adverse outcome in CTD, 48 (76%) share zero target proteins under this analysis's filters, and the FENTANYL + MIDAZOLAM pair shares 0 target genes, 3 adverse outcomes, and 2 pharmacokinetic genes. A third route reaches the same outcome through individual genotype, where CODEINE and CYP2D6 are annotated at ClinPGx evidence level 1A and ultrarapid metabolisers convert codeine to morphine faster. These are hypotheses from shared nodes; no mixture experiment was performed, and layer scores are reported separately and never summed.

## 1. Scope and target adverse outcome

The target adverse outcome is **respiratory depression secondary to CNS depression** (Homo sapiens). It was chosen from the data rather than from an AOP-Wiki ID because two initiating events in the selected substance set converge on the same outcome: **GABA-A positive allosteric modulation** (20 substances) and **mu-opioid receptor agonism** (5 substances). The convergence of these two mechanisms on one adverse outcome is the rationale recorded in the project configuration (`configs/project.local.yaml`, `target.rationale`).

The substance set is 42 selected substances, drawn from 320 unique INCB compounds (251 of which are in ChEMBL). The narrowing steps are recorded in `experiment/results/run_metadata.json`: 33 compounds were excluded for having no structure, leaving 251 in ChEMBL, and 42 were selected under the filters `pchembl_min = 6.0`, assay types B (binding) and F (functional), and exclusion of `PUBCHEM_BIOASSAY` (qHTS mass screening). The 42 substances span benzodiazepine (15), stimulant (8), sedative_other (7), barbiturate (5), opioid (5), dissociative (1), and other (1) (`data/sources_manifest.csv` and the chemicals summary).

No AOP-Wiki AOP exists for opioid-induced respiratory depression. This is recorded as a finding, not a gap in the work: `run_metadata.json` lists it under `known_gaps` as "No AOP exists in AOP-Wiki for opioid-induced respiratory depression; KE 1425 belongs to AOPs whose outcome is Analgesia (therapeutic)." The absence of an AOP-Wiki entry for this outcome is therefore stated as a result of the survey, and AOP-Wiki is not used as a source of evidence for this outcome.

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

ChEMBL supplied substance coverage and target-to-protein/gene mapping; UniProt supplied gene symbols, species and pathway membership; ClinPGx supplied variant annotations and substance presence; CTD supplied gene–substance interactions and disease associations; Reactome supplied pathway participation. ChEMBL could not support the pharmacokinetic layer because it records what a substance acts on, not what metabolises it; that layer was instead built from ClinPGx variant annotations and CTD gene–substance associations (see `experiment/results/run_metadata.json`, `known_gaps`).

## 3. Linking method

The dataset contains four kinds of link, each recorded by a different database and joined by a different key. They all meet at the substance node; no single identifier chain runs continuously from substance to adverse outcome.

**Table 1. Relation types in the dataset (reproduced from `experiment/results/evidence_table.csv` and `experiment/results/pair_scores.csv`).**

| from_type | to_type | n_edges | source_db | join_key | example_relations |
|---|---|---|---|---|---|
| substance | protein | 3194 | ChEMBL | InChIKey -> ChEMBL ID -> UniProt acc. | agonist; antagonist; binds |
| protein | pathway | 509 | Reactome (via UniProt xrefs) | UniProt acc. -> Reactome stable ID | participates_in |
| substance | variant | 489 | (this analysis) |  | pharmacogenomic_annotation |
| substance | psychiatric_outcome | 338 | (this analysis) |  | marker_or_mechanism |
| substance | pk_gene | 139 | CTD + ClinPGx | CAS / name -> gene symbol | Metabolism/PK; affects^binding/affects^metabolic processing; affects^chemical synthesis/affects^metabolic processing |
| substance | adverse_outcome | 53 | CTD | CAS -> MeSH ChemicalID -> MeSH disease | marker_or_mechanism |

The structure is a substance node with four separate branches. ChEMBL records substance–protein links; Reactome records protein–pathway links through UniProt cross-references; CTD and ClinPGx record substance–pk_gene links; CTD records substance–adverse_outcome links directly. The pathway branch stops at the protein layer: there is no edge from a pathway to an adverse outcome, so the pathway branch does not reach the outcome. The adverse-outcome layer is attached directly to the substance by CTD, not via the pathway branch.

**Table 2. Mapping audit (reproduced from `experiment/results/mapping_audit.csv`).**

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

**Filters.** The filters in `configs/project.local.yaml` and `experiment/results/run_metadata.json` are: pChEMBL >= 6.0; assay types B (binding) and F (functional) only; exclusion of PUBCHEM_BIOASSAY qHTS mass screens; a protein must have a UniProt mapping in `chembl_uniprot_mapping.txt`; and CTD records must have DirectEvidence == marker/mechanism. Each filter removes a specific source of noise: the pChEMBL and assay-type filters drop weak or non-binding measurements; the PUBCHEM_BIOASSAY exclusion removes high-throughput screens without a defined target; the UniProt mapping requirement keeps only proteins that can be linked to Reactome; the CTD DirectEvidence filter removes therapeutic associations, which would invert the direction of the claim.

**Species policy.** The primary species is *Homo sapiens*. Rat, mouse, and guinea pig records are kept but separated, so a link recorded in rat is not counted as a human link. Species names were normalised by lowercasing and stripping parentheses, which merged the split spellings "human" and "Homo sapiens (Human)" without losing rows.

**Figure 1.** Link map (`experiment/figures/fig6_link_map.png`).** Five boxes, one per node type, each with its identifier and node count. Four solid black arrows are the four kinds of link that exist, each labelled with the database, the relation, and the join key. One dashed red arrow runs from Pathway to Adverse outcome and is labelled "0 edges": it marks a link the project does not have. The substance box is the only point where all four branches meet.

The substance–protein layer is shown separately as a bipartite diagram in `experiment/figures/fig1_target_network.png`, with 29 substances grouped by drug class on the left and 24 proteins ordered by the number of drug classes that touch them on the right. It does not show pathways or adverse outcomes.
## 4. Results: network and candidate combinations

The network contains 860 nodes and 4,722 edges, built on 2026-12-15 by `experiment/build_network.py`. The node breakdown is 40 substance, 211 protein, 255 pathway (Reactome), 20 pk_gene, 28 psychiatric_outcome, 293 variant, and 13 adverse_outcome. Of the 4,722 edges, 2,887 carry a measured activity value (`db_recorded_quantitative`) and 1,835 are qualitative mechanism or pathway records (`db_recorded_qualitative`). Under the human-species filter, 589 substance pairs share at least one node, and 55 pairs share at least one specific target gene. Of the 589 pairs, 439 cross a drug-class boundary, and only 8 of those also share a specific target.

**Figure 2.** Bipartite substance–protein diagram, 29 substances in the left column grouped and coloured by drug class, 24 proteins in the right column ordered by how many drug classes touch them (count in brackets); cream-filled squares are proteins touched by two or more drug classes (15 of them), white squares by one; edges to a cross-class protein are drawn in the substance's class colour, within-class edges in pale grey; CYP3A4 and CYP2C19 each touch 4 drug classes and sit at the top; does not show pathways or adverse outcomes and has no dashed edges. Source: `experiment/figures/fig1_target_network.png`.

**Figure 3.** Substance × substance heatmap of shared target genes among the 20 substances that have any; not substance × protein. Source: `experiment/figures/fig2_pair_heatmap.png`.

**Figure 4.** Horizontal bar chart, one bar per substance (40 bars), split into measured activity (pchembl ≥ 6) and mechanism records with no potency value; log x-axis; not a breakdown by source database. Source: `experiment/figures/fig3_evidence_counts.png`.

Filters removed 351 records with pchembl < 6.0, 218 records whose target was not a protein (no UniProt mapping), 117 CTD psychiatric records that were therapeutic rather than adverse, 42 records whose assay type was neither binding nor functional, 11 qHTS mass-screening records, 5 CTD respiratory records that were therapeutic, and 3 mechanism records whose target was not a protein. The full filter counts are in `experiment/results/run_metadata.json`.

### Candidate combinations

Table 1 shows the first 10 of 589 human substance pairs, ranked. Rows are ordered by shared adverse outcomes first, then shared PK genes, then shared specific target genes. This is a sample, not the full set.

**Table 3. First 10 of 589 human substance pairs, ranked by shared adverse outcomes, then shared PK genes, then shared specific target genes. Source: `experiment/results/pair_scores.csv`.**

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

Table 2 shows the first 8 of 439 cross-class pairs, with the same ordering. This is a sample, not the full set.

**Table 4. First 8 of 439 cross-class pairs, ordered by shared adverse outcomes, then shared PK genes, then shared specific target genes. Source: `experiment/results/pair_scores.csv`.**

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

The top-ranked pair by shared specific targets is DIAZEPAM + TRIAZOLAM, which share 6 specific GABA-A subunit genes (GABRA1, GABRA2, GABRA3, GABRA5, GABRB3, GABRG2) and 16 group-level genes. FENTANYL + MORPHINE share 3 specific opioid receptor genes (OPRD1, OPRK1, OPRM1). DIAZEPAM + MIDAZOLAM share 0 specific targets but 16 group-level targets and 4 shared adverse outcomes.

### Key finding: target-based ranking misses outcome convergence

Of the 63 human substance pairs that share at least one respiratory adverse outcome in CTD, 48 (76%) share zero target proteins at either the specific or the group level under this analysis's filters (human records, pChEMBL ≥ 6.0, assay type B or F). Ranking pairs by shared targets alone places these 48 pairs last. They become visible only when outcome convergence and shared pharmacokinetic genes are counted as separate layers.

The example pair is FENTANYL + MIDAZOLAM. It shares 0 target genes, 3 shared adverse outcomes, and 2 shared PK genes. The benzodiazepine-opioid co-prescription carries a documented clinical risk that this target-based ranking does not reproduce; that risk is reported by external literature (literature_refs.csv R5: Domzaridou 2023, weighted RR 1.45, 95% CI 1.26–1.67) and is NOT derived from this analysis.

**Table 5. First 8 of 48 human substance pairs that share at least one adverse outcome while sharing zero target genes (neither specific nor group-level), ordered by shared adverse outcomes descending. This is a sample, not the full set. Source: `experiment/results/pair_scores.csv`.**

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

### Layer scores are reported separately and never summed

Each row in `pair_scores.csv` is `evidence_type = analyst_inferred` and `line_style = dashed`. Shared target gene counts, shared adverse outcome counts, and shared PK gene counts are reported as separate columns. They are not summed into a single interaction score. The reason is structural: ChEMBL records what a substance acts on, not what metabolises it, so the PK layer cannot be built from ChEMBL activity data and must come from a database that records substrate/inhibitor/inductor relationships directly. Sharing a pharmacokinetic gene is a shared annotation, not an observed pharmacokinetic interaction. Sharing an adverse outcome is co-annotation in CTD, not evidence of synergy; no mixture experiment was performed. Zero shared targets is a statement about this filtered dataset, not about biology: a target absent from ChEMBL under these filters is not thereby absent in vivo. This analysis did not compare absolute risk between combinations.

### Robustness of the zero-target count

The shared adverse outcomes in CTD include both narrow MeSH terms such as Apnea and broad ones such as Respiratory Tract Diseases. The table below re-counts the zero-target pairs after removing the broad categories, to test whether the 48-pair figure depends on how broadly the outcome is defined.

**Table 6. Sensitivity of the zero-target pair count to outcome definition. Source: `experiment/results/s11_sensitivity.csv`, produced by `experiment/build_link_map.py`.**

| condition | pairs_zero_target | of_which_cross_class | conclusion_holds |
|---|---|---|---|
| baseline: any shared adverse outcome | 48 | 45 | yes |
| exclude the 5 broad MeSH categories | 48 | 45 | yes |
| Apnea or Respiratory Insufficiency only | 48 | 45 | yes |
| Apnea only (narrowest single term) | 27 | 27 | yes |

The count barely moves: removing every broad MeSH category leaves the count unchanged at 48, and only the narrowest single term (Apnea alone) reduces it to 27. The conclusion that many outcome-sharing pairs have no shared target holds under all four definitions tested.
## 5. Psychiatric association

Psychiatric outcomes and pharmacogenomic variants are not a separate study. They are node types in the same network: 28 psychiatric outcome nodes and 293 variant nodes, joined to substances by the same evidence-table rules as every other edge. Because they are nodes, they enter the shared-node count: 474 human pairs share at least one psychiatric outcome and 36 share at least one variant allele. These counts are kept in their own columns and are never added to the respiratory-outcome count: a shared psychiatric annotation is a different claim from a shared respiratory outcome. Adding these two node types raised the number of human pairs sharing any node from 351 to 589.

CTD supplied 338 psychiatric association rows across 28 diseases and 33 substances. 117 rows were excluded because their DirectEvidence was `therapeutic` rather than `marker/mechanism`; mixing them would invert the direction of the claim, since a therapeutic relationship is not an adverse outcome. After exclusion, the remaining rows describe marker or mechanism associations.

Figure 5 shows the substance × disease presence matrix for the 14 most frequent psychiatric or cognitive outcomes, coloured by drug class. Substance Withdrawal Syndrome is the widest, with 29 substances and 65 association rows; Hallucinations, Cognition Disorders, and Memory Disorders appear across classes rather than within one.

A CTD association count reflects how much a substance has been studied, not patient incidence or risk. Cocaine, diazepam, and morphine rank high partly because they are well studied, not because they are the most hazardous.

**Figure 5.** Substance × disease presence matrix for the 14 most frequent psychiatric or cognitive outcomes, coloured by drug class; empty cells are pale grey. Therapeutic rows were excluded. Original file: `experiment/figures/fig4_psychiatric.png`.

## 6. Inter-individual variability

Variant alleles are node types in the same network, joined to substances by the same evidence-table rules as every other edge (integration_note; `experiment/results/s10_pharmacogenomics.csv`). The pharmacogenomic layer contains 209 annotation rows across 79 genes (ClinPGx). Of these, 3 rows are evidence level 1A, 3 rows are level 2A, 184 rows are level 3, and 19 rows are level 4. Because they are nodes, variant alleles enter the shared-node count: 36 human pairs share at least one variant allele (integration_note). These counts are kept in their own columns and are not added to the respiratory-outcome count.

The strongest annotation is CODEINE × CYP2D6 at evidence level 1A (Toxicity) (s10_summary; `experiment/results/s10_pharmacogenomics.csv`). CYP2D6 ultrarapid metabolisers convert codeine to morphine faster, so a normal dose produces higher morphine exposure (Crews et al., 2014; Crews et al., 2021). The result is respiratory depression — the adverse outcome selected for this project. This is a second route to the same outcome: not only do multiple substances converge on GABA-A or opioid targets, but a substance × genotype combination can also produce the same adverse outcome (s10_summary). The annotation itself is what ClinPGx recorded; that an ultrarapid metaboliser reaches a different outcome at a given dose is the interpretation drawn from it.

Most annotations are level 3 or 4. A low-level annotation is a record that the source database carries the annotation; it is not a clinical conclusion about a given person (s10_summary). Several genes carry annotations across multiple substances — for example ABCB1 and OPRM1 each appear with 6 substances, and CYP2D6 with 4 (s10_summary; `experiment/results/s10_pharmacogenomics.csv`). This breadth is a property of the annotation set, not a measured interaction.

Figure 6 shows genes with ClinPGx annotations as stacked bars by evidence level, sorted so that genes with high-level (1A/2A) annotations come first.

**Figure 6.** Genes with ClinPGx pharmacogenomic annotations, stacked by evidence level (1A/2A/3/4), sorted with high-level genes first. Source: `experiment/figures/fig5_pharmacogenomics.png`, generated by `experiment/make_figures.py`.

## 7. Attempts, mistakes and improvements

The table below summarizes the eight most instructive corrections from the project log. Entries were selected where a wrong result was produced and later caught, rather than steps that simply succeeded. The full log is in `experiment/attempt_log.md`.

| What was tried | What happened | What it taught | What changed |
|---|---|---|---|
| Count shared target proteins to rank substance pairs (no filter) | Benzodiazepines 9종 were reported to share the κ-opioid receptor; the underlying record was one broad screening hit with AC50 1.2–20 µM, a weak non-specific binding | Counting shared nodes alone creates false links; measurement potency and assay type must be checked | Applied `pchembl>=6` (1 µM or tighter) plus `assay_type in (B,F)`; rationale recorded in `docs/analysis_decisions.md` |
| Use `target_pref_name` directly as a node | The field contained `Unchecked` (162 rows), `Rattus norvegicus` (39), `Albumin`, `Prelamin-A/C` — values that are not targets | A database field name does not guarantee its content; inspect the value distribution before using it as a node | Built an exclusion list with reasons; later replaced it with the structural rule "no UniProt mapping ⇒ not a protein" |
| Identify pharmacokinetic proteins with the regex `SLC[0-9]*A` | SLC6A2/3/4 were classified as PK, but they are norepinephrine/dopamine/serotonin transporters — pharmacological targets of stimulants, not clearance pathways | A gene family name does not guarantee function; SLC has hundreds of subfamilies with unrelated roles | Restricted PK proteins to `SLCO` and `SLC22A` only |
| Write the PK regex as `^(CYP[0-9]\|...)$` | CYP3A4 was not matched; `CYP[0-9]` matches only "CYP3" and the `$` anchor required the string to end there, so PK pairs came out as 0 | When an anchor is added, the pattern must cover the whole string; a partial match silently drops valid genes | Changed to `CYP\d+[A-Z]*\d*` and verified against 8 representative genes |
| Treat all CTD respiratory disease associations as adverse evidence | Rows with `DirectEvidence=therapeutic` were mixed in; `FENTANYL + Apnea` was also recorded as a therapeutic relation (neonatal care context) | The same substance–disease pair can carry opposite relationship directions, the same class of trap as the AOP 10 GABA-A direction issue | Used only `marker/mechanism`; excluded 728 rows overall and 5 from respiratory disease, with reasons recorded |
| Rank inter-individual variability by annotation count alone | OPRM1 topped the list with 29 rows, all Level 3 (low); CYP2D6 had 13 rows but 3 at Level 1A | Annotation count and evidence strength are different; ranking by count pushes weak evidence to the top | Drew the figure as a stacked bar by evidence level and sorted by high-level (1A/2A) count first |
| Define blind pairs as "shared specific targets = 0" | 57 pairs were produced, conflicting with the 48 in `run_metadata.json`; the 9 extra pairs shared 16 GABA-A group targets (benzodiazepine–benzodiazepine and benzodiazepine–barbiturate pairs) | Group targets are still targets; "shares no targets" requires both specific and group counts to be 0 | Redefined the criterion as both specific and group equal to 0, restoring 48 and aligning the report with metadata |
| Hardcode "the most dangerous combination is invisible to shared-target counting" | The analysis never compared absolute risks across pairs; the danger of benzodiazepine + opioid comes from the FDA warning and external literature (R5), not from these data | A finding must stay within what the data support; clinical risk is attributed to its source, not inferred from shared-target counts | Reworded the core finding to "counting shared target proteins misses pairs that reach the same adverse outcome by different routes," marked four items as `not_claimed`, and attributed clinical risk to literature |

The log also records routine successes (cache structure, batched ChEMBL queries, identifier normalization, figure reproducibility fixes). Those are retained in `experiment/attempt_log.md` but are less instructive for a reader than the corrections above, so they are not repeated here.

## 8. Limitations and what is not shown

This section lists what the analysis cannot conclude from the repository's evidence files. It follows the gaps recorded in `experiment/results/run_metadata.json` and adds points required by the linking and scoring steps.

- **No AOP for the target adverse outcome in AOP-Wiki.** The chosen adverse outcome is respiratory depression secondary to CNS depression. AOP-Wiki has no AOP for opioid-induced respiratory depression; KE 1425 belongs to AOPs whose outcome is analgesia (therapeutic). This was checked in `docs/ao_candidate_survey.md` and `scripts/05_fetch_aopwiki.py`. AOP-Wiki records marked "Under development: Do not cite" are used only for network structure, not as evidence for conclusions.

- **ChEMBL cannot supply the pharmacokinetic layer.** ChEMBL records what a substance acts on, not what metabolises it. Shared pharmacokinetic genes therefore come from annotation overlap, not from a measured metabolic interaction. Sharing a pharmacokinetic gene is a shared annotation, not an observed pharmacokinetic interaction.

- **CTD association counts reflect study volume, not danger.** CTD associations reflect how much a substance has been studied, not how dangerous it is. A pair sharing a respiratory adverse outcome in CTD is co-annotated in CTD, not evidence of synergy. No mixture experiment was performed in this project.

- **Binding-only measurements are not evidence of inhibition.** Where only binding is recorded, the relation is written as "binds", not "inhibits" or "activates". Functional assay records (assay type F) are kept separately, but a binding record alone does not support an activation or inhibition claim.

- **Species mismatch is kept visible, not merged.** The primary species is *Homo sapiens*. Records from rat, mouse, and guinea pig are kept separately and are not folded into the human counts. Species and measurement conditions are stated per record in `experiment/results/evidence_table.csv`. Values without species, tissue, unit, or condition are marked "condition unknown" and excluded from conclusions.

- **Zero shared targets is a filtered-dataset statement, not a biological claim.** Of the 63 human substance pairs that share at least one respiratory adverse outcome in CTD, 48 share zero target proteins at either the specific or the group level under this analysis's filters (human records, pChEMBL ≥ 6.0, assay type B or F). Ranking pairs by shared targets alone places them last. This is a statement about this filtered dataset: a target absent from ChEMBL under these filters is not thereby absent in vivo.

- **Layer scores are reported separately and never summed.** Common nodes are counted on three separate layers: shared target genes, shared adverse outcomes, and shared pharmacokinetic genes. They are not added into a single score. The example pair FENTANYL + MIDAZOLAM shares 0 target genes, 3 adverse outcomes, and 2 pharmacokinetic genes under these filters; those numbers are reported as they are, not combined.

- **ClinPGx evidence is mostly low grade.** Most ClinPGx annotations are Level 3 (low). Conclusion does not rely on low-grade ClinPGx links; they are reported as recorded.

- **One substance failed to collect.** ETHINAMATE (CHEMBL1576) failed to collect during a ChEMBL outage. It is absent from the selected set for that reason.

- **What is not shown.** This analysis did not compare absolute risk between combinations. It did not measure mixture toxicity. It did not test whether shared nodes translate into a larger effect in vivo. Psychiatric association and inter-individual variability analyses were performed only where the repository contains the corresponding result files; where those files are absent, the section states that the analysis was not done rather than filling the gap.

## 9. References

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
