# Security policy

## Supported versions

The project is in alpha. Security fixes target the latest released version and the default branch.

## Reporting a vulnerability

Please do not publish exploit details in a public issue. Use GitHub's **Report a vulnerability** feature for this repository when it is enabled. If private vulnerability reporting is unavailable, contact the maintainer through the private contact listed on the public repository profile and include only the information needed to reproduce the issue.

Please allow time for investigation and a coordinated fix before public disclosure. Do not include candidate personal data, credentials, or live account information in a report.

## Security boundaries

The application is designed for local use and binds to `127.0.0.1` by default. It has no authentication and is not intended to be exposed to the public internet. Job descriptions and source data are untrusted input and should be treated as such.
