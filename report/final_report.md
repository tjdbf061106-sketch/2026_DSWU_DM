# Convergence on Respiratory Depression Without Shared Target Proteins: A Network Hypothesis from 42 CNS-Active Substances

DSWU Data Mining 2026 Final Project  
2026-12-16

This report asked whether 42 CNS-active substances converge on respiratory depression through shared molecular targets. Counting shared target proteins misses pairs that reach the same adverse outcome by different routes: of 63 human pairs sharing a respiratory outcome, 48 share zero target proteins, and FENTANYL + MIDAZOLAM share 0 targets, 3 adverse outcomes, and 2 pharmacokinetic genes. A third route reaches the same outcome through individual genotype, where CODEINE and CYP2D6 at ClinPGx evidence level 1A show ultrarapid metabolisers convert codeine to morphine faster. These are hypotheses from shared nodes; no mixture experiment was performed.

# GABA-A and mu-opioid convergence on respiratory depression: a target-first network of 42 CNS depressants

## 1. Scope and target adverse outcome

The target adverse outcome is respiratory depression secondary to CNS depression. It was chosen from the data because GABA-A positive allosteric modulation (20 substances) and mu-opioid receptor agonism (5 substances) converge on the same outcome, not from an AOP-Wiki ID. No AOP-Wiki AOP exists for opioid-induced respiratory depression; KE 1425 belongs to AOPs whose outcome is Analgesia. That absence is a finding, not a gap in the work.

The narrowing follows this order. 373 INCB table rows, of which 33 carry no usable structure, leave 320 unique compounds; 251 of those are in ChEMBL; the selection rule leaves 42. The 33 are excluded only at the first step.

**Table 1. substance counts by drug class among the 42 selected substances.**

| drug_class | n |
|---|---|
| benzodiazepine | 15 |
| stimulant | 8 |
| sedative_other | 7 |
| barbiturate | 5 |
| opioid | 5 |
| dissociative | 1 |
| other | 1 |

The two converging initiating events are GABA-A receptor positive allosteric modulation and mu-opioid receptor agonism.

**Table 2. candidate AOP skeleton assembled from this project's collected evidence.**

| step | level | event | source_db | n_records |
|---|---|---|---|---|
| MIE-1 | molecular | GABA-A receptor positive allosteric modulation | ChEMBL | 814 |
| MIE-2 | molecular | Mu-opioid receptor agonism | ChEMBL | 389 |
| KE-1 | cellular | Reduced neuronal excitability in respiratory centres |  | 0 |
| KE-2 | organ | Depressed central respiratory drive | PubMed | 2 |
| AO | individual | Respiratory depression | CTD | 53 |
| MODULATOR | individual | CYP2D6 ultrarapid metaboliser genotype (codeine to morphine) | ClinPGx | 1 |

This table is a candidate skeleton and a proposal, not an AOP this project established. KE-1, the cellular step, is empty: no database queried here records a cellular event, and although there are 509 protein-pathway edges there is no pathway-to-outcome edge, so the molecular steps do not reach the individual-level outcome. KE-2 rests on external literature only. Entering this skeleton in AOP-Wiki would require each key event relationship to be assessed for biological plausibility and empirical support, which was not done. Source file: `experiment/results/s18_aop_skeleton.csv`, produced by `experiment/build_aop_skeleton.py`.

**Figure 1.** candidate AOP skeleton diagram. Source path: `experiment/figures/fig11_aop_skeleton.png`.

## 2. Databases used

**Table 3. databases used, the question each answered, records extracted, output file, and access date.**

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

ChEMBL supplied substance coverage, target-to-protein/gene mapping, and binding/functional activity data. UniProt resolved proteins to gene symbols, species, and pathway membership. CTD supplied gene–disease and chemical–disease co-annotation. ClinPGx supplied variant annotations for metabolism, toxicity, and efficacy. STRING tested whether the converging target proteins are functionally associated. ClinicalTrials.gov supplied registered-study conditions.

ChEMBL could not support the pharmacokinetic layer because it records what a substance acts on, not what metabolises it; ClinPGx replaced that layer with variant annotations (data/sources_manifest.csv).

## 3. Linking method

The dataset is a substance node with four separate branches, each recorded by a different database. No edge joins a pathway to an adverse outcome, so the pathway branch does not reach the outcome.

