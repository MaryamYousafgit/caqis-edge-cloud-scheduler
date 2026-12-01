<div style="page-break-before: auto;"></div>

# Carbon-Aware Hybrid Classical and Quantum-Inspired Software Architecture for Resource-Constrained Edge Environments

## CA-QIS Edge-Cloud Scheduler

**Expanded Research Report**

**Programme:** MS Software Engineering  
**Institution:** National University of Sciences and Technology (NUST), College of Electrical & Mechanical Engineering  
**Research area:** Sustainable software systems, edge-cloud computing and optimization  
**Report type:** Simulation-based software engineering research

**Prepared as an expanded account of the implemented prototype and completed experiments.**

**Important scope statement:** This work evaluates a software prototype through controlled simulation. It does not report a live production deployment, physical energy measurements, or computation on quantum hardware.

<div style="page-break-before: always;"></div>



## Abstract

Cloud and edge systems provide computing resources in different locations. A scheduler decides where each workload should run. These decisions affect response time, resource use and, indirectly, the carbon emissions linked to electricity consumption. Electricity does not have the same carbon intensity everywhere or at every hour. This creates an opportunity to include carbon information in workload placement.

This project develops CA-QIS, a carbon-aware hybrid scheduler for a simulated edge-cloud environment. It combines candidate filtering, a quadratic unconstrained binary optimization (QUBO) model, classical simulated annealing, local improvement, independent plan validation and a safe classical fallback. The prototype is compared with Round Robin, Minimum Completion Time, Carbon-Aware Greedy, a Genetic Algorithm (GA) and a mixed-integer linear programming (MILP) reference.

Workload characteristics are informed by the Azure Trace for Packing 2020. Hourly 2025 carbon-intensity records for Germany-Luxembourg and France are used as regional inputs. Experiments study workload size, deadline slack, edge capacity, resource pressure, rejection penalties and deferred workloads over multiple epochs.

Results show that CA-QIS can improve on a simple greedy policy in selected settings. It does not consistently outperform GA or MILP, and its decision overhead can be high. The study therefore presents a qualified engineering result: hybrid carbon-aware optimization is feasible to investigate in a reproducible prototype, but further calibration and real-system testing are required before operational claims can be made.

<div style="page-break-before: always;"></div>



## Keywords

Edge-cloud computing; carbon-aware scheduling; workload placement; QUBO; quantum-inspired optimization; simulated annealing; resource allocation; software architecture; simulation; energy modelling.

## How to read this report

The report uses plain language wherever possible. Technical terms are introduced before they are used in detail. The first chapters explain the problem and why it matters. The middle chapters describe the architecture, mathematical model, software implementation and experimental method. The later chapters explain what the experiments found and what those findings mean.

A key distinction is maintained throughout: **measured software behaviour** refers to values produced by the prototype, while **modeled environmental outcomes** refer to estimates calculated from the model. The carbon values in this project are modeled estimates. They are not readings from a physical power meter.

The term *quantum-inspired* describes the use of a QUBO formulation and an annealing-style search executed on an ordinary classical computer. It does not mean that a quantum processor was used.





# 1. Introduction

Computing services are now used for communication, business, education, transport, health and many other activities. These services depend on computers in data centres and, increasingly, on smaller computers located closer to users. The latter are commonly described as edge devices or edge nodes.

A cloud data centre can provide large amounts of computing capacity. An edge node may be closer to a user and may reduce communication delay, but it usually has fewer resources. A system that uses both types of resources must decide where each task should run. This decision is called workload placement or scheduling.

A traditional scheduler may focus mainly on resource availability or response time. These are important, but they do not describe the full environmental picture. Electricity generation differs between regions and changes over time. As a result, the same estimated amount of electricity can be associated with different levels of carbon emissions.

This project investigates whether carbon-intensity information can be included in a resource-aware placement process without ignoring deadlines and capacity. It develops a prototype and compares it with several established scheduling approaches in controlled simulation experiments.

<div style="page-break-before: always;"></div>



## 1.1 Motivation

The motivation for this project comes from three connected challenges.

First, edge-cloud environments are not uniform. Nodes can have different CPU capacity, memory capacity, network delay and power characteristics. A placement that is suitable for one node may not be suitable for another.

Second, carbon intensity varies by region and time. A scheduler that has access to a regional carbon signal may be able to prefer a lower-carbon location when the workload can still meet its service requirements. However, sending work to a distant or overloaded node simply because its carbon value is lower may harm users.

Third, optimization itself has a cost. A complicated scheduler may take longer to make a decision and consume additional computing resources. This matters in resource-constrained systems where decisions may need to be made quickly.

The project therefore does not treat carbon reduction as the only goal. It considers carbon together with workload completion, deadline feasibility, deferrals and decision time. This makes the evaluation more balanced and helps avoid a misleading conclusion based on one metric alone.

<div style="page-break-before: always;"></div>



## 1.2 Problem statement

