"""Multi-epoch deferred-work lifecycle simulator for scheduling research."""

from __future__ import annotations

from dataclasses import dataclass, field, replace

from .models import CarbonSignal, EdgeNode, Workload


@dataclass
class LifecycleRecord:
    workload: Workload
    arrival_epoch: int
    status: str = "queued"
    attempts: int = 0
    deferrals: int = 0
    completed_epoch: int | None = None
    expired_epoch: int | None = None
    carbon_gco2: float = 0.0
    time_to_service_epochs: int | None = None


@dataclass
class EpochResult:
    epoch: int
    arrivals: int
    queue_before: int
    scheduled: int
    deferred: int
    expired: int
    carbon_gco2: float
    decision_time_ms: float


@dataclass
class LifecycleResult:
    policy: str
    records: list[LifecycleRecord] = field(default_factory=list)
    epochs: list[EpochResult] = field(default_factory=list)

    def summary(self) -> dict[str, float | int | str]:
        total = len(self.records)
        completed = sum(r.status == "completed" for r in self.records)
        expired = sum(r.status == "expired" for r in self.records)
        queued = sum(r.status in {"queued", "deferred"} for r in self.records)
        served = [
            r.time_to_service_epochs for r in self.records if r.time_to_service_epochs is not None
        ]
        return {
            "policy": self.policy,
            "workloads_total": total,
            "completed": completed,
            "completion_rate": completed / total if total else 0.0,
            "expired": expired,
            "expired_rate": expired / total if total else 0.0,
            "still_queued": queued,
            "mean_deferrals": sum(r.deferrals for r in self.records) / total if total else 0.0,
            "max_deferrals": max((r.deferrals for r in self.records), default=0),
            "mean_time_to_service_epochs": sum(served) / len(served) if served else None,
            "total_carbon_gco2": sum(r.carbon_gco2 for r in self.records),
            "decision_time_ms_total": sum(e.decision_time_ms for e in self.epochs),
            "scheduling_epochs": len(self.epochs),
            "sla_wait_violation_rate": sum(
                r.time_to_service_epochs is not None and r.time_to_service_epochs > 2
                for r in self.records
            )
            / total
            if total
            else 0.0,
        }


def run_lifecycle(
    *,
    policy_name: str,
    scheduler,
    nodes: list[EdgeNode],
    carbon_base: CarbonSignal,
    arrivals_by_epoch: list[list[Workload]],
    max_epochs: int = 4,
    max_deferrals: int = 3,
    aging_factor: float = 0.15,
    carbon_multipliers: tuple[float, ...] = (0.85, 1.20, 0.65, 1.05),
) -> LifecycleResult:
    """Apply one policy to an arrival stream, retrying deferred jobs in later epochs."""
    if max_epochs < 1 or max_deferrals < 0 or aging_factor < 0:
        raise ValueError("invalid lifecycle parameters")
    result = LifecycleResult(policy=policy_name)
    all_records: dict[str, LifecycleRecord] = {}
    queued: list[LifecycleRecord] = []

    for epoch in range(max_epochs):
        arrivals = arrivals_by_epoch[epoch] if epoch < len(arrivals_by_epoch) else []
        for workload in arrivals:
            if workload.workload_id in all_records:
                raise ValueError(f"duplicate workload id: {workload.workload_id}")
            record = LifecycleRecord(workload=workload, arrival_epoch=epoch)
            all_records[workload.workload_id] = record
            queued.append(record)

        factor = carbon_multipliers[epoch % len(carbon_multipliers)]
        signal = CarbonSignal(
            {
                region: intensity * factor
                for region, intensity in carbon_base.intensity_gco2_kwh_by_region.items()
            },
            source=f"{carbon_base.source}-epoch-{epoch}-factor-{factor:g}",
            timestamp_utc=carbon_base.timestamp_utc,
        )
        queue_before = len(queued)
        aged = [
            replace(
                r.workload, deadline_s=r.workload.deadline_s / (1.0 + aging_factor * r.deferrals)
            )
            for r in queued
        ]
        plan = scheduler(aged, nodes, signal, epoch)
        assigned = plan.assigned_workload_ids
        carbon_map = {p.workload_id: p.estimated_carbon_gco2 for p in plan.placements}
        for record in queued:
            record.attempts += 1
            wid = record.workload.workload_id
            if wid in assigned:
                record.status = "completed"
                record.completed_epoch = epoch
                record.time_to_service_epochs = epoch - record.arrival_epoch + 1
                record.carbon_gco2 += carbon_map.get(wid, 0.0)
            else:
                record.deferrals += 1
                record.status = (
                    "expired"
                    if record.deferrals > max_deferrals or epoch == max_epochs - 1
                    else "deferred"
                )
                if record.status == "expired":
                    record.expired_epoch = epoch
        queued = [r for r in queued if r.status in {"queued", "deferred"}]
        result.epochs.append(
            EpochResult(
                epoch=epoch,
                arrivals=len(arrivals),
                queue_before=queue_before,
                scheduled=len(assigned),
                deferred=len(queued),
                expired=sum(
                    r.status == "expired" and r.expired_epoch == epoch for r in all_records.values()
                ),
                carbon_gco2=sum(carbon_map.values()),
                decision_time_ms=plan.decision_time_ms,
            )
        )
    result.records = list(all_records.values())
    return result
