from classes import *
from dataclasses import dataclass
from typing import Dict, Iterable, Set
import argparse

# Student-proposing (student optimal) stable matching
# returns matching of college UUID to list of student UUIDs
def deferred_acceptance_students(stu: List[Student], colleges: List[College]) -> dict[UUID, List[UUID]]:
    # Track currently accepted students for each college
    accepted_students: dict[UUID, List[UUID]] = {c.id : [] for c in colleges}

    remaining_students = set(stu.copy())

    while len(remaining_students) > 0:

        # collect new proposals for this round
        new_proposals: dict[UUID, List[UUID]] = {c.id : [] for c in colleges}

        # every student proposes to their top choice
        for s in list(remaining_students):
            if len(s.college_ranking) == 0:
                # Student has no more preferences, remove them from remaining students
                remaining_students.remove(s)
                continue
            top_choice = s.college_ranking.pop()
            new_proposals[top_choice].append(s.id)

        # check if any new proposals were made
        total_new_proposals = sum(len(proposers) for proposers in new_proposals.values())
        if total_new_proposals == 0:
            break

        # each college considers current acceptances + new proposals
        for co_id, new_proposer_list in new_proposals.items():
            if len(new_proposer_list) == 0:
                continue

            college = next(c for c in colleges if c.id == co_id)
            ranking = college.student_ranking
            capacity = college.capacity
            all_candidates = accepted_students[co_id] + new_proposer_list

            candidate_ranks = []
            for candidate_id in all_candidates:
                try:
                    rank = ranking.index(candidate_id)
                    candidate_ranks.append((rank, candidate_id))
                except ValueError:
                    candidate_ranks.append((len(ranking), candidate_id))

            candidate_ranks.sort()

            accepted = [student_id for _rank, student_id in candidate_ranks[:capacity]]

            newly_accepted = [sid for sid in accepted if sid not in accepted_students[co_id]]

            rejected = [sid for sid in accepted_students[co_id] if sid not in accepted]

            # add rejected students back to remaining_students
            for student_id in rejected:
                rejected_student = next(s for s in stu if s.id == student_id)
                remaining_students.add(rejected_student)

            # remove newly accepted students from remaining_students
            for student_id in newly_accepted:
                favored = next(s for s in stu if s.id == student_id)
                remaining_students.remove(favored)

            accepted_students[co_id] = accepted

    return accepted_students
            
    

@dataclass(frozen=True)
class RoundState:
    round_num: int
    accepted_before: Dict[UUID, List[UUID]]
    proposals: Dict[UUID, List[UUID]]
    accepted_after: Dict[UUID, List[UUID]]
    rejected: List[UUID]


def deferred_acceptance_students_steps(
    stu: List[Student], colleges: List[College]
) -> Iterable[RoundState]:
    """
    A step-recording version of deferred acceptance that yields per-round states.

    Important: does NOT mutate `Student.college_ranking` on the passed-in students.
    """
    # Precompute rank maps for O(1) ranking lookups
    rank_maps: Dict[UUID, Dict[UUID, int]] = {}
    for c in colleges:
        rank_maps[c.id] = {sid: i for i, sid in enumerate(c.student_ranking)}

    accepted_students: Dict[UUID, List[UUID]] = {c.id: [] for c in colleges}

    # Track remaining students by UUID (avoid mutating Student objects)
    remaining: Set[UUID] = {s.id for s in stu}

    # Copy preferences and maintain a pointer from the end, to match `.pop()` behavior
    preferences: Dict[UUID, List[UUID]] = {s.id: list(s.college_ranking) for s in stu}
    next_choice_idx: Dict[UUID, int] = {sid: len(prefs) - 1 for sid, prefs in preferences.items()}

    round_num = 0

    while remaining:
        proposals: Dict[UUID, List[UUID]] = {c.id: [] for c in colleges}

        accepted_before = {cid: list(sids) for cid, sids in accepted_students.items()}

        # Each remaining student proposes to their next choice
        exhausted: List[UUID] = []
        for sid in list(remaining):
            idx = next_choice_idx[sid]
            if idx < 0:
                exhausted.append(sid)
                remaining.remove(sid)
                continue
            top_choice = preferences[sid][idx]
            next_choice_idx[sid] = idx - 1
            proposals[top_choice].append(sid)

        total_new_proposals = sum(len(v) for v in proposals.values())
        if total_new_proposals == 0:
            break

        rejected_all: List[UUID] = []

        # Each college considers current acceptances + new proposals
        for co_id, new_proposer_list in proposals.items():
            if not new_proposer_list:
                continue

            college = next(c for c in colleges if c.id == co_id)
            capacity = college.capacity
            all_candidates = accepted_students[co_id] + new_proposer_list

            rank_map = rank_maps[co_id]
            candidate_ranks = [(rank_map.get(candidate_id, len(college.student_ranking)), candidate_id) for candidate_id in all_candidates]
            candidate_ranks.sort()

            accepted = [student_id for _rank, student_id in candidate_ranks[:capacity]]

            newly_accepted = [sid for sid in accepted if sid not in accepted_students[co_id]]
            rejected = [sid for sid in accepted_students[co_id] if sid not in accepted]
            rejected_all.extend(rejected)

            # Rejected students re-enter the pool
            for sid in rejected:
                remaining.add(sid)

            # Newly accepted students leave the pool
            for sid in newly_accepted:
                remaining.discard(sid)

            accepted_students[co_id] = accepted

        accepted_after = {cid: list(sids) for cid, sids in accepted_students.items()}

        round_num += 1
        yield RoundState(
            round_num=round_num,
            accepted_before=accepted_before,
            proposals=proposals,
            accepted_after=accepted_after,
            rejected=rejected_all,
        )

    # Emit a final “settled” state to let the animation land on a stable end frame
    yield RoundState(
        round_num=round_num + 1,
        accepted_before={cid: list(sids) for cid, sids in accepted_students.items()},
        proposals={c.id: [] for c in colleges},
        accepted_after={cid: list(sids) for cid, sids in accepted_students.items()},
        rejected=[],
    )


def main():
    parser = argparse.ArgumentParser(description="College acceptance simulation")
    parser.add_argument("--visualize", action="store_true", help="Write a Plotly HTML animation of deferred acceptance.")
    parser.add_argument("--num-colleges", type=int, default=5)
    parser.add_argument("--num-students", type=int, default=150)
    parser.add_argument("--out", type=str, default="deferred_acceptance_animation.html")
    args = parser.parse_args()

    colleges, students = setup(
        num_colleges=args.num_colleges,
        num_students=args.num_students
    )
    

    if args.visualize:
        print("Running algorithm + writing animation HTML…")
        from viz import write_deferred_acceptance_animation_html

        rounds = list(deferred_acceptance_students_steps(stu=students, colleges=colleges))
        out_path = write_deferred_acceptance_animation_html(
            students=students,
            colleges=colleges,
            rounds=rounds,
            output_path=args.out,
        )
        print(f"Wrote: {out_path}")
        return

    print("Running algorithm")
    results = deferred_acceptance_students(stu=students, colleges=colleges)

    for _cid, slst in results.items():
        if len(slst) != 20:
            print(len(slst))
    


if __name__ == "__main__":
    main()
