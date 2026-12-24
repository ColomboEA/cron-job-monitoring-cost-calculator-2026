#!/usr/bin/env python3
"""Cron job monitoring cost and scheduled-ping calculator.

Inputs are user-supplied workloads and rates. Provider prices are the public
list amounts captured on 2026-12-23. This module performs no network I/O.
"""

from __future__ import annotations

import argparse
import json
from dataclasses import asdict, dataclass
from typing import Optional

SNAPSHOT_DATE = "2026-12-23"
DAYS_PER_MONTH = 30


@dataclass(frozen=True)
class Plan:
    name: str
    max_monitors: int
    monthly: float
    annual_equivalent: Optional[float]


HEALTHCHECKS_PLANS = (
    Plan("Hobby", 20, 0.0, 0.0),
    Plan("Business", 100, 20.0, 16.0),
    Plan("Business Plus", 1_000, 80.0, 64.0),
)

# Anonymous EN pricing returned EUR-geo amounts on the capture date.
# UptimeRobot Free excludes heartbeat monitoring, so the paid catalog starts at Solo.
UPTIMEROBOT_PLANS = (
    Plan("Solo 10", 10, 10.0, 9.0),
    Plan("Solo 50", 50, 22.0, 19.0),
    Plan("Team 100", 100, 41.0, 35.0),
    Plan("Scale 200", 200, 77.0, 65.0),
    Plan("Scale 500", 500, 179.0, 149.0),
)

MONITORIO_PER_MONITOR = 2.0
MONITORIO_FREE_LIMIT = 5


@dataclass(frozen=True)
class Inputs:
    jobs: int
    runs_per_day: float = 24.0
    nodes: int = 2
    node_monthly: float = 6.0
    smtp_monthly: float = 0.0
    ops_hours: float = 2.0
    hourly_rate: float = 60.0
    fx_eur_usd: float = 1.10


def select_plan(jobs: int, plans: tuple[Plan, ...]) -> Optional[Plan]:
    for plan in plans:
        if jobs <= plan.max_monitors:
            return plan
    return None


def healthchecks_plan(jobs: int) -> Optional[Plan]:
    return select_plan(jobs, HEALTHCHECKS_PLANS)


def uptimerobot_plan(jobs: int) -> Optional[Plan]:
    return select_plan(jobs, UPTIMEROBOT_PLANS)


def monitorio_monthly(jobs: int) -> float:
    if jobs <= MONITORIO_FREE_LIMIT:
        return 0.0
    return jobs * MONITORIO_PER_MONITOR


def validate(inputs: Inputs) -> None:
    if inputs.jobs < 1:
        raise ValueError("jobs must be >= 1")
    if inputs.runs_per_day <= 0:
        raise ValueError("runs-per-day must be > 0")
    if inputs.nodes < 1:
        raise ValueError("nodes must be >= 1")
    if inputs.node_monthly < 0 or inputs.smtp_monthly < 0:
        raise ValueError("monthly costs cannot be negative")
    if inputs.ops_hours < 0 or inputs.hourly_rate < 0:
        raise ValueError("ops hours and hourly rate cannot be negative")
    if inputs.fx_eur_usd <= 0:
        raise ValueError("fx-eur-usd must be > 0")


def estimate(inputs: Inputs) -> dict:
    validate(inputs)
    pings = inputs.jobs * inputs.runs_per_day * DAYS_PER_MONTH
    infra = inputs.nodes * inputs.node_monthly + inputs.smtp_monthly
    labor = inputs.ops_hours * inputs.hourly_rate
    self_hosted = infra + labor

    hc = healthchecks_plan(inputs.jobs)
    ur = uptimerobot_plan(inputs.jobs)
    monitorio = monitorio_monthly(inputs.jobs)

    options = []
    if hc:
        options.append(
            {
                "provider": "Healthchecks.io",
                "plan": hc.name,
                "currency": "USD",
                "monthly": hc.monthly,
                "annual_equivalent": hc.annual_equivalent,
                "monthly_usd": hc.monthly,
                "annual_equivalent_usd": hc.annual_equivalent,
            }
        )
    if ur:
        options.append(
            {
                "provider": "UptimeRobot",
                "plan": ur.name,
                "currency": "EUR",
                "monthly": ur.monthly,
                "annual_equivalent": ur.annual_equivalent,
                "monthly_usd": round(ur.monthly * inputs.fx_eur_usd, 2),
                "annual_equivalent_usd": round(ur.annual_equivalent * inputs.fx_eur_usd, 2)
                if ur.annual_equivalent is not None
                else None,
            }
        )
    options.append(
        {
            "provider": "Monitor.io",
            "plan": "Hacker" if inputs.jobs <= MONITORIO_FREE_LIMIT else "Business",
            "currency": "USD",
            "monthly": monitorio,
            "annual_equivalent": None,
            "monthly_usd": monitorio,
            "annual_equivalent_usd": None,
        }
    )
    options.append(
        {
            "provider": "Self-hosted Healthchecks",
            "plan": f"{inputs.nodes} node(s) + operator time",
            "currency": "USD",
            "monthly": round(self_hosted, 2),
            "annual_equivalent": round(self_hosted, 2),
            "monthly_usd": round(self_hosted, 2),
            "annual_equivalent_usd": round(self_hosted, 2),
            "infrastructure_usd": round(infra, 2),
            "operator_usd": round(labor, 2),
        }
    )

    break_even = {}
    if inputs.hourly_rate > 0:
        for option in options[:-1]:
            hours = (option["monthly_usd"] - infra) / inputs.hourly_rate
            break_even[option["provider"]] = {
                "monthly_bill_max_ops_hours": round(hours, 4) if hours >= 0 else 0.0,
                "note": "self-hosted infrastructure is already more expensive" if hours < 0 else "hours before self-hosting costs more",
            }

    return {
        "snapshot": SNAPSHOT_DATE,
        "inputs": asdict(inputs),
        "scheduled_pings_per_month": round(pings, 2),
        "self_hosted_infrastructure_usd": round(infra, 2),
        "options": options,
        "break_even": break_even,
    }