The problem addressed in this research is the placement of workloads across heterogeneous edge and cloud nodes when resource limits, deadlines and regional carbon-intensity differences must be considered together.

A carbon-only decision can reject or delay too much work. A latency-only decision can ignore differences in electricity-related emissions. A resource-only decision can fill a node without considering whether another feasible location has a lower modeled carbon cost. A highly complex optimizer may find a good placement but take too long to be practical.

The research problem can therefore be stated as follows:

**How can a hybrid scheduling prototype use carbon-intensity information and constrained optimization to make feasible edge-cloud placement decisions, while keeping workload completion and decision overhead visible in the evaluation?**

The project studies this question in simulation. The workload trace and carbon records provide realistic input characteristics, but they are not a geographically matched replay of a live cloud deployment. The results should be interpreted within this boundary.





## 1.3 Aim

The aim is to design, implement and evaluate a carbon-aware hybrid classical and quantum-inspired scheduling prototype for resource-constrained edge-cloud environments.

## 1.4 Objectives

1. Build a modular software prototype for workload placement across heterogeneous simulated nodes.
2. Include regional carbon-intensity information in placement cost estimates.
3. Formulate placement decisions as a QUBO problem.
4. Use classical simulated annealing and local refinement to search for candidate placements.
5. Validate optimizer output independently and provide a safe classical fallback.
6. Compare CA-QIS with heuristic, evolutionary and mathematical optimization baselines.
7. Study the effects of workload scale, deadlines, capacity, demand pressure and rejection costs.
8. Evaluate deferred workloads across multiple simulated epochs.
9. Report carbon, completion, deferrals and decision overhead together.
10. Explain model assumptions and limitations clearly.

These objectives focus on an implementable software engineering contribution. They do not require a physical quantum computer or a production cluster deployment.

<div style="page-break-before: always;"></div>



## 1.5 Research questions

The project is guided by five research questions.

**RQ1:** How does CA-QIS compare with conventional scheduling baselines in terms of modeled carbon and workload completion?

**RQ2:** How do workload size, deadline slack and edge capacity affect the behaviour of the scheduling policies?

**RQ3:** How do different rejection-cost settings change the balance between carbon outcomes and workload completion?

**RQ4:** Does considering deferred workloads across several scheduling epochs change the relative performance of the policies?

**RQ5:** What decision-time overhead does CA-QIS introduce, and when could that overhead become a disadvantage?

These questions are answered using the experiments available in the project repository. They are not claims that the system has been tested under every possible real-world condition.

<div style="page-break-before: always;"></div>



## 1.6 Scope and boundaries

The project covers software design, algorithm implementation and simulation-based evaluation. Workloads, nodes, network delay, deadlines and power characteristics are represented in software models. Carbon intensity is supplied as a time- and region-dependent input.

The prototype includes several scheduling policies, a QUBO builder, a simulated-annealing engine, local search, validation and fallback. It also includes a multi-epoch lifecycle model with deferred work.

The project does **not** include a live Kubernetes or K3s scheduler integration, physical edge devices, a measured data-centre power profile, or execution on quantum hardware. The energy model is an approximation. It estimates incremental dynamic energy and does not represent total facility electricity consumption.

The Azure workload trace and the Germany/France carbon series are not geographically matched. They are combined for controlled experiments, not presented as a historical replay of actual Azure workloads in those regions. These boundaries are important when interpreting the results and are discussed again in the limitations chapter.





# 2. Background and Key Concepts

## 2.1 Cloud computing

Cloud computing provides computing, storage and networking resources through large shared infrastructures. It can scale to handle many workloads, but the physical distance between a cloud data centre and a user may add communication delay. Cloud resources can also differ in location, capacity and electricity mix.

## 2.2 Edge computing

Edge computing places some processing closer to the devices or people that use a service. Examples include gateways, local servers and small regional data centres. Edge processing can reduce the need to send every piece of data to a distant cloud. However, edge nodes often have limited CPU and memory.

## 2.3 The edge-cloud continuum

In an edge-cloud system, a workload may have several possible locations. A scheduler must decide which location is suitable. It must consider the workload's resource requests, estimated runtime, deadline, network delay and the node's available capacity. In this project, these properties are represented in a controlled software model.

<div style="page-break-before: always;"></div>



## 2.4 Carbon-aware computing

Carbon-aware computing considers the carbon intensity associated with electricity when deciding when or where computing should take place. Grid carbon intensity is commonly expressed in grams of carbon-dioxide equivalent per kilowatt-hour (gCO2e/kWh).

A location-based intensity value describes the average emissions associated with electricity consumed in a region over a particular period. It is different from a marginal emissions estimate, which attempts to represent the emissions change caused by additional electricity demand. This project uses a location-based hourly signal and does not treat it as a marginal signal.

