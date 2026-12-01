# Carbon-Aware Hybrid Classical and Quantum-Inspired Software Architecture for Resource-Constrained Edge Environments

**CA-QIS Edge-Cloud Scheduler — Final Project Research Report (submission draft)**

## Abstract

Edge-cloud computing offers geographically distributed resources for workloads with differing computational and latency needs, but placement decisions may also influence operational carbon emissions because electricity-grid carbon intensity varies across regions and time. This project develops CA-QIS, a carbon-aware hybrid scheduler that combines candidate filtering, a quadratic unconstrained binary optimization (QUBO) placement model, classical simulated annealing, local refinement, and independently validated fallback placement. The prototype is evaluated against Round Robin, Minimum Completion Time, Carbon-Aware Greedy, a Genetic Algorithm, and a mixed-integer linear programming (MILP) reference. Workload demand is informed by a public Azure VM allocation trace, while carbon-intensity inputs use hourly 2025 records for the Germany-Luxembourg and France bidding zones. Experiments examine trace-driven scheduling, workload scale, deadline slack, edge capacity, resource pressure, explicit rejection penalties, and deferred workloads over multiple epochs. The results show that the hybrid can be competitive in selected constrained scenarios, but it does not consistently outperform the Genetic Algorithm or MILP reference and incurs higher decision overhead. Under a multi-epoch contention experiment, CA-QIS improved completion compared with Greedy and GA but remained behind MILP and required substantially more compute time. The evidence supports a qualified conclusion: carbon-aware optimization and hybrid placement are promising for modeled edge-cloud environments, but adaptive optimizer selection, overhead reduction, stronger realism, and hardware-based validation are needed before production claims can be made.

**Keywords:** edge-cloud scheduling; carbon-aware computing; QUBO; quantum-inspired optimization; simulated annealing; software architecture; workload placement; energy modeling.

## 1. Introduction

Cloud computing has enabled flexible allocation of computing resources, while edge computing moves selected computation closer to users, devices, or data sources. Hybrid edge-cloud environments introduce a scheduling problem: workloads must be assigned to heterogeneous nodes while respecting resource capacity, network delay, runtime estimates, and service constraints. In addition to performance, the operational electricity consumed by workloads can carry different carbon impacts depending on the region and time.

A scheduler that selects placements using only availability or latency may ignore carbon variation. Conversely, a scheduler that minimizes modeled carbon without considering deadlines, capacity, completion, or the cost of optimization itself may produce unacceptable operational trade-offs. The challenge is therefore multi-objective and constrained: reduce estimated carbon while retaining useful service and keeping decision overhead practical.

This project investigates a hybrid classical and quantum-inspired scheduling architecture. “Quantum-inspired” refers to a classical optimization approach that uses a QUBO representation and simulated annealing; no quantum hardware is used. The work implements a software prototype and compares its behavior with several conventional scheduling and optimization baselines.

### 1.1 Motivation

The research motivation is threefold. First, carbon intensity is time- and region-dependent, so placement decisions can potentially shift work toward lower-intensity locations when constraints allow. Second, edge nodes are resource-constrained and heterogeneous, so carbon-aware decisions must remain feasible. Third, optimization algorithms can be expensive: a complex scheduler may spend more time searching than the operational context can tolerate.

The project treats these issues as an engineering problem and evaluates the scheduler through reproducible simulation experiments. The results are modeled estimates rather than direct measurements from a deployed cluster.

### 1.2 Objectives

The objectives are to:

1. Design a modular edge-cloud scheduling prototype with separate workload, carbon-data, candidate-filtering, policy, optimization, validation, and metrics components.
2. Formulate workload placement as a QUBO optimization problem with assignment and resource constraints.
3. Implement a classical simulated-annealing search and local refinement within a hybrid scheduler.
4. Compare the proposed policy with established baselines under shared scenarios.
5. Evaluate performance across workload sizes, deadline slack, resource pressure, rejection costs, and multi-epoch deferred-work conditions.
6. Analyze carbon, completion, deferrals, and decision overhead jointly and report limitations transparently.

### 1.3 Research questions

- **RQ1:** How does CA-QIS compare with conventional scheduling baselines on modeled carbon and workload completion?
- **RQ2:** How do workload scale, deadline slack, and edge capacity affect policy behavior?
- **RQ3:** How do rejection-cost settings change the carbon/completion trade-off?
- **RQ4:** Does a multi-epoch deferred-work model change the relative performance of the scheduling policies?
- **RQ5:** What computational overhead does CA-QIS introduce, and when is it a practical disadvantage?