**Table 4. every kind of link in the dataset.**

| from_type | to_type | n_edges | source_db | join_key | example_relations |
|---|---|---|---|---|---|
| substance | protein | 3194 | ChEMBL | InChIKey -> ChEMBL ID -> UniProt acc. | agonist; antagonist; binds |
| protein | pathway | 509 | Reactome (via UniProt xrefs) | UniProt acc. -> Reactome stable ID | participates_in |
| substance | variant | 489 | (this analysis) |  | pharmacogenomic_annotation |
| substance | psychiatric_outcome | 338 | (this analysis) |  | marker_or_mechanism |
| substance | pk_gene | 139 | CTD + ClinPGx | CAS / name -> gene symbol | Metabolism/PK; affects^binding/affects^metabolic processing; affects^chemical synthesis/affects^metabolic processing |
| substance | adverse_outcome | 53 | CTD | CAS -> MeSH ChemicalID -> MeSH disease | marker_or_mechanism |

**Table 5. mapping audit, each stage and what was lost.**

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

**Figure 2.** link map of the four branches and the missing pathway-to-outcome link.** `experiment/figures/fig6_link_map.png` (source: `experiment/figures/fig6_link_map.png`).

The filters in `configs/project.local.yaml` and `experiment/results/run_metadata.json` are: pChEMBL >= 6.0 and assay types B or F, which keep only records with a numeric potency value and exclude mass-screen hits; the UniProt mapping test, which keeps only ChEMBL targets that resolve to a protein accession; and CTD DirectEvidence == marker/mechanism, which excludes therapeutic rows that would invert the claim direction. Human records are the primary species; rat, mouse, and guinea pig are kept separately and never merged into the human layer. The bipartite substance–protein layout in `experiment/figures/fig1_target_network.png` shows the protein layer that the link map abstracts.
## 4. Network and candidate combinations

The network has 860 nodes and 4,722 edges. Nodes break down as 40 substance, 211 protein, 255 pathway, 20 pk_gene, 28 psychiatric_outcome, 293 variant, and 13 adverse_outcome. Among human substance pairs, 589 share at least one node, 55 share at least one specific target gene, 439 cross a drug-class boundary, and 8 cross-class pairs also share a specific target.

**Table 6. first 5 of 589 human substance pairs, ranked by shared adverse outcomes, then shared PK genes, then shared specific target genes. This is a sample, not the full set.**

| substance_a | substance_b | class_a | class_b | shared_adverse_outcomes | shared_pk | shared_genes_specific | shared_genes_group |
|---|---|---|---|---|---|---|---|
| DIAZEPAM | MIDAZOLAM | benzodiazepine | benzodiazepine | 4 | 1 | 0 | 16 |
| FENTANYL | MORPHINE | opioid | opioid | 3 | 2 | 3 | 0 |
| FENTANYL | MIDAZOLAM | opioid | benzodiazepine | 3 | 2 | 0 | 0 |
| CLONAZEPAM | MORPHINE | benzodiazepine | opioid | 3 | 0 | 0 | 0 |
| CLONAZEPAM | PHENOBARBITAL | benzodiazepine | barbiturate | 3 | 0 | 0 | 0 |

Source: `experiment/results/pair_scores.csv`.

**Figure 3.** fig1_target_network.png.** Bipartite diagram: 29 substances (left, grouped and coloured by drug class) and 24 proteins (right, ordered by number of drug classes touching them, count in brackets). Cream squares are proteins touched by 2 or more classes (15); white squares by one. Edges to a cross-class protein use the substance's class colour; within-class edges are pale grey. CYP3A4 and CYP2C19 each touch 4 classes and sit at the top; they are metabolising enzymes counted in the pharmacokinetic layer, not as shared target proteins. Source: `experiment/figures/fig1_target_network.png`.

**Figure 4.** fig2_pair_heatmap.png.** Substance × substance heatmap of shared target genes among the 20 substances that have any. Not substance × protein. Source: `experiment/figures/fig2_pair_heatmap.png`.