A scheduler can combine an energy estimate with a carbon-intensity value to calculate modeled operational emissions. If the energy estimate is inaccurate, the carbon estimate will also be uncertain. For this reason, the results in this report are described as modeled carbon rather than measured emissions.

Carbon-aware scheduling must also account for network transfer, deadlines and the cost of moving work. This prototype represents some of these effects through modeled placement latency and cost terms, but does not model a full production network.

<div style="page-break-before: always;"></div>



## 2.5 Scheduling approaches

A scheduling policy is a set of rules used to choose a node for a workload. Simple policies are often quick and easy to understand. Round Robin distributes work in a rotating order. Minimum Completion Time favours a placement with a shorter estimated completion time. A carbon-aware greedy policy chooses a locally attractive placement based on its cost.

More advanced methods search a larger set of possible assignments. A Genetic Algorithm evolves candidate solutions through selection and variation. Mixed-integer linear programming represents decisions and constraints mathematically and uses an optimization solver to find a high-quality solution for tractable problem sizes.

No method is best in every setting. A simple policy may be fast but miss a better global combination. A complex method may find a better plan but require more time. This is why the project compares both solution outcomes and decision overhead.





## 2.6 QUBO and quantum-inspired optimization

QUBO stands for quadratic unconstrained binary optimization. It represents a problem using binary decision variables and a quadratic cost function. A binary variable can take only two values: zero or one.

For workload placement, a variable can represent whether a particular workload is assigned to a particular node. The QUBO objective gives lower cost to attractive placements and adds penalties when a proposed assignment breaks important rules.

Simulated annealing is a classical search method. It starts from a candidate solution and repeatedly considers changes. At the beginning, it may accept some worse changes to explore the search space. As the search temperature decreases, it becomes less willing to accept worse moves.

The method is called quantum-inspired in this project because of its QUBO-based formulation and its relationship to optimization ideas also studied in quantum computing. The implementation runs on a conventional computer. It does not use quantum hardware and does not demonstrate quantum speedup.

<div style="page-break-before: always;"></div>



# 3. Related Work

## 3.1 Carbon-aware workload placement

Research on carbon-aware computing studies how workloads can be shifted across time or locations to make better use of lower-carbon electricity. Asadov and colleagues (2025) reviewed 28 studies in carbon-aware computing. Their review discusses temporal shifting, spatial shifting, carbon-intensity metrics, network energy, forecasting and power mapping. It reports that 11 of the reviewed studies considered both spatial and temporal shifting, while only two developed a combined optimization algorithm.

This review is relevant because it shows that carbon-aware scheduling is not simply a matter of choosing the lowest carbon number. A practical system must also consider the effect of moving work, forecasting uncertainty, service quality and how energy is estimated.

The CA-QIS project takes a narrower engineering approach. It focuses on a simulated placement decision across candidate edge and cloud nodes. It includes a carbon signal and reports completion and decision overhead alongside carbon estimates.

<div style="page-break-before: always;"></div>



## 3.2 Edge-cloud scheduling and optimization

Edge-cloud scheduling research addresses the challenge of assigning tasks to distributed resources with different capabilities. The scheduling decision may involve CPU, memory, network delay, task priority and deadline requirements. Heuristic methods are useful because they can make decisions quickly. Evolutionary methods can search more broadly but may require tuning and additional computation. Mathematical optimization provides a useful reference when the problem size is manageable.

The CA-QIS evaluation uses these families as comparison points. Round Robin and Minimum Completion Time represent simple scheduling rules. Carbon-Aware Greedy represents a direct carbon-aware heuristic. GA provides an evolutionary baseline. MILP provides a mathematical reference for tractable cases.

The comparison is designed to be practical rather than to claim that one family is always superior. Each policy has different strengths, and the best choice may depend on workload size, capacity pressure, time budget and the importance assigned to carbon versus completion.





## 3.3 Research gap

The project addresses a focused gap in the engineering evaluation of carbon-aware edge-cloud placement: how a QUBO-based hybrid scheduler behaves when carbon estimates are evaluated together with feasibility, completion, explicit rejection and optimizer overhead under several controlled workload conditions.

The contribution is not a new quantum algorithm. It is an implemented software prototype and an experimental comparison that makes trade-offs visible. The project includes candidate filtering, a QUBO formulation, classical simulated annealing, local improvement, independent validation and fallback. It also extends the evaluation beyond a single batch by studying deferred work across multiple simulated epochs.

## 3.4 Main contributions

- A modular carbon-aware placement prototype.
- A QUBO-based representation of workload-to-node assignments.
- A classical annealing search with local refinement.
- Independent feasibility validation and fallback handling.
- Comparison with heuristic, genetic and MILP baselines.
- Sensitivity studies for workload size, deadlines, capacity and rejection cost.
- A multi-epoch lifecycle experiment.
- A transparent account of assumptions and limitations.

<div style="page-break-before: always;"></div>



# 4. Proposed System

## 4.1 Overview