## 2. Background

### 2.1 Edge-cloud scheduling

Edge-cloud systems combine nodes with differing compute, memory, geographic placement, and network characteristics. Scheduling policies may prioritize simple rotation, estimated completion time, resource fit, or multi-objective optimization. A fair policy comparison requires each algorithm to see the same workload, node capacities, network assumptions, and carbon signal.

### 2.2 Carbon-aware computing

Grid carbon intensity is commonly expressed as grams of carbon-dioxide equivalent per kilowatt-hour. This project uses a location-based hourly intensity signal. It is not a marginal emissions estimate and should not be interpreted as a signal of the emissions caused by one additional unit of consumption. The scheduler combines modeled energy estimates with the corresponding carbon-intensity value to estimate operational emissions.

### 2.3 QUBO and quantum-inspired search

A QUBO objective is expressed as a quadratic function over binary decision variables. For placement, binary variables indicate whether a workload is assigned to a candidate node. The objective can encode placement costs and penalties for constraint violations. Simulated annealing is a classical stochastic search inspired by annealing processes: it explores candidate states and may accept worse moves early in the search to escape local minima, while the acceptance behavior becomes more selective as the temperature decreases.

The approach is quantum-inspired in its formulation and optimization framing, not in its execution substrate. It does not establish a quantum computational advantage.

## 3. Related-work framing and research gap

The literature relevant to this project spans carbon-aware data-center scheduling, edge-cloud resource allocation, combinatorial optimization, QUBO formulations, and software engineering evaluation of optimization systems. Carbon-aware scheduling work motivates the use of time- and location-varying emissions signals. Edge resource-allocation research emphasizes the heterogeneity and constraints of distributed nodes. Classical heuristic, evolutionary, and mathematical-programming methods provide useful comparison points because their runtime and solution quality differ.

A final scholarly submission must verify and cite the original peer-reviewed sources for these themes. This report deliberately does not fabricate bibliographic entries. The research repository contains experiment and data-provenance documentation, but a source-verified literature review and correctly formatted reference list remain an essential final editorial task if not supplied by the course.

The project gap is framed narrowly: evaluate a hybrid carbon-aware QUBO placement prototype under controlled simulated edge/cloud constraints and varied workload pressure, with explicit reporting of completion, rejection, modeled carbon, and decision overhead. The contribution is the implementation and systematic comparative evaluation—not a claim that QUBO is universally superior or that simulated annealing is equivalent to quantum computation.

## 4. Problem definition

Let a set of workloads be indexed by (i\) and candidate nodes by (j\). Each workload has a CPU request, memory request, service class, predicted runtime, and deadline. Each node has CPU and memory capacity, region, and modeled power characteristics. A workload may be assigned to at most one node; candidate placements are removed when they cannot satisfy individual feasibility checks.

The scheduler seeks a placement that balances estimated carbon, latency-related cost, and dynamic energy while respecting aggregate capacity and assignment constraints. When aggregate capacity is insufficient, the system must explicitly handle workloads that cannot be assigned, rather than allowing an optimizer to lower carbon by silently dropping work.

### 4.1 Decision variables

Binary variable (x_{ij}\) equals 1 when workload (i\) is assigned to node (j\), and 0 otherwise. Candidate filtering defines the valid workload-node pairs. Assignment penalties encourage one valid placement for accepted workloads. Resource-capacity penalties discourage exceeding CPU and memory limits. Slack variables are used for encoded capacity constraints.

### 4.2 Objective design

The placement cost combines normalized modeled carbon, latency-related cost, and incremental dynamic energy. Penalty terms represent assignment and capacity constraints. The weights are configuration parameters; their choice affects the trade-off and is examined through sensitivity analysis, including rejection penalty multipliers.

Carbon is estimated as the product of modeled IT energy and the hourly regional intensity. The power model approximates incremental dynamic power using utilization relative to idle and maximum power. Idle energy and scheduler energy are excluded unless separately measured. These simplifications are explicitly part of the model boundary.

### 4.3 Feasibility and safe fallback

The optimizer's output is not trusted without independent validation. A validator checks assignment uniqueness, individual deadline feasibility, and aggregate CPU and memory capacity. If a plan fails validation, the hybrid engine uses a classical fallback and records the reason. Explicit rejection is supported in later experiments with a penalty so that rejecting difficult workloads is not a free way to reduce carbon.