The key finding is that counting shared target proteins misses pairs that reach the same adverse outcome by different routes. Of the 63 human substance pairs that share at least one respiratory adverse outcome in CTD, 48 (76%) share zero target proteins, at either the specific or the group level, under this analysis's filters (human records, pChEMBL ≥ 6.0, assay type B or F). Ranking pairs by shared targets alone places them last. They become visible only when outcome convergence and shared pharmacokinetic genes are counted as separate layers. The example pair is FENTANYL + MIDAZOLAM, with shared target genes 0, shared adverse outcomes 3, and shared PK genes 2.

**Table 7. first 5 of 48 pairs with zero shared targets, ordered by shared adverse outcomes, descending. This is a sample, not the full set.**

| substance_a | substance_b | class_a | class_b | shared_adverse_outcomes | shared_pk |
|---|---|---|---|---|---|
| FENTANYL | MIDAZOLAM | opioid | benzodiazepine | 3 | 2 |
| CLONAZEPAM | MORPHINE | benzodiazepine | opioid | 3 | 0 |
| CLONAZEPAM | PHENOBARBITAL | benzodiazepine | barbiturate | 3 | 0 |
| COCAINE | DIAZEPAM | stimulant | benzodiazepine | 3 | 0 |
| COCAINE | MIDAZOLAM | stimulant | benzodiazepine | 3 | 0 |

Source: `experiment/results/pair_scores.csv`.

**Robustness**

**Table 8. sensitivity of the zero-target pair count to MeSH category breadth. Source: `experiment/results/s11_sensitivity.csv`.**

| condition | pairs_zero_target | of_which_cross_class | conclusion_holds |
|---|---|---|---|
| baseline: any shared adverse outcome | 48 | 45 | yes |
| exclude the 5 broad MeSH categories | 48 | 45 | yes |
| Apnea or Respiratory Insufficiency only | 48 | 45 | yes |
| Apnea only (narrowest single term) | 27 | 27 | yes |

The shared adverse outcomes include both narrow MeSH terms such as Apnea and broad ones such as Respiratory Tract Diseases, so the table re-counts the zero-target pairs after removing the broad categories. The count holds at 48 until only the narrowest single term (Apnea alone) is used, which reduces it to 27.

Layer scores are reported separately and never summed. Shared target genes, shared adverse outcomes, and shared PK genes are different kinds of annotation and are not added into one score. Summing would mix a binding record, a co-annotation in CTD, and a shared metabolising-enzyme annotation as if they were one measure.

Toxicology distinguishes additive, synergistic (potentiating), and antagonistic interaction, and this analysis assigns no pair to any of them. Separating them needs a dose-response measurement of the mixture against the effect expected from each substance alone, and no database used here records mixture measurements. The metric reported is therefore interaction in the neutral sense of how many nodes two substances share. No pair is called additive, synergistic, or antagonistic.

This analysis does not establish the following. It did not compare absolute risk between combinations. Sharing a pharmacokinetic gene is a shared annotation, not an observed pharmacokinetic interaction. Sharing an adverse outcome is co-annotation in CTD, not evidence of synergy; no mixture experiment was performed. Zero shared targets is a statement about this filtered dataset, not about biology: a target absent from ChEMBL under these filters is not thereby absent in vivo.
## 5. Searching from the outcome

This section reverses the direction: it starts from the respiratory adverse outcome recorded in CTD and works back to the proteins those substances bind.

**Table 9. First 5 of 19 proteins reached outcome-first, ordered by number of converging substances, descending.**

| gene_symbol | n_converging_substances | n_drug_classes | drug_classes |
|---|---|---|---|
| OPRM1 | 4 | 1 | opioid |
| GABRA1 | 2 | 1 | benzodiazepine |
| GABRA2 | 2 | 1 | benzodiazepine |
| GABRA3 | 2 | 1 | benzodiazepine |
| GABRA5 | 2 | 1 | benzodiazepine |

Among the 13 substances CTD records for a respiratory outcome, every human specific protein reached is bound by one drug class only. No protein bridges benzodiazepines and opioids. This outcome-first direction reaches the same conclusion as the target-first direction by an independent route.

Limit: This reverses links already collected from the 42-substance set. CTD was not re-queried by disease, so substances outside that set cannot appear.