CA-QIS receives a set of workloads, a set of candidate nodes and a carbon-intensity signal for the relevant regions and time. It estimates the cost and feasibility of possible workload-node assignments. Candidate placements that fail individual checks are removed before optimization.

The remaining choices are passed to the selected scheduling policy. For CA-QIS, the QUBO builder creates a binary optimization model. The simulated-annealing engine searches for a candidate plan, and local search attempts further improvement. The result is then checked by an independent validator.

If the candidate plan fails validation, the hybrid engine uses a safe classical fallback and records the reason. This design separates the search process from the final feasibility check. An optimizer is allowed to propose a plan, but it is not allowed to bypass validation.

The system records run-level outcomes so that policies can be compared using common metrics.

<div style="page-break-before: always;"></div>



## 4.2 Main components

**Workload and node models:** store CPU and memory requests, runtime estimates, service class, deadline, node capacities, region and modeled power characteristics.

**Carbon-data adapter:** provides a timestamped intensity value for each modeled region. The data adapter keeps the source signal separate from the scheduling logic.

**Candidate generator:** estimates placement properties and removes candidates that cannot satisfy individual feasibility checks.

**Policy engine:** provides Round Robin, Minimum Completion Time and Carbon-Aware Greedy policies.

**QUBO builder:** creates binary assignment variables, placement costs, assignment penalties and resource-capacity penalties.

**Annealing engine:** searches the QUBO using classical simulated annealing.

**Hybrid engine:** combines warm starting, annealing, local improvement, validation and fallback.

**Baseline optimizers:** provide GA and MILP comparison methods.

**Lifecycle manager:** models queueing, deferral, aging, retry limits and expiration across epochs.

**Metrics and experiment runners:** save run-level outcomes, summaries, tests and figures.





## 4.3 Scheduling workflow

The main workflow follows these steps:

1. Load the workload records and node configuration.
2. Read the carbon-intensity value associated with each candidate region and time.
3. Generate possible workload-node placements.
4. Remove placements that fail individual capacity or deadline checks.
5. Calculate normalized placement costs.
6. Select a scheduling policy.
7. For CA-QIS, build the QUBO and run the annealing search.
8. Apply local improvement within the configured search budget.
9. Validate assignment uniqueness, deadlines and aggregate resource capacity.
10. Accept a valid plan or use the classical fallback.
11. Record completion, deferrals, modeled carbon and decision time.

This workflow is implemented as a software prototype. It does not submit placements to a live cluster. The architecture documentation in the repository describes the current system boundary and the planned integration boundary separately.

<div style="page-break-before: always;"></div>



# 5. Problem Formulation

## 5.1 Workloads and nodes

Let i represent a workload and j represent a candidate node. Each workload has a CPU request, memory request, predicted runtime, service class and deadline. Each node has CPU and memory capacity, a region, network characteristics and modeled power parameters.

The scheduler must choose a placement for each workload that it accepts. A workload should not be assigned to more than one node. A placement must satisfy individual deadline checks and the combined resource use of a node must not exceed its available capacity.

## 5.2 Decision variable

A binary decision variable x(i,j) represents whether workload i is assigned to node j:

- x(i,j) = 1 means workload i is assigned to node j.
- x(i,j) = 0 means it is not assigned to node j.

Only candidate pairs that pass the initial feasibility filter are included in the optimization model. This reduces the search space and avoids asking the optimizer to consider obviously unsuitable placements.

<div style="page-break-before: always;"></div>



## 5.3 Objective function

The placement objective combines normalized estimates of operational carbon, latency-related cost and incremental dynamic energy. The terms are weighted so that the scheduler can balance environmental and service considerations.

In simplified form:

**Total cost = carbon cost + latency cost + energy-related cost + constraint penalties.**

The exact coefficients are configuration choices. They must be recorded because changing them can change the placement selected by the optimizer.

## 5.4 Assignment and capacity constraints

An assignment penalty encourages each accepted workload to have one valid placement. Capacity penalties discourage CPU and memory usage from exceeding a node's limits. Binary slack variables are used to represent capacity constraints in the QUBO formulation.

The implementation uses conservative quantization for CPU and memory: demands are rounded upward to 0.25-unit quanta and capacities downward. This can reject borderline placements that might fit under continuous values. The final validator checks the original feasibility conditions independently, reducing the risk that a quantized model produces an invalid plan.





## 5.5 Modeled carbon

The carbon estimate is based on modeled IT energy and the location-based grid intensity associated with the node's region and time. In general terms:

**Modeled emissions = modeled energy (kWh) × carbon intensity (gCO2e/kWh).**

The power model estimates incremental dynamic energy using the difference between maximum and idle power, multiplied by CPU utilization and runtime. Idle energy is excluded. Scheduler energy is not measured. Network transfer energy is not fully represented as a measured quantity.

This model is useful for comparing policies under shared assumptions, but it is not a complete life-cycle assessment and it is not a physical measurement. The results should be read as estimates produced by the chosen model.

