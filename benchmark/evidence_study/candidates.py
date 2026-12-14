"""CANDIDATE evidence rules as studied. Only A has since been adopted in engine.py.

Each rule takes (baseline, followups) like spec.expected_finding. B and C also
read followups['setup_2'], a proposed second three-option setup item that does
not exist in the product.
"""
from spec import FORMATS, expected_finding_v1 as expected_finding


def current(baseline, followups):
    return expected_finding(baseline, followups)


def corroborate(baseline, followups):
    """A: no new questions. A maths-specific finding needs calculation evidence to agree."""
    finding = current(baseline, followups)
    if finding == 'SETUP':
        # "Can calculate, cannot set up": need a calculation success besides the single compute item.
        if not (any(baseline['symbolic']) or followups['symbolic_followup']):
            return 'INCONCLUSIVE'
    if finding == 'COMPUTATION' and all(baseline['symbolic']):
        return 'INCONCLUSIVE'  # both starting calculations were right
    return finding


def _errors_everywhere(baseline, followups):
    return (all(not all(baseline[f]) for f in FORMATS if f != 'symbolic')
            and not (all(baseline['symbolic']) and followups['symbolic_followup']))


def confirm_computation(baseline, followups):
    """B: A, plus "computation" needs two correct setup items."""
    finding = corroborate(baseline, followups)
    if finding == 'COMPUTATION' and not followups['setup_2']:
        return 'BROAD' if _errors_everywhere(baseline, followups) else 'INCONCLUSIVE'
    return finding


def confirm_both(baseline, followups):
    """C: B, plus "setup" needs two wrong setup items."""
    finding = confirm_computation(baseline, followups)
    if finding == 'SETUP' and followups['setup_2']:
        return 'INCONCLUSIVE'
    return finding


def strict_wording(baseline, followups):
    """W: no new questions. A format gap needs all three academic items wrong."""
    finding = current(baseline, followups)
    if finding == 'FORMAT_GAP' and (any(baseline['academic']) or followups['academic_followup']):
        return 'INCONCLUSIVE'
    return finding


RULES = {'current': current, 'A_corroborate': corroborate, 'B_confirm_computation': confirm_computation,
         'C_confirm_both': confirm_both, 'W_strict_wording': strict_wording}
