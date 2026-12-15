# Convergence on Respiratory Depression Without Shared Target Proteins: A Network Hypothesis from 42 CNS-Active Substances

DSWU Data Mining 2026 Final Project  
2026-12-16

We asked whether 42 GABA-A and mu-opioid substances converge on respiratory depression through shared molecular targets. Counting shared target proteins misses pairs that reach the same adverse outcome by different routes: of 63 human pairs sharing a respiratory outcome, 48 share zero target proteins, and FENTANYL + MIDAZOLAM share 0 target genes, 3 adverse outcomes, and 2 PK genes. A third route reaches the same outcome through individual genotype, where CODEINE and CYP2D6 at ClinPGx evidence level 1A let ultrarapid metabolisers convert codeine to morphine faster. These are hypotheses from shared nodes; no mixture experiment was performed.

## 1. Scope and target adverse outcome

The target adverse outcome is respiratory depression secondary to CNS depression, chosen because GABA-A positive allosteric modulation (20 substances) and mu-opioid receptor agonism (5 substances) converge on the same outcome. From 320 unique INCB compounds, 251 are in ChEMBL; after structure and filter steps, 42 substances were selected. No AOP-Wiki AOP exists for opioid-induced respiratory depression (AOP-Wiki has no matching AOP; KE 1425 belongs to AOPs whose outcome is Analgesia). This absence is a finding, not a gap in the work.

**Table 1. substance counts by drug class (42 selected substances).**

| drug_class | n |
|---|---|
| benzodiazepine | 15 |
| stimulant | 8 |
| sedative_other | 7 |
| barbiturate | 5 |
| opioid | 5 |
| dissociative | 1 |
| other | 1 |

Source: `experiment/results/run_metadata.json` (counts.selected_substances = 42; target.adverse_outcome, target.adverse_outcome_rationale, target.primary_species); `data/sources_manifest.csv`; `configs/project.local.yaml`.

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

ChEMBL supplied substance identity, target proteins, and binding/functional activity records; UniProt resolved proteins to genes and species; CTD supplied gene–disease and chemical–disease co-annotations; ClinPGx supplied variant annotations; Reactome supplied pathway membership; STRING supplied functional association tests among the resolved proteins; ClinicalTrials.gov supplied registered study conditions. ChEMBL cannot support the pharmacokinetic layer because it records what a substance acts on, not what metabolises it; ClinPGx replaced that layer with variant annotations (data/sources_manifest.csv).

## 3. Linking method

The dataset is a substance node with four separate branches, each recorded by a different database. No edge joins a pathway to an adverse outcome, so the pathway branch does not reach the outcome.

**Table 3. every kind of link in the dataset (from `experiment/results/evidence_table.csv`).**

| from_type | to_type | n_edges | source_db | join_key | example_relations |
|---|---|---|---|---|---|
| substance | protein | 3194 | ChEMBL | InChIKey -> ChEMBL ID -> UniProt acc. | agonist; antagonist; binds |
| protein | pathway | 509 | Reactome (via UniProt xrefs) | UniProt acc. -> Reactome stable ID | participates_in |
| substance | variant | 489 | (this analysis) |  | pharmacogenomic_annotation |
| substance | psychiatric_outcome | 338 | (this analysis) |  | marker_or_mechanism |
| substance | pk_gene | 139 | CTD + ClinPGx | CAS / name -> gene symbol | Metabolism/PK; affects^binding/affects^metabolic processing; affects^chemical synthesis/affects^metabolic processing |
| substance | adverse_outcome | 53 | CTD | CAS -> MeSH ChemicalID -> MeSH disease | marker_or_mechanism |

**Table 4. mapping audit (from `experiment/results/mapping_audit.csv`).**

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

Filters in `configs/project.local.yaml` and `experiment/results/run_metadata.json`: pChEMBL >= 6.0 keeps only records with a numeric potency value; assay types B (binding) and F (functional) are kept because they report a measured interaction, while PUBCHEM_BIOASSAY qHTS mass screens are excluded as unconfirmed hits; the UniProt mapping requirement keeps only ChEMBL targets that resolve to a protein; CTD DirectEvidence == marker/mechanism keeps the adverse direction and drops therapeutic rows that would invert the claim.

Species policy: primary species is Homo sapiens; rat, mouse, and guinea pig records are kept separately and not merged into the human layer. Figure 1 shows the four branches and the missing pathway-to-outcome link (`experiment/figures/fig6_link_map.png`). The bipartite target network in Figure 1 (`experiment/figures/fig1_target_network.png`) shows the substance-to-protein branch only.