The use of a location-based carbon signal also matters. The project does not claim that the signal represents marginal emissions or the exact emissions caused by one additional workload.

<div style="page-break-before: always;"></div>



## 5.6 Feasibility validation

The QUBO optimizer searches for a low-cost candidate, but an attractive objective value does not automatically make a plan valid. The prototype therefore uses an independent validator.

The validator checks:
- whether a workload has been assigned more than once;
- whether each accepted placement satisfies the modeled deadline check;
- whether aggregate CPU capacity is respected;
- whether aggregate memory capacity is respected.

If validation fails, the hybrid engine returns a classical fallback placement and records the fallback reason. This is important because a scheduling system should not rely only on the internal penalty terms of an optimizer to guarantee feasibility.

The fallback mechanism is part of the implemented prototype. It should not be confused with a fully adaptive solver-selection system. A production-grade adaptive controller that chooses among algorithms based on live operating conditions remains future work.

<div style="page-break-before: always;"></div>



# 6. Implementation

## 6.1 Development approach

The prototype is implemented in Python and organized as a package. The source code is separated into modules so that data models, candidate generation, policies, optimization, lifecycle handling and metrics can be tested independently.

The repository includes source code, experiment scripts, configuration and documentation, test cases, processed datasets, result tables and figures. This organization supports repeatability and makes it easier to inspect how a result was produced.

## 6.2 Main source modules

The core package includes models.py, candidates.py, carbon_data.py, policies.py, qubo.py, annealing.py, engine.py, genetic.py, milp.py, lifecycle.py, metrics.py and scenarios.py. Each module has a specific responsibility. This separation reduces the need to place all scheduling logic in one large program and supports comparison between policies.





## 6.3 Optimizers and policies

The prototype contains simple policies and more advanced optimizers.

Round Robin distributes work in sequence. Minimum Completion Time selects a placement with a favourable estimated completion time. Carbon-Aware Greedy uses the modeled placement cost to make a local choice.

The Genetic Algorithm searches through populations of candidate solutions using evolutionary operations. The MILP reference formulates the placement decision as a mathematical optimization problem and uses the SciPy/HiGHS solver for tractable instances.

CA-QIS builds a QUBO representation and uses classical simulated annealing. The hybrid engine warm-starts from a carbon-aware greedy placement, applies search and local improvement, and validates the result.

These methods are compared because they represent different trade-offs between simplicity, search quality and decision time.

<div style="page-break-before: always;"></div>



# 7. Data and Experimental Setup

## 7.1 Workload data

The workload input is informed by Microsoft's Azure Trace for Packing 2020. The project uses a deterministic sample of 10,000 high-priority VM allocation records active at day seven, for machine type 16, with seed 42.

The trace contains resource allocation information. The project normalizes the resource fields using reference scales of 16 vCPU and 64 GiB. This is a modeling choice and does not claim that the anonymized machines in the original trace had exactly those physical specifications.

Remaining VM lifetime is used as a reservation-duration proxy. It is not treated as measured CPU execution time or actual user response latency. This distinction is important because a VM allocation trace does not directly provide all the runtime information needed by a workload scheduler.

<div style="page-break-before: always;"></div>



## 7.2 Carbon-intensity data

The carbon input uses hourly 2025 location-based grid-intensity records for the Germany-Luxembourg bidding zone and France. The processed data contains 8,760 Germany observations and 8,756 France observations. Four French hourly values are missing and are not filled in by interpolation.

For paired comparisons, the analysis uses timestamps available in both series. This avoids comparing policies on different sets of hours simply because one series has missing values.

## 7.3 Data alignment limitation

The Azure workload trace and the regional carbon series do not describe the same physical deployment or geographic location. The project combines them for controlled simulation experiments. It is therefore not accurate to describe the evaluation as a replay of Azure workloads in Germany or France.

The report keeps this limitation visible. A future study should use workload and carbon data that are geographically aligned, or a trace from a real edge-cloud deployment with a documented node-to-region mapping.





## 7.4 Experimental design

The experiments compare policies under shared scenarios. Where applicable, each policy receives the same workload set, node capacities, runtime and network assumptions, and carbon signal. Repeated random seeds are used to examine variation caused by the scenario generator and stochastic optimization.

The experimental suite includes:
- trace-driven benchmarking and optimizer diagnostics;
- workload sizes of 12, 24, 36 and 48;
- three deadline-slack settings;
- four edge-capacity settings;
- resource-pressure experiments;
- explicit rejection and rejection-cost sensitivity;
- a deferred-work lifecycle study across four epochs.

The project reports multiple metrics rather than using carbon alone. These include completion, deferrals, modeled carbon per completed workload, total modeled carbon and decision time. Statistical tests and adjusted comparisons are used in the relevant experiment summaries. Their interpretation remains limited to the tested scenarios and seeds.

<div style="page-break-before: always;"></div>



## 7.5 Evaluation metrics