def money(value: float, currency: str) -> str:
    sign = "€" if currency == "EUR" else "$"
    return f"{sign}{value:,.2f}"


def render_markdown(result: dict) -> str:
    lines = [
        "| Provider | Selected plan | Monthly | Annual-equivalent / month | Monthly USD equivalent |",
        "|---|---|---:|---:|---:|",
    ]
    for o in result["options"]:
        annual = "not published" if o["annual_equivalent"] is None else money(o["annual_equivalent"], o["currency"])
        lines.append(
            f"| {o['provider']} | {o['plan']} | {money(o['monthly'], o['currency'])} | {annual} | {money(o['monthly_usd'], 'USD')} |"
        )
    lines.append("")
    lines.append(f"Scheduled pings/month at the stated run rate: **{result['scheduled_pings_per_month']:,.0f}**.")
    return "\n".join(lines)


def render_matrix(inputs: Inputs) -> str:
    rows = [
        "| Jobs | Scheduled pings/month | Healthchecks.io | UptimeRobot | Monitor.io | Self-hosted Healthchecks |",
        "|---:|---:|---|---|---|---|",
    ]
    for jobs, hours in ((20, 1.0), (100, 2.0), (500, 4.0)):
        case = Inputs(
            jobs=jobs,
            runs_per_day=inputs.runs_per_day,
            nodes=inputs.nodes,
            node_monthly=inputs.node_monthly,
            smtp_monthly=inputs.smtp_monthly,
            ops_hours=hours,
            hourly_rate=inputs.hourly_rate,
            fx_eur_usd=inputs.fx_eur_usd,
        )
        r = estimate(case)
        by = {o["provider"]: o for o in r["options"]}
        hc = by["Healthchecks.io"]
        ur = by["UptimeRobot"]
        mi = by["Monitor.io"]
        sh = by["Self-hosted Healthchecks"]
        rows.append(
            f"| {jobs} | {r['scheduled_pings_per_month']:,.0f} | "
            f"{money(hc['monthly'], 'USD')} ({hc['plan']}) | "
            f"{money(ur['monthly'], 'EUR')} (~{money(ur['monthly_usd'], 'USD')}; {ur['plan']}) | "
            f"{money(mi['monthly'], 'USD')} ({mi['plan']}) | "
            f"{money(sh['monthly'], 'USD')} ({inputs.nodes} × {money(inputs.node_monthly, 'USD')} + {hours:g} h × {money(inputs.hourly_rate, 'USD')}) |"
        )
    return "\n".join(rows)


