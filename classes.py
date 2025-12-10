from pydantic import BaseModel, Field
from uuid import UUID, uuid4
from typing import Literal, List
import random

# ability to pay, in range of 0 to $100k
def generate_ability_to_pay():
    return random.randint(0, 100)

def generate_tuition():
    return random.randint(20, 90)

def generate_capacity():
    # return random.randint(20, 30)
    return 20

class CollegeRequirements(BaseModel):
    finaid_dollars: int
    

class College(BaseModel):
    id: UUID = Field(default_factory=uuid4)
    usnw_ranking: int
    tuition: int = Field(default_factory=generate_tuition)
    student_ranking: List[UUID] = Field(default=[]) # how they rank the students
    slots: List[UUID] = Field(default=[]) # List of students, by UUID
    capacity: int = Field(default_factory=generate_capacity)

Race = Literal["Black", "White", "Asian", "Pacific Islander", "Hispanic", "American Indian", "Mixed", "Unknown"]

APPLICANT_RACE_DISTRIBUTION: dict[Race, float] = {
    "White": 0.45,
    "Hispanic": 0.2,
    "Black": 0.13,
    "Asian": 0.1,
    "Mixed": 0.05,
    "American Indian": 0.01,
    "Pacific Islander": 0.01,
    "Unknown": 0.05
}

Major = Literal["Humanities", "Engineering", "Computer Science", "Sciences", "Business", "Health", "Social Sciences", "Education"]

APPLICANT_MAJOR_DISTRIBUTION: dict[Major, float] = {
    "Humanities": 0.12,
    "Engineering": 0.08,
    "Computer Science": 0.06,
    "Sciences": 0.24,
    "Business": 0.2,
    "Health": 0.15,
    "Social Sciences": 0.08,
    "Education": 0.07
}

class Student(BaseModel):
    id: UUID = Field(default_factory=uuid4)
    race: Race
    major: Major
    ability_to_pay: int = Field(default_factory=generate_ability_to_pay)
    college_ranking: List[UUID]
    
    def __hash__(self) -> int:
        return hash(self.id)
    
    def __eq__(self, other) -> bool:
        if isinstance(other, Student):
            return self.id == other.id
        return NotImplemented
    
def create_students(num_students: int, colleges: List[College]) -> List[Student]:
    rand_races = random.choices(
        population=list[Race](APPLICANT_RACE_DISTRIBUTION.keys()), 
        weights=list[float](APPLICANT_RACE_DISTRIBUTION.values()),
        k=num_students
    )
    rand_majors = random.choices(
        population=list[Major](APPLICANT_MAJOR_DISTRIBUTION.keys()),
        weights=list[float](APPLICANT_MAJOR_DISTRIBUTION.values()),
        k=num_students
    )
    
    students = []
    
    for i in range(0, num_students):
        preferences = colleges.copy()
        
        random.shuffle(preferences)
        
        students.append(Student(
            race=rand_races[i],
            major=rand_majors[i],
            college_ranking=[c.id for c in preferences]
        ))
    
    return students
    
def setup(num_colleges, num_students):
    colleges = [College(usnw_ranking=i) for i in range(1, num_colleges+1)]
    students = create_students(num_students=num_students, colleges=colleges)
    
    s = students.copy()
    
    for c in colleges:
        random.shuffle(s)
        c.student_ranking = [student.id for student in s]
    
    return colleges, students
    
    

    