**Completion rate** is the proportion of workloads completed or accepted according to the experiment's modeled rules. It is a useful service indicator, but it is not identical to a real-world SLA measurement.

**Deferrals and rejections** show how much work is not placed in the current epoch. They are important because a scheduler can appear to reduce carbon by doing less work.

**Modeled carbon** is estimated from modeled energy and carbon intensity. It is not a meter reading.

**Carbon per completed workload** helps compare environmental cost relative to delivered work. It should be read together with total carbon and completion.

**Decision time** measures the time taken by the scheduler or optimization process in the experiment. It is not the same as workload execution time.

A fair comparison requires that policies see the same scenario inputs and that their stopping rules are documented. Fixed-work and wall-clock experiments should not be combined as if they used identical computational budgets.

<div style="page-break-before: always;"></div>



# 8. Results

## 8.1 Workload-size sensitivity

The workload-scale study evaluated 12, 24, 36 and 48 workloads, using 30 seeds per size. CA-QIS completion was approximately 100% at 12 workloads and approximately 97.08% at 48 workloads. Its reported decision time was around 0.51 to 0.62 seconds across the scale settings.

These results suggest that CA-QIS can maintain a high completion rate in the tested workload range. However, its carbon performance was not consistently better than GA or MILP. The results should not be simplified into a claim that CA-QIS wins as workload size increases.

The study is useful because it shows how the scheduler behaves as the number of placement decisions grows. It also highlights the need to report decision time as the problem becomes larger.





## 8.2 Deadline sensitivity

The deadline experiment considered tight, normal and relaxed deadline slack. CA-QIS completion was 99.58% under tight and normal conditions and 100% under relaxed conditions. Its decision time was approximately 0.58 to 0.62 seconds.

Under tighter settings, CA-QIS had lower modeled carbon than the Greedy baseline in the reported comparisons. GA and MILP remained competitive, particularly when deadlines were relaxed. This means that the advantage of a policy depends on the scenario rather than being constant.

## 8.3 Edge-capacity sensitivity

The edge-capacity study varied available edge CPU and memory across four levels: very low, low, baseline and high. Capacity changes affect which placements are feasible and how much flexibility remains for the optimizer.

The study did not establish a consistent, statistically reliable carbon advantage for CA-QIS over GA. MILP was generally competitive and had lower decision overhead. This reinforces the need to assess both solution quality and computational cost.

<div style="page-break-before: always;"></div>



## 8.4 Resource pressure

Resource-pressure experiments examined what happens when workload demand approaches or exceeds available node capacity. Under overload, a scheduler must decide which work to place and what to defer or reject. If this behaviour is not handled consistently, optimizer comparisons can become misleading.

A follow-up introduced shared priority-aware rejection costs for CA-QIS, GA and MILP. This made explicit deferral part of the decision rather than allowing unplaced work to disappear from the analysis.

Under normal demand, CA-QIS modeled carbon was around 263 micrograms per completed workload, compared with around 326 micrograms for Carbon-Aware Greedy. The evidence did not establish a reliable advantage over GA or MILP. Under heavier pressure, capacity constraints became a major influence on completion.

The central lesson is that the scheduler's admission and rejection rules are part of the system design, not merely implementation details.

<div style="page-break-before: always;"></div>



## 8.5 Rejection-cost sensitivity

The rejection-penalty study included 1,080 runs: 30 seeds, four demand levels, three rejection-cost multipliers and three optimizers. CA-QIS was evaluated at 0.5×, 1× and 2× penalty settings.

A lower rejection penalty generally allowed the optimizer to avoid expensive placements by deferring more work. At high demand, the 0.5× setting reduced total modeled carbon by approximately 22.6% compared with 1×, but completion fell by 2.78 percentage points.

At 2×, completion increased by approximately 1.25 percentage points compared with 1×, but that increase was not statistically significant after adjustment. Total modeled carbon increased by approximately 15.9%.

This result demonstrates a real trade-off in the model. A scheduler cannot be judged by carbon alone if it achieves a lower value by completing fewer workloads. Total carbon, completion and deferrals must be considered together.





## 8.6 Deferred-work lifecycle study

The lifecycle study considered four epochs, with 24 new workloads arriving in each epoch. It used 30 seeds and compared six policies under a capacity-constrained scenario. Workloads could be deferred, aged, retried or expired.

The reported completion rates were 86.84% for CA-QIS, 81.70% for Greedy, 82.99% for GA and 87.92% for MILP. Mean total modeled carbon per 96-workload lifecycle was 0.06278 g CO2e for CA-QIS, 0.07004 g for Greedy, 0.06561 g for GA and 0.06041 g for MILP.

CA-QIS completed more work than Greedy and GA and had lower modeled carbon than Greedy. It did not outperform MILP on completion or total carbon. Its mean decision time was approximately 10.9 seconds per lifecycle, compared with about 1.0 second for GA and 1.33 seconds for MILP.