**Figure 1.** A link map, not a network of individual nodes. Source: experiment/figures/fig6_link_map.png
## 4. Results: network and candidate combinations

The network contains 860 nodes and 4,722 edges (experiment/results/run_metadata.json). The node breakdown is 40 substance, 211 protein, 255 pathway, 20 pk_gene, 28 psychiatric_outcome, 293 variant, and 13 adverse_outcome. Of the 589 human substance pairs that share at least one node, 55 share at least one specific target gene and 439 cross a drug-class boundary; 8 of those cross-class pairs also share a specific target.

**Table 5. first 5 of 589 human substance pairs, ranked by shared adverse outcomes, then shared PK genes, then shared specific target genes (sample, not the full set).**

| substance_a | substance_b | class_a | class_b | shared_adverse_outcomes | shared_pk | shared_genes_specific | shared_genes_group |
|---|---|---|---|---|---|---|---|
| DIAZEPAM | MIDAZOLAM | benzodiazepine | benzodiazepine | 4 | 1 | 0 | 16 |
| FENTANYL | MORPHINE | opioid | opioid | 3 | 2 | 3 | 0 |
| FENTANYL | MIDAZOLAM | opioid | benzodiazepine | 3 | 2 | 0 | 0 |
| CLONAZEPAM | MORPHINE | benzodiazepine | opioid | 3 | 0 | 0 | 0 |
| CLONAZEPAM | PHENOBARBITAL | benzodiazepine | barbiturate | 3 | 0 | 0 | 0 |

Source: `experiment/results/pair_scores.csv`.

**Figure 2.** bipartite target network: 29 substances (left, grouped and coloured by drug class) and 24 proteins (right, ordered by number of drug classes touching them, count in brackets). Cream squares are proteins touched by 2+ classes; edges to a cross-class protein use the substance's class colour, within-class edges are pale grey. CYP3A4 and CYP2C19 each touch 4 classes and are counted in the pharmacokinetic layer, not as shared target proteins. No pathways or adverse outcomes are shown, and there are no dashed edges. Source: `experiment/figures/fig1_target_network.png`.

**Figure 3.** substance × substance heatmap of shared target genes among the 20 substances that have any. Not substance × protein. Source: `experiment/figures/fig2_pair_heatmap.png`.

The key finding is that counting shared target proteins misses pairs that reach the same adverse outcome by different routes. Of the 63 human pairs sharing at least one respiratory adverse outcome in CTD, 48 (76%) share zero target proteins at either the specific or group level under these filters (human records, pChEMBL ≥ 6.0, assay type B or F). Ranking by shared targets alone places them last. They become visible only when outcome convergence and shared pharmacokinetic genes are counted as separate layers. The example is FENTANYL + MIDAZOLAM: shared target genes 0, shared adverse outcomes 3, shared PK genes 2 (experiment/results/pair_scores.csv).

**Table 6. first 5 of 48 human pairs that share at least one adverse outcome while sharing zero target genes (sample, not the full set; ordered by shared adverse outcomes, descending).**

| substance_a | substance_b | class_a | class_b | shared_adverse_outcomes | shared_pk |
|---|---|---|---|---|---|
| FENTANYL | MIDAZOLAM | opioid | benzodiazepine | 3 | 2 |
| CLONAZEPAM | MORPHINE | benzodiazepine | opioid | 3 | 0 |
| CLONAZEPAM | PHENOBARBITAL | benzodiazepine | barbiturate | 3 | 0 |
| COCAINE | DIAZEPAM | stimulant | benzodiazepine | 3 | 0 |
| COCAINE | MIDAZOLAM | stimulant | benzodiazepine | 3 | 0 |

Source: `experiment/results/pair_scores.csv`.

### Robustness

**Table 7. zero-target pairs after re-counting under different adverse-outcome scopes (all four rows reproduced; source: `experiment/results/s11_sensitivity.csv`).**

| condition | pairs_zero_target | of_which_cross_class | conclusion_holds |
|---|---|---|---|
| baseline: any shared adverse outcome | 48 | 45 | yes |
| exclude the 5 broad MeSH categories | 48 | 45 | yes |
| Apnea or Respiratory Insufficiency only | 48 | 45 | yes |
| Apnea only (narrowest single term) | 27 | 27 | yes |