## 5. Software architecture

The prototype is organized into modules with defined responsibilities:

- **Models:** workload, node, carbon signal, candidate placement, and plan data structures.
- **Candidate generation:** estimates placement characteristics and filters individually infeasible options.
- **Policies:** Round Robin, Minimum Completion Time, and Carbon-Aware Greedy.
- **QUBO builder:** placement variables, assignment penalties, capacity encoding, and objective coefficients.
- **Annealing engine:** classical simulated annealing search.
- **Hybrid engine:** warm-starting, search, local improvement, validation, and fallback.
- **Genetic optimizer:** evolutionary baseline.
- **MILP reference:** tractable mixed-integer model solved using SciPy/HiGHS.
- **Lifecycle manager:** queueing, deferred workload aging, retry limits, and expiration across epochs.
- **Metrics and experiments:** run data, statistics, plots, and reproducible seed-based runners.

The separation enables optimizer comparison and lets candidate feasibility and validation remain independent of the optimizer's internal logic.

## 6. Methodology

### 6.1 Baselines

Six policies are evaluated:

1. Round Robin (RR), a simple allocation baseline.
2. Minimum Completion Time (MCT), which favors estimated completion time.
3. Carbon-Aware Greedy, which selects locally attractive carbon-aware placements.
4. Genetic Algorithm (GA), an evolutionary search baseline.
5. CA-QIS Hybrid, combining QUBO, classical simulated annealing, local search, and independent validation.
6. MILP Reference, a mathematical optimization baseline for tractable cases.

The MILP is a reference rather than an assumed production scheduler. Runtime and decision overhead are included because solution quality alone is insufficient.

### 6.2 Data sources

**Workload trace.** Microsoft Azure Trace for Packing 2020 provides VM allocation records. A deterministic 10,000-record sample uses high-priority requests active at day seven, machine type 16, and seed 42. The original resource fields are fractional machine units and are normalized using reference scales of 16 vCPU and 64 GiB. This normalization does not claim the exact physical specifications of anonymized machines. Remaining VM lifetime is a reservation-duration proxy rather than measured CPU execution time or user response latency.

**Carbon intensity.** Hourly 2025 location-based carbon intensity is obtained from the Grid Intensity API for the Germany-Luxembourg bidding zone (DE) and France (FR). DE has 8,760 observations and FR has 8,756; four French hours are missing and are not imputed. The paired primary analysis uses common timestamps. These regional signals and the Azure workload trace are not geographically matched; experiments are controlled cross-region simulations, not Azure deployment replays.

### 6.3 Experimental design

Experiments use controlled scenarios and seed-based repetition. Within each comparison, policies receive the same workloads, nodes, runtime/network assumptions, and carbon signal. Results report more than carbon alone, including completion, deferrals, carbon per completed workload, and decision time.

Studies include:
- Trace-driven benchmark and optimizer diagnostics.
- Workload-size sensitivity at 12, 24, 36, and 48 workloads.
- Deadline sensitivity at three slack settings.
- Edge-capacity sensitivity across four capacity levels.
- Resource-pressure comparisons with and without explicit rejection.
- Rejection-cost sensitivity at 0.5×, 1×, and 2×.
- Deferred-work lifecycle evaluation across four epochs, with queue aging and changing carbon signal.

For statistical comparisons, seed-level paired results are analyzed using paired tests and Holm adjustment where documented. Confidence intervals are reported in study summaries. Because outcomes depend on the simulation assumptions and seed set, statistical significance is not equivalent to operational significance or generalizability.

## 7. Results synthesis

### 7.1 Workload-size sensitivity

The workload-scale study tested 12, 24, 36, and 48 workloads with 30 seeds per size. CA-QIS completion declined from 100% at 12 workloads to approximately 97.08% at 48. CA-QIS modeled carbon was competitive at moderate sizes but did not consistently beat GA or MILP. Decision time was approximately 0.51–0.62 seconds in the reported scale settings. The results indicate that performance changes with scenario scale and that a single workload-size result would be misleading.

### 7.2 Deadline sensitivity