The lifecycle model resets capacity at each epoch and does not simulate persistent execution or reservations across epochs. It is a useful extension of the batch experiments, but it is not a full discrete-event production model.

<div style="page-break-before: always;"></div>



# 9. Discussion

The experiments show that CA-QIS is a competitive prototype, not a universally superior scheduler. Its performance changes with workload size, deadline flexibility, capacity pressure, rejection costs and the way deferred work is handled.

The comparison with Greedy is encouraging in selected settings. The lifecycle experiment showed higher completion and lower modeled carbon for CA-QIS than Greedy. The rejection sensitivity experiment also showed that the penalty setting has a measurable effect on the balance between carbon and completion.

However, GA and MILP remain strong alternatives. MILP achieved higher completion and lower total modeled carbon than CA-QIS in the lifecycle scenario. GA and MILP were also competitive in other studies. The decision-time overhead of CA-QIS is an important weakness, particularly in the lifecycle experiment.

These results suggest that a hybrid approach may be most useful when the value of a better placement justifies the extra search time. A future adaptive scheduler could choose a simpler method when time is tight and invoke a more expensive optimizer only in scenarios where it has demonstrated value. That adaptive selection idea is a future direction, not a result already proven by this project.

<div style="page-break-before: always;"></div>



## 9.1 Threats to validity

**Construct validity:** Carbon and energy are modeled. The power estimate excludes idle energy and scheduler energy. Deadline and latency values are modeled rather than measured from users.

**Internal validity:** Algorithm settings, search budgets, fallback behaviour and rejection rules can affect results. Fixed-work and wall-clock experiments have different stopping conditions and should be interpreted separately.

**External validity:** The workload trace and carbon-intensity data are not geographically matched. The node model is synthetic and small. The findings cannot be generalized directly to commercial cloud or live edge infrastructure.

**Statistical validity:** Repeated seeds capture variation in the selected scenario generator. They do not represent every possible real-world workload. Statistical significance does not automatically imply practical importance.

**Reproducibility:** The repository stores source code, experiment scripts, result tables and figures. Exact reproduction may still require obtaining source datasets under their applicable access and use terms.





# 10. Limitations

The project has several limitations that should be acknowledged openly.

First, it is simulation-based. No live edge devices, production cloud instances or Kubernetes cluster were used to execute the scheduler.

Second, the power model is simplified. It estimates incremental dynamic energy from CPU utilization and runtime. It does not include all facility-level energy, cooling, idle power over the full system lifetime or the scheduler's own energy consumption.

Third, the carbon signal is location-based. It is not a marginal emissions forecast. The use of hourly historical values also does not represent the uncertainty of a live carbon forecast.

Fourth, the workload and carbon datasets are not geographically matched. The experiment is a controlled combination of public inputs, not a real deployment replay.

Fifth, the lifecycle model is simplified. It allows deferral and retry behaviour but does not maintain real persistent execution reservations across epochs.

Finally, CA-QIS has meaningful decision overhead. In the lifecycle experiment it was slower than GA and MILP. This is a practical concern for resource-constrained systems and should be addressed before deployment.

<div style="page-break-before: always;"></div>



# 11. Conclusion

This project designed, implemented and evaluated CA-QIS, a carbon-aware hybrid scheduling prototype for simulated edge-cloud environments. The system combines candidate filtering, QUBO-based placement, classical simulated annealing, local improvement, independent validation and fallback handling. It was compared with simple heuristics, a Genetic Algorithm and a MILP reference.

The experiments show that CA-QIS can improve on a greedy policy in selected scenarios, but it does not consistently outperform GA or MILP. Rejection-cost sensitivity revealed a trade-off between modeled carbon and workload completion. The lifecycle study showed that deferred work changes the comparison and that optimizer overhead can become substantial.

The project therefore meets its central prototype and simulation-evaluation aim, within the stated scope. It does not establish production readiness or quantum advantage.

## 11.1 Future work

Future work should include geographically matched workload and carbon data, calibrated power measurements, persistent workload execution, network energy accounting, and a live testbed. An adaptive solver-selection layer could be investigated to control decision overhead. A stronger literature review and fully verified reference list should also be completed before formal academic submission.

<div style="page-break-before: always;"></div>



# References

1. Asadov, N., Coroamă, V. C., Franzil, M., Galantino, S., & Finkbeiner, M. (2025). Carbon-Aware Spatio-Temporal Workload Shifting in Edge–Cloud Environments: A Review and Novel Algorithm. *Sustainability, 17*(14), 6433. https://doi.org/10.3390/su17146433

