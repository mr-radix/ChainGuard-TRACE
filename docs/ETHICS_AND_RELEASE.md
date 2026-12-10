# Ethics, Legal & Responsible Release Checklist

1. **Intended Use:** Research and analyst decision support only; never automated enforcement or legal attribution.
2. **Harms & Controls:**
   - False accusations / privacy-tool false positives -> mitigated via `AbstentionPolicy`, `insufficient_evidence` / `unreliable_period` states, CoinJoin confidence downgrade, and mandatory `review.state = "pending"` before report finalization.
3. **Evasion-Risk Stance:** Robustness tests (`E15`) measure degradation under incomplete/missing observations; no evasion recipes are published.
4. **Data Terms & Licensing:**
   - Elliptic, Elliptic++, and BitcoinHeist raw CSVs are git-ignored and never redistributed.
   - Upstream commercial rights remain unverified (`Decision D-10`); therefore, release artifacts consist strictly of **code, configs, split definitions, and JSON run manifests** (no raw CSVs or derived model weights redistributed).
   - Repository `LICENSE` (`Non-Commercial Personal & Educational Use License`) and `README.md` are aligned.
5. **Security & Serving:**
   - Bearer token auth + RBAC (`viewer`/`analyst`/`admin`), restricted CORS, rate limiting, SHA-256 allowlist artifact loading (`weights_only=True` / JSON), BTC-only validation (with Base58Check checksums), and `EvidenceObject`-only outputs.
   - Dependency audit recorded in `docs/SECURITY_DEPS.md`.
