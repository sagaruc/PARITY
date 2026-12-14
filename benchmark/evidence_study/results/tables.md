> **SYNTHETIC BENCHMARK DATA. No real students. These results describe rule behaviour under invented assumptions; they are not evidence of diagnostic accuracy.**

### Fresh holdout profiles: supported / wrong specific (%)

| Profile | current | A_corroborate | B_confirm_computation | C_confirm_both | W_strict_wording |
|---|---|---|---|---|---|
| broad_moderate | 38.8 / 34.7 | 38.8 / 27.9 | 50.6 / 14.8 | 50.6 / 12.4 | 38.8 / 34.7 |
| broad_severe | 62.8 / 33.4 | 62.8 / 30.5 | 82.7 / 10.5 | 82.7 / 10.3 | 62.8 / 33.4 |
| broad_eliminator | 43.5 / 45.3 | 43.5 / 41.3 | 63.0 / 21.3 | 63.0 / 20.6 | 43.5 / 45.3 |
| computation_moderate | 36.2 / 12.1 | 34.2 / 10.6 | 29.0 / 15.1 | 29.0 / 13.1 | 36.2 / 12.0 |
| setup_moderate | 34.4 / 6.4 | 34.0 / 5.9 | 34.0 / 5.9 | 22.7 / 5.9 | 34.4 / 5.9 |
| wording_moderate | 70.4 / 0.0 | 70.4 / 0.0 | 70.4 / 0.0 | 70.4 / 0.0 | 30.8 / 0.0 |
| secure_slips | 43.0 / 2.4 | 43.0 / 2.4 | 43.0 / 2.4 | 43.0 / 2.4 | 43.0 / 0.1 |
| reversed_language_gap | 0.0 / 5.7 | 0.0 / 5.6 | 0.0 / 5.6 | 0.0 / 2.9 | 0.0 / 5.7 |
| hindi_only | 0.0 / 0.7 | 0.0 / 0.7 | 0.0 / 0.7 | 0.0 / 0.7 | 0.0 / 0.1 |

### Original profiles: supported / wrong specific (%)

| Profile | current | A_corroborate | B_confirm_computation | C_confirm_both | W_strict_wording |
|---|---|---|---|---|---|
| proficient | 78.4 / 0.3 | 78.4 / 0.3 | 78.4 / 0.3 | 78.4 / 0.3 | 78.4 / 0.0 |
| careless | 16.8 / 6.2 | 16.8 / 6.2 | 16.8 / 6.2 | 16.8 / 6.1 | 16.8 / 0.7 |
| academic_wording | 89.8 / 0.0 | 89.8 / 0.0 | 89.8 / 0.0 | 89.8 / 0.0 | 58.7 / 0.0 |
| hindi_reading | 0.0 / 0.2 | 0.0 / 0.2 | 0.0 / 0.2 | 0.0 / 0.2 | 0.0 / 0.0 |
| setup_gap | 50.6 / 2.1 | 50.6 / 1.9 | 50.6 / 1.9 | 33.7 / 1.9 | 50.6 / 2.0 |
| computation_gap | 63.6 / 9.3 | 62.5 / 8.4 | 56.2 / 14.3 | 56.2 / 13.8 | 63.6 / 9.3 |
| broad_difficulty | 58.1 / 33.5 | 58.1 / 28.4 | 75.3 / 10.7 | 75.3 / 10.1 | 58.1 / 33.5 |
| fatigued | 7.0 / 9.4 | 7.0 / 9.3 | 7.0 / 9.2 | 7.0 / 9.1 | 7.0 / 2.3 |

### If the second setup answer copies the first (holdout, supported / wrong specific %)

| Profile | correlation | current | B_confirm_computation | C_confirm_both |
|---|---|---|---|---|
| broad_moderate | 0.5 | 38.8 / 34.7 | 44.7 / 21.4 | 44.7 / 20.2 |
| broad_severe | 0.5 | 62.8 / 33.4 | 72.8 / 20.5 | 72.8 / 20.4 |
| broad_eliminator | 0.5 | 43.5 / 45.3 | 53.2 / 31.3 | 53.2 / 30.9 |
| computation_moderate | 0.5 | 36.2 / 12.1 | 31.6 / 12.8 | 31.6 / 11.8 |
| setup_moderate | 0.5 | 34.4 / 6.4 | 34.0 / 5.9 | 28.4 / 5.9 |
| broad_moderate | 1.0 | 38.8 / 34.7 | 38.8 / 27.9 | 38.8 / 27.9 |
| broad_severe | 1.0 | 62.8 / 33.4 | 62.8 / 30.5 | 62.8 / 30.5 |
| broad_eliminator | 1.0 | 43.5 / 45.3 | 43.5 / 41.3 | 43.5 / 41.3 |
| computation_moderate | 1.0 | 36.2 / 12.1 | 34.2 / 10.6 | 34.2 / 10.6 |
| setup_moderate | 1.0 | 34.4 / 6.4 | 34.0 / 5.9 | 34.0 / 5.9 |

### Holdout scenarios (24) not met

- **current**: lucky_one_setup (got COMPUTATION), lucky_compute (got SETUP), lucky_two_setups (got COMPUTATION), calculated_then_failed (got COMPUTATION), one_compute_success_only (got SETUP)
- **A_corroborate**: lucky_one_setup (got COMPUTATION), lucky_two_setups (got COMPUTATION)
- **B_confirm_computation**: lucky_two_setups (got COMPUTATION), computation_one_setup_slip (got BROAD)
- **C_confirm_both**: lucky_two_setups (got COMPUTATION), computation_one_setup_slip (got BROAD)
- **W_strict_wording**: lucky_one_setup (got COMPUTATION), lucky_compute (got SETUP), lucky_two_setups (got COMPUTATION), calculated_then_failed (got COMPUTATION), one_compute_success_only (got SETUP), gap_at_boundary (got INCONCLUSIVE)

### Pre-set criterion

| Rule | Mean wrong specific, struggling | Largest supported loss | Newly lost legitimate | Meets |
|---|---|---|---|---|
| current | 26.4% | 0.0% | none | no |
| A_corroborate | 23.2% | 2.0% | none | yes |
| B_confirm_computation | 13.5% | 7.1% | computation_one_setup_slip | no |
| C_confirm_both | 12.5% | 11.8% | computation_one_setup_slip | no |
| W_strict_wording | 26.3% | 39.6% | gap_at_boundary | no |
