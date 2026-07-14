"""Run `python seed.py` once after starting the server to add a few demo HCPs."""
from database import SessionLocal, Base, engine
import models

Base.metadata.create_all(bind=engine)

demo_hcps = [
    {"name": "Dr. Anjali Rao", "specialty": "Cardiology", "hospital": "Ruby Hall Clinic",
     "email": "anjali.rao@example.com", "phone": "9876500001", "tier": "A"},
    {"name": "Dr. Vikram Shah", "specialty": "Endocrinology", "hospital": "Sahyadri Hospital",
     "email": "vikram.shah@example.com", "phone": "9876500002", "tier": "B"},
    {"name": "Dr. Neha Kulkarni", "specialty": "Oncology", "hospital": "Jehangir Hospital",
     "email": "neha.kulkarni@example.com", "phone": "9876500003", "tier": "A"},
]

db = SessionLocal()
try:
    for h in demo_hcps:
        exists = db.query(models.HCP).filter(models.HCP.name == h["name"]).first()
        if not exists:
            db.add(models.HCP(**h))
    db.commit()
    print("Seeded demo HCPs.")
finally:
    db.close()
