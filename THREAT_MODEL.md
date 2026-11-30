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