The shared adverse outcomes include both narrow MeSH terms such as Apnea and broad ones such as Respiratory Tract Diseases, so the table re-counts the zero-target pairs after removing the broad categories. The count holds at 48 until the narrowest single term (Apnea alone), which reduces it to 27.

Layer scores are reported separately and never summed. Toxicology distinguishes additive, synergistic (potentiating) and antagonistic interaction, and this analysis assigns no pair to any of them. Separating them needs a dose-response measurement of the mixture against the effect expected from each substance alone, and no database used here records mixture measurements. The metric reported is therefore interaction in the neutral sense of how many nodes two substances share. No pair is called additive, synergistic or antagonistic.

This analysis does not establish: an absolute risk comparison between combinations; that sharing a pharmacokinetic gene is an observed pharmacokinetic interaction (it is a shared annotation); that sharing an adverse outcome is evidence of synergy (it is co-annotation in CTD, and no mixture experiment was performed); or that zero shared targets is a biological statement (a target absent from ChEMBL under these filters is not thereby absent in vivo).
## 5. Searching from the outcome

This section reverses the direction: it starts from the respiratory adverse outcome and works back to the proteins those substances bind.

**Table 8. first 5 of 19 proteins reached outcome-first, ordered by number of converging substances, descending.**

| gene_symbol | n_converging_substances | n_drug_classes | drug_classes |
|---|---|---|---|
| OPRM1 | 4 | 1 | opioid |
| GABRA1 | 2 | 1 | benzodiazepine |
| GABRA2 | 2 | 1 | benzodiazepine |
| GABRA3 | 2 | 1 | benzodiazepine |
| GABRA5 | 2 | 1 | benzodiazepine |

Every human specific protein reached is bound by one drug class only. No protein bridges benzodiazepines and opioids. This outcome-first direction reaches the same conclusion as the target-first direction by an independent route.

Limit: this reverses links already collected from the 42-substance set. CTD was not re-queried by disease, so substances outside that set cannot appear.

**Figure 4.** Two panels. LEFT: outcome-first search result — one horizontal bar per protein, bar length = how many of the 13 substances CTD records for a respiratory outcome bind it, bars coloured by drug class; every bar is a single colour, showing no protein is reached by more than one drug class. RIGHT: one bar per selected substance, length = edges carrying a numeric activity value on a symlog scale, coloured by data status; substance labels are coloured by status too, and bars of length zero show no colour. '1*' means records exist but none carry a numeric value above the cut; 'ID?' means identity unresolved. Neither means the substance is inactive. Source: `experiment/figures/fig7_two_directions.png`.

## 6. An independent check in a protein association network

Proteins that are not shared may still be functionally linked. If they were, the two initiating events would not be separate. STRING v12.5 (Homo sapiens, 9606, full network, combined score ≥ 0.700, no added nodes) was queried once, used nowhere else in this report.

**Table 9. STRING associations among the 18 resolved target proteins, by whether the edge crosses a drug class.**

| edges_cross_drug_class | strongest_support | n_edges | n_also_in_physical_subnetwork |
|---|---|---|---|
| no | experimental_or_curated | 29 | 29 |
| yes | text_mining_only | 4 | 0 |

Settings, result, and reading follow the repository's `string_note`. Of 33 associations among the 18 resolved proteins, 28 are between benzodiazepine targets and 1 is between opioid targets. Four cross a drug class, and all four are carried by the text-mining channel alone, with no experimental or curated-database support; none survives in the physical subnetwork. No association links a GABA-A subunit to an opioid receptor at this threshold. A text-mining edge records that two names co-appear in papers; drugs of abuse are studied together, so a co-mention edge between them is expected and is not mechanistic evidence. Treating it as such would be circular. STRING therefore supports, by an independent route, the reading that the two initiating events are separate. An absent edge at 0.700 means no high-confidence association is recorded, not that the proteins are unrelated. A STRING edge is an association, not binding. OPRK1 could not be resolved to a STRING identifier and is absent from this network by search, not by biology (tried: OPRK1; P41145; ENSP00000265572; KOR; OPRK).

**Figure 5.** STRING v12.5 association network of the 18 resolved target proteins, coloured by drug class, with solid lines for experimental or curated support and dashed lines for text-mining co-mention only; every red cross-class line is dashed, and OPRK1 is drawn outside the ring with a dashed outline because it could not be resolved. Source: `experiment/figures/fig8_string_network.png`.

## 7. Psychiatric association