**Figure 5.** Two panels from experiment/figures/fig7_two_directions.png. LEFT: outcome-first search, one horizontal bar per protein, bar length = how many of the 13 substances CTD records for a respiratory outcome bind it, bars coloured by drug class; every bar is a single colour. RIGHT: one bar per selected substance, length = edges carrying a numeric activity value on a symlog scale, coloured by data status; substance labels are coloured by status too; '1*' means records exist but none carry a numeric value above the cut, 'ID?' means identity unresolved, and neither means the substance is inactive.

## 6. Two independent checks of the zero-shared-target finding

Forty-eight human pairs share an adverse outcome and zero target proteins. Two objections can be tested: the non-shared proteins may still be functionally linked, and the targets may simply not be recorded yet.

**First check, STRING.** STRING v12.5 (Homo sapiens, 9606, full network, combined score ≥ 0.700, no added nodes) was queried for the 18 proteins that resolved.

**Table 10. STRING associations among the 18 resolved proteins, by whether the edge crosses a drug class.**

| edges_cross_drug_class | strongest_support | n_edges | n_also_in_physical_subnetwork |
|---|---|---|---|
| no | experimental_or_curated | 29 | 29 |
| yes | text_mining_only | 4 | 0 |

Twenty-eight edges stay inside the benzodiazepine class and one stays inside the opioid class. Four edges cross a drug class, and all four are carried by the text-mining channel alone, with no experimental or curated-database support; none survives in the physical subnetwork. A text-mining edge records that two names appear together in papers; drugs of abuse are studied together, so a co-mention edge between them is expected and is not mechanistic evidence. No edge links a GABA-A subunit to an opioid receptor at this threshold. OPRK1 could not be resolved to a STRING identifier (tried OPRK1;P41145;ENSP00000265572;KOR;OPRK) and is absent from this network by search, not by biology. An absent edge at 0.700 means no high-confidence association is recorded, not that the proteins are unrelated; a STRING edge is an association, not binding.

**Figure 6.** STRING network of the 18 resolved proteins, coloured by drug class, with solid lines for experimental or curated support and dashed lines for text-mining co-mention alone; every red cross-class line is dashed, and OPRK1 is drawn outside the ring with a dashed outline. Source: `experiment/figures/fig8_string_network.png`.

**Second check, link prediction.** A bipartite link-prediction model was fitted to the human substance–protein matrix of specific targets only (21 substances × 26 proteins, 76 observed edges, 86% of cells empty). Group targets were excluded because one GABA-A complex-group target expands into 16 subunits, which makes all 18 GABA-A-acting substances identical. Validation by leave-one-out gave AUC 0.839 for Adamic-Adar and 0.837 for common neighbours, against 0.624 for a preferential-attachment baseline that uses popularity alone and 0.500 for random.

**Table 11. Link-prediction test of whether database incompleteness explains the zero-shared-target finding. Rows ordered by top-k cut-off, ascending.**

| top_k | pairs_testable | observed_pairs_with_shared_prediction | null_mean | p_value |
|---|---|---|---|---|
| 3 | 14 | 4 | 4.3 | 0.677 |
| 5 | 14 | 11 | 9.3 | 0.269 |
| 10 | 14 | 14 | 14.0 | 0.965 |

Only 14 of the 48 pairs are testable, because both substances must carry at least one specific target. The observed overlap never exceeds the random expectation (p = 0.677 at top 3, p = 0.269 at top 5, p = 0.965 at top 10). The apparent 14 of 14 at the top 10 cut-off is an artefact of there being only 26 proteins to choose from, which the random comparison makes visible. Database incompleteness therefore does not explain the zero-shared-target finding. A prediction is a hypothesis, never a binding record.

**Table 12. Highest-scoring candidate edges, by Adamic-Adar score, descending.**

| substance | gene_symbol | score_AA |
|---|---|---|
| ZOLPIDEM | GABRA5 | 12.031 |
| TRIAZOLAM | GABRB2 | 11.164 |
| ALPRAZOLAM | GABRB3 | 11.164 |
| FLUNITRAZEPAM | GABRB1 | 6.252 |
| PEMOLINE | SLC6A2 | 5.960 |

These are predictions, not records.

**Figure 7.** Link-prediction results for the 14 testable pairs, showing observed shared predictions against the random null at each top-k cut-off. Source: `experiment/figures/fig10_link_prediction.png`.

