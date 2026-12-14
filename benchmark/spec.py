"""Oracle: the finding the DOCUMENTED rules give for a right/wrong pattern.

This module must never import production code. If the engine and this file
disagree, the benchmark reports it; do not edit either one just to make them match.

A response pattern is:
    baseline:  {'academic': (bool, bool), 'simple': ..., 'hindi': ..., 'symbolic': ...}
    followups: {role: bool} for the roles in FOLLOWUP_ROLES
"""
SPEC_VERSION = '2 (v0.8 rules plus evidence rule A)'

FORMATS = ('academic', 'simple', 'hindi', 'symbolic')
WORDING_ROLES = ('academic_followup', 'simple_followup', 'vocab')
MATHS_ROLES = ('setup', 'compute', 'symbolic_followup')
FOLLOWUP_ROLES = WORDING_ROLES + MATHS_ROLES

# code -> exact finding text the product is expected to emit
FINDINGS = {
    'NONE_OBSERVED': 'no difficulty observed on this sample',
    'FORMAT_GAP': 'academic-English performance gap; cause uncertain',
    'WORDING': 'possible academic-English wording barrier',
    'SETUP': 'possible percentage-setup difficulty',
    'COMPUTATION': 'possible computation difficulty',
    'BROAD': 'difficulty observed across all tested formats; cause uncertain',
    'INCONCLUSIVE': 'inconclusive',
}


def required_followups(baseline):
    total = sum(sum(baseline[f]) for f in FORMATS)
    if total == 8:
        return ()
    return MATHS_ROLES if total <= 3 else WORDING_ROLES


def expected_finding(baseline, followups):
    """Current documented rules: version 1 plus evidence rule A."""
    finding = expected_finding_v1(baseline, followups)
    if finding == 'SETUP' and not (any(baseline['symbolic']) or followups['symbolic_followup']):
        return 'INCONCLUSIVE'
    if finding == 'COMPUTATION' and all(baseline['symbolic']):
        return 'INCONCLUSIVE'
    return finding


def expected_finding_v1(baseline, followups):
    """Rules before evidence rule A. Kept so the evidence study stays reproducible."""
    total = sum(sum(baseline[f]) for f in FORMATS)
    if total == 8:
        return 'NONE_OBSERVED'
    if total <= 3:
        setup, compute, symbolic = (followups[r] for r in MATHS_ROLES)
        if not setup and compute:
            return 'SETUP'
        if setup and not compute and not symbolic:
            return 'COMPUTATION'
        error_everywhere = (all(not all(baseline[f]) for f in ('academic', 'simple', 'hindi'))
                            and not (all(baseline['symbolic']) and symbolic))
        if not setup and not compute and error_everywhere:
            return 'BROAD'
        return 'INCONCLUSIVE'
    academic = sum(baseline['academic']) + followups['academic_followup']
    other = sum(sum(baseline[f]) for f in FORMATS if f != 'academic') + followups['simple_followup']
    if academic <= 1 and other >= 6:
        return 'WORDING' if academic == 0 and not followups['vocab'] else 'FORMAT_GAP'
    return 'INCONCLUSIVE'
