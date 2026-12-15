"""
MongoDB model for post-adoption wellbeing check-ins.
One document per check-in submitted by the adopter.
"""
from datetime import datetime
from mongoengine import (Document, IntField, StringField, FloatField, ListField,
                         BooleanField, DateTimeField)


class WellbeingCheckin(Document):
    meta = {
        'collection': 'wellbeing_checkins',
        'indexes': ['request_id', 'center_id', 'animal_id'],
        'ordering': ['checkin_date'],
    }

    request_id = IntField(required=True)       # MySQL adoption_requests.request_id
    animal_id = StringField(required=True)     # MongoDB Animal id
    adopter_id = IntField(required=True)
    center_id = IntField(required=True)

    checkin_date = DateTimeField(default=datetime.utcnow)
    day_number = IntField()                    # days since adoption approval

    # Ratings 1 (very poor) - 5 (excellent)
    appetite = IntField(min_value=1, max_value=5, required=True)
    energy = IntField(min_value=1, max_value=5, required=True)
    mood = IntField(min_value=1, max_value=5, required=True)
    sleep = IntField(min_value=1, max_value=5, required=True)
    social = IntField(min_value=1, max_value=5, required=True)
    adopter_happiness = IntField(min_value=1, max_value=5)

    weight_kg = FloatField()
    behaviour_flags = ListField(StringField())
    health_issues = ListField(StringField())
    vet_visit = BooleanField(default=False)
    notes = StringField()

    wellbeing_score = FloatField()
    status = StringField()                     # thriving / good / needs attention / at risk
    alerts = ListField(StringField())
    created_at = DateTimeField(default=datetime.utcnow)

    def to_dict(self):
        return {
            'id': str(self.id),
            'request_id': self.request_id,
            'animal_id': self.animal_id,
            'checkin_date': self.checkin_date.isoformat() if self.checkin_date else None,
            'day_number': self.day_number,
            'appetite': self.appetite, 'energy': self.energy, 'mood': self.mood,
            'sleep': self.sleep, 'social': self.social,
            'adopter_happiness': self.adopter_happiness,
            'weight_kg': self.weight_kg,
            'behaviour_flags': list(self.behaviour_flags or []),
            'health_issues': list(self.health_issues or []),
            'vet_visit': self.vet_visit,
            'notes': self.notes,
            'wellbeing_score': self.wellbeing_score,
            'status': self.status,
            'alerts': list(self.alerts or []),
        }