Both checks return a negative result, and two negatives from independent methods support the separate-route reading.
## 7. Psychiatric association

Psychiatric outcomes and pharmacogenomic variants are node types in the same network, joined by the same evidence-table rules as every other edge. The network contains 28 psychiatric outcome nodes and 293 variant nodes. These counts enter the shared-node count: 474 human pairs share at least one psychiatric outcome and 36 share at least one variant allele. These counts are kept in their own columns and are never added to the respiratory-outcome count; a shared psychiatric annotation is a different claim from a shared respiratory outcome. Adding these two node types raised the number of human pairs sharing any node from 351 to 589.

**Table 13. psychiatric outcomes by number of substances CTD records them for (first 5 of 28, ordered by distinct substances descending).**

| psychiatric_outcome | n_substances | n_drug_classes | n_association_rows |
|---|---|---|---|
| Substance Withdrawal Syndrome | 29 | 5 | 65 |
| Hallucinations | 18 | 4 | 20 |
| Substance-Related Disorders | 17 | 5 | 28 |
| Cognition Disorders | 17 | 5 | 27 |
| Psychoses, Substance-Induced | 15 | 5 | 23 |

CTD association rows total 338 across 28 outcomes and 33 substances. 117 rows with DirectEvidence = therapeutic were excluded because a therapeutic relation is not an adverse outcome; keeping them would invert the direction of the claim. A CTD association count reflects how much a substance has been studied, not patient incidence or risk.

**Figure 8.** Substance × disease presence matrix for the 14 most frequent psychiatric or cognitive outcomes; filled cells are coloured by the substance's drug class, empty cells are pale grey, and therapeutic rows were excluded. Source: experiment/figures/fig4_psychiatric.png.

## 8. A second source for the psychiatric signal

ClinicalTrials.gov answers a different question than CTD. CTD records chemical–disease associations from papers; the registry lists conditions that sponsors chose to study. A condition in a registered study is NOT evidence that the substance causes it: the drug may be the treatment under test, or the study may simply enrol that population.

**Table 14. First 5 of 17 substances whose CTD psychiatric terms are also listed by a registered study, ordered by corroborated CTD terms descending.**

| input_name | ctd_psychiatric_terms | registry_psychiatric_conditions | ctd_terms_corroborated_by_a_study | example_corroborated_term |
|---|---|---|---|---|
| COCAINE | 16 | 40 | 10 | delirium |
| LORAZEPAM | 12 | 50 | 8 | delirium |
| METHYLPHENIDATE | 13 | 45 | 8 | sleep bruxism |
| AMFETAMINE | 12 | 30 | 7 | schizophrenia |
| DEXAMFETAMINE | 12 | 26 | 7 | bipolar disorder |

**Table 15. Registry retrieval caveats.**

| statement | value | reading |
|---|---|---|
| Studies retrieved | 5709 | Rows returned by an intervention-field query, not a free-text search. |
| Substances with at least one registered study | 36 of 42 | Six substances return zero studies. That is registry coverage, not evidence of safety or of disuse. |
| Substances whose result set hit the retrieval cap | 5 | Capped at 600 rows each. Counts above the cap are reported from the registry total, and the retrieved rows for those substances are a subset. |
| Completed studies | 3694 | Completed is a status field. |
| Completed studies with no posted results | 2499 of 3694 (68%) | Completion and posted results are separate fields. A completed study with no posted results supports no statement about an effect, in either direction. |

**Figure 9.** Paired bars per substance: blue = distinct CTD psychiatric terms (adverse direction); gold = distinct psychiatric conditions listed by registered studies. The red label gives CTD terms a registered study also lists. The two bars answer different questions and are not two measurements of one quantity. Source: `experiment/figures/fig9_two_sources.png`.

## 9. Inter-individual variability

**Table 16. Pharmacogenomic annotations from ClinPGx, strongest evidence level first (sample of 5 of 117 unique drug-gene associations).**