def run_selftests() -> int:
    cases = []

    def add(name, fn):
        cases.append((name, fn))

    add("healthchecks 20 jobs fits Hobby", lambda: healthchecks_plan(20).name == "Hobby")
    add("healthchecks 21 jobs uses Business", lambda: healthchecks_plan(21).name == "Business")
    add("healthchecks 101 jobs uses Business Plus", lambda: healthchecks_plan(101).name == "Business Plus")
    add("healthchecks over 1000 has no self-serve tier", lambda: healthchecks_plan(1001) is None)
    add("uptimerobot 20 jobs uses Solo 50", lambda: uptimerobot_plan(20).name == "Solo 50")
    add("uptimerobot starts at paid Solo for one heartbeat", lambda: uptimerobot_plan(1).monthly == 10.0)
    add("uptimerobot 100 jobs uses Team", lambda: uptimerobot_plan(100).name == "Team 100")
    add("uptimerobot 500 jobs uses Scale 500", lambda: uptimerobot_plan(500).monthly == 179.0)
    add("uptimerobot over 500 needs a custom quote", lambda: uptimerobot_plan(501) is None)
    add("monitor.io free through five jobs", lambda: monitorio_monthly(5) == 0.0)
    add("monitor.io charges two dollars per monitor", lambda: monitorio_monthly(20) == 40.0)
    add("scheduled ping formula", lambda: estimate(Inputs(jobs=100, runs_per_day=24))["scheduled_pings_per_month"] == 72000.0)
    add("self-host arithmetic", lambda: estimate(Inputs(jobs=100, nodes=2, node_monthly=6, smtp_monthly=0, ops_hours=2, hourly_rate=60))["self_hosted_infrastructure_usd"] == 12.0 and next(o for o in estimate(Inputs(jobs=100, nodes=2, node_monthly=6, ops_hours=2, hourly_rate=60))["options"] if o["provider"] == "Self-hosted Healthchecks")["monthly_usd"] == 132.0)
    add("EUR conversion", lambda: next(o for o in estimate(Inputs(jobs=100, fx_eur_usd=1.1))["options"] if o["provider"] == "UptimeRobot")["monthly_usd"] == 45.1)
    add("break-even arithmetic", lambda: estimate(Inputs(jobs=100, ops_hours=0, hourly_rate=60, fx_eur_usd=1.1))["break_even"]["UptimeRobot"]["monthly_bill_max_ops_hours"] == 0.5517)
    add("reject zero jobs", lambda: _raises(ValueError, lambda: estimate(Inputs(jobs=0))))
    add("reject negative cost", lambda: _raises(ValueError, lambda: estimate(Inputs(jobs=1, node_monthly=-1))))
    add("matrix has three scenarios", lambda: render_matrix(Inputs(jobs=1)).count("\n|") == 4)

    failures = []
    for name, fn in cases:
        try:
            if not fn():
                failures.append(name)
        except Exception as exc:  # pragma: no cover - diagnostic path
            failures.append(f"{name}: {type(exc).__name__}: {exc}")
    if failures:
        print("FAIL: " + "; ".join(failures))
        return 1
    print(f"OK: {len(cases)} self-tests passed")
    return 0


def _raises(exc_type, fn) -> bool:
    try:
        fn()
    except exc_type:
        return True
    return False


def parse_args(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--jobs", type=int, default=100, help="number of monitored cron jobs (default: 100)")
    p.add_argument("--runs-per-day", type=float, default=24.0)
    p.add_argument("--nodes", type=int, default=2, help="self-hosted application/database nodes (default: 2)")
    p.add_argument("--node-monthly", type=float, default=6.0, help="monthly cost per node in USD (default: 6)")
    p.add_argument("--smtp-monthly", type=float, default=0.0, help="monthly alert-delivery cost in USD (default: 0)")
    p.add_argument("--ops-hours", type=float, default=2.0, help="self-hosted operator hours per month (default: 2)")
    p.add_argument("--hourly-rate", type=float, default=60.0, help="loaded operator cost in USD per hour (default: 60)")
    p.add_argument("--fx-eur-usd", type=float, default=1.10, help="comparison FX rate for EUR-denominated plans (default: 1.10)")
    p.add_argument("--json", action="store_true", help="emit JSON instead of a human-readable summary")
    p.add_argument("--markdown", action="store_true", help="emit a Markdown option table")
    p.add_argument("--matrix", action="store_true", help="emit the 20/100/500-job scenario table")
    p.add_argument("--selftest", action="store_true", help="run built-in self-tests without network access")
    return p.parse_args(argv)


def main(argv=None) -> int:
    a = parse_args(argv)
    if a.selftest:
        return run_selftests()
    inputs = Inputs(
        jobs=a.jobs,
        runs_per_day=a.runs_per_day,
        nodes=a.nodes,
        node_monthly=a.node_monthly,
        smtp_monthly=a.smtp_monthly,
        ops_hours=a.ops_hours,
        hourly_rate=a.hourly_rate,
        fx_eur_usd=a.fx_eur_usd,
    )
    try:
        result = estimate(inputs)
    except ValueError as exc:
        print(f"error: {exc}")
        return 2
    if a.json:
        print(json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True))
    elif a.markdown:
        print(render_markdown(result))
    elif a.matrix:
        print(render_matrix(inputs))
        print("\nAssumptions: 30-day month; 24 runs/day; self-host ops hours 1/2/4 for 20/100/500 jobs; EUR plans converted at the supplied FX rate.")
    else:
        print(f"Cron job monitoring model — {SNAPSHOT_DATE}")
        print(f"Jobs: {inputs.jobs}; scheduled pings/month: {result['scheduled_pings_per_month']:,.0f}")
        print(render_markdown(result))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
