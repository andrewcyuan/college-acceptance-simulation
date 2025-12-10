from classes import *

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
            
    

def main():
    
    colleges, students = setup(
        num_colleges=5,
        num_students=150
    )
    

    print("Running algorithm")
    
    results = deferred_acceptance_students(stu=students, colleges=colleges)
    
    for cid, slst in results.items():
        if len(slst) != 20:
            print(len(slst))
    


if __name__ == "__main__":
    main()
