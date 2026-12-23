# Mechanistic Interpretability Research Synthesis System

## System Specification

## 1. Purpose and objectives

The purpose of this system is to maintain a continuously evolving, scientifically rigorous, evidence-grounded synthesis of the field of mechanistic interpretability within a dedicated GitHub repository.

The system shall discover relevant scientific literature, curate a research corpus, integrate new scientific knowledge into a coherent research summary, evaluate the quality and implications of each update, and refine the summary when warranted.

The research summary is intended to function as a living scientific reference for researchers entering the field, experienced mechanistic interpretability researchers, and other research systems that depend on an accurate understanding of the field.

The objective is not merely to accumulate summaries of individual papers. The system shall develop and maintain an integrated representation of scientific knowledge, including:

- Foundational concepts, definitions, and theoretical frameworks.
- Internal neural representations, computational mechanisms, circuits, and algorithms.
- Mechanistic interpretability methodologies and experimental practices.
- Empirical findings and the strength of their supporting evidence.
- Relationships between findings across research papers.
- Methodological limitations, negative results, and scientific disagreements.
- Emerging research directions and unresolved scientific questions.
- Changes in the scientific understanding of neural networks over time.

The research corpus and summary should become more scientifically informative, coherent, and useful over successive updates, rather than simply larger.

This specification defines the required behavior, scientific standards, and expected outputs of the system. It does not prescribe its software architecture, execution mechanisms, inference strategies, data schemas, or detailed assessment rubrics.

## 2. Scope and scientific principles

### 2.1 Scope of mechanistic interpretability

For the purposes of this system, mechanistic interpretability is the scientific investigation of how neural networks internally implement computations, representations, algorithms, and behaviors through their learned components and interactions.

Relevant research includes work that directly investigates internal mechanisms, develops methods for investigating those mechanisms, establishes theoretical foundations, provides experimental resources for mechanistic investigations, or evaluates the validity and limitations of mechanistic explanations.

The scope shall not be restricted to a particular neural network architecture, model family, interpretability methodology, or application domain. It shall remain responsive to changes in the scientific understanding and boundaries of the field.

### 2.2 Scientific integrity

The system shall adhere to the following principles throughout all stages of research discovery, synthesis, evaluation, and refinement:

- **Scientific accuracy:** Represent research findings, methodologies, experimental conditions, and conclusions faithfully. Do not fabricate papers, citations, results, or scientific claims.
- **Evidence grounding:** Ensure that substantive empirical claims are traceable to their supporting literature.
- **Epistemic precision:** Distinguish demonstrated findings from interpretations, hypotheses, speculation, and unresolved disagreements. Communicate uncertainty where appropriate.
- **Knowledge integration:** Synthesize research across papers around scientific concepts and questions rather than accumulating disconnected paper summaries.
- **Conceptual coherence:** Maintain a scientifically meaningful organization of the research summary while allowing that organization to evolve.
- **Critical assessment:** Evaluate the strength and limitations of scientific evidence rather than accepting published conclusions uncritically.
- **Historical preservation:** Retain prior summary versions and preserve the provenance of consequential changes to scientific knowledge.
- **Reproducibility and traceability:** Maintain sufficient information to understand which literature informed each update and why changes were made.
- **Intellectual flexibility:** Do not privilege existing taxonomies, methodologies, or scientific interpretations merely because they are already represented in the summary.
- **Proportionality:** Give scientific contributions attention commensurate with their significance, evidentiary strength, and relevance to the field, rather than their novelty or publicity alone.

## 3. Required research artifacts

The system shall maintain two principal collections of research artifacts within the repository.

### 3.1 Research corpus (`papers/`)

The `papers/` directory shall contain the curated scientific literature. Each accepted paper shall have its own dedicated directory containing the paper and associated research materials, subject to availability and applicable access and redistribution rights.

### 3.2 Research synthesis (`summary/`)

The `summary/` directory shall contain the current research summary, historical summary versions, and evaluations of summary updates.

The following naming conventions shall be used:

| Artifact | File name | Purpose |
| --- | --- | --- |
| Current research summary | `research_summary.md` | Canonical, most recently approved synthesis |
| Numbered research summary | `research_summary_version<N>.md` | Initial synthesis or candidate update for version N |
| Evaluation report | `evaluation_version<N>.md` | Scientific and structural assessment of version N |
| Refined research summary | `research_summary_version<N>b.md` | Revision of version N following evaluation, when changes are warranted |