The deadline study compared three deadline-slack settings across 30 seeds and 24 workloads. CA-QIS completion was 99.58% under tight and normal slack and 100% under relaxed slack. Mean carbon per completed workload was approximately 220–310 micrograms, depending on the setting. CA-QIS was significantly lower carbon than Greedy under tighter settings, but GA and MILP remained competitive or better under relaxed deadlines. CA-QIS decision time was roughly 0.58–0.62 seconds, materially higher than GA and MILP in that experiment.

### 7.3 Edge-capacity sensitivity

The edge-capacity study varied edge CPU and memory capacity across very low, low, baseline, and high settings. CA-QIS completion remained high in the reported experiment but did not show a consistent statistically reliable carbon advantage over GA. MILP was generally competitive and had lower decision overhead. Capacity changes affect both the feasible search space and the benefit of placement flexibility.

### 7.4 Resource pressure and explicit rejection

The original overload study showed that fallback behavior can dominate optimizer comparisons when aggregate demand exceeds available capacity. A follow-up implemented shared priority-aware rejection costs for CA-QIS, GA, and MILP so workloads could be explicitly deferred rather than forcing assignment or relying only on fallback.

Under normal demand, CA-QIS modeled carbon was around 263 micrograms per completed workload, compared with 326 for Carbon-Aware Greedy, with no statistically reliable advantage over GA or MILP. Under overload, completion became capacity-limited and optimizer results were more similar. This reinforces the need to interpret fallback and rejection behavior separately from search quality.

### 7.5 Rejection-cost sensitivity

The rejection sensitivity study included 1,080 fixed-work optimizer runs (30 seeds × four demand levels × three penalty settings × three optimizers). For CA-QIS, reducing the penalty multiplier to 0.5× generally reduced total modeled carbon but also reduced completion and increased explicit deferrals. Raising the multiplier to 2× generally favored completion and reduced deferrals at higher carbon cost. At high demand, 0.5× versus 1× reduced total modeled carbon by approximately 22.6% but completion fell by 2.78 percentage points. The 2× setting increased completion by 1.25 points versus 1×, a difference not significant after adjustment, while total carbon increased by approximately 15.9%.

These results show that rejection cost materially shapes the trade-off. Carbon per completed workload alone can be misleading when the optimizer rejects more difficult jobs. Total carbon, completion, and deferrals should be reported together.

### 7.6 Deferred-work lifecycle

The lifecycle study modeled four epochs, 24 new jobs per epoch, 30 seeds, and six policies, under 50% scaled node capacity with changing regional carbon multipliers. Jobs could be deferred, aged, retried, or expired. The reported mean completion was 86.84% for CA-QIS, 81.70% for Greedy, 82.99% for GA, and 87.92% for MILP. CA-QIS total modeled carbon averaged 0.06278 g CO2e per 96-workload lifecycle, versus 0.07004 g for Greedy, 0.06561 g for GA, and 0.06041 g for MILP.

CA-QIS completed 5.14 percentage points more jobs than Greedy and 3.85 points more than GA, with paired adjusted results reported as significant. Carbon was significantly lower than Greedy but not significantly different from GA or MILP. CA-QIS reduced repeated deferrals relative to Greedy and GA. MILP remained better in completion and total carbon in this scenario.

CA-QIS decision time was high, averaging approximately 10.9 seconds per lifecycle, versus about 1.0 second for GA and 1.33 seconds for MILP. This is an important drawback for resource-constrained scheduling. The lifecycle experiment is a simulation: assignments are considered served based on modeled placement latency, and capacity resets at each epoch. It does not model persistent job execution or reservations across epochs.

## 8. Discussion

The experiments do not support a blanket claim that CA-QIS is the best scheduler. They indicate that its relative performance depends on workload size, deadline flexibility, capacity, rejection costs, and lifecycle conditions. A carbon-aware hybrid can improve on a simple greedy policy in some settings, but GA and MILP often remain competitive and MILP provides a strong reference.

The lifecycle result is particularly instructive: CA-QIS improved completion over Greedy and GA and lowered modeled carbon relative to Greedy, but the advantage was accompanied by substantially higher decision time and did not exceed MILP. For a resource-constrained environment, a multi-second optimizer may be impractical unless scheduling is infrequent, optimization is asynchronous, or the policy can selectively invoke the expensive search.

A potential engineering direction is an adaptive scheduler that first estimates scenario complexity and time budget, then selects a simple policy, GA, CA-QIS, or MILP based on validated operating regions. Such a policy should be evaluated separately; it is not implemented as a demonstrated result in this report.

## 9. Threats to validity and limitations

