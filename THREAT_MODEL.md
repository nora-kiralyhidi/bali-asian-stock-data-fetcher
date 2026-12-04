# Threat Model - Bali

This document describes what Bali protects, what could go wrong, and how each risk is handled. It follows the four-question framework (what are we working on, what can go wrong, what are we doing about it, did we do a good job) and uses STRIDE to find threats.

## 1. System overview

Bali is a Python script that downloads public stock prices with `yfinance` and stores them in a local SQLite database. It runs on an Amazon EC2 instance in `eu-north-1`. Every weekday, EventBridge Scheduler starts the instance, then sends an SSM Run Command that runs Bali and shuts the instance down. The source code is stored in this public GitHub repository.

## 2. Assets

| ID | Asset | Why it matters | Most important property |
|---|---|---|---|
| A1 | AWS account and billing | Misuse can cause unexpected costs (e.g. cryptomining) | Integrity |
| A2 | Login identities (AWS, GitHub, email used for recovery) | Control over these gives control over everything else | Confidentiality |
| A3 | Source code and dependencies | Modified code would run on the server | Integrity |
| A4 | IAM roles (scheduler role, EC2 instance role) | They can start the instance and run commands on it | Integrity |
| A5 | EC2 instance | Could be abused as a computer for attacks or mining | Integrity |
| A6 | Collected data (SQLite on encrypted EBS) | The result of the daily runs; public market data, so not secret | Integrity, Availability |
| A7 | Daily automated run | The purpose of the system | Availability |
| A8 | Identifying information (Account ID, Instance ID, personal email) | Helps an attacker target the account | Confidentiality |

## 3. Trust boundaries

A trust boundary is a point where data or control passes between parts that are trusted to different degrees. Most threats appear at these points, so section 4 examines each one with STRIDE.

| ID | Boundary | What crosses it | Related assets |
|---|---|---|---|
| TB1 | My devices -> AWS console and GitHub | Logins, configuration changes, code commits | A1, A2, A8 |
| TB2 | GitHub and PyPI -> EC2 instance | Source code (`git pull`) and Python packages (`pip install`) | A3, A5 |
| TB3 | Yahoo Finance -> Bali | Stock price data downloaded by `yfinance` | A6 |
| TB4 | EventBridge Scheduler -> EC2 (via IAM role) | The command that starts the instance | A4, A5, A7 |
| TB5 | Systems Manager -> EC2 operating system | Shell commands run as `ssm-user` | A4, A5, A7 |

There is no boundary from the internet directly into the EC2 instance: it has no inbound rules and no SSH key, so all access goes through TB5.

## 4. Threats (STRIDE)

Each threat is linked to a trust boundary (TB) from section 3. Status shows whether the mitigation is already in place (Done) or still planned (Planned).

| ID | Boundary | STRIDE | Threat | Mitigation | Status |
|---|---|---|---|---|---|
| T1 | TB1 | Spoofing | Someone steals my password and logs in to AWS or GitHub | MFA on the AWS account and 2FA on GitHub | Done |
| T2 | TB1 | Repudiation | A change is made in AWS and nobody can tell who made it | CloudTrail event history records API calls | Done |
| T3 | TB1 | Information disclosure | Account ID, Instance ID or personal email leaks through screenshots or commits | Placeholders in public files; GitHub noreply email for commits | Planned (noreply) |
| T4 | TB2 | Tampering | A malicious or compromised Python package is installed (supply chain attack) | Exact versions pinned in requirements.txt; scan with pip-audit | Partly done |
| T5 | TB2 | Tampering | Someone changes the source code in the repository | Only I can push; protected by T1 | Done |
| T6 | TB3 | Spoofing | A fake server pretends to be Yahoo Finance | HTTPS with certificate verification (certifi) | Done |
| T7 | TB3 | Tampering | Incomplete or wrong data is saved to the database | Basic validation; failed tickers are listed | Partly done |
| T8 | TB3 | Denial of service | Yahoo Finance blocks requests or returns no data, and Bali crashes on empty data | Handle empty results without crashing | Planned |
| T9 | TB4 | Elevation of privilege | The scheduler role is misused to do more than start the instance | Least privilege: one instance, one document; trust policy with aws:SourceAccount | Done |
| T10 | TB4 | Denial of service | A scheduler run fails and nobody notices | Run Command history; CloudWatch alerts | Partly done |
| T11 | TB5 | Elevation of privilege | Bali runs as ssm-user, which has passwordless sudo by default | Bali runs as non-root; remove sudo or use a dedicated user | Partly done |
| T12 | TB5 | Information disclosure | Temporary credentials are stolen from the instance metadata service | IMDSv2 required | Done |
| T13 | TB5 | Denial of service (cost) | The instance keeps running after a failed run and creates costs | 20-minute timeout, shutdown always runs; monthly budget alert | Done |

## 5. Review

Status on 4 December 2026: 13 threats identified, 7 done, 4 partly done, 2 planned.

Next steps, ordered by risk (likelihood x impact):

1. **T11**: run Bali as a dedicated user without sudo (highest impact: full control of the server)
2. **T8**: handle empty data without crashing (known bug, easy fix)
3. **T3**: use the GitHub noreply email for commits
4. **T4**: scan dependencies with pip-audit
5. **T10**: add CloudWatch Logs and failure alerts
6. **T7**: stronger data validation

This threat model is reviewed whenever the system changes, for example when a new AWS service or a new agent is added.