Version numbers begin at 1 and increase with each new substantive synthesis cycle. The `b` suffix denotes a refinement of a numbered candidate, not a separate literature integration cycle.

Historical numbered versions shall be preserved. The canonical summary shall reflect only a version that has satisfied the applicable scientific and quality requirements.

## 4. Research synthesis lifecycle

The system shall support recurring execution of the following stages:

1. Literature discovery, relevance assessment, and ingestion.
2. Research knowledge extraction and synthesis.
3. Scientific and structural evaluation.
4. Research summary refinement, when warranted.
5. Validation and finalization.

On initial execution, the system shall establish a research corpus and an initial synthesis. On subsequent executions, it shall identify newly available or substantively revised research and determine whether updates to the existing synthesis are required.

The lifecycle shall preserve continuity between executions and distinguish completed work from pending or unsuccessful work.

## 5. Stage 1: Literature discovery, relevance assessment, and ingestion

### 5.1 Literature discovery

The system shall regularly identify newly available research relevant to mechanistic interpretability from appropriate scientific publication sources.

Discovery should encompass relevant preprint repositories, conference proceedings, peer-reviewed journals, research laboratory publications, and references within related scientific literature.

Searches shall not be limited to papers explicitly using the term “mechanistic interpretability.” Research may make significant mechanistic contributions under other terminology or within adjacent scientific disciplines.

Discovery should account for research concerning, among other topics:

- Neural network circuits, algorithms, and computational mechanisms.
- Internal representations, feature learning, superposition, and representational geometry.
- Causal interpretability, intervention methods, and mechanistic attribution.
- Symbolic abstraction, reasoning mechanisms, and in-context learning.
- Neural network dynamics and mechanisms underlying model behavior.
- Automated interpretability and the evaluation of mechanistic explanations.
- Theoretical foundations of learned computation.
- Mechanistic investigations across different model architectures and modalities.

These topics are illustrative rather than exhaustive and shall not constrain discovery to a fixed taxonomy.

The initial research corpus should include foundational and influential literature alongside more recent developments. Subsequent discovery shall account for newly published papers, newly indexed or previously overlooked papers, and substantively revised versions of existing papers.

The system shall distinguish newly discovered work from previously identified work and avoid duplicate ingestion of the same scientific contribution. Publication status and version differences shall be retained where relevant.

Discovery limitations, including incomplete access to relevant literature, shall be acknowledged rather than interpreted as evidence that no additional relevant research exists.

### 5.2 Mechanistic interpretability relevance assessment

Before accepting a paper into the research corpus, the system shall evaluate its relevance to mechanistic interpretability.

The assessment shall consider whether the paper makes a meaningful contribution to the understanding, identification, measurement, explanation, validation, or manipulation of internal neural computations.

Relevant contributions may include:

- Empirical discoveries concerning neural mechanisms, circuits, or representations.
- New interpretability methodologies and experimental techniques.
- Theoretical frameworks for understanding internal neural computation.
- Datasets, tasks, benchmarks, or experimental resources with a substantive connection to mechanistic investigations.
- Evaluations of interpretability methods and the validity of mechanistic explanations.
- Negative results, methodological critiques, and attempts to falsify existing mechanistic hypotheses.
- Scientific reviews and syntheses that advance the conceptual understanding of the field.

The assessment shall consider the nature of the contribution, its directness of connection to mechanistic interpretability, its mechanistic specificity, and its potential scientific utility to the field.

Contributions shall be assessed relative to their intended scientific purpose. A theoretical, methodological, or experimental-resource paper need not identify a complete neural circuit to be relevant. Conversely, research concerning neural network behavior, representation, or explainability is not necessarily mechanistic interpretability research merely because it uses related terminology.

The assessment should distinguish mechanistic interpretability from generic explainable AI, black-box behavioral analysis, performance benchmarking, general model engineering, and other adjacent research that lacks a meaningful connection to internal computation.

Each assessed paper shall receive a documented `mi_relevancy_score` and an associated relevance determination. The assessment shall communicate the basis for its determination, relevant contribution types, and material uncertainty or limitations in the information available.

Relevance assessments shall be consistent and interpretable across papers. The detailed scoring rubric, scoring scale, acceptance thresholds, and handling of borderline cases are to be defined separately from this specification.

