# Literature review

## Scope and method

This targeted review covers 31 works. Sources were accessed on 2026-11-30. Searches combined method names and terms for multi-hop QA, graph paths, cost-aware routing, evidence coverage, provenance, verification and stopping. The review prioritizes original proceedings, author manuscripts and dataset repositories. BM25 is a scholarly review of its authors' probabilistic relevance work. Findings below describe each study's own setting. They provide neither pooled effect estimates nor a systematic priority search.

The main split is between retrieval that finds relevant passages and retrieval that gathers enough jointly supporting evidence to justify an answer. Dense and sparse ranking address the former. IRCoT and EfficientRAG gather evidence iteratively, while PropRAG and HippoRAG connect information through graph structure. HALT already uses generated hop claims and evidence checks to decide when to stop. Any contribution here must isolate what source-span verification of graph relations adds to that existing idea. IndexRAG offers a complementary single-pass comparison that charges reasoning work to indexing. [HALT](https://aclanthology.org/2026.findings-emnlp.343/) · [PropRAG](https://aclanthology.org/2025.emnlp-main.317/) · [IndexRAG](https://aclanthology.org/2026.findings-aacl.175/)

## Paper records

### Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks

Patrick Lewis, Ethan Perez, Aleksandra Piktus, Fabio Petroni, Vladimir Karpukhin, Naman Goyal, Heinrich Küttler, Mike Lewis, Wen-tau Yih, Tim Rocktäschel, Sebastian Riedel, Douwe Kiela. 2020. NeurIPS. Peer-reviewed publication. [Primary source](https://proceedings.neurips.cc/paper/2020/hash/6b493230205f780e1bc26945df7481e5-Abstract.html)

- **Problem** — Knowledge access in parametric generators.
- **Method and contribution** — Joint dense retrieval and sequence generation with sequence- or token-level document marginalization. Established a trainable retrieve-and-generate formulation.
- **Reported findings** — Reported leading results on three open-domain QA tasks and greater factuality than its parametric baseline in generation.
- **Limitation and AGRA relevance** — No explicit path verification or stop policy. Defines the historical RAG reference.

### Dense Passage Retrieval for Open-Domain Question Answering

Vladimir Karpukhin, Barlas Oguz, Sewon Min, Patrick Lewis, Ledell Wu, Sergey Edunov, Danqi Chen, Wen-tau Yih. 2020. EMNLP. Peer-reviewed publication. [Primary source](https://aclanthology.org/2020.emnlp-main.550/)

- **Problem** — Lexical mismatch in passage search.
- **Method and contribution** — Dual encoders trained with positive passages and hard negatives. Demonstrated practical supervised dense retrieval.
- **Reported findings** — Reported 9–19 percentage points higher top-20 retrieval accuracy than its Lucene BM25 baseline on studied open QA benchmarks.
- **Limitation and AGRA relevance** — Training and corpus shift affect transfer. Dense retrieval control.

### The Probabilistic Relevance Framework: BM25 and Beyond

Stephen Robertson, Hugo Zaragoza. 2009. Foundations and Trends in Information Retrieval. Peer-reviewed publication. [Primary source](https://doi.org/10.1561/1500000019)

- **Problem** — Probabilistic ranking of documents.
- **Method and contribution** — Derives and reviews BM25, BM25F and extensions. Explains term saturation, length normalization and field weighting.
- **Reported findings** — Synthesizes earlier empirical experience and discusses parameter tuning. The review has no comparable multi-hop QA experiment.
- **Limitation and AGRA relevance** — Lexical matching can miss paraphrases. Sparse control and scoring rationale.

### Reciprocal Rank Fusion Outperforms Condorcet and Individual Rank Learning Methods

G. V. Cormack, C. L. A. Clarke, Stefan Büttcher. 2009. SIGIR (short paper). Peer-reviewed publication. [Primary source](https://cormack.uwaterloo.ca/cormacksigir09-rrf.pdf)

- **Problem** — Fusing rankings from multiple IR systems.
- **Method and contribution** — Adds reciprocal rank contributions across input lists. Simple rank-only fusion avoids score-scale alignment.
- **Reported findings** — Outperformed individual component rankings and Condorcet Fuse in reported TREC experiments and performed strongly on LETOR 3.
- **Limitation and AGRA relevance** — Rank ignores score magnitude and fusion requires extra searches. Hybrid retrieval baseline.

### BEIR: A Heterogenous Benchmark for Zero-shot Evaluation of Information Retrieval Models

Nandan Thakur, Nils Reimers, Andreas Rücklé, Abhishek Srivastava, Iryna Gurevych. 2021. NeurIPS Datasets and Benchmarks. Peer-reviewed publication. [Primary source](https://arxiv.org/abs/2104.08663)

- **Problem** — Zero-shot retrieval transfer.
- **Method and contribution** — Benchmark of 18 retrieval datasets with multiple retrieval families. Cross-domain ranking and efficiency comparison.
- **Reported findings** — BM25 was robust and reranking and late interaction performed strongly at greater cost.
- **Limitation and AGRA relevance** — Retrieval relevance does not establish full reasoning-chain coverage. Motivates strong lexical controls and cost accounting.

### From Local to Global: A Graph RAG Approach to Query-Focused Summarization

Darren Edge, Ha Trinh, Newman Cheng, Joshua Bradley, Alex Chao, Apurva Mody, Steven Truitt, Dasha Metropolitansky, Robert Osazuwa Ness, Jonathan Larson. 2024. arXiv preprint, revised 2025. [Primary source](https://arxiv.org/abs/2404.16130)

- **Problem** — Global questions requiring corpus-wide synthesis.
- **Method and contribution** — Extract entities and relations, cluster graph communities, summarize then aggregate. Introduces hierarchical graph summaries for global queries.
- **Reported findings** — Reported better comprehensiveness and diversity than its vector-RAG comparator on global summarization.
- **Limitation and AGRA relevance** — Global summary evaluation differs from short evidence-annotated QA, and construction consumes resources. Distinguishes community-summary GraphRAG from passage-path retrieval.

### HippoRAG: Neurobiologically Inspired Long-Term Memory for Large Language Models

Bernal Jiménez Gutiérrez, Yiheng Shu, Yu Gu, Michihiro Yasunaga, Yu Su. 2024. NeurIPS. Peer-reviewed publication. [Primary source](https://proceedings.neurips.cc/paper_files/paper/2024/hash/6ddc001d07ca4f319af96a3024f6dbd1-Abstract-Conference.html)

- **Problem** — Connecting information across passages.
- **Method and contribution** — Open information extraction graph plus personalized PageRank. Associative passage discovery without repeating conventional searches.
- **Reported findings** — Reported gains on multi-hop QA and favorable single-step efficiency in its configuration.
- **Limitation and AGRA relevance** — Sensitive to entity linking and preprocessing. Closest fixed associative graph baseline.

### From RAG to Memory: Non-Parametric Continual Learning for Large Language Models

Bernal Jiménez Gutiérrez, Yiheng Shu, Weijian Qi, Sizhe Zhou, Yu Su. 2025. ICML. Peer-reviewed publication. [Primary source](https://proceedings.mlr.press/v267/gutierrez25a.html)

- **Problem** — Continual knowledge integration without parameter updates.
- **Method and contribution** — Integrates phrases and passages in graph-based retrieval with recognition memory. Improves associative and factual retrieval with linked passage representations.
- **Reported findings** — Reported overall performance gains across QA tasks compared with earlier systems.
- **Limitation and AGRA relevance** — Index build and evaluation settings affect cost comparisons. Strong current graph reference.

### Adaptive-RAG: Learning to Adapt Retrieval-Augmented Large Language Models through Question Complexity

Soyeong Jeong, Jinheon Baek, Sukmin Cho, Sung Ju Hwang, Jong Park. 2024. NAACL. Peer-reviewed publication. [Primary source](https://aclanthology.org/2024.naacl-long.389/)

- **Problem** — One retrieval strategy wastes resources across mixed complexity.
- **Method and contribution** — Classifier routes to zero, single or iterative retrieval. Separates pre-query routing from retrieval branches.
- **Reported findings** — Reported favorable effectiveness and efficiency on mixed QA benchmarks.
- **Limitation and AGRA relevance** — Initial complexity label cannot reflect newly observed evidence. Routing baseline and RQ1 comparator.

### Self-RAG: Learning to Retrieve, Generate, and Critique through Self-Reflection

Akari Asai, Zeqiu Wu, Yizhong Wang, Avirup Sil, Hannaneh Hajishirzi. 2024. ICLR. Peer-reviewed publication. [Primary source](https://arxiv.org/abs/2310.11511)

- **Problem** — Indiscriminate retrieval and unsupported generation.
- **Method and contribution** — Trains retrieval and critique tokens and uses them in decoding. Joint retrieval decisions and support assessment.
- **Reported findings** — Reported gains across several QA and generation tasks, including citation accuracy.
- **Limitation and AGRA relevance** — Requires specialized training and self-assessment can err. Compare adaptive support assessment.

### Corrective Retrieval Augmented Generation

Shi-Qi Yan, Jia-Chen Gu, Yun Zhu, Zhen-Hua Ling. 2026. Findings of AACL. Peer-reviewed publication. [Primary source](https://aclanthology.org/2026.findings-aacl.151/)

- **Problem** — Low-quality retrieval harms generation.
- **Method and contribution** — Grades retrieved documents, refines evidence and can fall back to external search. Conditional correction of retrieved evidence.
- **Reported findings** — Reported improvements across tested QA and generation benchmarks.
- **Limitation and AGRA relevance** — External web fallback changes corpus and reproducibility. Reference for recovery under weak retrieval.

### Interleaving Retrieval with Chain-of-Thought Reasoning for Knowledge-Intensive Multi-Step Questions

Harsh Trivedi, Niranjan Balasubramanian, Tushar Khot, Ashish Sabharwal. 2023. ACL. Peer-reviewed publication. [Primary source](https://aclanthology.org/2023.acl-long.557/)

- **Problem** — Later searches depend on earlier reasoning.
- **Method and contribution** — Interleaves generated intermediate steps with text retrieval. Demonstrates retrieval feedback across reasoning steps.
- **Reported findings** — Reported retrieval and QA gains on four multi-step datasets.
- **Limitation and AGRA relevance** — Intermediate text can drift and adds inference cost. Graph-free iterative control.

### ReAct: Synergizing Reasoning and Acting in Language Models

Shunyu Yao, Jeffrey Zhao, Dian Yu, Nan Du, Izhak Shafran, Karthik Narasimhan, Yuan Cao. 2023. ICLR. Peer-reviewed publication. [Primary source](https://arxiv.org/abs/2210.03629)

- **Problem** — Reasoning benefits from interaction with external tools.
- **Method and contribution** — Prompts interleaved reasoning, actions and observations. General agentic search pattern with inspectable actions.
- **Reported findings** — Reported benefits on knowledge tasks including HotpotQA and FEVER, and interactive benchmarks.
- **Limitation and AGRA relevance** — Action traces alone do not establish entailment. Agentic comparator and logging precedent.

### Go for a Walk and Arrive at the Answer: Reasoning Over Paths in Knowledge Bases using Reinforcement Learning

Rajarshi Das, Shehzaad Dhuliawala, Manzil Zaheer, Luke Vilnis, Ishan Durugkar, Akshay Krishnamurthy, Alex Smola, Andrew McCallum. 2018. ICLR. Peer-reviewed publication. [Primary source](https://arxiv.org/abs/1711.05851)

- **Problem** — Multi-edge inference over incomplete symbolic KBs.
- **Method and contribution** — Policy-gradient agent traverses relations from a starting entity. Learns query-conditioned graph navigation.
- **Reported findings** — Reported competitive results across seven KB datasets.
- **Limitation and AGRA relevance** — Symbolic terminal entities differ from source-cited natural-language answers. Sequential graph action precedent.

### Active Retrieval Augmented Generation

Zhengbao Jiang, Frank Xu, Luyu Gao, Zhiqing Sun, Qian Liu, Jane Dwivedi-Yu, Yiming Yang, Jamie Callan, Graham Neubig. 2023. EMNLP. Peer-reviewed publication. [Primary source](https://aclanthology.org/2023.emnlp-main.495/)

- **Problem** — Single initial retrieval is inadequate for long generation.
- **Method and contribution** — Uses low-confidence predicted tokens to trigger retrieval for regeneration. Confidence-driven retrieval during decoding.
- **Reported findings** — Competitive or better results across four long-form tasks in the paper.
- **Limitation and AGRA relevance** — Token confidence can diverge from missing-hop support. Uncertainty trigger comparator.

### EfficientRAG: Efficient Retriever for Multi-Hop Question Answering

Ziyuan Zhuang, Zhiyang Zhang, Sitao Cheng, Fangkai Yang, Jia Liu, Shujian Huang, Qingwei Lin, Saravan Rajmohan, Dongmei Zhang, Qi Zhang. 2024. EMNLP. Peer-reviewed publication. [Primary source](https://aclanthology.org/2024.emnlp-main.199/)

- **Problem** — LLM calls each retrieval hop are expensive.
- **Method and contribution** — Iteratively filters relevant spans and generates next queries using trained modules. Reduces dependence on per-hop LLM querying.
- **Reported findings** — Authors report retrieval and QA improvements on three multi-hop benchmarks.
- **Limitation and AGRA relevance** — Model and training signal can depend on benchmark distribution. Efficiency and progressive retrieval comparator.

### MBA-RAG: a Bandit Approach for Adaptive Retrieval-Augmented Generation through Question Complexity

Xiaqiang Tang, Qiang Gao, Jian Li, Nan Du, Qi Li, Sihong Xie. 2025. COLING. Peer-reviewed publication. [Primary source](https://aclanthology.org/2025.coling-main.218/)

- **Problem** — Routing should balance quality and retrieval effort.
- **Method and contribution** — Contextual bandit selects retrieval strategy from question context. Learns reward-sensitive routing.
- **Reported findings** — Reported favorable quality–efficiency comparisons in its QA experiments.
- **Limitation and AGRA relevance** — Single route selection cannot directly credit individual later graph steps. Cost-aware routing precedent.

### PropRAG: Guiding Retrieval with Beam Search over Proposition Paths

Jingjin Wang, Jiawei Han. 2025. EMNLP. Peer-reviewed publication. [Primary source](https://aclanthology.org/2025.emnlp-main.317/)

- **Problem** — Triples can collapse source context.
- **Method and contribution** — Builds proposition graph and uses LLM-free online beam search. Preserves richer facts and surfaces multi-step paths.
- **Reported findings** — Reported leading zero-shot Recall@5 and F1 on HotpotQA, 2Wiki and MuSiQue in its comparisons.
- **Limitation and AGRA relevance** — Path coherence and attributed entailment are distinct evaluation targets. Direct graph-path baseline.

### HALT: Verification-Aware Stopping for Retrieval-Augmented Search Agents

Daeyoung Roh, Donghee Han. 2026. Findings of EMNLP. Peer-reviewed publication. [Primary source](https://aclanthology.org/2026.findings-emnlp.343/)

- **Problem** — Iterative search continues after evidence arrives.
- **Method and contribution** — Stops when accumulated evidence supports expected hop claims. Makes hop coverage an explicit stopping signal.
- **Reported findings** — Reported fewer redundant searches with largely preserved EM on three benchmarks, with larger savings using gold claims.
- **Limitation and AGRA relevance** — Generated claims gave more conservative stopping, open-corpus results are pilots. Closest stop-policy comparator.

### IndexRAG: Index-Time Reasoning for Multi-Hop Retrieval-Augmented Generation

Zhenghua Bao, Yi Shi. 2026. Findings of AACL. Peer-reviewed publication. [Primary source](https://aclanthology.org/2026.findings-aacl.175/)

- **Problem** — Online graph and iterative reasoning add query-time work.
- **Method and contribution** — Precomputes bridge facts and indexes them as retrievable units. Moves cross-document reasoning to indexing.
- **Reported findings** — Reported +4.6 F1 points on average over its naive baseline with one retrieval and one generation call.
- **Limitation and AGRA relevance** — Bridge construction costs and corpus changes affect amortization. Strong non-graph efficiency comparator.

### Sufficient Context: A New Lens on Retrieval Augmented Generation Systems

Hailey Joren, Jianyi Zhang, Chun-Sung Ferng, Da-Cheng Juan, Ankur Taly, Cyrus Rashtchian. 2025. ICLR. Peer-reviewed publication. [Primary source](https://proceedings.iclr.cc/paper_files/paper/2025/hash/33dffa2e3d2ab74a783d1a8c292f66d9-Abstract-Conference.html)

- **Problem** — Errors may stem from retrieval insufficiency or failure to use sufficient context.
- **Method and contribution** — Labels context sufficiency and tests selective generation. Separates evidence availability from model utilization.
- **Reported findings** — Stronger models often erred under insufficient context, and sufficiency-guided abstention improved correctness among answered queries in several models.
- **Limitation and AGRA relevance** — Sufficiency autoraters need calibration and vary with inputs. Global sufficiency control.

### Enabling Large Language Models to Generate Text with Citations

Tianyu Gao, Howard Yen, Jiatong Yu, Danqi Chen. 2023. EMNLP. Peer-reviewed publication. [Primary source](https://aclanthology.org/2023.emnlp-main.398/)

- **Problem** — Generated text needs verifiable attribution.
- **Method and contribution** — Benchmarks correctness, citation completeness and citation precision. Links generated claims to cited passages with automated and human assessment.
- **Reported findings** — Even the best tested models lacked complete citation support about half the time on ELI5.
- **Limitation and AGRA relevance** — Automatic entailment can misjudge joint support. Basis for citation evaluation.

### FActScore: Fine-grained Atomic Evaluation of Factual Precision in Long Form Text Generation

Sewon Min, Kalpesh Krishna, Xinxi Lyu, Mike Lewis, Wen-tau Yih, Pang Koh, Mohit Iyyer, Luke Zettlemoyer, Hannaneh Hajishirzi. 2023. EMNLP. Peer-reviewed publication. [Primary source](https://aclanthology.org/2023.emnlp-main.741/)

- **Problem** — Whole-answer labels hide mixed factuality.
- **Method and contribution** — Decomposes outputs into atomic facts and verifies against a knowledge source. Defines factual precision over claims.
- **Reported findings** — Automated evaluator approximated human scores on studied biographies.
- **Limitation and AGRA relevance** — Depends on decomposition, corpus and claim distribution. Claim-level support annotation reference.

### RAGAs: Automated Evaluation of Retrieval Augmented Generation

Shahul Es, Jithin James, Luis Espinosa Anke, Steven Schockaert. 2024. EACL System Demonstrations. Peer-reviewed publication. [Primary source](https://aclanthology.org/2024.eacl-demo.16/)

- **Problem** — Reference annotations are expensive.
- **Method and contribution** — Automates faithfulness, context and relevance assessment. Separates retrieval and generation diagnostics.
- **Reported findings** — Reported correspondence with human judgments in its evaluation, varying across metrics.
- **Limitation and AGRA relevance** — Evaluator bias and limited validation transfer. Secondary metrics with human calibration.

### SelfCheckGPT: Zero-Resource Black-Box Hallucination Detection for Generative Large Language Models

Potsawee Manakul, Adian Liusie, Mark Gales. 2023. EMNLP. Peer-reviewed publication. [Primary source](https://aclanthology.org/2023.emnlp-main.557/)

- **Problem** — Detecting errors without token probabilities or external evidence.
- **Method and contribution** — Samples multiple responses and scores inconsistencies. Introduces black-box factuality diagnostics.
- **Reported findings** — Reported improved hallucination discrimination relative to tested grey-box controls on WikiBio generations.
- **Limitation and AGRA relevance** — Consistent repeated falsehoods can escape detection. Optional uncertainty control alongside evidence-based labels.

### HotpotQA: A Dataset for Diverse, Explainable Multi-hop Question Answering

Zhilin Yang, Peng Qi, Saizheng Zhang, Yoshua Bengio, William Cohen, Ruslan Salakhutdinov, Christopher D. Manning. 2018. EMNLP. Peer-reviewed publication. [Primary source](https://aclanthology.org/D18-1259/)

- **Problem** — QA benchmarks need multi-document reasoning supervision.
- **Method and contribution** — Crowdsources Wikipedia questions with sentence-level supporting facts. Releases bridge and comparison questions and two evaluation settings.
- **Reported findings** — Original baselines left substantial room for improvement on QA and support prediction.
- **Limitation and AGRA relevance** — Some items reward shortcuts, evidence labels can be incomplete. Main open-corpus and supporting-fact track.

### Constructing A Multi-hop QA Dataset for Comprehensive Evaluation of Reasoning Steps

Xanh Ho, Anh-Khoa Duong Nguyen, Saku Sugawara, Akiko Aizawa. 2020. COLING. Peer-reviewed publication. [Primary source](https://aclanthology.org/2020.coling-main.580/)

- **Problem** — Supporting facts alone may hide reasoning structure.
- **Method and contribution** — Uses Wikipedia text, Wikidata relations and templates with evidence triples. Adds explicit relational evidence to answer and supporting sentence labels.
- **Reported findings** — Authors show that reasoning-step evaluation reveals limitations of QA baselines.
- **Limitation and AGRA relevance** — Templates and public reference triples can leak patterns and paths. Audit graph-to-text evidence alignment.

### MuSiQue: Multihop Questions via Single-hop Question Composition

Harsh Trivedi, Niranjan Balasubramanian, Tushar Khot, Ashish Sabharwal. 2022. TACL. Peer-reviewed publication. [Primary source](https://aclanthology.org/2022.tacl-1.31/)

- **Problem** — Shortcut-prone multi-hop benchmarks.
- **Method and contribution** — Composes connected questions with filtering and unanswerable counterparts. Provides two- to four-hop supervision and contrast cases.
- **Reported findings** — Reported a larger gap between single-hop and multi-hop models than prior benchmarks.
- **Limitation and AGRA relevance** — Curated candidate pools and construction artifacts. Primary hop-coverage and abstention test.

### Measuring and Narrowing the Compositionality Gap in Language Models

Ofir Press, Muru Zhang, Sewon Min, Ludwig Schmidt, Noah A. Smith, Mike Lewis. 2023. Findings of EMNLP. Peer-reviewed publication. [Primary source](https://aclanthology.org/2023.findings-emnlp.378/)

- **Problem** — Models answer component questions yet miss compositions.
- **Method and contribution** — Measures compositionality gaps and tests self-ask with search. Releases a manually constructed two-hop challenge set.
- **Reported findings** — Search-augmented decomposition improved performance in tested settings.
- **Limitation and AGRA relevance** — Small test set with limited evidence labels. Optional transfer check.

### Search-R1: Training LLMs to Reason and Leverage Search Engines with Reinforcement Learning

Bowen Jin, Hansi Zeng, Zhenrui Yue, Jinsung Yoon, Sercan Arik, Dong Wang, Hamed Zamani, Jiawei Han. 2025. COLM. Peer-reviewed publication. [Primary source](https://arxiv.org/abs/2503.09516)

- **Problem** — LLMs need to learn when and what to search.
- **Method and contribution** — End-to-end RL with repeated real-time search and answer reward. Learns search trajectories during generation.
- **Reported findings** — Reported gains over tested RAG and reasoning baselines across QA benchmarks.
- **Limitation and AGRA relevance** — Training cost and reward confounds, changing generator weakens component isolation. Upper-complexity agentic reference.

### SAFE: An LLM-as-Verifier Framework for Evidence-Grounded Multi-Hop Reasoning

Daeyong Kwon, Soyoung Yoon, Seung-Won Hwang. 2026. EMNLP. Peer-reviewed publication. [Primary source](https://aclanthology.org/2026.emnlp-main.853/)

- **Problem** — Correct answers can mask intermediate reasoning errors.
- **Method and contribution** — Checks KG-triple supervision against passages and uses an external verifier for atomic reasoning feedback during generation.
- **Reported findings** — Improved accuracy by 8.8 percentage points on average across three benchmarks in the paper.
- **Limitation and AGRA relevance** — Adds verification at reasoning time over supplied evidence. Test separately whether passage-verified graph traversal improves retrieval stopping and attribution when the evidence pool must be found.

## Research implications

Use answer and citation quality together. Rank metrics can reward an early relevant hit while missing the opposing branch of a comparison or the bridge needed by a final hop. Gold-hop stopping remains an oracle diagnostic. Match evidence access, model and cost accounting for causal comparisons. See the [baseline matrix](baseline_methods.md) and [research gaps](research_gap_analysis.md).
