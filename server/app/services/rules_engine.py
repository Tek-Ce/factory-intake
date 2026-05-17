from dataclasses import dataclass
from statistics import stdev


@dataclass
class RuleResult:
    rule_code: str
    severity: str
    passed: bool
    message: str


@dataclass
class SessionContext:
    session_total_kg: float
    farmer_max_yield: float
    farmer_min_yield: float
    gps_accuracy_m: float | None
    gps_age_seconds: float | None
    farmer_has_closed_session_on_trip: bool
    trip_status: str
    point_radius_m: float
    gps_distance_from_point_m: float | None


@dataclass
class ChunkContext:
    running_total_kg: float
    farmer_max_yield: float
    gps_accuracy_m: float | None
    gps_age_seconds: float | None
    trip_status: str


@dataclass
class SoftSignalContext:
    chunk_weights: list[float]
    session_duration_seconds: float
    total_kg: float
    gps_drift_m: float | None
    point_radius_m: float
    farmer_first_visit_to_point: bool
    reconciliation_variance_pct: float | None


def check_hard_rules_session_open(ctx: SessionContext) -> list[RuleResult]:
    results = []

    if ctx.trip_status != "in_progress":
        results.append(
            RuleResult("TRIP_NOT_IN_PROGRESS", "hard", False, "Trip is not in progress")
        )

    if ctx.farmer_has_closed_session_on_trip:
        results.append(
            RuleResult("DUPLICATE_FARMER_SESSION", "hard", False, "Farmer already has a closed session on this trip")
        )

    if ctx.gps_accuracy_m is not None and ctx.gps_accuracy_m > 30:
        results.append(
            RuleResult("GPS_ACCURACY_LOW", "hard", False, f"GPS accuracy {ctx.gps_accuracy_m}m exceeds 30m threshold")
        )

    if ctx.gps_age_seconds is not None and ctx.gps_age_seconds > 60:
        results.append(
            RuleResult("GPS_FIX_STALE", "hard", False, f"GPS fix is {ctx.gps_age_seconds}s old, exceeds 60s limit")
        )

    return results


def check_hard_rules_chunk(ctx: ChunkContext) -> list[RuleResult]:
    results = []

    if ctx.trip_status != "in_progress":
        results.append(
            RuleResult("TRIP_NOT_IN_PROGRESS", "hard", False, "Trip is not in progress")
        )

    if ctx.running_total_kg > ctx.farmer_max_yield:
        results.append(
            RuleResult(
                "EXCEEDS_MAX_YIELD",
                "hard",
                False,
                f"Running total {ctx.running_total_kg}kg exceeds farmer max {ctx.farmer_max_yield}kg",
            )
        )

    if ctx.gps_accuracy_m is not None and ctx.gps_accuracy_m > 30:
        results.append(
            RuleResult("GPS_ACCURACY_LOW", "hard", False, f"GPS accuracy {ctx.gps_accuracy_m}m exceeds 30m threshold")
        )

    if ctx.gps_age_seconds is not None and ctx.gps_age_seconds > 60:
        results.append(
            RuleResult("GPS_FIX_STALE", "hard", False, f"GPS fix is {ctx.gps_age_seconds}s old, exceeds 60s limit")
        )

    return results


def compute_soft_signals(ctx: SoftSignalContext) -> list[RuleResult]:
    signals = []

    if len(ctx.chunk_weights) >= 3:
        try:
            sd = stdev(ctx.chunk_weights)
            if sd < 0.5:
                signals.append(
                    RuleResult(
                        "UNIFORM_WEIGHTS",
                        "soft",
                        False,
                        f"Chunk weights unusually uniform (std dev {sd:.2f}kg)",
                    )
                )
        except Exception:
            pass

    if ctx.session_duration_seconds > 0 and ctx.total_kg > 0:
        kg_per_min = ctx.total_kg / (ctx.session_duration_seconds / 60)
        if kg_per_min > 200:
            signals.append(
                RuleResult(
                    "SPEED_ANOMALY",
                    "soft",
                    False,
                    f"Capture rate {kg_per_min:.1f} kg/min is unusually high",
                )
            )

    if ctx.gps_drift_m is not None and ctx.gps_drift_m > ctx.point_radius_m:
        signals.append(
            RuleResult(
                "GPS_DRIFT",
                "soft",
                False,
                f"GPS drift {ctx.gps_drift_m:.0f}m exceeds point radius {ctx.point_radius_m:.0f}m",
            )
        )

    if ctx.farmer_first_visit_to_point:
        signals.append(
            RuleResult(
                "NEW_POINT_FOR_FARMER",
                "soft",
                False,
                "Farmer delivering at a picking point they have not used before",
            )
        )

    if ctx.reconciliation_variance_pct is not None and abs(ctx.reconciliation_variance_pct) > 2.0:
        signals.append(
            RuleResult(
                "RECONCILIATION_VARIANCE",
                "soft",
                False,
                f"Reconciliation variance {ctx.reconciliation_variance_pct:.1f}% exceeds 2% tolerance",
            )
        )

    return signals
