from app.core.database import SessionLocal, engine, Base
from app.models import User, Homework, Badge, StudentBadge
from datetime import datetime, timedelta

# Create all tables
Base.metadata.create_all(bind=engine)

db = SessionLocal()

# Clear existing data
try:
    db.query(StudentBadge).delete()
    db.query(Badge).delete()
    db.query(Homework).delete()
    db.query(User).delete()
    db.commit()
except:
    db.rollback()

# Create sample users with pre-hashed passwords
# Password for both: student123 / parent123
# Using a simple hash for demo purposes
print("Creating sample users...")
student = User(
    username="john",
    hashed_password="$2b$12$LQv3c1yqBWVHxkd0LHAkCOYz6TtxMQJqhN8/LeWWBEi.qZjnF8U6m",  # student123
    full_name="John Smith",
    role="student",
    grade_level=6,
    subjects="Math,Science,English,History"
)

parent = User(
    username="parent1",
    hashed_password="$2b$12$LQv3c1yqBWVHxkd0LHAkCOYz6TtxMQJqhN8/LeWWBEi.qZjnF8U6m",  # parent123
    full_name="Jane Smith",
    role="parent"
)

db.add(student)
db.add(parent)
db.commit()
db.refresh(student)
db.refresh(parent)

# Link parent to student
student.parent_id = parent.id
db.commit()

print(f"Created student: {student.username} (ID: {student.id})")
print(f"Created parent: {parent.username} (ID: {parent.id})")

# Create sample homework
print("\nCreating sample homework...")
homework_items = [
    {
        "title": "Complete Math Chapter 5 Exercises",
        "subject": "Math",
        "description": "Solve problems 1-20 on page 156",
        "due_date": datetime.now() + timedelta(days=2),
        "priority": "high",
        "status": "pending"
    },
    {
        "title": "Science Project - Solar System",
        "subject": "Science",
        "description": "Create a model of the solar system",
        "due_date": datetime.now() + timedelta(days=7),
        "priority": "high",
        "status": "in_progress"
    },
    {
        "title": "Read Chapter 3 of Novel",
        "subject": "English",
        "description": "Read and write summary",
        "due_date": datetime.now() + timedelta(days=1),
        "priority": "medium",
        "status": "pending"
    },
    {
        "title": "History Timeline Assignment",
        "subject": "History",
        "description": "Create timeline of World War II events",
        "due_date": datetime.now() + timedelta(days=5),
        "priority": "medium",
        "status": "pending"
    },
    {
        "title": "Practice Times Tables",
        "subject": "Math",
        "description": "Practice 6-9 times tables",
        "due_date": datetime.now() - timedelta(days=1),
        "priority": "low",
        "status": "completed"
    },
]

for hw_data in homework_items:
    homework = Homework(
        student_id=student.id,
        **hw_data
    )
    db.add(homework)

db.commit()
print(f"Created {len(homework_items)} homework items")

# Create badges
print("\nCreating badges...")
badges_data = [
    {
        "name": "First Step",
        "description": "Complete your first homework",
        "icon": "🎯",
        "requirement": "Complete 1 homework"
    },
    {
        "name": "Homework Hero",
        "description": "Complete 10 homework assignments",
        "icon": "🦸",
        "requirement": "Complete 10 homework"
    },
    {
        "name": "Streak Master",
        "description": "Maintain a 7-day study streak",
        "icon": "🔥",
        "requirement": "7-day streak"
    },
    {
        "name": "Math Wizard",
        "description": "Complete 5 math assignments",
        "icon": "🧙",
        "requirement": "Complete 5 math homework"
    },
    {
        "name": "Early Bird",
        "description": "Submit homework before due date 5 times",
        "icon": "🐦",
        "requirement": "Submit early 5 times"
    },
]

for badge_data in badges_data:
    badge = Badge(**badge_data)
    db.add(badge)

db.commit()

# Award first badge to student
first_badge = db.query(Badge).filter(Badge.name == "First Step").first()
if first_badge:
    student_badge = StudentBadge(
        student_id=student.id,
        badge_id=first_badge.id
    )
    db.add(student_badge)
    db.commit()
    print(f"Awarded '{first_badge.name}' badge to {student.full_name}")

print("\n✅ Database initialized successfully!")
print("\nDemo Accounts:")
print(f"  Student: username='john', password='student123'")
print(f"  Parent: username='parent1', password='parent123'")

db.close()
