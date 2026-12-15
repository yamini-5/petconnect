"""
Seed demo data for presentations.

Creates (only if missing - safe to run more than once):
  * 1 admin
  * 4 approved adoption centres
  * ~25 pets of 9 species, each with a vet record (activity + temperament)
  * 3 demo adopters with very different lifestyles

Run from the project root (with the venv active and MySQL + MongoDB running):
    python backend\\seed_demo_data.py

To remove the demo pets again:
    python backend\\seed_demo_data.py --reset-pets
"""
import os
import sys
from datetime import datetime, timedelta
from pathlib import Path

project_root = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(project_root))
os.chdir(project_root)

from mongoengine import connect
from sqlalchemy.orm import sessionmaker

from config.py_db import engine
from backend.models.sql_models import User, AdoptionCenter, CenterStatusEnum
from backend.controllers.auth_controller import register_user
from database.mongodb.models.animal import Animal, VetRecord

if engine is None:
    sys.exit("MySQL is not connected - check config/.env and that the MySQL service is running.")

connect(db=os.getenv('MONGO_DB') or 'pet_adoption',
        host=os.getenv('MONGO_URI') or 'mongodb://localhost:27017',
        uuidRepresentation='standard')
Session = sessionmaker(bind=engine)

DEMO_TAG = '[demo]'   # stored in vet summary so demo pets can be removed later

ADMIN = dict(username='demo_admin', email='admin@petconnect.demo', password='Admin@123')

CENTRES = [
    dict(username='happy_paws', email='happypaws@petconnect.demo', password='Center@123',
         center_name='Happy Paws Shelter', location='Indiranagar, Bengaluru', contact_number='9845000001'),
    dict(username='whiskers_home', email='whiskers@petconnect.demo', password='Center@123',
         center_name='Whiskers & Wings Rescue', location='Koramangala, Bengaluru', contact_number='9845000002'),
    dict(username='green_meadows', email='greenmeadows@petconnect.demo', password='Center@123',
         center_name='Green Meadows Farm Sanctuary', location='Devanahalli, Bengaluru Rural', contact_number='9845000003'),
    dict(username='stable_hearts', email='stablehearts@petconnect.demo', password='Center@123',
         center_name='Stable Hearts Equine Rescue', location='Mysuru Road, Bengaluru', contact_number='9845000004'),
]

ADOPTERS = [
    dict(username='demo_quiet', email='quiet@petconnect.demo', password='Adopter@123',
         full_name='Priya (quiet apartment)', address='HSR Layout, Bengaluru', phone_number='9900000001',
         lifestyle='quiet', home_environment='apartment', family_composition='alone',
         pet_experience='beginner', preferred_pet_age_min=6, preferred_pet_age_max=72),
    dict(username='demo_family', email='family@petconnect.demo', password='Adopter@123',
         full_name='Rahul (family house)', address='Whitefield, Bengaluru', phone_number='9900000002',
         lifestyle='moderate', home_environment='house', family_composition='with children',
         pet_experience='intermediate', preferred_pet_age_min=3, preferred_pet_age_max=60),
    dict(username='demo_farm', email='farm@petconnect.demo', password='Adopter@123',
         full_name='Anil (active farm owner)', address='Doddaballapur, Bengaluru Rural', phone_number='9900000003',
         lifestyle='active', home_environment='farm', family_composition='with other pets',
         pet_experience='expert', preferred_pet_age_min=12, preferred_pet_age_max=120),
]

