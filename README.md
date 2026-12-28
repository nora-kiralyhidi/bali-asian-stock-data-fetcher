# Bali – Asian Stock Market Data Fetcher

Bali is a small Python project that collects and stores recent price data for 46 stocks of 39 Chinese companies listed in Hong Kong, mainland China and the United States. It is the first building block (the "Data Fetcher") of a larger, planned multi-agent analysis system.

This is a learning project. I am building it step by step, with the help of AI assistants, and I make sure I understand and can explain every part of the code.

## What it does

- Downloads the last 5 trading days of prices for each ticker with `yfinance`
- Calculates the latest closing price and the 5-day percentage change
- Saves the results to a local SQLite database (one row per ticker per day; running the script again on the same day updates the rows instead of duplicating them)
- Prints a report sorted by sector
- Handles missing data and errors, and lists the tickers that failed
- Skips tickers whose first or latest closing price is missing (NaN) and lists them as failed
- Returns an exit code: 0 (all stocks saved), 1 (no data), 2 (some stocks missing)

## Coverage

| Market | Tickers |
|---|---|
| Hong Kong (`.HK`) | 16 |
| Shanghai (`.SS`) | 9 |
| Shenzhen (`.SZ`) | 9 |
| Chinese companies listed in the US | 12 |

Sectors include tech/AI, automotive, finance, semiconductors, energy, renewable energy, e-commerce and more.

## Tech stack

Python · pandas · yfinance · SQLite

## Project structure

| File | Purpose |
|---|---|
| `asia_app.py` | Main script: downloads data, builds the report |
| `bali_memory.py` | SQLite layer: creates the database and saves reports |
| `check_db.py` | Small helper that counts the rows in the database |
| `migrate_sectors.py` | One-time migration: renames sector names to English in the database |
| `requirements.txt` | Pinned dependency versions |
| `THREAT_MODEL.md` | Threat model: assets, trust boundaries, STRIDE threats |

## How to run

```bash
pip install -r requirements.txt
python asia_app.py
```

The database file `bali_data.db` is created automatically on the first run. To check how many rows it contains:

```bash
python check_db.py
```

## Deployment on AWS

Bali runs automatically in AWS every weekday, with no manual steps.

### Architecture

```mermaid
flowchart LR
    A["EventBridge Scheduler<br/>10:00 Mon-Fri"] -->|StartInstances| B["EC2 instance<br/>bali-server"]
    C["EventBridge Scheduler<br/>10:05 Mon-Fri"] -->|SendCommand| D["Systems Manager<br/>Run Command"]
    D --> B
    B --> E["Bali runs<br/>46 stocks to SQLite"]
    E --> F["Server shuts itself down"]
```

### How it works

1. **10:00 (Europe/Budapest)**: an EventBridge Scheduler schedule starts the EC2 instance.
2. **10:05**: a second schedule sends an SSM Run Command that runs Bali as a non-root user, then shuts the server down.
3. The server runs for only a few minutes per day.

### Why 10:00?

- By 10:00 Budapest time in winter, the Hong Kong, Shanghai and Shenzhen markets are closed, so Bali saves final closing prices.
- The US market is not open yet, so US-listed stocks show the previous trading day's close.
- The server is stopped after each run, so I pay for compute only while it is running.
- Known issue: China has no daylight saving time. In summer, Hong Kong closes around 10:00-10:10 Budapest time, so I plan to switch the schedule to the Hong Kong time zone.

### Security design

- **No inbound ports, no SSH keys**: access only through AWS Systems Manager Session Manager
- **Least privilege IAM**: the scheduler role can only start this one instance and run only the `AWS-RunShellScript` document on it
- **Trust policy** limited to `scheduler.amazonaws.com`, with an `aws:SourceAccount` condition (confused deputy protection)
- **No long-term access keys**: only IAM roles with temporary STS credentials
- **Encrypted EBS volume** (AWS KMS)
- **Fail-safe**: 20 minute timeout, and the server shuts down even if the script fails
- **Account security**: MFA enabled, monthly budget alert
- **Verified with AWS CloudTrail**: the scheduled start was performed by the scheduler role (`AssumedRole`)
- **Threat model**: assets, trust boundaries and STRIDE threats are documented in [THREAT_MODEL.md](THREAT_MODEL.md)

