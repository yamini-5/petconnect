"""
Care planner and post-adoption wellbeing monitoring routes.

  GET  /api/care/options                     check-in form options
  GET  /api/care/plan/<animal_id>?budget=    personalised care plan
  GET  /api/care/my-pets                     adopter: adopted pets + monitoring summary
  POST /api/care/checkins/<request_id>       adopter: submit a wellbeing check-in
  GET  /api/care/checkins/<request_id>       adopter/centre/admin: check-in history
  GET  /api/care/center/monitoring           centre: all adopted pets + alerts
"""
from datetime import datetime

from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity, get_jwt
from sqlalchemy.orm import sessionmaker

from config.py_db import engine
from backend.models.sql_models import (Adopter, AdoptionCenter, AdoptionRequest, AdoptionStatusEnum,
                                       PostAdoptionTracking, HealthStatusEnum)
from backend.services.care_planner import generate_care_plan, BUDGET_FACTOR
from backend.services import wellbeing as wb
from database.mongodb.models.animal import Animal
from database.mongodb.models.wellbeing import WellbeingCheckin
from ml_model.scripts.recommender import build_adopter_data, species_emoji

Session = sessionmaker(bind=engine)
care_bp = Blueprint('care', __name__, url_prefix='/api/care')

ADOPTED_STATES = (AdoptionStatusEnum.approved, AdoptionStatusEnum.completed)


def _role():
    return get_jwt().get('role')


def _user_id():
    try:
        return int(get_jwt_identity())
    except (TypeError, ValueError):
        return None


def _animal(animal_id):
    try:
        return Animal.objects(id=animal_id).first()
    except Exception:
        return None


def _checkins(request_id):
    return list(WellbeingCheckin.objects(request_id=request_id).order_by('checkin_date'))


def _pet_card(session, req, animal, center_name=None, adopter_name=None):
    checkins = _checkins(req.request_id)
    return {
        'request_id': req.request_id,
        'status': req.status.value,
        'approval_date': req.approval_date.isoformat() if req.approval_date else None,
        'animal_id': req.animal_mongo_id,
        'animal_name': animal.name if animal else 'Unknown',
        'species': animal.species if animal else None,
        'breed': animal.breed if animal else None,
        'emoji': species_emoji(animal.species if animal else None),
        'center_name': center_name,
        'adopter_name': adopter_name,
        'monitoring': wb.summarise(checkins, req.approval_date),
    }


@care_bp.route('/options', methods=['GET'])
def care_options():
    return jsonify(wb.options()), 200


@care_bp.route('/plan/<animal_id>', methods=['GET'])
@jwt_required()
def care_plan(animal_id):
    animal = _animal(animal_id)
    if not animal:
        return jsonify(error='Animal not found'), 404
    budget = (request.args.get('budget') or 'standard').lower()
    if budget not in BUDGET_FACTOR:
        return jsonify(error=f'budget must be one of {list(BUDGET_FACTOR)}'), 400

    adopter_data = {}
    session = Session()
    try:
        if _role() == 'adopter':
            adopter = session.query(Adopter).filter(Adopter.user_id == _user_id()).first()
            if adopter:
                adopter_data = build_adopter_data(adopter)
        elif _role() == 'center':
            # A centre previewing a plan for an adopted pet uses that adopter's profile
            req = session.query(AdoptionRequest).filter(
                AdoptionRequest.animal_mongo_id == animal_id,
                AdoptionRequest.status.in_(ADOPTED_STATES)).first()
            if req:
                adopter = session.query(Adopter).filter(Adopter.adopter_id == req.adopter_id).first()
                if adopter:
                    adopter_data = build_adopter_data(adopter)
        return jsonify(plan=generate_care_plan(animal, adopter_data, budget)), 200
    except Exception as e:
        return jsonify(error=str(e)), 500
    finally:
        session.close()


@care_bp.route('/my-pets', methods=['GET'])
@jwt_required()
def my_pets():
    if _role() != 'adopter':
        return jsonify(error='Forbidden'), 403
    session = Session()
    try:
        adopter = session.query(Adopter).filter(Adopter.user_id == _user_id()).first()
        if not adopter:
            return jsonify(error='Adopter profile not found'), 404
        reqs = session.query(AdoptionRequest).filter(
            AdoptionRequest.adopter_id == adopter.adopter_id,
            AdoptionRequest.status.in_(ADOPTED_STATES)).all()
        centers = {c.center_id: c.center_name for c in session.query(AdoptionCenter).all()}
        pets = [_pet_card(session, r, _animal(r.animal_mongo_id), centers.get(r.center_id)) for r in reqs]
        return jsonify(total=len(pets), pets=pets), 200
    except Exception as e:
        return jsonify(error=str(e)), 500
    finally:
        session.close()


def _int_rating(data, key, required=True):
    v = data.get(key)
    if v in (None, ''):
        if required:
            raise ValueError(f'{key} is required (1-5)')
        return None
    v = int(v)
    if not 1 <= v <= 5:
        raise ValueError(f'{key} must be between 1 and 5')
    return v