| input_name | gene_symbol | best_level_of_evidence | n_annotation_rows | annotation_types |
|---|---|---|---|---|
| CODEINE | CYP2D6 | 1A | 5 | Efficacy;Metabolism/PK;Toxicity |
| CLOBAZAM | CYP2C19 | 2A | 3 | Dosage;Efficacy;Metabolism/PK |
| FENTANYL | CYP3A4 | 2A | 5 | Dosage;Efficacy;Metabolism/PK |
| OXYCODONE | CYP2D6 | 2A | 4 | Efficacy;Metabolism/PK;Toxicity |
| ALPRAZOLAM | CYP3A4 | 3 | 3 | Efficacy;Metabolism/PK;Toxicity |

Variant alleles are node types in the same network as the pharmacodynamic and pharmacokinetic layers, joined by the same evidence-table rules. The layer holds 209 annotation rows across 79 genes and 117 unique drug-gene associations. Adding these 293 variant nodes raised the number of human pairs sharing any node from 351 to 589; 36 human pairs share at least one variant allele. These counts are kept in their own columns and are not added to the respiratory-outcome count.

The strongest annotation is CODEINE and CYP2D6 at evidence level 1A (Toxicity). CYP2D6 ultrarapid metabolisers convert codeine to morphine faster, so a normal dose produces higher morphine exposure and respiratory depression — the same adverse outcome the pharmacodynamic layer converges on. This is a substance-by-genotype route to the same outcome, not a measured mixture effect. Crews et al. (2021) and Crews et al. (2014) are the guideline sources behind this annotation.

Most annotations are level 3 or 4. A low-level annotation is a ClinPGx record, not a clinical conclusion; the table counts rows, but the association count is what describes evidence. What ClinPGx recorded is the annotation; that a given person reaches a different outcome is interpretation.

**Figure 10.** Genes with ClinPGx annotations shown as stacked bars by evidence level, sorted so that genes with high-level (1A/2A) annotations appear first. Source: `experiment/figures/fig5_pharmacogenomics.png`.

## 10. Attempts, mistakes and improvements

**Table 17. Eight instructive attempts, mistakes, and improvements (source: `experiment/attempt_log.md`).**

| What was tried | What happened | What it taught | What changed |
|---|---|---|---|
| Counted shared target genes to rank substance pairs | Top 10 pairs all tied at 17; a GABA-A complex group target was split into 16 subunits, so every GABA-A-acting substance shared the same 16 | "Acts on GABA-A" is not the same as "shares GABRA1"; ranking by raw shared count is meaningless when specificity is not separated | Counted SINGLE PROTEIN and PROTEIN COMPLEX (specific) separately from COMPLEX GROUP and FAMILY; ranking restored (DIAZEPAM+ZOLPIDEM first with 7) |
| Used a regex `SLC[0-9]*A` to identify pharmacokinetic proteins | SLC6A2/3/4 were classified as PK, producing a false claim that COCAINE+MDMA have pharmacokinetic interference | Gene family names do not guarantee function; SLC subfamilies do very different jobs | Restricted PK proteins to SLCO and SLC22A only |
| Wrote a regex `^(CYP[0-9]\|...)$` for CYP genes | CYP3A4 was missed; the pattern matched "CYP3" but the `$` anchor required end-of-string, so the PK pair count came out 0 | Anchors must cover the whole string, not just a prefix | Changed to `CYP\d+[A-Z]*\d*`; verified with 8 representative genes |
| Used ChEMBL shared-target counting for pharmacokinetic interactions | PK shared pairs = 0; ChEMBL records "X acts on Y", not "Y metabolizes X"; a MIDAZOLAM CYP3A4 "inhibition" pChEMBL 7.2 is really a substrate measurement | Databases record different relation types; forcing a missing relation from available data produces claims in the wrong direction | Moved the PK layer to ClinPGx, which directly records substrates/inhibitors/inducers; kept the computation code so another DB can be attached later |
| Tried to recover 162 `Unchecked` ChEMBL target names via `target_chembl_id` | All 162 were `CHEMBL612545`, an ID that denotes "target not assigned"; there was nothing to recover | A plan must be checked for recoverability before it is written down; judging GABA-A from `assay_description` would be analyst inference, not a DB record | Concluded recovery is impossible; excluded from the main analysis and recorded the reason in `docs/analysis_decisions.md` |
| Counted ClinPGx annotation rows to rank inter-individual variability | OPRM1 ranked first with 29 rows, all Level 3 (low); CYP2D6 had 13 rows but 3 were Level 1A | Annotation count and evidence strength are different; counting rows pushes weak evidence to the top | Drew the figure as a stacked bar by evidence level and sorted by high-level (1A/2A) count first |
| Used CTD psychiatric associations from the full file | `therapeutic` rows were mixed in (117 rows, e.g. benzodiazepine-anxiety disorder as a treatment use) | Direction separation is not a one-time step; it must be repeated every time CTD disease data are used | Used only `marker/mechanism`; recorded the excluded count in the figure title |
| Counted ClinicalTrials.gov registration conditions as adverse-evidence overlap | AMFETAMINE's overlapping conditions included ADHD and schizophrenia — ADHD treatment and a model compound in schizophrenia research, not adverse effects | Registration conditions say "what was planned to be studied," not "what the drug causes"; this is the same misreading as "PBO is safe for people" | Stated the distinction in the figure title and body; counted overlap by unique CTD terms to avoid triple-counting one condition |

