from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Dict, Iterable, List, Literal, Mapping, Sequence, Tuple
from uuid import UUID

from classes import College, Student
from main import RoundState

Status = Literal["accepted", "proposing", "rejected", "pool"]


@dataclass(frozen=True)
class FrameData:
    name: str
    title: str
    x: List[float]
    y: List[float]
    status: List[Status]
    group_label: List[str]
    student_label: List[str]


def _build_group_index(colleges: Sequence[College]) -> Tuple[Dict[str, int], List[str]]:
    # x=0 is always the pool; colleges follow in the given order
    labels = ["pool"] + [f"college_{i+1}" for i in range(len(colleges))]
    idx = {label: i for i, label in enumerate(labels)}
    return idx, labels


def _college_label_map(colleges: Sequence[College]) -> Dict[UUID, str]:
    # Human-readable labels (stable)
    return {c.id: f"College {c.usnw_ranking}" for c in colleges}


def _matching_to_student_group(
    student_ids: Sequence[UUID],
    accepted: Mapping[UUID, Sequence[UUID]],
) -> Dict[UUID, UUID | None]:
    """
    Return mapping student_id -> college_id (or None for pool).
    """
    result: Dict[UUID, UUID | None] = {sid: None for sid in student_ids}
    for co_id, sids in accepted.items():
        for sid in sids:
            result[sid] = co_id
    return result


def _frame_positions(
    student_ids: Sequence[UUID],
    group_for_student: Mapping[UUID, str],
    group_order: Sequence[str],
) -> Dict[UUID, Tuple[float, float]]:
    """
    Deterministic (x,y) positions for each student within a frame.
    - x: group index
    - y: packed vertically by group with deterministic order
    """
    group_to_students: Dict[str, List[UUID]] = {g: [] for g in group_order}
    for sid in student_ids:
        group_to_students[group_for_student[sid]].append(sid)

    # Sort within each group for stable y positions
    for g in group_to_students:
        group_to_students[g].sort(key=lambda u: str(u))

    pos: Dict[UUID, Tuple[float, float]] = {}
    for gi, g in enumerate(group_order):
        sids = group_to_students[g]
        n = max(1, len(sids))
        # y in [0,1], with a small margin
        for j, sid in enumerate(sids):
            y = (j + 0.5) / n
            pos[sid] = (float(gi), float(y))
    return pos


def build_animation_frames(
    students: Sequence[Student],
    colleges: Sequence[College],
    rounds: Iterable[RoundState],
) -> List[FrameData]:
    student_ids = [s.id for s in students]
    student_label = {s.id: f"Student {i+1}" for i, s in enumerate(students)}
    college_labels = _college_label_map(colleges)

    group_index, group_order = _build_group_index(colleges)
    college_to_group = {c.id: f"college_{i+1}" for i, c in enumerate(colleges)}

    frames: List[FrameData] = []

    for r in rounds:
        # Frame A: proposals (students move toward their proposed college this round)
        base_group_by_student = _matching_to_student_group(student_ids, r.accepted_before)
        group_for_student_a: Dict[UUID, str] = {
            sid: (college_to_group[co] if co is not None else "pool") for sid, co in base_group_by_student.items()
        }
        status_a: Dict[UUID, Status] = {sid: ("accepted" if base_group_by_student[sid] is not None else "pool") for sid in student_ids}

        for co_id, proposers in r.proposals.items():
            for sid in proposers:
                group_for_student_a[sid] = college_to_group[co_id]
                status_a[sid] = "proposing"

        pos_a = _frame_positions(student_ids, group_for_student_a, ["pool"] + [f"college_{i+1}" for i in range(len(colleges))])

        frames.append(
            FrameData(
                name=f"r{r.round_num}_propose",
                title=f"Round {r.round_num}: proposals",
                x=[pos_a[sid][0] for sid in student_ids],
                y=[pos_a[sid][1] for sid in student_ids],
                status=[status_a[sid] for sid in student_ids],
                group_label=[
                    ("Pool" if group_for_student_a[sid] == "pool" else college_labels[base_group_by_student[sid]] if base_group_by_student[sid] is not None else "Pool")
                    for sid in student_ids
                ],
                student_label=[student_label[sid] for sid in student_ids],
            )
        )

        # Frame B: decisions (accepted stay; rejected return to pool)
        group_by_student_b = _matching_to_student_group(student_ids, r.accepted_after)
        group_for_student_b: Dict[UUID, str] = {
            sid: (college_to_group[co] if co is not None else "pool") for sid, co in group_by_student_b.items()
        }
        status_b: Dict[UUID, Status] = {sid: ("accepted" if group_by_student_b[sid] is not None else "pool") for sid in student_ids}
        for sid in r.rejected:
            # rejected students are in pool after decisions; mark them for one frame
            status_b[sid] = "rejected"
            group_for_student_b[sid] = "pool"

        pos_b = _frame_positions(student_ids, group_for_student_b, ["pool"] + [f"college_{i+1}" for i in range(len(colleges))])

        frames.append(
            FrameData(
                name=f"r{r.round_num}_decide",
                title=f"Round {r.round_num}: decisions",
                x=[pos_b[sid][0] for sid in student_ids],
                y=[pos_b[sid][1] for sid in student_ids],
                status=[status_b[sid] for sid in student_ids],
                group_label=[
                    ("Pool" if group_for_student_b[sid] == "pool" else college_labels[group_by_student_b[sid]] if group_by_student_b[sid] is not None else "Pool")
                    for sid in student_ids
                ],
                student_label=[student_label[sid] for sid in student_ids],
            )
        )

    return frames


