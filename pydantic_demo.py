from pydantic_demo import BaseModel

class Employee(BaseModel):
    name: str
    age: int

employee = Employee(name="Arun", age=25)

print(employee.name)
print(employee.age)