The most instructive pattern is that several wrong results came from assuming a field name guarantees its content, or that one database's relation types transfer to another. Each time the error was caught by reading the actual records rather than the schema, and the fix was to restrict the data to what each source actually records.

## 11. Limitations and what is not shown

- No AOP exists in AOP-Wiki for opioid-induced respiratory depression; KE 1425 belongs to AOPs whose outcome is Analgesia (therapeutic) (`run_metadata.json`).
- ChEMBL cannot support the pharmacokinetic layer: it records what a substance acts on, not what metabolises it (`run_metadata.json`).
- ETHINAMATE (CHEMBL1576) failed to collect during a ChEMBL outage; SECOBARBITAL also has no surviving edge. Both are marked ID? (`run_metadata.json`).
- The quantitative layer is systematically thin for barbiturates and older sedatives. 11 of 42 substances (AMOBARBITAL, BUTALBITAL, PHENOBARBITAL, PENTOBARBITAL, METHAQUALONE, GLUTETHIMIDE, MEPROBAMATE, METHYPRYLON, CARISOPRODOL, NIMETAZEPAM, PHENTERMINE) have records but no numeric activity above the pChEMBL cut. This is a gap in ChEMBL coverage of older drugs, not evidence that they do not act on these targets. It means the GABA-A side of the quantitative network is represented mainly by benzodiazepines (`run_metadata.json`).
- ClinPGx annotation rows are not independent observations: 209 rows collapse to 117 unique drug-gene associations, because the same association is split across phenotype categories (CODEINE x CYP2D6 appears as Metabolism/PK, Toxicity and Efficacy). All records are clinical annotations; no guideline or variant-annotation records are mixed in (`run_metadata.json`).
- Most ClinPGx annotations are Level 3 (low) (`run_metadata.json`).
- CTD associations reflect how much a substance has been studied, not how dangerous it is (`run_metadata.json`).
- Tissue expression of the target proteins was never checked. No expression database (for example Expression Atlas) was queried, so this analysis cannot say whether a target is present in the brainstem tissue that controls breathing. Binding a protein and that protein being expressed where the outcome arises are two different facts, and only the first is evidenced here. Not checked is not the same as not expressed: no absence of expression may be inferred from this gap (`run_metadata.json`).
- Reactome evidence here is pathway membership only. Individual reaction records were not opened, so the inputs, outputs and catalyst of each reaction are unverified, and set members were not separated from candidates, which Reactome adds by sequence similarity rather than by assay. Membership places a protein inside a pathway; it does not show which reaction step it performs or that it acts on any substance studied here (`run_metadata.json`).
- Species mismatch: secondary species (rat, mouse, guinea pig) are kept separately and are not merged into the human network (`run_metadata.json`).
- Binding-only measurements are not evidence of inhibition; they are recorded as binding (`evidence_table.csv`).
- Mixture toxicity was never measured in this project; shared adverse outcomes are co-annotation in CTD, not evidence of synergy (`run_metadata.json`).

**Table 18. data coverage status for selected substances.**

| substance | data_status | quantitative_edges | qualitative_edges |
|---|---|---|---|
| ETHINAMATE | ID? | 0 | 0 |
| SECOBARBITAL | ID? | 0 | 0 |
| AMOBARBITAL | 1* | 0 | 1 |
| BUTALBITAL | 1* | 0 | 16 |
| CARISOPRODOL | 1* | 0 | 8 |
| GLUTETHIMIDE | 1* | 0 | 18 |

