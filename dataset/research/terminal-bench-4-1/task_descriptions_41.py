"""Hand-written task descriptions for Terminal-Bench tasks with no existing row.

Written from each task's instruction.md at v4.1.0 (unchanged from v4.0.0), to
the dataset's common-sense one-liner standard. Tasks that already have rows
reuse the existing text for their task_id.
"""

NEW_DESCRIPTIONS = {
    "cargo-flight-dispatch": (
        "Fix the bugs in a cargo airline's flight-planning code so it produces a correct "
        "single-tour flight plan with right fuel, weight and crosswind checks."),
    "lake-temp-glm": (
        "Train a given LSTM to predict lake water-temperature profiles from weather data, "
        "to a stated error on held-out depth profiles."),
    "layout-config-recreation": (
        "Reverse-engineer a poster image into an editable layout file of positioned image "
        "and text components, drawing any missing artwork as SVG."),
    "medical-claims-processing": (
        "Fix a German medical-invoice rules engine against reference cases, then review a set "
        "of invoice claims and approve, reduce or reject each line."),
    "music-harmony": (
        "Complete a four-part Bach-chorale harmonization of a given excerpt by writing the "
        "upper voices and labelling each chord with Roman numerals, as MusicXML."),
}
