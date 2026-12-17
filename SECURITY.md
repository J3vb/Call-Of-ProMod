# Security reporting

For a security flaw, exposed credential or build-system vulnerability, use **Security → Report a vulnerability** on GitHub if available. If disabled, ask the maintainer to enable private reporting using a short public issue with no technical or personal details. Wait for a private channel before sharing reproduction steps. Never publish exploit material, keys, raw logs or a sensitive patch in a public issue or PR.

Privately include the affected commit, platform, impact and minimal safe reproduction. A maintainer should restrict access, revoke exposed credentials promptly, reproduce in isolation, agree on disclosure timing and add a regression check. Removing a secret from a file alone leaves previous copies accessible.

Review repository instructions, dependencies, hooks and automation before trusting an unfamiliar checkout. Treat Unreal builds, test binaries and Blueprint assets as executable content. Keep unreviewed contributions off developer PCs and self-hosted runners. See [CI boundaries](docs/ci.md).