42 substances were selected. 29 carry a numeric activity value. 11 are marked 1*: records exist but none carry a numeric value above the pChEMBL cut. 2 are marked ID?: identity unresolved at collection time. Neither 1* nor ID? means the substance does not act on these targets; both are statements about database coverage and about this search. Almost every 1* substance is a barbiturate or an older sedative, so the quantitative network represents the GABA-A side mainly through benzodiazepines. The full status table for all 42 substances is `experiment/results/s12_data_coverage.csv`.

## 12. References

### Database citations

1. Zdrazil B, Felix E, Hunter F, et al. (2024). The ChEMBL Database in 2023: a drug discovery platform spanning multiple bioactivity data types and time periods. *Nucleic Acids Research*. PMID 37933841. doi:10.1093/nar/gkad1004

2. Davis AP, Wiegers TC, Sciaky D, et al. (2025). Comparative Toxicogenomics Database's 20th anniversary: update 2025. *Nucleic Acids Research*. PMID 39385618. doi:10.1093/nar/gkae883

### Methodological references

3. Knapen D, Angrish MM, Fortin MC, et al. (2018). Adverse outcome pathway networks I: Development and applications. *Environmental Toxicology and Chemistry*. PMID 29488651. doi:10.1002/etc.4125

4. Wang Y, Qiao M, Yang H, et al. (2024). Investigating the relationship of co-exposure to multiple metals with chronic kidney disease: An integrated perspective from epidemiology and adverse outcome pathways. *Journal of Hazardous Materials*. PMID 39357351. doi:10.1016/j.jhazmat.2024.135844

### Mechanism of the adverse outcome

5. Baldo BA, Rose MA (2022). Mechanisms of opioid-induced respiratory depression. *Archives of Toxicology*. PMID 35471232. doi:10.1007/s00204-022-03300-7

6. Dahan A, van der Schrier R, Smith T, et al. (2018). Averting Opioid-induced Respiratory Depression without Affecting Analgesia. *Anesthesiology*. PMID 29553984. doi:10.1097/ALN.0000000000002184

### Shared-target pharmacology

7. Althaus AL, Ackley MA, Belfort GM, et al. (2020). Preclinical characterization of zuranolone (SAGE-217), a selective neuroactive steroid GABA_A_ receptor positive allosteric modulator. *Neuropharmacology*. PMID 32976892. doi:10.1016/j.neuropharm.2020.108333

### Clinical and forensic evidence on co-exposure

8. Domzaridou E, Carr MJ, Millar T, Webb RT, Ashcroft DM (2023). Non-fatal overdose risk associated with prescribing opioid agonists concurrently with other medication: Cohort study conducted using linked primary care, secondary care and mortality records. *Addiction*. PMID 37536685. doi:10.1111/add.16306

9. Nielsen MKK, Johansen SS, Linnet K (2015). Evaluation of poly-drug use in methadone-related fatalities using segmental hair analysis. *Forensic Science International*. PMID 25622032. doi:10.1016/j.forsciint.2015.01.004

10. Krotulski AJ, Chapman BP, Marks SJ, et al. (2022). Sentanyl: a comparison of blood fentanyl concentrations and naloxone dosing after non-fatal overdose. *Clinical Toxicology*. PMID 34278904. doi:10.1080/15563650.2021.1948558

### Pharmacogenomics

11. Crews KR, Monte AA, Huddart R, et al. (2021). Clinical Pharmacogenetics Implementation Consortium Guideline for CYP2D6, OPRM1, and COMT Genotypes and Select Opioid Therapy. *Clinical Pharmacology and Therapeutics*. PMID 33387367. doi:10.1002/cpt.2149

12. Crews KR, Gaedigk A, Dunnenberger HM, et al. (2014). Clinical Pharmacogenetics Implementation Consortium guidelines for cytochrome P450 2D6 genotype and codeine therapy: 2014 update. *Clinical Pharmacology and Therapeutics*. PMID 24458010. doi:10.1038/clpt.2013.254


All 12 references were checked against PubMed on 2026-12-15: title, journal, DOI and PMID each match. This list is generated from the verified table, not written from memory.