# (centre index, name, species, breed, age_months, gender, description, activity %, temperament 0-1, weight kg, heart rate)
PETS = [
    (0, 'Bruno',   'dog', 'Labrador Retriever', 24, 'male',   'Playful, loves fetch and long walks. Great with kids.', 85, 0.88, 30, 90),
    (0, 'Daisy',   'dog', 'Indie (Indian Pariah)', 36, 'female', 'Calm, loyal and house-trained. Happy in smaller homes.', 50, 0.85, 18, 85),
    (0, 'Rocky',   'dog', 'German Shepherd', 48, 'male',  'Very energetic and protective; needs an experienced, active owner.', 92, 0.62, 34, 95),
    (0, 'Coco',    'dog', 'Shih Tzu', 60, 'female', 'Gentle lap dog, low exercise needs, loves cuddles.', 30, 0.90, 6, 100),
    (0, 'Max',     'dog', 'Beagle', 18, 'male',   'Curious and friendly, good with other dogs.', 75, 0.80, 12, 92),
    (1, 'Luna',    'cat', 'Persian', 30, 'female', 'Quiet, independent and fine alone during the day.', 25, 0.86, 4, 150),
    (1, 'Simba',   'cat', 'Indian Domestic Shorthair', 12, 'male', 'Playful kitten, gets on with other cats.', 60, 0.82, 3, 160),
    (1, 'Misty',   'cat', 'Siamese', 48, 'female', 'Talkative and affectionate, prefers a calm home.', 40, 0.78, 4, 155),
    (1, 'Oreo',    'rabbit', 'Holland Lop', 10, 'male', 'Litter-trained bunny, gentle with children.', 35, 0.84, 2, 180),
    (1, 'Snowball','rabbit', 'New Zealand White', 20, 'female', 'Calm rabbit, enjoys a quiet corner and greens.', 30, 0.80, 3, 170),
    (1, 'Kiwi',    'bird', 'Budgerigar (pair)', 14, 'unknown', 'Cheerful pair of budgies, easy first birds.', 45, 0.80, 0.04, 250),
    (1, 'Mango',   'bird', 'Indian Ringneck Parrot', 36, 'male', 'Can say a few words; needs daily interaction.', 55, 0.70, 0.12, 260),
    (1, 'Peanut',  'guinea pig', 'American', 8, 'female', 'Friendly and vocal; ideal for families with children.', 30, 0.90, 1, 230),
    (2, 'Billy',   'goat', 'Beetal', 24, 'male',   'Friendly goat used to children visiting the farm.', 65, 0.80, 45, 80),
    (2, 'Nanny',   'goat', 'Sirohi', 36, 'female', 'Gentle milking goat, calm around other animals.', 55, 0.86, 40, 75),
    (2, 'Dolly',   'sheep', 'Deccani', 30, 'female', 'Docile and easy to handle; lives happily in a flock.', 40, 0.88, 35, 75),
    (2, 'Woolly',  'sheep', 'Nellore', 18, 'male', 'Young and curious, needs grazing space.', 50, 0.80, 30, 80),
    (2, 'Gauri',   'cow', 'Gir', 60, 'female', 'Rescued Gir cow, very gentle; needs a farm and daily care.', 35, 0.90, 380, 65),
    (2, 'Quackers','duck', 'Pekin Duck (pair)', 12, 'unknown', 'Friendly ducks that need a pond or yard.', 50, 0.82, 3, 200),
    (3, 'Thunder', 'horse', 'Marwari', 72, 'male', 'Spirited Marwari; for an experienced rider with land.', 90, 0.65, 420, 40),
    (3, 'Bella',   'horse', 'Kathiawari', 96, 'female', 'Retired riding mare, calm and good with beginners on a farm.', 55, 0.88, 380, 38),
    (3, 'Spirit',  'horse', 'Thoroughbred', 60, 'male', 'Ex-racehorse, high energy, needs daily exercise.', 95, 0.60, 480, 42),
    (3, 'Pebbles', 'horse', 'Miniature Pony', 84, 'female', 'Small, gentle pony loved by children; needs a paddock.', 45, 0.92, 120, 45),
    (0, 'Tiger',   'cat', 'Bengal', 20, 'male', 'Very active cat, needs play and climbing space.', 80, 0.70, 5, 165),
    (0, 'Shadow',  'dog', 'Golden Retriever', 84, 'male', 'Senior, mellow and gentle - perfect for a quiet home.', 25, 0.93, 32, 80),
]


def get_or_create_user(session, data, role):
    user = session.query(User).filter(User.email == data['email']).first()
    if user:
        print(f"  exists : {role:8} {data['email']}")
        return user
    extra = {k: v for k, v in data.items() if k not in ('username', 'email', 'password')}
    result, status = register_user(data['username'], data['email'], data['password'], role, **extra)
    if status != 201:
        raise RuntimeError(f"Could not create {role} {data['email']}: {result}")
    print(f"  created: {role:8} {data['email']}  (password: {data['password']})")
    session.commit()  # end the current transaction so the new row is visible
    return session.query(User).filter(User.email == data['email']).first()


def main():
    if '--reset-pets' in sys.argv:
        removed = Animal.objects(vet_records__summary__contains=DEMO_TAG).delete()
        print(f"Removed {removed} demo pets.")
        return

    session = Session()
    try:
        print("Users:")
        admin = get_or_create_user(session, ADMIN, 'admin')

        centre_ids = []
        for c in CENTRES:
            user = get_or_create_user(session, c, 'center')
            centre = session.query(AdoptionCenter).filter(AdoptionCenter.user_id == user.user_id).first()
            if centre.status != CenterStatusEnum.approved:
                centre.status = CenterStatusEnum.approved
                centre.reviewed_by = admin.user_id
                centre.reviewed_at = datetime.utcnow()
                session.commit()
            centre_ids.append(centre.center_id)

        for a in ADOPTERS:
            get_or_create_user(session, a, 'adopter')

        print("\nPets:")
        created = 0
        for i, (ci, name, species, breed, age, gender, desc, activity, temperament, weight, hr) in enumerate(PETS):
            centre_id = centre_ids[ci]
            if Animal.objects(name=name, center_id=centre_id).first():
                continue
            animal = Animal(
                name=name, species=species, breed=breed, age=age, gender=gender,
                description=desc, center_id=centre_id, is_adopted=False,
                vet_records=[VetRecord(
                    summary=f"Health check - healthy and vaccinated. {DEMO_TAG}",
                    stats={'weight': weight, 'heart_rate': hr, 'activity_level': activity},
                    temperament_score=temperament,
                    last_updated=datetime.utcnow() - timedelta(days=i),
                )],
            )
            animal.save()
            created += 1
            print(f"  added  : {species:10} {name:9} -> {CENTRES[ci]['center_name']}")
        print(f"  {created} new pets added ({len(PETS) - created} already existed).")

        print("\nDone. Demo logins:")
        print(f"  Admin    : {ADMIN['email']} / {ADMIN['password']}")
        print(f"  Centres  : {CENTRES[0]['email']} (and 3 more) / Center@123")
        for a in ADOPTERS:
            print(f"  Adopter  : {a['email']} / {a['password']}  -> {a['full_name']}")
    finally:
        session.close()


if __name__ == '__main__':
    main()