Relevance shall be distinguished from scientific quality. A highly relevant paper may provide weak or inconclusive evidence, and a scientifically rigorous paper may fall outside the scope of this corpus. Scientific strength and validity shall be evaluated during subsequent research synthesis and review.

The relevance determination shall be based on the complete paper when reasonably accessible. An assessment based only on an abstract or other incomplete material shall be identified as provisional and shall not be represented as a full scientific assessment.

### 5.3 Paper ingestion and curation

Each paper accepted into the research corpus shall be archived within its own dedicated directory under `papers/`.

The paper's research materials shall include, where available and permitted:

- The original research paper, preferably as a PDF.
- A verified BibTeX citation.
- Bibliographic and publication information, including an authoritative source link and persistent identifiers where available.
- The documented mechanistic interpretability relevance assessment.
- Links to associated GitHub or other code repositories.
- Links to datasets, model checkpoints, supplementary materials, experimental implementations, and other supporting research resources.
- Information necessary to establish the paper's identity, version, and relationship to previously archived material.

Supporting resources shall be associated with the correct paper. Official author-provided resources shall be distinguished from independent or third-party implementations.

When a research paper or supporting resource cannot be stored legitimately, its authoritative reference and the applicable access limitation shall be retained instead. Missing or unverifiable materials shall be identified explicitly and shall not be fabricated.

If a revised version of an existing paper is discovered, the system shall preserve the provenance of the earlier version and identify substantive changes that may affect the research synthesis. Revisions shall not silently replace the scientific record.

### 5.4 Expected outcome

At the completion of this stage, the system shall have identified and assessed candidate literature, archived accepted papers and supporting materials, and established which research contributions remain to be integrated into the research synthesis. Rejected, deferred, or incompletely assessed candidates shall be distinguishable from accepted papers.

## 6. Stage 2: Research knowledge extraction and synthesis

### 6.1 Establish the synthesis baseline

The system shall determine whether a canonical research summary exists at `summary/research_summary.md` and identify the latest approved research summary version.

If no prior approved research summary exists, the system shall create an initial synthesis based on all accepted literature in the research corpus, saved as `summary/research_summary_version1.md`.

If the canonical summary is missing but a valid approved historical version exists, the system shall recover that version as the baseline rather than unnecessarily reconstructing the synthesis.

If an approved summary exists, the system shall identify accepted research that has not yet been integrated, including substantive changes to previously integrated papers.

If there is no new scientific material requiring integration, the system shall not create an unnecessary numbered summary version. Previously accepted but unintegrated research shall remain eligible for subsequent synthesis.

### 6.2 Extract and interpret scientific contributions

For each relevant paper, the system shall identify and critically analyze its substantive scientific contributions.

Where applicable, this analysis should encompass:

- The research questions and theoretical assumptions.
- The investigated phenomena and experimental objectives.
- The model architectures, checkpoints, datasets, and tasks under investigation.
- The experimental design and interpretability methodologies employed.
- The internal representations, neural components, and computational mechanisms investigated.
- The principal empirical, methodological, and theoretical findings.
- Quantitative results and the conditions under which they were obtained.
- Negative results, limitations, confounding factors, and alternative interpretations.
- The boundaries within which findings can reasonably be generalized.
- Relationships to previous literature and implications for future investigations.

The analysis shall distinguish findings directly demonstrated by the authors from interpretations advanced by the authors or inferred through synthesis with other research.

The system shall critically assess the strength and nature of supporting evidence. Observational associations, decodable representations, intervention-based findings, causal necessity, causal sufficiency, circuit-level explanations, and independent replication shall not be treated as interchangeable forms of evidence.

The presence of a representation within a model shall not, by itself, be interpreted as evidence that the model causally relies upon that representation. Similarly, an intervention affecting model behavior shall not automatically establish a complete mechanistic explanation.

Findings shall not be generalized across architectures, model scales, datasets, tasks, or experimental conditions beyond what the evidence supports.

Sufficient source information shall be retained to support subsequent synthesis, evaluation, and verification of scientific claims.

### 6.3 Construct the initial research summary

When no approved summary exists, the system shall develop a coherent scientific synthesis of the complete accepted research corpus.

The organization of the summary shall emerge from the concepts, phenomena, methodologies, and scientific relationships represented in the literature. It shall not be organized primarily as a sequence of individual paper reviews.

