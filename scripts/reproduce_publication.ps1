$ErrorActionPreference = "Stop"
Set-Location (Join-Path $PSScriptRoot "..")
$Python = Join-Path (Get-Location) ".venv\Scripts\python.exe"
$Ruff = Join-Path (Get-Location) ".venv\Scripts\ruff.exe"

Write-Host "1/9 Running primary 100-seed benchmark..."
& $Python experiments/run_trace_driven_benchmark.py --seeds 100 --workloads 24 --annealing-time-budget-s 0.5 --local-search-time-budget-s 0.02 --output results/trace_driven_100seed_2025_exact_quantum_stable.csv
if ($LASTEXITCODE -ne 0) { throw "Primary benchmark failed." }

Write-Host "2/9 Running paired statistical audit..."
& $Python experiments/audit_primary_results.py --bootstrap-reps 30000
if ($LASTEXITCODE -ne 0) { throw "Statistical audit failed." }

Write-Host "3/9 Re-running workload-scale scenarios..."
foreach ($n in @(12, 24, 36, 48)) {
    & $Python experiments/run_trace_driven_benchmark.py --seeds 30 --workloads $n --output "results/trace_driven_workload_scale_30seed_$n.csv"
    if ($LASTEXITCODE -ne 0) { throw "Workload-scale run failed for $n workloads." }
}
& $Python experiments/analyze_workload_scale.py
if ($LASTEXITCODE -ne 0) { throw "Workload-scale analysis failed." }

Write-Host "4/9 Running deadline-sensitivity study..."
& $Python experiments/run_deadline_sensitivity.py --seeds 30 --workloads 24 --deadline-slacks 1.25 2.0 4.0 --output results/trace_driven_deadline_sensitivity_30seed_2025.csv
if ($LASTEXITCODE -ne 0) { throw "Deadline-sensitivity run failed." }
& $Python experiments/analyze_deadline_sensitivity.py --input results/trace_driven_deadline_sensitivity_30seed_2025.csv
if ($LASTEXITCODE -ne 0) { throw "Deadline-sensitivity analysis failed." }

Write-Host "5/9 Running four-epoch lifecycle study..."
& $Python experiments/run_lifecycle_study.py --seeds 30 --epochs 4 --arrivals 24 --capacity-factor 0.5
if ($LASTEXITCODE -ne 0) { throw "Lifecycle study failed." }
& $Python experiments/analyze_lifecycle_study.py
if ($LASTEXITCODE -ne 0) { throw "Lifecycle analysis failed." }

Write-Host "6/9 Running rejection-cost sensitivity..."
& $Python experiments/run_rejection_sensitivity.py --seeds 30 --workloads 24 --levels normal high very_high extreme --scales 0.5 1.0 2.0 --output results/rejection_sensitivity_runs.csv
if ($LASTEXITCODE -ne 0) { throw "Rejection sensitivity failed." }
& $Python experiments/analyze_rejection_sensitivity.py
if ($LASTEXITCODE -ne 0) { throw "Rejection analysis failed." }

Write-Host "7/9 Regenerating publication figures..."
& $Python experiments/make_publication_figures.py
if ($LASTEXITCODE -ne 0) { throw "Publication figures failed." }

Write-Host "8/9 Running automated tests..."
& $Python -m pytest -q
if ($LASTEXITCODE -ne 0) { throw "Tests failed." }

Write-Host "9/9 Running lint..."
& $Ruff check src tests experiments
if ($LASTEXITCODE -ne 0) { throw "Lint failed." }

Write-Host "Publication reproduction workflow completed."
