from pathlib import Path

def write_deferred_acceptance_animation_html(
    *,
    num_colleges: int,
    num_students: int,
    output_path: str | Path = "deferred_acceptance_animation.html",
    initial_speed_ms: int = 1200,
    capacity: int = 20,
    template_path: str | Path | None = None,
) -> Path:
    """
    Writes a human-editable HTML page that runs the randomized setup + deferred acceptance
    simulation in the browser (JS) and renders it with plotly.js.

    Restart regenerates a brand-new randomized instance (including all random inputs).
    """
    import json
    from classes import APPLICANT_MAJOR_DISTRIBUTION, APPLICANT_RACE_DISTRIBUTION

    output_path = Path(output_path)
    if template_path is None:
        template_path = Path(__file__).with_name("animation_wrapper.html")
    template_path = Path(template_path)

    template = template_path.read_text(encoding="utf-8")

    plot_div_id = "da_anim"
    plotly_cdn = "https://cdn.plot.ly/plotly-2.27.0.min.js"

    output_html = (
        template.replace("{{PLOT_DIV_ID}}", plot_div_id)
        .replace("{{PLOTLY_CDN}}", plotly_cdn)
        .replace("{{INITIAL_SPEED_MS}}", str(int(initial_speed_ms)))
        .replace("{{NUM_COLLEGES}}", str(int(num_colleges)))
        .replace("{{NUM_STUDENTS}}", str(int(num_students)))
        .replace("{{CAPACITY}}", str(int(capacity)))
        .replace("{{RACE_DIST_JSON}}", json.dumps(APPLICANT_RACE_DISTRIBUTION))
        .replace("{{MAJOR_DIST_JSON}}", json.dumps(APPLICANT_MAJOR_DISTRIBUTION))
    )

    output_path.write_text(output_html, encoding="utf-8")
    return output_path


