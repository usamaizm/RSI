# Security policy

## Reporting a vulnerability

Please do not disclose exploitable vulnerabilities in public issues. Use
GitHub's private vulnerability reporting for this repository where available.
If private reporting is unavailable, contact the maintainer privately before
publishing details.

## Scope and current limitations

RSI is an early research framework, not a hardened multi-user service.
The current local JSONL store is not encrypted, tamper-proof, or designed for
concurrent writers. Do not place secrets, credentials, or sensitive personal
data in experiment records. Provider adapters are responsible for protecting
credentials and for documenting external data handling.
