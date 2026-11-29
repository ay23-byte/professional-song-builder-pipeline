"""Genre-aware rhythmic profiles used by the deterministic arrangement engine.

Positions are normalized to a bar (0.0 is the downbeat, 1.0 is the next bar).
This keeps the profiles valid across every supported time signature.
"""

GROOVE_PROFILES = {
    "pop": {
        "kick": (0.0, 0.5), "snare": (0.5,), "hat_subdivisions": 8,
        "hat_density": 1.0, "bass": (0.0, 0.5),
    },
    "rock": {
        "kick": (0.0, 0.5), "snare": (0.25, 0.75), "hat_subdivisions": 8,
        "hat_density": 1.0, "bass": (0.0, 0.5),
    },
    "hip-hop": {
        "kick": (0.0, 0.375), "snare": (0.5,), "hat_subdivisions": 8,
        "hat_density": 0.75, "bass": (0.0, 0.375, 0.75),
    },
    "rap": {
        "kick": (0.0, 0.375), "snare": (0.5,), "hat_subdivisions": 8,
        "hat_density": 0.75, "bass": (0.0, 0.375, 0.75),
    },
    "edm": {
        "kick": (0.0, 0.25, 0.5, 0.75), "snare": (0.5,),
        "hat_subdivisions": 8, "hat_density": 1.0, "bass": (0.0, 0.5),
    },
    "cinematic": {
        "kick": (0.0,), "snare": (0.5,), "hat_subdivisions": 4,
        "hat_density": 0.5, "bass": (0.0,),
    },
    "lofi": {
        "kick": (0.0,), "snare": (0.5,), "hat_subdivisions": 8,
        "hat_density": 0.5, "bass": (0.0, 0.5),
    },
    "ambient": {
        "kick": (), "snare": (), "hat_subdivisions": 4,
        "hat_density": 0.0, "bass": (0.0,),
    },
    "indian-fusion": {
        "kick": (0.0, 0.667), "snare": (0.333, 0.833),
        "hat_subdivisions": 8, "hat_density": 0.75, "bass": (0.0, 0.667),
    },
    "classical": {
        "kick": (), "snare": (), "hat_subdivisions": 4,
        "hat_density": 0.0, "bass": (0.0,),
    },
    "folk": {
        "kick": (0.0, 0.5), "snare": (0.5,), "hat_subdivisions": 4,
        "hat_density": 0.5, "bass": (0.0, 0.5),
    },
    "r-and-b": {
        "kick": (0.0, 0.375), "snare": (0.5,), "hat_subdivisions": 8,
        "hat_density": 0.75, "bass": (0.0, 0.375, 0.75),
    },
}


def groove_for_genre(genre):
    """Return the immutable rhythmic profile for a validated genre."""
    try:
        return GROOVE_PROFILES[genre]
    except KeyError as exc:
        raise ValueError(f"unsupported groove genre: {genre}") from exc