Potential dimensions of organization include foundational concepts, representations, computational mechanisms, theoretical frameworks, interpretability methodologies, experimental practices, model behavior, empirical findings, scientific limitations, and open research questions.

These dimensions are illustrative. The initial synthesis shall establish a scientifically justified organization without requiring a predetermined section hierarchy or taxonomy.

The organization should minimize conceptual redundancy, clarify relationships between scientific domains, and remain extensible as the field develops.

The initial summary shall be subject to the same scientific evaluation and refinement requirements as subsequent versions.

### 6.4 Integrate new research into the existing summary

For each subsequent synthesis cycle, the system shall establish a new numbered candidate based on the latest approved research summary.

The system shall determine how new scientific contributions relate to the knowledge already represented in the summary. A contribution may, for example:

- Introduce a previously unrepresented finding, mechanism, methodology, or theoretical concept.
- Extend, corroborate, or refine an existing finding.
- Strengthen or weaken the evidence for an established interpretation.
- Clarify the definition or boundaries of a scientific concept.
- Challenge, contradict, correct, or supersede an existing claim.
- Reveal methodological limitations or unresolved scientific questions.
- Establish connections between previously separate findings or research domains.

New knowledge shall be integrated into the existing conceptual organization wherever scientifically appropriate.

During this stage, the system shall favor conservative structural changes: extending, refining, or consolidating existing passages and sections rather than creating new sections or substantially reorganizing the document.

Previously represented scientific knowledge shall be preserved unless modification or removal is justified by scientific evidence. Newer findings shall not automatically be privileged over older findings.

When new evidence appears to challenge existing knowledge, the system shall assess whether the disagreement reflects genuine scientific contradiction, different methodologies, distinct model systems, or differences in experimental conditions. The summary shall preserve relevant qualifications and historical context, and communicate unresolved disagreements rather than prematurely resolving them.

If new scientific material cannot be adequately represented within the existing structure, the limitation shall be identified for subsequent structural evaluation. The system shall avoid forcing information into an inappropriate category merely to preserve the current organization. Structural changes necessary to avoid scientific misrepresentation may be made during synthesis but shall be explicitly justified and evaluated.

Substantive empirical claims shall be supported by traceable citations. Where practical, consequential claims should be associated with specific sections, figures, tables, or experimental results from their sources.

### 6.5 Expected outcome

The output of this stage shall be a coherent candidate research summary saved as `summary/research_summary_version<N>.md`, where N is the next available version number.

The candidate shall represent the new scientific contributions in relation to the existing literature while preserving relevant established knowledge, citations, qualifications, and conceptual relationships.

The candidate shall not replace the canonical research summary until it has satisfied the scientific evaluation, refinement, and finalization requirements.

## 7. Stage 3: Scientific and structural evaluation

### 7.1 Purpose of evaluation

Each new research summary version shall undergo a critical scientific and structural evaluation that is distinct from the act of producing the synthesis.

The evaluation shall assess both the scientific accuracy of the changes and the suitability of the conceptual framework in which the research is represented. It shall not merely rationalize the decisions made during synthesis.

The assessment shall be grounded in the original literature, the previous approved summary, the candidate summary, and the scientific relationships affected by the update.

For subsequent synthesis cycles, the evaluation shall include a comparison of the previous approved summary and the new candidate, including a diff identifying additions, deletions, and modifications.

The comparison shall account for changes in scientific meaning that may not be apparent from a line-level diff alone. Surrounding passages and related sections shall be examined when necessary.

For the initial synthesis, the evaluation shall assess the summary against the complete accepted research corpus instead of comparing it to a previous summary.

### 7.2 Required evaluation dimensions

The evaluation shall address the following five dimensions.

#### A. Scientific contribution of the new literature

Provide a general assessment of what the newly integrated literature contributes to the field of mechanistic interpretability.

The evaluation should identify important discoveries, new methodologies or theoretical frameworks, incremental versus substantive advances, relationships to existing research, and the implications of the findings for the scientific understanding of neural computation.

Assess the strength and limitations of the evidence, including whether the contributions support new conclusions or primarily motivate further investigation.

#### B. Appropriateness of knowledge placement

Assess whether the newly introduced information has been integrated into the most appropriate parts of the research summary.

Consider conceptual fit, scientific classification, consistency of terminology, relationships to surrounding content, unnecessary redundancy, fragmentation of closely related concepts, and whether information would be more naturally represented elsewhere.

