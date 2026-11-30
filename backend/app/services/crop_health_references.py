"""Extension references for crop-condition pairs covered by reviewed guidance."""

KVK_DIRECTORY = "https://kvk.icar.gov.in/"
EARLY_BLIGHT = "https://extension.umn.edu/agriculture/specialty-crops/vegetable-farming/disease-management/early-blight-in-tomato-and-potato"
LATE_BLIGHT = "https://extension.umn.edu/agriculture/specialty-crops/vegetable-farming/disease-management/late-blight"
CORN_BLIGHT = "https://www.udel.edu/academics/colleges/canr/cooperative-extension/fact-sheets/northern-corn-leaf-blight/"

REFERENCES = {
    "early blight": (
        "early_blight", EARLY_BLIGHT,
        "Check older leaves for brown spots with concentric rings.",
        "Reduce leaf wetness and soil splash. Discuss crop rotation and residue management with local extension staff.",
    ),
    "late blight": (
        "late_blight", LATE_BLIGHT,
        "Check for dark irregular patches, pale margins, and affected stems.",
        "Seek prompt local verification. Check nearby plants and limit handling of wet foliage.",
    ),
    "northern leaf blight": (
        "northern_leaf_blight", CORN_BLIGHT,
        "Check for long tan or gray lesions on maize leaves.",
        "Review field history and locally adapted resistant hybrids with an extension specialist.",
    ),
}


def reference_for(crop, condition):
    crop = crop.casefold()
    condition = condition.casefold()
    available = (
        crop in {"tomato", "potato"} and condition in {"early blight", "late blight"}
        or crop == "maize" and condition == "northern leaf blight"
    )
    if not available:
        return None
    key, url, symptoms, management = REFERENCES[condition]
    return {"key": key, "source": url, "symptoms": symptoms, "management": management}
