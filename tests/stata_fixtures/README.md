# T08 known-truth fixtures

`generate.py` uses Python's standard library and seed 20261107. Generated data
remain in `cache/stata/fixtures`; no user data are changed.

- `did_clean`: 240 units, 14 periods, cohorts 4/10/never, dynamic heterogeneous
  treatment effects. Cohort-time noise means are centered to make finite-sample
  ATT truth exact, while retaining nonzero within-cell and cluster variation.
- `did_pretrend`: treatment effect 0.2 and explicit pre-treatment trend violations.
- `did_few`: 30 clusters and a constant treatment effect of 2, for wild bootstrap.
- `did_unbalanced`: one observation removed, to verify Bacon's skip behavior.
- `iv_strong` / `iv_weak`: true beta=1.5, endogenous treatment, first stage 1/.003.
- `iv_exclusion`: true beta=0, direct instrument effect=.10; a deliberately fragile
  reduced form. UCI is a sensitivity calculation, not a test detecting all invalid
  instruments, so this fixture must not be generalized into such a claim.
- `iv_exclusion_robust`: true beta=0, direct effect=.6; this invalid instrument
  still passes the registered UCI rule. It is an explicit counterexample to
  interpreting sensitivity-rule success as proof of exclusion validity.
- `iv_balance_joint` / `ssiv_balance_joint`: two covariates, including one
  deliberately related to the instrument/shock; the joint balance rule must fail.
- `ssiv`: 300 locations and 30 independent shocks; beta=1.8; incomplete shares.
  Effective shock count is computed directly from normalized mean exposures.
- `mpdta.dta`: the public data URL printed in the author's CSDID help file.

```powershell
& '.\.venv\Scripts\python.exe' tests/stata_fixtures/generate.py --dry-run --limit 2
```