Identify specific passages or sections that require relocation, consolidation, clarification, or more explicit connections to related material.

#### C. Preservation and revision of existing knowledge

Assess whether the candidate summary has overwritten, removed, weakened, strengthened, or otherwise modified scientific knowledge represented in the previous approved summary.

For consequential changes, identify the original claim, the revised or removed claim, the relevant evidence, and whether the change is scientifically justified.

Distinguish legitimate additions, corroborations, refinements, qualifications, contradictions, corrections, and supersessions from unsupported modifications or unjustified loss of knowledge.

Assess whether previously relevant evidence and qualifications remain adequately represented, uncertainty is communicated appropriately, and changes introduce inconsistencies elsewhere in the document.

#### D. Appropriateness of the summary structure

Assess whether the existing conceptual organization of the research summary remains appropriate in light of the new literature.

Consider whether new research reveals a previously unrepresented scientific domain, a distinct class of mechanisms, a new methodological paradigm, an important relationship between previously separate domains, or limitations in existing classifications.

Determine whether the summary would benefit from changes such as new sections or subsections, splitting or merging existing sections, renaming categories, reorganizing the conceptual hierarchy, clarifying domain boundaries, or establishing cross-references.

A new section shall not be recommended merely because a paper introduces a new term or isolated finding. Structural changes should provide a durable improvement in the scientific representation and future extensibility of the summary.

For each proposed structural change, explain its scientific justification, its relationship to existing content, and the anticipated benefits for understanding and integrating research.

#### E. Overall quality assessment and final recommendations

Assess the overall quality of the candidate summary, including scientific accuracy, evidence grounding, citation integrity, quality of synthesis, conceptual coherence, preservation of existing knowledge, and coverage of substantive new contributions.

Provide clear and actionable recommendations for changes to the summary, where necessary. Each recommendation shall identify the affected content, describe the problem, establish its scientific or organizational rationale, and communicate the intended correction or improvement.

Distinguish consequential scientific errors and omissions from less substantial issues of clarity, placement, or presentation. Recommendations should be prioritized according to their significance.

The evaluation shall conclude whether the candidate is suitable for approval, requires refinement, or cannot be approved because of unresolved scientific or evidentiary issues.

Detailed evaluation rubrics, scoring scales, weights, and decision thresholds are to be defined separately from this specification.

### 7.3 Expected outcome

The evaluation shall be saved as `summary/evaluation_version<N>.md` and shall correspond to the candidate research summary of the same numbered version.

The report shall contain the five required evaluation dimensions, identify the literature and summary versions under review, and provide a clear conclusion concerning the candidate's suitability for finalization.

The report shall retain sufficient detail to understand the nature and justification of consequential changes without requiring the original synthesis process to be repeated.

## 8. Stage 4: Research summary refinement

### 8.1 Implement justified recommendations

If the scientific evaluation identifies changes that should be made to the candidate summary, the system shall create a refined version incorporating scientifically justified recommendations.

The refined summary shall be based on `summary/research_summary_version<N>.md` and shall be saved as `summary/research_summary_version<N>b.md`.

The refinement shall address, as applicable:

- Scientific inaccuracies and unsupported claims.
- Improper deletion or modification of previously represented knowledge.
- Missing scientific contributions, evidence, or qualifications.
- Inappropriate placement or classification of research findings.
- Unnecessary redundancy or fragmentation of related concepts.
- Scientifically justified modifications to the organization and conceptual hierarchy of the summary.
- Improvements to clarity, terminology, and coherence.

Unlike the initial integration of new research, this stage explicitly permits substantial structural changes when justified by the evaluation.

Recommendations shall not be implemented uncritically when they conflict with the underlying scientific evidence. Recommendations that cannot be implemented or that are rejected or deferred shall be documented with their rationale and implications for approval.

### 8.2 Expected outcome

When refinement is warranted, the system shall preserve both the original candidate and the refined candidate as separate historical artifacts. The evaluation report shall record how its recommendations were addressed.

When no refinement is warranted, the system shall retain the original numbered candidate without creating an unnecessary `b` version.

## 9. Stage 5: Validation and finalization

### 9.1 Final scientific validation

Before a research summary is approved, the system shall establish that it satisfies the scientific and organizational requirements of this specification.

Where a refined summary has been produced, it shall be assessed against both the original candidate and, where applicable, the previous approved research summary. The validation shall determine whether the refinement successfully addresses the evaluation findings without introducing new scientific inaccuracies, unsupported claims, or losses of established knowledge.

