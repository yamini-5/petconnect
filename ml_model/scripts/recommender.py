"""
Lifestyle-based pet recommender (all species).

The pre-trained compatibility model (compatibility_model.pkl) does not use the
pet's species at all, so on its own it cannot tell that a horse needs a farm or
that a cat suits a quiet apartment. This module combines:

  * a transparent rule score (species needs vs adopter lifestyle)   -> 75%
  * the existing ML compatibility score                              -> 25%

and returns a 0-100 match score, a label and short human-readable reasons.
"""

# ---------------------------------------------------------------------------
# Species profiles
#   home:        fit (0-1) for each home_environment
#   activity:    default energy level (0-1) when no vet record exists
#   experience:  0 = beginner OK, 1 = intermediate, 2 = expert
#   kids:        how well the species usually suits homes with children (0-1)
#   other_pets:  how well it usually gets on with other animals (0-1)
#   alone_ok:    how well it copes with an owner living alone / out a lot (0-1)
# ---------------------------------------------------------------------------
SPECIES_PROFILES = {
    'dog':        {'emoji': '🐶', 'home': {'apartment': 0.6, 'house': 1.0, 'farm': 1.0}, 'activity': 0.7, 'experience': 0, 'kids': 0.9, 'other_pets': 0.8, 'alone_ok': 0.5},
    'cat':        {'emoji': '🐱', 'home': {'apartment': 1.0, 'house': 1.0, 'farm': 0.8}, 'activity': 0.4, 'experience': 0, 'kids': 0.7, 'other_pets': 0.6, 'alone_ok': 0.9},
    'rabbit':     {'emoji': '🐰', 'home': {'apartment': 0.9, 'house': 1.0, 'farm': 0.8}, 'activity': 0.35, 'experience': 0, 'kids': 0.7, 'other_pets': 0.5, 'alone_ok': 0.7},
    'guinea pig': {'emoji': '🐹', 'home': {'apartment': 1.0, 'house': 1.0, 'farm': 0.7}, 'activity': 0.3, 'experience': 0, 'kids': 0.9, 'other_pets': 0.5, 'alone_ok': 0.8},
    'bird':       {'emoji': '🦜', 'home': {'apartment': 0.9, 'house': 1.0, 'farm': 0.8}, 'activity': 0.4, 'experience': 1, 'kids': 0.6, 'other_pets': 0.4, 'alone_ok': 0.6},
    'horse':      {'emoji': '🐴', 'home': {'apartment': 0.0, 'house': 0.15, 'farm': 1.0}, 'activity': 0.85, 'experience': 2, 'kids': 0.6, 'other_pets': 0.8, 'alone_ok': 0.3},
    'goat':       {'emoji': '🐐', 'home': {'apartment': 0.0, 'house': 0.35, 'farm': 1.0}, 'activity': 0.65, 'experience': 1, 'kids': 0.8, 'other_pets': 0.9, 'alone_ok': 0.5},
    'sheep':      {'emoji': '🐑', 'home': {'apartment': 0.0, 'house': 0.2, 'farm': 1.0}, 'activity': 0.4, 'experience': 1, 'kids': 0.8, 'other_pets': 0.9, 'alone_ok': 0.6},
    'duck':       {'emoji': '🦆', 'home': {'apartment': 0.1, 'house': 0.6, 'farm': 1.0}, 'activity': 0.5, 'experience': 0, 'kids': 0.8, 'other_pets': 0.8, 'alone_ok': 0.7},
    'cow':        {'emoji': '🐄', 'home': {'apartment': 0.0, 'house': 0.0, 'farm': 1.0}, 'activity': 0.35, 'experience': 2, 'kids': 0.6, 'other_pets': 0.8, 'alone_ok': 0.5},
}
DEFAULT_PROFILE = {'emoji': '🐾', 'home': {'apartment': 0.6, 'house': 0.9, 'farm': 0.9}, 'activity': 0.5, 'experience': 1, 'kids': 0.6, 'other_pets': 0.6, 'alone_ok': 0.6}

SPECIES_LIST = list(SPECIES_PROFILES.keys())

LIFESTYLE_TARGET = {'active': 0.8, 'moderate': 0.5, 'quiet': 0.25}
EXPERIENCE_LEVEL = {'beginner': 0, 'intermediate': 1, 'expert': 2}

WEIGHTS = {'home': 0.35, 'lifestyle': 0.25, 'experience': 0.15, 'family': 0.15, 'age': 0.10}
RULE_SHARE = 0.75
ML_SHARE = 0.25


def get_profile(species):
    return SPECIES_PROFILES.get((species or '').strip().lower(), DEFAULT_PROFILE)


def species_emoji(species):
    return get_profile(species)['emoji']


def _clip(x, lo=0.0, hi=1.0):
    return max(lo, min(hi, x))


def _normalise_activity(value, default):
    """Vet records store activity as 0-100 (%), older ones as 0-10 or 0-1."""
    if value is None:
        return default
    try:
        v = float(value)
    except (TypeError, ValueError):
        return default
    if v <= 0:
        return default
    if v > 10:
        return _clip(v / 100.0)
    if v > 1:
        return _clip(v / 10.0)
    return _clip(v)


def _normalise_temperament(value):
    if value is None:
        return 0.6
    v = float(value)
    return _clip(v / 10.0 if v > 1 else v)


def _latest_vet(animal):
    records = getattr(animal, 'vet_records', None) or []
    return max(records, key=lambda v: v.last_updated) if records else None