**Construct validity.** Carbon and energy are modeled, not directly measured. The power approximation excludes idle energy and scheduler energy. Latency and deadlines are modeled.

**Internal validity.** The policies share scenario inputs, but algorithm-specific settings and search budgets influence outcomes. Rejection and fallback logic can change results. Fixed-work and wall-clock experiments should not be pooled without acknowledging their differing stopping conditions.

**External validity.** The workload trace and carbon signal are geographically unmatched. The node model is synthetic and small. Results cannot be generalized to a live Kubernetes, K3s, or commercial edge-cloud deployment.

**Statistical validity.** Seed-based tests capture variability in the chosen scenario generator, not all real-world variability. Multiple comparisons are adjusted within metric families where specified. Confidence intervals do not remove model uncertainty.

**Reproducibility and data licensing.** Code, experiment runners, result tables, and figures are maintained in the repository. Workload trace attribution and carbon-data provenance are documented. Raw data licensing is not assumed to be unrestricted; carbon-data outputs are not redistributed in the repository.

**Optimization claims.** QUBO and simulated annealing are classical methods in this implementation. No physical quantum computation or quantum speedup is demonstrated.

## 10. Conclusion

This project implemented and evaluated a hybrid carbon-aware edge-cloud placement prototype based on QUBO modeling, classical simulated annealing, local search, and feasibility validation. The scheduler was compared with simple heuristics, a Genetic Algorithm, and a MILP reference across several controlled experiments.

The findings are mixed but useful. CA-QIS was competitive and showed improvements against Greedy in selected conditions, including a multi-epoch lifecycle setting, while its results were not consistently superior to GA or MILP. Rejection-cost sensitivity revealed a clear trade-off between carbon and workload completion. Decision overhead remains a central limitation.

The project demonstrates a functioning research prototype and a systematic experimental framework, not a production scheduler. Future work should include adaptive optimizer selection, better-calibrated energy models, geographically matched workload/carbon traces, live cluster evaluation, queue semantics with persistent execution, and a verified source-based literature review.

## Reproducibility

Repository: https://github.com/ABC123MARYAM/caqis-edge-cloud-scheduler

The code, experiment scripts, documentation, figures, and committed run-level results are maintained in the repository. Reproduction instructions and data-provenance notes are provided in the README and documentation. Exact raw data files may require independent retrieval under their source terms.

## References\n\n1. Asadov, N., Coroamă, V. C., Franzil, M., Galantino, S., & Finkbeiner, M. (2025). Carbon-Aware Spatio-Temporal Workload Shifting in Edge–Cloud Environments: A Review and Novel Algorithm. *Sustainability, 17*(14), 6433. https://doi.org/10.3390/su17146433\n2. Bahreini, T., Tantawi, A., & Youssef, A. (2023). A Carbon-aware Workload Dispatcher in Cloud Computing Systems. In *Proceedings of IEEE CLOUD 2023*. DOI link: https://doi.org/ (verify the publication landing page before submission).\n3. Hadary, O., Marshall, L., Menache, I., Pan, A., Dion, D., Greeff, E., Dorminey, S., Joshi, S., Chen, Y., Russinovich, M., & Moscibroda, T. (2020). Protean: VM Allocation Service at Scale. *Proceedings of the 14th USENIX Symposium on Operating Systems Design and Implementation (OSDI 2020)*. (Azure Trace for Packing dataset citation; verify proceedings page for exact pagination.)\n4. *Scheduling workloads in a network of datacentres to reduce electricity cost and carbon footprint*. (2015). *Sustainable Computing: Informatics and Systems, 5*, 31–40. (Authors and DOI must be verified against the publisher record before formal submission.)\n5. ENTSO-E Transparency Platform. Generation and system data. https://transparency.entsoe.eu/ (accessed via the Grid Intensity API; dataset provenance and upstream terms should be checked.)\n6. Grid Intensity API. Historical grid carbon-intensity data and methodology. https://grid.deknijf.com/ (retrieved 2025 hourly data; see project data manifest for retrieval metadata.)\n7. IPCC. (2022). *Climate Change 2022: Mitigation of Climate Change*. Working Group III contribution to the Sixth Assessment Report. (Consult the exact lifecycle emission-factor source cited by the API methodology.)\n\n**Submission note:** entries 2, 3, 4, and 7 require bibliographic metadata checking before formal submission; do not present unverified DOI, pagination, or author information as confirmed.