Psychiatric outcomes and pharmacogenomic variants are node types in the same network, joined by the same evidence-table rules as every other edge. The network contains 28 psychiatric outcome nodes and 293 variant nodes. These node types enter the shared-node count: 474 human pairs share at least one psychiatric outcome and 36 share at least one variant allele. These counts are kept in their own columns and are never added to the respiratory-outcome count: a shared psychiatric annotation is a different claim from a shared respiratory outcome. Adding these two node types raised the number of human pairs sharing any node from 351 to 589.

**Table 10. Psychiatric outcomes by number of substances CTD records them for (first 5 of 28, ordered by distinct substances descending).**

| psychiatric_outcome | n_substances | n_drug_classes | n_association_rows |
|---|---|---|---|
| Substance Withdrawal Syndrome | 29 | 5 | 65 |
| Hallucinations | 18 | 4 | 20 |
| Substance-Related Disorders | 17 | 5 | 28 |
| Cognition Disorders | 17 | 5 | 27 |
| Psychoses, Substance-Induced | 15 | 5 | 23 |

CTD association rows total 338 across 28 outcomes and 33 substances. 117 rows with DirectEvidence = therapeutic were excluded, because a therapeutic relation is not an adverse outcome; mixing them would invert the direction of the claim. A CTD association count reflects how much a substance has been studied, not patient incidence or risk.

**Figure 6.** Substance × disease presence matrix for the 14 most frequent psychiatric or cognitive outcomes; filled cells are coloured by drug class, empty cells are pale grey; therapeutic rows were excluded. Source: `experiment/figures/fig4_psychiatric.png`.

## 8. A second source for the psychiatric signal

ClinicalTrials.gov is used here only as a second source for the psychiatric signal, alongside the CTD evidence in the previous section. It answers a different question: which conditions registered studies list for a substance, not which conditions the literature reports the substance to cause.

CTD psychiatric terms and registry conditions are paired to find substances whose adverse-direction CTD terms also appear as conditions in registered studies. Seventeen substances meet this criterion. The table below shows the first five, ordered by the number of CTD terms a registered study also lists, descending.

**Table 11. first five of 17 substances whose CTD psychiatric terms are also listed as conditions in registered studies, ordered by corroborated CTD terms descending.**

| input_name | ctd_psychiatric_terms | registry_psychiatric_conditions | ctd_terms_corroborated_by_a_study | example_corroborated_term |
|---|---|---|---|---|
| COCAINE | 16 | 40 | 10 | delirium |
| LORAZEPAM | 12 | 50 | 8 | delirium |
| METHYLPHENIDATE | 13 | 45 | 8 | sleep bruxism |
| AMFETAMINE | 12 | 30 | 7 | schizophrenia |
| DEXAMFETAMINE | 12 | 26 | 7 | bipolar disorder |

A condition listed by a registered study is NOT evidence that the substance causes it: the drug may be the treatment under test, or the study may simply enrol that population. Of 3,694 completed studies retrieved, 2,499 (68%) have posted no results, so completion alone supports no statement about an effect in either direction.

**Table 12. registry retrieval caveats and their reading.**

| statement | value | reading |
|---|---|---|
| Studies retrieved | 5709 | Rows returned by an intervention-field query, not a free-text search. |
| Substances with at least one registered study | 36 of 42 | Six substances return zero studies. That is registry coverage, not evidence of safety or of disuse. |
| Substances whose result set hit the retrieval cap | 5 | Capped at 600 rows each. Counts above the cap are reported from the registry total, and the retrieved rows for those substances are a subset. |
| Completed studies | 3694 | Completed is a status field. |
| Completed studies with no posted results | 2499 of 3694 (68%) | Completion and posted results are separate fields. A completed study with no posted results supports no statement about an effect, in either direction. |

**Figure 7.** Paired bars per substance: blue counts distinct adverse-direction CTD psychiatric terms; gold counts distinct psychiatric conditions listed by registered studies; the red label gives how many CTD terms a registered study also lists. The two bars answer different questions and are not two measurements of one quantity. Source: `experiment/figures/fig9_two_sources.png`.

## 9. Inter-individual variability

**Table 13. Pharmacogenomic annotations from ClinPGx, strongest evidence level first (sample of 5 of 117 unique drug-gene associations).**

