# icf_engine.py
from dataclasses import dataclass
from typing import List, Dict, Optional


@dataclass
class RegionState:
    name: str
    military_tension: float  # 0–100
    economic_stress: float   # 0–100
    weight: float = 1.0      # later some regions can be more important


# Toy example world state with TWO factors per region
REGIONS: List[RegionState] = [
    RegionState(name="Indo-Pacific", military_tension=90, economic_stress=75),
    RegionState(name="Eurozone",    military_tension=55, economic_stress=70),
    RegionState(name="North America", military_tension=40, economic_stress=60),
    RegionState(name="Middle East", military_tension=95, economic_stress=80),
]


def _combine_factors(military: float, economic: float) -> float:
    """
    Combine military tension + economic stress into one 'overall tension' score.
    For now: weighted average, e.g. 60% military, 40% economic.
    """
    # You can tune these weights as you like
    alpha = 0.6  # weight for military
    beta = 0.4   # weight for economic

    return alpha * military + beta * economic


def _tension_to_curvature(combined_tension: float, max_tension: float) -> float:
    """
    Convert a raw combined tension score into an ICF-like curvature between 0 and 1.
    """
    if max_tension <= 0:
        return 0.0

    # normalize to [0,1]
    x = combined_tension / max_tension

    # slight non-linearity: makes high-tension regions more curved
    curvature = x ** 1.2

    # clip to [0,1]
    return max(0.0, min(1.0, curvature))


def _curvature_to_risk(curvature: float) -> str:
    """Map curvature value into a readable risk label."""
    if curvature < 0.3:
        return "Low"
    elif curvature < 0.6:
        return "Moderate"
    elif curvature < 0.8:
        return "Elevated"
    else:
        return "High"


def compute_regional_icf_for_states(states: List[RegionState]) -> List[Dict]:
    """
    Compute curvature and risk for a given list of RegionState objects.
    Uses BOTH military_tension and economic_stress.
    """
    if not states:
        return []

    # First compute combined tension per region
    combined_values = [
        _combine_factors(r.military_tension, r.economic_stress) for r in states
    ]
    max_tension = max(combined_values) if combined_values else 1.0

    results: List[Dict] = []
    for region, combined_tension in zip(states, combined_values):
        curvature = _tension_to_curvature(combined_tension, max_tension)
        risk = _curvature_to_risk(curvature)
        results.append(
            {
                "region": region.name,
                "curvature": curvature,
                "risk": risk,
                "military_tension": region.military_tension,
                "economic_stress": region.economic_stress,
                "combined_tension": combined_tension,
            }
        )

    return results


def compute_regional_icf() -> List[Dict]:
    """
    Compute curvature and risk for the default global REGIONS.
    """
    return compute_regional_icf_for_states(REGIONS)


def compute_global_icf(regional_data: Optional[List[Dict]] = None) -> float:
    """
    Compute a simple global ICF index as the average curvature across regions.
    """
    if regional_data is None:
        regional_data = compute_regional_icf()

    if not regional_data:
        return 0.0

    total = sum(item["curvature"] for item in regional_data)
    return total / len(regional_data)


def compute_scenario_icf(region_name: str, factor: str, new_value: float) -> Dict:
    """
    Compute regional + global ICF for a hypothetical scenario where
    ONE region's military_tension OR economic_stress is changed.

    factor: "military" or "economic"
    new_value: 0–100
    """
    # Build a temporary list of RegionState with adjusted value
    temp_states: List[RegionState] = []

    for r in REGIONS:
        if r.name == region_name:
            if factor == "military":
                temp_states.append(
                    RegionState(
                        name=r.name,
                        military_tension=new_value,
                        economic_stress=r.economic_stress,
                        weight=r.weight,
                    )
                )
            elif factor == "economic":
                temp_states.append(
                    RegionState(
                        name=r.name,
                        military_tension=r.military_tension,
                        economic_stress=new_value,
                        weight=r.weight,
                    )
                )
            else:
                # Unknown factor: just keep original as fallback
                temp_states.append(r)
        else:
            temp_states.append(r)

    regional = compute_regional_icf_for_states(temp_states)
    global_value = compute_global_icf(regional)

    return {
        "regional": regional,
        "global": global_value,
    }