### IAM permission policy (scheduler role)

```json
{
    "Version": "2012-10-17",
    "Statement": [
        {
            "Sid": "StartBaliServer",
            "Effect": "Allow",
            "Action": "ec2:StartInstances",
            "Resource": "arn:aws:ec2:eu-north-1:<ACCOUNT_ID>:instance/<INSTANCE_ID>"
        },
        {
            "Sid": "RunBaliCommand",
            "Effect": "Allow",
            "Action": "ssm:SendCommand",
            "Resource": [
                "arn:aws:ec2:eu-north-1:<ACCOUNT_ID>:instance/<INSTANCE_ID>",
                "arn:aws:ssm:eu-north-1::document/AWS-RunShellScript"
            ]
        }
    ]
}
```

### Trust policy

```json
{
    "Version": "2012-10-17",
    "Statement": [
        {
            "Effect": "Allow",
            "Principal": { "Service": "scheduler.amazonaws.com" },
            "Action": "sts:AssumeRole",
            "Condition": {
                "StringEquals": { "aws:SourceAccount": "<ACCOUNT_ID>" }
            }
        }
    ]
}
```

### Daily run command

```bash
cd /home/ssm-user/bali-asian-stock-data-fetcher && sudo -u ssm-user timeout 20m .venv/bin/python asia_app.py; code=$?; shutdown -h +1; exit $code
```

- `&&` runs Bali only if the directory change succeeded
- `;` makes sure the shutdown always happens, even if Bali fails
- `code=$?` saves Bali's exit code before the next command overwrites it
- `exit $code` passes it to AWS, so Run Command shows Failed if any data is missing
- `sudo -u ssm-user` runs Bali as a regular user instead of root (least privilege on the server too)

### AWS services used

Amazon EC2 (Amazon Linux 2023, t3.micro) · Amazon EventBridge Scheduler · AWS Systems Manager (Session Manager, Run Command) · AWS IAM · AWS KMS · AWS CloudTrail · AWS Budgets

## Challenges and what I learned

- **Silent failures are worse than crashes.** One test run finished "successfully" but saved missing prices (NaN) over good data. A crash would have been noticed. I restored the database from a backup and added a NaN check.
- **"Success" does not prove the data is good.** AWS cuts the output at 24,000 characters, so at first the failed tickers list at the end was missing. I shortened the output and moved the list before the report, so now it is fully visible.
- **Least privilege limits the damage.** The scheduler role has only the two permissions it needs. If someone misused it, they could not reach the rest of my AWS account.
- **Starting from zero.** This is my first IT project, and new ideas kept coming while I was building it. I am proud that Bali is now a working base for the whole planned system.

## Known limitations

- `yfinance` is an unofficial data source (it reads Yahoo Finance data). Data can be incomplete, delayed or change without notice, so this project is meant for learning and personal experimentation.
- Data validation is still basic: missing prices are detected, but unrealistic values are not.
- There is no automatic database backup yet (see Roadmap).
- Bali is currently a data collection and processing script. It is not yet an AI agent.
- The output is data and analysis only, **not investment advice**.

## Roadmap

- [x] Automatic daily run
- [x] Cloud deployment on AWS (scheduled run on EC2)
- [ ] Database backup (EBS snapshot or Amazon S3)
- [ ] CloudWatch Logs for the full run output and failure alerts
- [ ] Stronger data validation
- [ ] Charts and generated reports
- [ ] Analysis of the collected data
- [ ] Infrastructure as Code (AWS CloudFormation)
- [ ] AI-agent functions and a multi-agent team (researcher, analyst, tester, coder, coordinator)

## Author

Built by Királyhidi Nóra as part of a career change toward AI and cloud development.