| input_name | gene_symbol | best_level_of_evidence | n_annotation_rows | annotation_types |
|---|---|---|---|---|
| CODEINE | CYP2D6 | 1A | 5 | Efficacy;Metabolism/PK;Toxicity |
| CLOBAZAM | CYP2C19 | 2A | 3 | Dosage;Efficacy;Metabolism/PK |
| FENTANYL | CYP3A4 | 2A | 5 | Dosage;Efficacy;Metabolism/PK |
| OXYCODONE | CYP2D6 | 2A | 4 | Efficacy;Metabolism/PK;Toxicity |
| ALPRAZOLAM | CYP3A4 | 3 | 3 | Efficacy;Metabolism/PK;Toxicity |

The pharmacogenomic layer is not a separate study. Variant alleles are node types in the same network, joined to substances by the same evidence-table rules as every other edge. They enter the shared-node count: 36 human pairs share at least one variant allele (integration_note). The layer has 209 annotation rows but only 117 unique drug-gene associations; the same association is split across phenotype categories, so count the association, not the rows (pgx_association_note).

The strongest annotation is CODEINE and CYP2D6 at evidence level 1A (Toxicity). CYP2D6 ultrarapid metabolisers convert codeine to morphine faster, so a normal dose produces higher morphine exposure and respiratory depression — the same adverse outcome this project selected. This is a pharmacogenomic route to the same outcome, alongside the pharmacodynamic convergence on GABA-A and opioid receptors. Crews et al. (2021) and Crews et al. (2014) are the primary sources behind this level 1A annotation.

Most annotations are level 3 or 4 (184 and 19 rows respectively). A low-level annotation is a ClinPGx record, not a clinical conclusion; the layer does not support a claim that any given person will experience a different outcome. What ClinPGx recorded is the annotation; that this produces a different outcome in a given person is interpretation.

**Figure 8.** Genes with ClinPGx annotations shown as stacked bars by evidence level, sorted so that genes with high-level (1A/2A) annotations come first. Source: `experiment/figures/fig5_pharmacogenomics.png`.

## 10. Attempts, mistakes and improvements

**Table 14. Eight instructive attempts, mistakes, and improvements (source: `experiment/attempt_log.md`).**

| What was tried | What happened | What it taught | What changed |
|---|---|---|---|
| Count shared target proteins to rank substance pairs | Top 10 pairs all tied at 17; GABA-A complex group released 16 subunits at once, so every GABA-A-acting substance shared the same 16 | Counting alone creates false links; group-level targets must be separated from specific ones | Ranked by specific-target count only; DIAZEPAM+ZOLPIDEM rose to 7 and became top pair |
| Use a regex `SLC[0-9]*A` to identify pharmacokinetic proteins | SLC6A2/3/4 were classified as PK; they are norepinephrine/dopamine/serotonin transporters, not clearance routes | Gene family names do not guarantee function; SLC subfamilies do very different jobs | Restricted PK pattern to `SLCO` and `SLC22A` only |
| Use a regex `^(CYP[0-9]\|...)$` to match CYP genes | CYP3A4 was missed; `CYP[0-9]` matched only "CYP3" and `$` required end-of-string | Anchors must cover the whole string, not just a prefix | Changed to `CYP\d+[A-Z]*\d*`; verified with 8 representative genes |
| Treat CTD `DirectEvidence=therapeutic` rows as adverse-outcome evidence | FENTANYL + Apnea appeared as a therapeutic relation (neonatal care context); 728 rows excluded overall | The same substance–disease pair can carry opposite relation directions | Used `marker/mechanism` only; recorded excluded counts per source |
| Read ClinicalTrials.gov registration conditions as evidence of what a drug causes | AMFETAMINE conditions included ADHD and schizophrenia — treatment and model-use contexts, not adverse effects | Registration conditions record what was studied, not what the drug causes | Stated this explicitly in figure title and text; counted unique CTD terms to avoid double-counting synonyms |
| Aggregate ClinPGx annotation rows as independent evidence counts | CODEINE × CYP2D6 Level 1A appeared as 3 rows (Metabolism/PK, Toxicity, Efficacy) but is one association; 209 rows became 117 unique drug–gene associations | Rows per phenotype category are not independent observations | Reported association counts for evidence, row counts only when describing the table |
| Use `date.today()` to name input files in analysis scripts | On a different run day, files were not found; `read()` returned empty lists silently, producing a report with zeros (e.g., ChEMBL targets 0, CTD 42→0) | Silent failure with empty input is worse than a hard error; wrong numbers reached the report | Separated snapshot date from run date; made `read()` a `read_required()` that stops on missing or empty input; re-ran and confirmed byte-identical outputs |
| Place a legend inside the plot at `lower right` | The legend covered the GABRB3 node | Legend placement must be checked against the data after drawing | Moved legend to upper-left outside the axes, in empty space |

