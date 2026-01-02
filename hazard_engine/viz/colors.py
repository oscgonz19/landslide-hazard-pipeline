"""
Color utilities following SGC (Colombian Geological Survey) standards.
"""

import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap, BoundaryNorm
import matplotlib.patches as mpatches
from typing import List, Tuple

from ..config import HAZARD_COLORS, INVIAS_THRESHOLDS


def get_hazard_colormap() -> Tuple[ListedColormap, BoundaryNorm]:
    """
    Get matplotlib colormap and norm for hazard classes.

    Returns:
        Tuple of (ListedColormap, BoundaryNorm) for use with imshow/plot
    """
    colors = [HAZARD_COLORS[i] for i in range(1, 6)]
    cmap = ListedColormap(colors)
    norm = BoundaryNorm(boundaries=[0.5, 1.5, 2.5, 3.5, 4.5, 5.5], ncolors=5)
    return cmap, norm


def get_legend_patches(language: str = "en") -> List[mpatches.Patch]:
    """
    Get legend patches for hazard levels.

    Args:
        language: "en" for English, "es" for Spanish labels

    Returns:
        List of matplotlib Patch objects for legend
    """
    labels = INVIAS_THRESHOLDS["labels_es" if language == "es" else "labels"]

    patches = []
    for hazard_class in range(1, 6):
        patch = mpatches.Patch(
            facecolor=HAZARD_COLORS[hazard_class],
            edgecolor="black",
            label=f"{hazard_class} - {labels[hazard_class]}",
        )
        patches.append(patch)

    return patches