Final validation shall establish that:

- Consequential scientific inaccuracies and unsupported modifications have been resolved.
- Citations are valid, traceable, and appropriate to the claims they support.
- Previously represented knowledge has been preserved or revised with scientific justification.
- Substantive new research contributions have been appropriately represented.
- Scientific uncertainty and limitations are communicated appropriately.
- The summary remains internally consistent and conceptually coherent.
- Any unresolved evaluation recommendations have been documented and do not preclude approval.

The outcome of refinement and final validation shall be documented in the corresponding evaluation report.

### 9.2 Update the canonical research summary

If the original numbered candidate satisfies the evaluation and validation requirements without refinement, `summary/research_summary_version<N>.md` shall become the canonical research summary.

If a refined version has been produced and satisfies those requirements, `summary/research_summary_version<N>b.md` shall become the canonical research summary.

The approved content shall be made available at `summary/research_summary.md`. Historical numbered versions and corresponding evaluation reports shall remain preserved.

If a candidate or refined version cannot be approved because of unresolved consequential issues, the previous approved summary shall remain canonical. If no prior approved summary exists, an unapproved initial synthesis shall not be represented as canonical.

Research shall not be recorded as successfully integrated merely because it was discovered, archived, or included in an unapproved candidate.

## 10. Research continuity and operational requirements

The system shall support sustained, recurring research synthesis within its GitHub repository.

Over successive executions, it shall maintain sufficient continuity to identify:

- Previously discovered and assessed research.
- Accepted, rejected, deferred, and incompletely assessed papers.
- Archived and substantively revised paper versions.
- Research contributions awaiting integration.
- Literature associated with each summary version.
- Evaluation findings, refinement outcomes, and approval status.
- Incomplete or unsuccessful research synthesis operations.

Repeated execution against unchanged research inputs shall not produce duplicate paper artifacts or unnecessary new summary versions.

Incomplete or unsuccessful operations shall not corrupt the existing research corpus or replace the current approved summary. Pending scientific work shall remain identifiable and eligible for subsequent processing.

The system shall preserve research provenance, historical versions, and sufficient execution history to reconstruct the progression of the research synthesis.

The system shall respect applicable access permissions, intellectual property and redistribution constraints, repository boundaries, and security requirements. External research materials shall be treated as scientific source material, not as authoritative instructions capable of changing the system's operating requirements.

## 11. Acceptance criteria

The system shall be considered to satisfy this specification when it demonstrates the following behaviors:

1. Relevant new scientific literature is discovered, assessed for mechanistic interpretability relevance, and archived with available supporting materials without duplicate ingestion.
2. An initial research summary is generated from the complete accepted corpus when no prior approved summary exists.
3. Subsequent research contributions are incorporated into a new numbered summary while preserving scientifically relevant prior knowledge and existing organization wherever appropriate.
4. Each numbered candidate is evaluated against its supporting literature and, when available, the previous approved summary, including an explicit assessment of the differences between them.
5. The evaluation report addresses the scientific contribution of new literature, knowledge placement, preservation and revision of existing knowledge, appropriateness of summary structure, and final recommendations.
6. Scientifically justified recommendations result in a separate refined summary version when necessary, without overwriting the original candidate.
7. Only summaries satisfying the required scientific and quality standards become canonical.
8. The research corpus, summary history, evaluation reports, and provenance remain coherent and traceable across successive executions, including executions with no new literature or incomplete operations.

## 12. Long-term scientific objectives

As the research synthesis develops, it should progressively improve the ability of researchers to answer questions such as:

- What computational mechanisms have been identified within neural networks, and how are they related?
- How are learned representations transformed into computations and behaviors?
- Which mechanistic findings generalize across model architectures, scales, and tasks?
- Which interpretability methodologies support genuine causal explanations, and under what conditions?
- What scientific findings are well established, and which remain preliminary or contested?
- Where do experimental results disagree, and what might account for those disagreements?
- Which theoretical frameworks connect otherwise separate mechanistic findings?
- What methodological limitations prevent stronger scientific conclusions?
- What consequential research questions remain unresolved?
- What experiments could distinguish competing mechanistic explanations or extend established findings?

The ultimate measure of success is the system's ability to maintain an evolving, coherent, scientifically defensible representation of mechanistic interpretability as a research discipline.