2. Sukprasert, T., Souza, A., Bashir, N., Irwin, D., & Shenoy, P. (2024). On the Limitations of Carbon-Aware Temporal and Spatial Workload Shifting in the Cloud. *Proceedings of the 19th European Conference on Computer Systems (EuroSys '24)*. https://doi.org/10.1145/3627703.3650079

3. Sanjalawe, Y., Al-E'mari, S., Fraihat, S., et al. (2025). AI-driven job scheduling in cloud computing: a comprehensive review. *Artificial Intelligence Review, 58*, 197. https://doi.org/10.1007/s10462-025-11208-8

4. Microsoft. (2020). Azure Trace for Packing 2020. Dataset and associated documentation. The exact dataset citation and licence should be checked against the source distribution used for this project.

5. Grid Intensity API. Historical grid carbon-intensity data and methodology. https://grid.deknijf.com/ . Consult the API documentation and data manifest for the exact retrieval details.

6. ENTSO-E. Transparency Platform. https://transparency.entsoe.eu/ . Consult the upstream data terms and provenance relevant to the processed carbon series.

**Reference note:** The first three scholarly records above have identifiable publication metadata. The exact formal citation for the Azure trace and the upstream carbon-data methodology should be checked against the original dataset and API documentation before submission. Do not add unverified author names, page ranges or DOI values.





# Appendix A. Reproducibility and Repository

The project repository contains the implementation and supporting material:

https://github.com/ABC123MARYAM/caqis-edge-cloud-scheduler

Important repository areas include:

- src/caqis/ — core implementation modules;
- experiments/ — experiment runners and analysis scripts;
- configs/ — experiment configuration;
- data/processed/ — prepared workload and carbon inputs;
- results/ — run-level outputs and summary tables;
- figures/ — generated plots;
- docs/ — architecture, dataset, methodology and experiment notes;
- tests/ — automated test cases;
- paper/ — research report and reference notes.

For reproducibility, a reader should record the Python environment, package versions, configuration, random seed, input data version and exact experiment command. Results should be generated from the committed scripts rather than copied manually into a new analysis.

Some raw datasets may need to be obtained independently under their source terms. The repository should not be assumed to grant redistribution rights for third-party data.

<div style="page-break-before: always;"></div>



# Appendix B. How to interpret the reported results

The numerical results in this report are summaries of experiments already present in the project. They should be checked against the corresponding CSV outputs and analysis scripts when preparing a final university submission.

A completion percentage describes the outcome under the simulator's rules. It does not guarantee that a live service would meet the same SLA. A carbon value is calculated from modeled energy and carbon intensity. It is not a direct measurement of greenhouse-gas emissions.

A decision-time value measures the scheduler's optimization time in the experiment. It does not include all possible deployment overheads such as container startup, image transfer, network congestion or real application execution.

When comparing policies, read completion, deferrals, total carbon, carbon per completed workload and decision time together. A lower carbon total may simply reflect less work being completed. A higher completion rate may come with higher modeled carbon or longer decision time.

The strongest conclusion is therefore comparative and conditional: CA-QIS showed benefits over Greedy in selected tested settings, while GA and MILP remained competitive and sometimes better.

<div style="page-break-before: always;"></div>



# Appendix C. Glossary

**Annealing:** A search process that gradually changes how willing it is to accept worse candidate solutions.

**Carbon intensity:** A measure of greenhouse-gas emissions associated with electricity generation, often expressed as gCO2e/kWh.

**Candidate placement:** A possible assignment of a workload to a node.

**Deferral:** A decision to postpone a workload rather than place it in the current scheduling epoch.

**Edge node:** A computing resource located closer to users or data sources than a central cloud data centre.

**Fallback:** A safe alternative policy used when the optimizer's proposed plan fails validation.

**Genetic Algorithm:** An optimization method that improves a population of candidate solutions through selection and variation.

**MILP:** Mixed-integer linear programming, a mathematical optimization approach with integer and continuous variables.

**QUBO:** Quadratic unconstrained binary optimization, a cost function over binary decision variables.

**Simulated annealing:** A classical stochastic optimization method inspired by annealing.

**Workload:** A unit of computing work that needs resources and a placement decision.

<div style="page-break-before: always;"></div>



# Appendix D. Final scope statement

The contribution of this project is a software prototype and a controlled simulation study. The implementation combines carbon-aware placement costs with QUBO-based optimization, classical simulated annealing, local improvement, independent validation and fallback. It evaluates several scheduling alternatives under multiple workload and resource conditions.

The study supports the conclusion that CA-QIS is competitive in selected scenarios and can improve on a simple greedy baseline in some outcomes. It also identifies important disadvantages: it does not consistently outperform GA or MILP, and its decision overhead can be high.

The project does not claim:
- a live cloud or edge deployment;
- measured physical energy consumption;
- exact real-world carbon savings;
- a quantum computer implementation;
- quantum speedup or quantum advantage;
- universal superiority over classical optimizers.

Keeping these statements clear makes the report more credible. A careful description of what was implemented is stronger than an exaggerated claim that cannot be supported by the code or experiment records.

[executed on device: DESKTOP-PE62L0P (28eff280-92fa-444b-8e11-dde0e3d0180a)]