The most instructive pattern is that several wrong results came from treating a data field's name as proof of its content (target pref_name, SLC regex, therapeutic evidence, registration conditions, ClinPGx rows). Each time the fix was to check the actual values or relation direction, not to trust the field name. The silent-failure entries (date-dependent file names, gateway 504 on section 0) show that a run can produce a broken report and still exit successfully; both were caught by provenance checks, not by the generation script alone.

## 11. Limitations and what is not shown

- No AOP exists in AOP-Wiki for opioid-induced respiratory depression; KE 1425 belongs to AOPs whose outcome is Analgesia (therapeutic) (`configs/project.local.yaml`).
- ChEMBL cannot support the pharmacokinetic layer: it records what a substance acts on, not what metabolises it (`run_metadata.json`).
- ETHINAMATE (CHEMBL1576) failed to collect during a ChEMBL outage; SECOBARBITAL also has no surviving edge. Both are marked ID? (`experiment/results/s12_data_coverage.csv`).
- The quantitative layer is systematically thin for barbiturates and older sedatives. 11 of 42 substances (AMOBARBITAL, BUTALBITAL, PHENOBARBITAL, PENTOBARBITAL, METHAQUALONE, GLUTETHIMIDE, MEPROBAMATE, METHYPRYLON, CARISOPRODOL, NIMETAZEPAM, PHENTERMINE) have records but no numeric activity above the pChEMBL cut; this is a gap in ChEMBL coverage of older drugs, not evidence that they do not act on these targets (`experiment/results/s12_data_coverage.csv`).
- ClinPGx annotation rows are not independent observations: 209 rows collapse to 117 unique drug-gene associations, because the same association is split across phenotype categories (CODEINE × CYP2D6 appears as Metabolism/PK, Toxicity and Efficacy). All records are clinical annotations; no guideline or variant-annotation records are mixed in (`experiment/results/evidence_table.csv`).
- Most ClinPGx annotations are Level 3 (low) (`experiment/results/evidence_table.csv`).
- CTD associations reflect how much a substance has been studied, not how dangerous it is (`data/sources_manifest.csv`).
- Tissue expression of the target proteins was never checked. No expression database (for example Expression Atlas) was queried, so this analysis cannot say whether a target is present in the brainstem tissue that controls breathing. Binding a protein and that protein being expressed where the outcome arises are two different facts, and only the first is evidenced here. Not checked is not the same as not expressed: no absence of expression may be inferred from this gap (`run_metadata.json`).
- Reactome evidence here is pathway membership only. Individual reaction records were not opened, so the inputs, outputs and catalyst of each reaction are unverified, and set members were not separated from candidates, which Reactome adds by sequence similarity rather than by assay. Membership places a protein inside a pathway; it does not show which reaction step it performs or that it acts on any substance studied here (`experiment/results/evidence_table.csv`).
- Species mismatch: secondary species (rat, mouse, guinea pig) are kept separately from the human network; records from those species are not merged into the human pairs (`configs/project.local.yaml`).
- Binding-only measurements are not evidence of inhibition; they are recorded as `binds` (`experiment/results/evidence_table.csv`).
- Mixture toxicity was never measured in this project; shared adverse outcomes are co-annotation in CTD, not evidence of synergy (`run_metadata.json`).
- The record-loss table from the linking method (mapping_audit.csv) is reported there and not repeated here.

**Table 15. data coverage status for the 42 selected substances (experiment/results/s12_data_coverage.csv).**

| substance | data_status | quantitative_edges | qualitative_edges |
|---|---|---|---|
| ETHINAMATE | ID? | 0 | 0 |
| SECOBARBITAL | ID? | 0 | 0 |
| AMOBARBITAL | 1* | 0 | 1 |
| BUTALBITAL | 1* | 0 | 16 |
| CARISOPRODOL | 1* | 0 | 8 |
| GLUTETHIMIDE | 1* | 0 | 18 |

`1*` means records exist but none carry a numeric value above the pChEMBL cut; it is not evidence that the substance is inactive. `ID?` means identity or search unresolved at collection time. Neither status means the substance does not act on these targets; both are statements about database coverage and about this search.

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
