from pydantic import BaseModel, Field
from uuid import UUID, uuid4
from typing import Literal, List
import random

# ability to pay, in range of 0 to $100k
def generate_ability_to_pay():
    return random.randint(0, 100)

def generate_tuition():
    return random.randint(15, 90)

class CollegeRequirements(BaseModel):
    finaid_dollars: int
    

class College(BaseModel):
    id: UUID = Field(default_factory=uuid4)
    name: str
    usnw_ranking: int
    tuition: int = Field(default_factory=generate_tuition)
    student_ranking: List[UUID] # how they rank the students
    slots: List[UUID] # List of students, by UUID

Race = Literal["Black", "White", "Asian", "Pacific Islander", "Hispanic", "American Indian"]

Major = Literal["Humanities", "Engineering", "Computer Science", "Theater", "Sciences"]

class Student(BaseModel):
    id: UUID = Field(default_factory=uuid4)
    name: str
    race: Race
    ability_to_pay: int = Field(default_factory=generate_ability_to_pay)
    major: Major
    college_ranking: List[UUID]
    
    