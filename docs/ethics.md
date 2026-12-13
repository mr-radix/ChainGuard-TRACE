# Ethics and Responsible Use

## Intended Use

ChainGuard-TRACE is a free, non-commercial research demo for studying temporal evaluation, probability calibration, abstention, and evidence-linked risk leads on Bitcoin transaction graphs. Outputs are leads for human review only.

## What the System Never Claims

- Never states or implies real-world identity, ownership, control, or criminal guilt.
- Never issues automated enforcement actions, compliance clearances, or asset freezes.
- Never treats heuristic pattern status (`peel_chain`, `fan_in_out`, `taint`) as a risk verdict.

## Safeguards Against Misuse and Harm

- **Abstention States:** `insufficient_evidence`, `unreliable_period`, and `ood_abstain` block confident outputs when evidence is weak or out-of-distribution.
- **Privacy-Tool Safeguards:** CoinJoin indicators downgrade confidence rather than inflating risk.
- **No Shareable Live Links:** Live On-Chain Check results are ephemeral and have no public shareable URLs.
- **Evasion-Risk Stance:** Robustness tests (`E15`) measure degradation under missing features without publishing evasion recipes.
- **Data Restrictions:** Raw Elliptic, Elliptic++, and BitcoinHeist CSVs are never redistributed.

## Takedown and Grievance Process

Any party who believes an identifier, public-list entry, or demo output causes harm or contains an error may request review or takedown via:

- **Contact:** Configured via `CHAINGUARD_TAKEDOWN_CONTACT` (`[AUTHOR TO FILL — real email required before public launch]`)
- **Expected Response Time:** Within 7 days (best-effort, non-commercial research project)