@care_bp.route('/checkins/<int:request_id>', methods=['POST'])
@jwt_required()
def submit_checkin(request_id):
    if _role() != 'adopter':
        return jsonify(error='Only the adopter can submit check-ins'), 403
    data = request.json or {}
    session = Session()
    try:
        adopter = session.query(Adopter).filter(Adopter.user_id == _user_id()).first()
        req = session.query(AdoptionRequest).filter(AdoptionRequest.request_id == request_id).first()
        if not req or not adopter or req.adopter_id != adopter.adopter_id:
            return jsonify(error='Adoption not found'), 404
        if req.status not in ADOPTED_STATES:
            return jsonify(error='Check-ins start once the adoption is approved'), 400

        try:
            clean = {k: _int_rating(data, k) for k in wb.RATING_WEIGHTS}
            happiness = _int_rating(data, 'adopter_happiness', required=False)
            weight = float(data['weight_kg']) if data.get('weight_kg') not in (None, '') else None
            if weight is not None and weight <= 0:
                raise ValueError('weight_kg must be positive')
        except (ValueError, TypeError) as e:
            return jsonify(error=str(e)), 400
        clean['behaviour_flags'] = [f for f in data.get('behaviour_flags') or [] if f in wb.BEHAVIOUR_FLAGS]
        clean['health_issues'] = [h for h in data.get('health_issues') or [] if h in wb.HEALTH_ISSUES]
        clean['weight_kg'] = weight

        history = _checkins(request_id)
        previous = history[-1] if history else None
        baseline = history[0] if history else None
        now = datetime.utcnow()
        if previous and (now - previous.checkin_date).total_seconds() < 24 * 3600:
            return jsonify(error='You already submitted a check-in in the last 24 hours'), 429

        score = wb.compute_score(clean)
        alerts = wb.detect_changes(clean, score, previous, baseline)
        checkin = WellbeingCheckin(
            request_id=request_id, animal_id=req.animal_mongo_id, adopter_id=adopter.adopter_id,
            center_id=req.center_id, checkin_date=now,
            day_number=(now - req.approval_date).days if req.approval_date else None,
            adopter_happiness=happiness, vet_visit=bool(data.get('vet_visit')),
            notes=(data.get('notes') or '').strip()[:2000],
            wellbeing_score=score, status=wb.status_for(score), alerts=alerts, **clean)
        checkin.save()

        # Mirror into the existing post_adoption_tracking table so the old feedback views keep working
        first = session.query(PostAdoptionTracking).filter(PostAdoptionTracking.request_id == request_id).count() == 0
        session.add(PostAdoptionTracking(
            request_id=request_id, followup_date=now.date(),
            notes=f"[Wellbeing check-in: {score:.0f}/100, {wb.status_for(score)}] {checkin.notes or ''}".strip(),
            health_status=HealthStatusEnum.good if score >= 70 else (HealthStatusEnum.average if score >= 45 else HealthStatusEnum.poor),
            happiness_rating=happiness if first else None))
        session.commit()

        history.append(checkin)
        return jsonify(message='Check-in saved', checkin=checkin.to_dict(),
                       monitoring=wb.summarise(history, req.approval_date)), 201
    except Exception as e:
        session.rollback()
        return jsonify(error=str(e)), 500
    finally:
        session.close()


@care_bp.route('/checkins/<int:request_id>', methods=['GET'])
@jwt_required()
def checkin_history(request_id):
    session = Session()
    try:
        req = session.query(AdoptionRequest).filter(AdoptionRequest.request_id == request_id).first()
        if not req:
            return jsonify(error='Adoption not found'), 404
        role, uid = _role(), _user_id()
        if role == 'adopter':
            adopter = session.query(Adopter).filter(Adopter.user_id == uid).first()
            if not adopter or adopter.adopter_id != req.adopter_id:
                return jsonify(error='Forbidden'), 403
        elif role == 'center':
            center = session.query(AdoptionCenter).filter(AdoptionCenter.user_id == uid).first()
            if not center or center.center_id != req.center_id:
                return jsonify(error='Forbidden'), 403
        elif role != 'admin':
            return jsonify(error='Forbidden'), 403

        checkins = _checkins(request_id)
        animal = _animal(req.animal_mongo_id)
        return jsonify(
            request_id=request_id,
            animal_name=animal.name if animal else 'Unknown',
            emoji=species_emoji(animal.species if animal else None),
            approval_date=req.approval_date.isoformat() if req.approval_date else None,
            checkins=[c.to_dict() for c in checkins],
            monitoring=wb.summarise(checkins, req.approval_date),
            labels={**{k: v[0] for k, v in wb.BEHAVIOUR_FLAGS.items()}, **{k: v[0] for k, v in wb.HEALTH_ISSUES.items()}},
        ), 200
    except Exception as e:
        return jsonify(error=str(e)), 500
    finally:
        session.close()


@care_bp.route('/center/monitoring', methods=['GET'])
@jwt_required()
def center_monitoring():
    if _role() != 'center':
        return jsonify(error='Forbidden'), 403
    session = Session()
    try:
        center = session.query(AdoptionCenter).filter(AdoptionCenter.user_id == _user_id()).first()
        if not center:
            return jsonify(error='Center not found'), 404
        reqs = session.query(AdoptionRequest).filter(
            AdoptionRequest.center_id == center.center_id,
            AdoptionRequest.status.in_(ADOPTED_STATES)).all()
        adopters = {a.adopter_id: a.full_name for a in session.query(Adopter).filter(
            Adopter.adopter_id.in_([r.adopter_id for r in reqs] or [-1])).all()}
        pets = [_pet_card(session, r, _animal(r.animal_mongo_id), center.center_name, adopters.get(r.adopter_id))
                for r in reqs]
        # Most urgent first: alerts, then declining, then overdue
        def urgency(p):
            m = p['monitoring']
            return (-len(m['latest_alerts']), m['trend'] != 'declining', -m['schedule']['overdue_count'])
        pets.sort(key=urgency)
        summary = {
            'adopted_pets': len(pets),
            'with_alerts': sum(1 for p in pets if p['monitoring']['latest_alerts']),
            'declining': sum(1 for p in pets if p['monitoring']['trend'] == 'declining'),
            'overdue_checkins': sum(p['monitoring']['schedule']['overdue_count'] for p in pets),
        }
        return jsonify(summary=summary, pets=pets), 200
    except Exception as e:
        return jsonify(error=str(e)), 500
    finally:
        session.close()