def build_adopter_data(adopter):
    """Extract the adopter fields from the SQLAlchemy Adopter object."""
    def val(e):
        return e.value if e is not None else None
    return {
        'lifestyle': val(adopter.lifestyle),
        'home_environment': val(adopter.home_environment),
        'family_composition': val(adopter.family_composition),
        'pet_experience': val(adopter.pet_experience),
        'preferred_pet_age_min': adopter.preferred_pet_age_min,
        'preferred_pet_age_max': adopter.preferred_pet_age_max,
    }


def _rule_score(adopter_data, animal, profile, activity, temperament):
    lifestyle = adopter_data.get('lifestyle') or 'moderate'
    home = adopter_data.get('home_environment') or 'house'
    family = adopter_data.get('family_composition') or 'with family'
    exp = EXPERIENCE_LEVEL.get(adopter_data.get('pet_experience') or 'beginner', 0)
    age_min = adopter_data.get('preferred_pet_age_min')
    age_max = adopter_data.get('preferred_pet_age_max')
    age = getattr(animal, 'age', None)

    reasons, warnings = [], []

    # 1. Home / space
    home_fit = profile['home'].get(home, 0.6)
    a_home = ('an ' if home[0] in 'aeiou' else 'a ') + home
    if home_fit >= 0.9:
        reasons.append(f"Suits {a_home}")
    elif home_fit <= 0.2:
        warnings.append("Needs a farm or large outdoor space")
    elif home_fit < 0.7:
        warnings.append(f"Not ideal for {a_home}")

    # 2. Lifestyle vs energy level
    target = LIFESTYLE_TARGET.get(lifestyle, 0.5)
    lifestyle_fit = _clip(1 - abs(activity - target) * 1.6)
    if lifestyle_fit >= 0.75:
        reasons.append(f"Energy level fits your {lifestyle} lifestyle")
    elif lifestyle_fit < 0.4:
        warnings.append("More energetic than your lifestyle" if activity > target else "Calmer than your lifestyle")

    # 3. Experience
    gap = profile['experience'] - exp
    experience_fit = 1.0 if gap <= 0 else (0.5 if gap == 1 else 0.1)
    if gap > 0:
        warnings.append("Needs a more experienced owner")
    elif profile['experience'] == 0 and exp == 0:
        reasons.append("Good for first-time owners")

    # 4. Family / household
    if family == 'with children':
        family_fit = 0.7 * profile['kids'] + 0.3 * temperament
        (reasons if family_fit >= 0.7 else warnings).append(
            "Good with children" if family_fit >= 0.7 else "May not suit young children")
    elif family == 'with other pets':
        family_fit = 0.7 * profile['other_pets'] + 0.3 * temperament
        if family_fit >= 0.7:
            reasons.append("Gets on with other pets")
        elif family_fit < 0.5:
            warnings.append("May not get on with other pets")
    elif family == 'alone':
        family_fit = profile['alone_ok']
        if family_fit < 0.5:
            warnings.append("Needs company and daily care")
    else:
        family_fit = 0.6 + 0.4 * temperament

    # 5. Preferred age
    if age is None or (age_min is None and age_max is None):
        age_fit = 0.8
    else:
        lo = age_min if age_min is not None else 0
        hi = age_max if age_max is not None else 10_000
        if lo <= age <= hi:
            age_fit = 1.0
            reasons.append("Within your preferred age range")
        else:
            dist = (lo - age) if age < lo else (age - hi)
            age_fit = _clip(1 - dist / 24.0)

    score = (WEIGHTS['home'] * home_fit + WEIGHTS['lifestyle'] * lifestyle_fit +
             WEIGHTS['experience'] * experience_fit + WEIGHTS['family'] * family_fit +
             WEIGHTS['age'] * age_fit)
    return score * 100, home_fit, reasons, warnings


def _ml_score(adopter_data, animal, activity, temperament):
    """Existing Random Forest model; returns None if it can't be used."""
    try:
        from ml_model.scripts.compatibility import predict_compatibility
        input_data = {
            **adopter_data,
            'age': getattr(animal, 'age', None),
            'activity_level': activity,
            'temperament_score': temperament,
        }
        return float(predict_compatibility(input_data)['compatibility_score'])
    except Exception:
        return None


def score_pet(adopter_data, animal):
    """Return {'score', 'label', 'reasons', 'warnings', 'rule_score', 'ml_score'}."""
    profile = get_profile(getattr(animal, 'species', None))
    vet = _latest_vet(animal)
    activity = _normalise_activity(vet.stats.get('activity_level') if vet and vet.stats else None,
                                   profile['activity'])
    temperament = _normalise_temperament(vet.temperament_score if vet else None)

    rule, home_fit, reasons, warnings = _rule_score(adopter_data, animal, profile, activity, temperament)
    ml = _ml_score(adopter_data, animal, activity, temperament)

    score = rule if ml is None else RULE_SHARE * rule + ML_SHARE * ml
    if home_fit <= 0.2:                      # e.g. horse / cow for an apartment
        score = min(score, 25.0)
    score = round(_clip(score, 0, 100), 1)

    label = 'High' if score >= 70 else ('Medium' if score >= 45 else 'Low')
    return {
        'score': score,
        'label': label,
        'reasons': reasons[:3],
        'warnings': warnings[:2],
        'rule_score': round(rule, 1),
        'ml_score': round(ml, 1) if ml is not None else None,
    }
