# Cron Job Monitoring Cost Calculator: UptimeRobot vs Healthchecks.io vs Monitor.io vs Self-Hosted (2026) (updated 2026-12-23)

> For 100 cron jobs running 24 times per day, captured list prices are **$20/month** for Healthchecks.io Business, **€41/month** for UptimeRobot Team 100 (about **$45.10/month** at the calculator's 1.10 EUR/USD input), **$200/month** for Monitor.io Business, or **$132/month** for a two-node self-hosted Healthchecks.io setup with two operator hours at $60/hour. Choose **UptimeRobot** when you also need endpoint monitoring and public status pages inside one paid monitor quota; choose **Healthchecks.io** when the workload is cron monitoring only.

This repository contains a small, dependency-free Python calculator for comparing cron-job monitoring plans. It converts a job count into the smallest published plan, estimates scheduled ping volume, adds infrastructure and operator time for a self-hosted Healthchecks.io deployment, and exposes every assumption on the command line.

All public prices were captured on **2026-12-23**. Source URLs, retrieval time, HTTP status, page SHA-256, and extracted facts are recorded in [`sources.json`](sources.json). The calculator itself makes no network requests, reads no credentials, and calls no APIs.

## Contents

- [Cost matrix for 20, 100, and 500 cron jobs](#cost-matrix-for-20-100-and-500-cron-jobs)
- [Run the calculator locally](#run-the-calculator-locally)
- [Plan selection rules and captured prices](#plan-selection-rules-and-captured-prices)
- [When UptimeRobot is the better purchase](#when-uptimerobot-is-the-better-purchase)
- [When Healthchecks.io or self-hosting wins](#when-healthchecksio-or-self-hosting-wins)
- [Break-even math you can audit](#break-even-math-you-can-audit)
- [Operational checks before choosing](#operational-checks-before-choosing)
- [FAQ](#faq)

## Cost matrix for 20, 100, and 500 cron jobs

The matrix assumes a 30-day month, 24 executions per job per day, two self-hosted nodes at $6/month each, and operator time of 1, 2, and 4 hours per month at $60/hour. UptimeRobot prices are shown in the EUR amounts returned by its anonymous pricing endpoint; USD equivalents use the supplied 1.10 EUR/USD input.

| Jobs | Scheduled pings/month | Healthchecks.io | UptimeRobot | Monitor.io | Self-hosted Healthchecks |
|---:|---:|---|---|---|---|
| 20 | 14,400 | $0.00 (Hobby) | €22.00 (~$24.20; Solo 50) | $40.00 (Business) | $72.00 (2 × $6.00 + 1 h × $60.00) |
| 100 | 72,000 | $20.00 (Business) | €41.00 (~$45.10; Team 100) | $200.00 (Business) | $132.00 (2 × $6.00 + 2 h × $60.00) |
| 500 | 360,000 | $80.00 (Business Plus) | €179.00 (~$196.90; Scale 500) | $1,000.00 (Business) | $252.00 (2 × $6.00 + 4 h × $60.00) |

The scheduled-ping column is `jobs × runs_per_day × 30`. It is a workload estimate, not a per-request invoice, because the captured plans are sold by monitor/job quota rather than by ping. Retries, probe locations, and additional notification calls should be added separately if your implementation generates them.

[Open the UptimeRobot paid heartbeat tiers](https://uptimerobot.com/?red=ventur8ceb3d)

## Run the calculator locally

Requires Python 3.9 or newer. No third-party packages are required.

```bash
python3 cost_calc.py --jobs 100 \
  --runs-per-day 24 \
  --nodes 2 \
  --node-monthly 6 \
  --ops-hours 2 \
  --hourly-rate 60 \
  --fx-eur-usd 1.10 \
  --markdown
```

Example output:

```text
| Provider | Selected plan | Monthly | Annual-equivalent / month | Monthly USD equivalent |
|---|---|---:|---:|---:|
| Healthchecks.io | Business | $20.00 | $16.00 | $20.00 |
| UptimeRobot | Team 100 | €41.00 | €35.00 | $45.10 |
| Monitor.io | Business | $200.00 | not published | $200.00 |
| Self-hosted Healthchecks | 2 node(s) + operator time | $132.00 | $132.00 | $132.00 |

Scheduled pings/month at the stated run rate: **72,000**.
```

Print the complete 20 / 100 / 500 scenario matrix:

```bash
python3 cost_calc.py --matrix --runs-per-day 24 --nodes 2 --node-monthly 6 --hourly-rate 60 --fx-eur-usd 1.10
```

Emit JSON for a spreadsheet, CI check, or internal procurement note:

```bash
python3 cost_calc.py --jobs 250 --runs-per-day 12 --json
```

The important inputs are explicit:

| Flag | Meaning |
|---|---|
| `--jobs` | Number of cron jobs or heartbeat monitors to cover |
| `--runs-per-day` | Expected executions per job; used only for scheduled-ping volume |
| `--nodes` / `--node-monthly` | Self-hosted node count and monthly cost per node in USD |
| `--smtp-monthly` | Any monthly cost for alert delivery |
| `--ops-hours` / `--hourly-rate` | Monthly operator time and loaded hourly cost in USD |
| `--fx-eur-usd` | Comparison rate for EUR-denominated UptimeRobot prices |

A higher `--jobs` value moves each provider to the next published tier. A higher `--ops-hours` or `--hourly-rate` increases the self-hosted total without changing hosted list prices.

## Plan selection rules and captured prices

The calculator chooses the smallest published tier that covers the requested number of jobs. It does not invent an enterprise price.

### Healthchecks.io

| Jobs covered | Published plan | Monthly price | Annual billing equivalent | Job allowance |
|---:|---|---:|---:|---:|
| 0–20 | Hobbyist | $0 | $0 | 20 jobs |
| 21–100 | Business | $20 | $16/month (`$192/year`) | 100 jobs |
| 101–1,000 | Business Plus | $80 | $64/month (`$768/year`) | 1,000 jobs |
| >1,000 | Custom | unknown | unknown | Public self-serve tiers stop at 1,000 jobs |

The pricing page also lists a $5 Supporter plan with the same 20-job allowance; the capacity-based selector therefore keeps Hobbyist at 20 jobs. The public plan table lists 100 log entries per job on the first two tiers and 1,000 log entries per job from Business upward.

### UptimeRobot

UptimeRobot's Free plan has 50 monitors and a five-minute check interval, but the official pricing table explicitly marks heartbeat monitoring as unavailable on Free. A cron deployment therefore starts from a paid tier, and its plan count is shared with any website or API monitors you place in the same account.

| Jobs covered | Selected paid plan | Monthly | Annual-equivalent/month | Published interval |
|---:|---|---:|---:|---:|
| 1–10 | Solo 10 | €10 | €9 | 60 seconds |
| 11–50 | Solo 50 | €22 | €19 | 60 seconds |
| 51–100 | Team 100 | €41 | €35 | 30 seconds |
| 101–200 | Scale 200 | €77 | €65 | 15 seconds |
| 201–500 | Scale 500 | €179 | €149 | 15 seconds |
| >500 | Enterprise quote | unknown | unknown | Custom terms |

The interval column is the published endpoint-check interval for the selected tier; heartbeat detection follows the job schedule and grace period. The captured anonymous pricing endpoint returned EUR-geo marketing amounts. The calculator keeps those EUR figures intact and applies only the `--fx-eur-usd` input you provide for the USD-equivalent column.

### Monitor.io (formerly Cronitor)

Monitor.io lists Hacker at $0 for five monitors and Business at $2 per monitor per month. Its public page states that cron, heartbeat, website, and API monitoring are included. At 20 / 100 / 500 jobs, the model charges $40 / $200 / $1,000 per month. The captured page does not publish an annual-equivalent discount, so the monthly figure is used and annual equivalent remains `not published`.

### Self-hosted Healthchecks.io

The Healthchecks.io application is open-source under BSD 3-clause. Its self-hosting documentation lists Python 3.12+, Django 6.0, PostgreSQL or MySQL, and working SMTP credentials for login links and alerts. The official Docker example runs one database node and one web server node on a single host and does not include TLS termination.

The calculator models this as:

```text
monthly self-hosted cost = nodes × node_monthly + smtp_monthly + ops_hours × hourly_rate
```

The default `$6/node` is the captured DigitalOcean 1 GiB Basic Droplet price, while `nodes=2` is a user-selectable redundancy choice rather than a capacity claim. A single host is not automatic visibility into a failed host; two nodes require a deliberate database, TLS, backup, and failover design. Those engineering choices remain yours, which is why the operator-time field is part of the model.

## When UptimeRobot is the better purchase

UptimeRobot is the stronger fit when the monitoring purchase covers more than cron jobs:

- **You already monitor websites or APIs.** Heartbeat monitors share the paid account's monitor allowance, so the marginal cost of adding cron coverage is the difference between the current plan and the next required tier, not a second subscription.
- **You need a public status page and team access in the same account.** The captured pricing table includes status pages on every paid tier; Team adds incident comments and root-cause details, three login seats, three notify seats, and all 12 integrations.
- **You want multi-location endpoint checks in the same product.** Paid plans add multi-location monitoring, DNS and SSL/domain expiry checks, maintenance windows, and the broader monitor types listed on the pricing page.
- **You prefer an operated service over running Django, a database, SMTP, TLS, backups, and alert retry logic.** The comparison is then between a larger line item and fewer operational responsibilities.

[Compare UptimeRobot's paid heartbeat capacity](https://uptimerobot.com/?red=ventur8ceb3d)

For a 100-monitor team, UptimeRobot Team 100 is €41/month (€35 annual-equivalent) before currency or tax differences. At the sample 1.10 EUR/USD rate, that is $45.10/month, or $38.50/month on the annual-equivalent basis. The calculator emits the exact conversion under the FX input being used.

UptimeRobot is not the cheapest choice when the only requirement is 20 cron jobs and no website monitoring is needed. Healthchecks.io Hobbyist covers that exact case at $0/month. The purchase decision changes when the same account also covers HTTP checks, status pages, multiple team members, or faster endpoint checks.

## When Healthchecks.io or self-hosting wins

| Situation | Better fit | Reason |
|---|---|---|
| Up to 20 cron jobs and no broader uptime dashboard requirement | Healthchecks.io Hobbyist | $0/month covers 20 jobs |
| 100 cron jobs with a single monthly bill | Healthchecks.io Business | $20/month ($16 annual-equivalent) |
| 500 cron jobs with predictable self-serve capacity | Healthchecks.io Business Plus | $80/month ($64 annual-equivalent) |
| Internal network, data-residency, custom alert routing, or source ownership requirement | Self-hosted Healthchecks.io | BSD 3-clause application with database and SMTP control |
| Count-heavy usage where a small per-monitor rate beats every tier | Monitor.io Business | $2/monitor/month at the captured rate |

Self-hosting only wins when the team can own the database, TLS, SMTP, backups, upgrades, and the monitoring path itself. At two $6 nodes and $60/hour, the infrastructure floor is $12/month. The self-hosted system must also be able to alert when its host fails; that requirement is why the model lets you add a second node and a higher operator-time estimate instead of presenting one VPS as a complete monitoring system.

## Break-even math you can audit

For a hosted option, the maximum monthly operator time before self-hosting costs more is:

```text
max ops hours = (hosted monthly USD - self-hosted infrastructure USD) / hourly rate
```

At 100 jobs, two $6 nodes, and $60/hour, the monthly break-even points are:

| Hosted comparison | Hosted USD | Infrastructure | Max operator time before self-hosting costs more |
|---|---:|---:|---:|
| Healthchecks.io Business | $20.00 | $12.00 | 0.1333 h/month (8 minutes) |
| UptimeRobot Team 100 | $45.10 | $12.00 | 0.5517 h/month (33.1 minutes) |
| Monitor.io Business | $200.00 | $12.00 | 3.1333 h/month |

Move the hourly rate, node count, SMTP bill, or operator hours and the break-even point moves with them. The script prints this calculation in the JSON output under `break_even`.

## Operational checks before choosing

1. **Count every monitor type.** UptimeRobot and Monitor.io quotas include more than cron jobs. Add website, API, TLS, DNS, port, and heartbeat monitors before selecting a tier.
2. **Measure the real execution rate.** `scheduled pings/month` is calculated from the run rate you enter. A job scheduled every minute creates 43,200 pings over 30 days; 100 such jobs create 4,320,000. Use the actual schedule when sizing outbound traffic.
3. **Set the grace period and retry policy before enabling alerts.** A noisy timeout policy can generate more operator work than the software price predicts.
4. **Separate application alerts from monitoring alerts.** An email provider failure, SMTP restriction, or expiring domain can silence a self-hosted monitor.
5. **Confirm the checkout currency and tax treatment.** UptimeRobot served EUR-geo amounts in this capture; Healthchecks.io and Monitor.io showed USD; DigitalOcean's public table showed USD. Country-specific currency, tax, and account eligibility belong in the final quote.
6. **Test the failure path, not only the happy path.** Stop a scheduled job and confirm that the grace period expires and the chosen alert channel receives the expected message.

## FAQ

**Does UptimeRobot Free include heartbeat monitoring?** No. The captured pricing table marks heartbeat monitoring as unavailable on Free. It starts on Solo, so a cron-only budget starts at Solo 10 or Solo 50 depending on monitor count.

**Can 20 cron jobs stay on Healthchecks.io Hobbyist?** Yes. The captured plan allows 20 jobs and 100 log entries per job at $0/month.

**Why does UptimeRobot show EUR while the other providers show USD?** The anonymous pricing endpoint returned EUR-geo amounts during capture. The script preserves the official figure and applies the `--fx-eur-usd` input you pass; it does not silently treat EUR and USD as the same number.

**Why default to two self-hosted nodes?** A monitor on the same failed host cannot reliably report that host's failure. Two nodes are an explicit redundancy model; replace `--nodes` with your real topology.

**Does the calculator call any provider API?** No. It reads no credentials and performs no network calls. It is a deterministic Python script over captured plan tables and CLI inputs.

**Can I use it for an annual budget?** Yes. Healthchecks.io and UptimeRobot annual-equivalent prices are included when published. Multiply the selected monthly row by 12 when you need a simple annualized view; the script also prints the published annual-equivalent amount.

## Validate locally

```bash
python3 cost_calc.py --selftest
```

Current self-test result: **18/18 passed**. The checks cover tier boundaries at 20/21, 100/101, 500/501 and 1,000/1,001 jobs, the fact that UptimeRobot's first paid Solo tier is selected for heartbeat monitoring, Monitor.io's free-five boundary, scheduled-ping arithmetic, self-host arithmetic, EUR conversion, break-even output, invalid input rejection, and matrix generation.

Run this check after editing prices or tier boundaries. The calculator deliberately uses integer job counts and raises a clear error for zero jobs, zero run rate, negative costs, or a non-positive FX rate.

## Sources and data

All facts below were captured on **2026-12-23** from public, anonymous pages with no query parameters:

- **UptimeRobot pricing and pricing companion:** plan names, EUR amounts, monitor limits, check intervals, heartbeat availability, annual-equivalent prices.
- **Healthchecks.io pricing:** Hobbyist, Business, and Business Plus job limits and monthly/annual amounts.
- **Healthchecks.io self-hosting documentation:** BSD 3-clause license, Python/Django/database/SMTP requirements, and the limits of the sampled Docker topology.
- **Monitor.io pricing:** Hacker and Business plan limits and $2 per monitor per month.
- **DigitalOcean Droplet pricing:** $4 and $6 Basic Droplet entry points used to define the editable node-cost default.

The full record—including URLs without tracking parameters, retrieval timestamp, HTTP status, page SHA-256, extracted facts, model inputs, and open items—is in [`sources.json`](sources.json). The cost model is intentionally transparent: list prices come from the captured pages, while node count, SMTP cost, operator hours, hourly rate, run rate, and FX are inputs that change with the operator.

[Check the current UptimeRobot paid tiers](https://uptimerobot.com/?red=ventur8ceb3d)
