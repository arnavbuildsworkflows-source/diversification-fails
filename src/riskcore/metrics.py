import numpy as np
from numpy.typing import ArrayLike


def expected_loss(pd: ArrayLike, lgd: ArrayLike, ead: ArrayLike) -> np.ndarray:
    """PD x LGD x EAD, in the currency of EAD, unrounded."""
    pd, lgd, ead = (np.asarray(v, dtype=float) for v in (pd, lgd, ead))
    for name, value, upper in (("pd", pd, 1), ("lgd", lgd, 1), ("ead", ead, np.inf)):
        if not (np.isfinite(value).all() and (value >= 0).all() and (value <= upper).all()):
            raise ValueError(f"{name} out of range")
    return pd * lgd * ead