def write_deferred_acceptance_animation_html(
    students: Sequence[Student],
    colleges: Sequence[College],
    rounds: Iterable[RoundState],
    output_path: str | Path = "deferred_acceptance_animation.html",
    frame_duration_ms: int = 450,
    transition_duration_ms: int = 350,
) -> Path:
    """
    Writes an interactive Plotly animation to an HTML file.

    Notes:
    - Plotly import is inside this function so the project can still be imported without Plotly installed.
    """
    import plotly.graph_objects as go

    output_path = Path(output_path)

    frames = build_animation_frames(students=students, colleges=colleges, rounds=rounds)
    if not frames:
        raise ValueError("No frames produced. Did the algorithm yield any steps?")

    def color_for_status(s: Status) -> str:
        return {
            "accepted": "#2ca02c",
            "proposing": "#1f77b4",
            "rejected": "#d62728",
            "pool": "#7f7f7f",
        }[s]

    # Axis labels
    x_tick_text = ["Pool"] + [f"College {c.usnw_ranking}" for c in colleges]
    x_tick_vals = list(range(len(x_tick_text)))

    initial = frames[0]

    fig = go.Figure(
        data=[
            go.Scatter(
                x=initial.x,
                y=initial.y,
                mode="markers",
                marker=dict(
                    size=10,
                    color=[color_for_status(s) for s in initial.status],
                    opacity=0.9,
                ),
                customdata=list(zip(initial.student_label, initial.group_label, initial.status)),
                hovertemplate="<b>%{customdata[0]}</b><br>%{customdata[1]}<br>Status: %{customdata[2]}<extra></extra>",
            )
        ],
        layout=go.Layout(
            title=initial.title,
            xaxis=dict(
                tickmode="array",
                tickvals=x_tick_vals,
                ticktext=x_tick_text,
                range=[-0.5, len(x_tick_text) - 0.5],
                fixedrange=True,
            ),
            yaxis=dict(range=[-0.02, 1.02], showticklabels=False, fixedrange=True),
            showlegend=False,
            updatemenus=[
                dict(
                    type="buttons",
                    direction="left",
                    x=0.0,
                    y=1.15,
                    buttons=[
                        dict(
                            label="Play",
                            method="animate",
                            args=[
                                None,
                                dict(
                                    frame=dict(duration=frame_duration_ms, redraw=True),
                                    transition=dict(duration=transition_duration_ms),
                                    fromcurrent=True,
                                ),
                            ],
                        ),
                        dict(
                            label="Pause",
                            method="animate",
                            args=[
                                [None],
                                dict(
                                    frame=dict(duration=0, redraw=False),
                                    mode="immediate",
                                    transition=dict(duration=0),
                                ),
                            ],
                        ),
                    ],
                )
            ],
            sliders=[
                dict(
                    active=0,
                    x=0.0,
                    y=1.08,
                    len=1.0,
                    pad=dict(t=10, b=10),
                    currentvalue=dict(prefix="Step: "),
                    steps=[
                        dict(
                            method="animate",
                            label=f.name,
                            args=[
                                [f.name],
                                dict(
                                    mode="immediate",
                                    frame=dict(duration=frame_duration_ms, redraw=True),
                                    transition=dict(duration=transition_duration_ms),
                                ),
                            ],
                        )
                        for f in frames
                    ],
                )
            ],
        ),
        frames=[
            go.Frame(
                name=f.name,
                data=[
                    go.Scatter(
                        x=f.x,
                        y=f.y,
                        marker=dict(color=[color_for_status(s) for s in f.status]),
                        customdata=list(zip(f.student_label, f.group_label, f.status)),
                    )
                ],
                layout=go.Layout(title=f.title),
            )
            for f in frames
        ],
    )

    fig.write_html(str(output_path), include_plotlyjs="cdn", full_html=True)
    return output_path


