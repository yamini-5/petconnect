"""
Personalised pet care planner.

Generates feeding, exercise, grooming, health and expense schedules for a pet,
tailored to its species, age, weight and energy level and to the adopter's
lifestyle, home and household.

Figures are general guidance (common veterinary rules of thumb such as the
Resting Energy Requirement formula and body-weight feeding percentages for
livestock). Costs are rough monthly estimates in Indian Rupees and are scaled
by the chosen budget tier. The plan always reminds the owner to confirm with a vet.
"""
from datetime import datetime

BUDGET_FACTOR = {'economy': 0.7, 'standard': 1.0, 'premium': 1.6}

# ---------------------------------------------------------------------------
# Species care data
#   weight:     typical adult weight (kg) used when no vet weight is recorded
#   adult_at:   age in months when the animal is treated as an adult
#   senior_at:  age in months when the animal is treated as a senior
#   feeding:    'rer' (dogs/cats, calorie based) or 'bw' (% of body weight per day)
#   exercise:   (min, max) active minutes per day for an adult
#   food_price: INR per kg of the main food at the 'standard' budget tier
#   monthly:    other monthly costs (INR, standard tier)
#   setup:      one-time setup costs (INR, standard tier)
# ---------------------------------------------------------------------------
SPECIES = {
    'dog': {
        'weight': 15, 'adult_at': 12, 'senior_at': 96, 'feeding': 'rer', 'kcal_per_g': 3.6,
        'food': 'Good-quality dry dog food (kibble), optionally mixed with plain cooked rice and chicken/egg',
        'extras': ['Fresh water always available (refill 2-3 times a day)', 'Treats under 10% of daily calories',
                   'Never give chocolate, grapes/raisins, onion, garlic or cooked bones'],
        'exercise': (45, 90),
        'activities': ['Brisk walk', 'Fetch / tug play', 'Sniff walk', 'Training session (sit, stay, recall)', 'Puzzle feeder'],
        'grooming': [('Brush coat', 'weekly', 2), ('Bath', 'monthly', 1), ('Trim nails', 'monthly', 1),
                     ('Brush teeth', 'weekly', 3), ('Check ears & clean if dirty', 'weekly', 1),
                     ('Tick & flea check', 'weekly', 1)],
        'health': ['Vaccinations: DHPPi + Rabies (yearly booster)', 'Deworming every 3 months',
                   'Tick/flea prevention monthly', 'Vet check-up every 6-12 months'],
        'food_price': 300, 'monthly': {'Treats & chews': 400, 'Grooming supplies / salon': 600,
                                       'Vet, vaccines & deworming (averaged)': 900, 'Tick/flea prevention': 500,
                                       'Toys & replacements': 250},
        'setup': {'Bed & bowls': 2000, 'Collar, leash & ID tag': 1200, 'First vet visit & vaccines': 2500, 'Toys & grooming kit': 1500},
    },
    'cat': {
        'weight': 4, 'adult_at': 12, 'senior_at': 120, 'feeding': 'rer', 'kcal_per_g': 3.8,
        'food': 'Complete cat food: dry kibble plus one wet-food meal (cats need taurine - never dog food)',
        'extras': ['Fresh water always available; a water fountain encourages drinking',
                   'Never give onion, garlic, milk in large amounts, or raw fish regularly'],
        'exercise': (20, 40),
        'activities': ['Wand / feather toy play', 'Laser or chase game (end with a catchable toy)', 'Climbing & scratching post', 'Food puzzle'],
        'grooming': [('Brush coat', 'weekly', 2), ('Trim nails', 'monthly', 2), ('Scoop litter box', 'daily', 1),
                     ('Full litter change & wash box', 'weekly', 1), ('Check ears, eyes & teeth', 'weekly', 1)],
        'health': ['Vaccinations: FVRCP + Rabies (yearly booster)', 'Deworming every 3 months',
                   'Flea prevention monthly', 'Vet check-up yearly (every 6 months for seniors)'],
        'food_price': 450, 'monthly': {'Wet food & treats': 700, 'Cat litter': 500, 'Vet, vaccines & deworming (averaged)': 600,
                                       'Flea prevention': 350, 'Toys & scratchers': 200},
        'setup': {'Litter box & scoop': 1200, 'Bed, bowls & carrier': 2200, 'Scratching post': 1200, 'First vet visit & vaccines': 2000},
    },
    'rabbit': {
        'weight': 2.5, 'adult_at': 7, 'senior_at': 72, 'feeding': 'rabbit',
        'food': 'Unlimited fresh hay (about 80% of the diet), leafy greens and a small portion of pellets',
        'extras': ['Fresh water in a bowl and bottle', 'Fruit/carrot only as small treats',
                   'Never give iceberg lettuce, chocolate, bread or potato'],
        'exercise': (180, 240),
        'activities': ['Free-roam time in a rabbit-proofed room', 'Tunnels & cardboard boxes', 'Foraging in hay', 'Gentle floor-level interaction'],
        'grooming': [('Brush coat (daily while shedding)', 'weekly', 2), ('Trim nails', 'monthly', 1),
                     ('Spot-clean litter tray', 'daily', 1), ('Full enclosure clean', 'weekly', 1),
                     ('Check teeth & bottom for soiling', 'weekly', 1)],
        'health': ['Vet check-up yearly (rabbit-savvy vet)', 'Watch for stopped eating or no droppings - emergency within 12 hours',
                   'Consider spay/neuter'],
        'food_price': 120, 'monthly': {'Pellets & treats': 400, 'Fresh greens': 600, 'Litter / bedding': 400,
                                       'Vet care (averaged)': 400, 'Chew toys': 150},
        'setup': {'Large pen or hutch': 4000, 'Litter tray, bowls & hay rack': 1200, 'First vet visit': 1000},
    },
    'guinea pig': {
        'weight': 1.0, 'adult_at': 6, 'senior_at': 60, 'feeding': 'guinea',
        'food': 'Unlimited hay, about 1 cup of fresh vegetables daily, and guinea-pig pellets with vitamin C',
        'extras': ['Vitamin C every day (bell pepper, guava, or fortified pellets) - they cannot make their own',
                   'Fresh water bottle refilled daily'],
        'exercise': (60, 120),
        'activities': ['Floor time in a safe pen', 'Hides & tunnels', 'Scatter-feeding vegetables', 'Gentle handling'],
        'grooming': [('Brush coat', 'weekly', 1), ('Trim nails', 'monthly', 1), ('Spot-clean cage', 'daily', 1),
                     ('Full cage clean', 'weekly', 1)],
        'health': ['Vet check-up yearly', 'Weigh weekly - weight loss is an early sign of illness', 'Keep in pairs if possible (social animals)'],
        'food_price': 120, 'monthly': {'Pellets': 300, 'Fresh vegetables': 500, 'Bedding': 400, 'Vet care (averaged)': 300},
        'setup': {'Cage (minimum 7.5 sq ft)': 3500, 'Hides, bowls & water bottle': 900, 'First vet visit': 800},
    },
    'bird': {
        'weight': 0.05, 'adult_at': 6, 'senior_at': 96, 'feeding': 'bird',
        'food': 'Quality seed or pellet mix plus fresh vegetables and some fruit daily',
        'extras': ['Fresh water changed daily', 'Cuttlebone or mineral block for calcium',
                   'Never give avocado, chocolate, caffeine or salty food'],
        'exercise': (60, 120),
        'activities': ['Out-of-cage flying time in a safe room', 'Foraging toys', 'Talking / training session', 'Rotate perches & toys'],
        'grooming': [('Offer a bath / misting', 'weekly', 2), ('Clean cage tray', 'daily', 1), ('Full cage & perch clean', 'weekly', 1),
                     ('Check beak & nails (vet trim if overgrown)', 'monthly', 1)],
        'health': ['Avian vet check-up yearly', 'Keep away from non-stick cookware fumes and drafts'],
        'food_price': 300, 'monthly': {'Fresh fruit & veg': 300, 'Toys & perches': 250, 'Vet care (averaged)': 300},
        'setup': {'Cage': 3000, 'Perches, toys & bowls': 1000, 'First vet visit': 800},
    },
    'duck': {
        'weight': 3, 'adult_at': 6, 'senior_at': 96, 'feeding': 'duck',
        'food': 'Waterfowl or layer feed, plus greens, peas and supervised foraging',
        'extras': ['Water deep enough to dip the whole head (needed to clean eyes and nostrils)',
                   'Never feed bread - it causes malnutrition'],
        'exercise': (240, 480),
        'activities': ['Free-range foraging in a fenced yard', 'Paddling pool / pond time', 'Scatter-feeding greens'],
        'grooming': [('Refresh pool water', 'daily', 1), ('Clean night shelter', 'weekly', 1), ('Check feet & feathers', 'weekly', 1)],
        'health': ['Vet check-up yearly', 'Secure predator-proof shelter every night', 'Keep in pairs or groups'],
        'food_price': 50, 'monthly': {'Bedding (straw)': 300, 'Greens & treats': 300, 'Vet care (averaged)': 250},
        'setup': {'Predator-proof shelter': 6000, 'Pool / tub & feeders': 1500},
    },
    'goat': {
        'weight': 40, 'adult_at': 12, 'senior_at': 120, 'feeding': 'bw', 'bw_pct': 3.0,
        'food': 'Good-quality hay or green fodder and browse (leaves, shrubs); concentrate feed only for milking or young goats',
        'extras': ['Clean water always (goats drink 4-10 litres a day)', 'Mineral lick / salt block',
                   'Never feed rhododendron, oleander or mouldy feed'],
        'exercise': (180, 360),
        'activities': ['Grazing / browsing in a fenced area', 'Climbing structures (rocks, platforms)', 'Companion time with other goats'],
        'grooming': [('Brush coat', 'weekly', 1), ('Trim hooves', 'monthly', 1), ('Clean shelter & bedding', 'weekly', 1),
                     ('Check eyes, coat & droppings', 'weekly', 2)],
        'health': ['Vaccinations: PPR, enterotoxaemia (as advised by vet)', 'Deworming every 3-4 months (faecal test if possible)',
                   'Vet check-up every 6 months', 'Keep at least two goats - they are herd animals'],
        'food_price': 12, 'monthly': {'Mineral lick & concentrate': 500, 'Bedding': 400, 'Vet, vaccines & deworming (averaged)': 500},
        'setup': {'Shelter / shed': 15000, 'Fencing (per small paddock)': 12000, 'Feeders & water trough': 2000},
    },
    'sheep': {
        'weight': 35, 'adult_at': 12, 'senior_at': 96, 'feeding': 'bw', 'bw_pct': 2.5,
        'food': 'Grazing pasture or good-quality hay; limited concentrate in late pregnancy or winter',
        'extras': ['Clean water always', 'Sheep-specific mineral lick (no copper supplements - toxic to sheep)'],
        'exercise': (240, 480),
        'activities': ['Daily grazing in a fenced pasture', 'Flock time - sheep must not live alone'],
        'grooming': [('Shearing', 'yearly', 1), ('Trim hooves', 'monthly', 1), ('Check for flystrike around the tail', 'weekly', 2),
                     ('Clean shelter', 'weekly', 1)],
        'health': ['Vaccinations: enterotoxaemia, PPR (as advised by vet)', 'Deworming every 3-4 months',
                   'Vet check-up every 6 months'],
        'food_price': 12, 'monthly': {'Mineral lick': 300, 'Bedding': 300, 'Vet, vaccines & deworming (averaged)': 450, 'Shearing (averaged)': 100},
        'setup': {'Shelter / shed': 12000, 'Fencing (per small paddock)': 12000, 'Feeders & water trough': 2000},
    },
    'cow': {
        'weight': 350, 'adult_at': 24, 'senior_at': 144, 'feeding': 'bw', 'bw_pct': 2.5,
        'food': 'Green fodder plus dry fodder (straw/hay); cattle feed concentrate as advised for milking cows',
        'extras': ['30-50 litres of clean water a day', 'Mineral mixture and salt daily'],
        'exercise': (120, 240),
        'activities': ['Grazing / walking in an open area', 'Shade and rest time'],
        'grooming': [('Brush / curry the coat', 'daily', 1), ('Clean shed & remove dung', 'daily', 1),
                     ('Check & trim hooves', 'monthly', 1), ('Tick check', 'weekly', 2)],
        'health': ['Vaccinations: FMD, HS, BQ (government schedules often free)', 'Deworming every 3-4 months',
                   'Vet check-up every 6 months'],
        'food_price': 8, 'monthly': {'Mineral mixture & concentrate': 1500, 'Bedding': 500, 'Vet care (averaged)': 700},
        'setup': {'Cattle shed': 40000, 'Feeding trough & water tank': 5000},
    },
    'horse': {
        'weight': 400, 'adult_at': 48, 'senior_at': 180, 'feeding': 'bw', 'bw_pct': 2.0,
        'food': 'Forage first: hay or pasture (at least 1.5-2% of body weight), with concentrate only if working hard',
        'extras': ['25-50 litres of clean water a day', 'Salt lick available', 'Never feed lawn clippings or mouldy hay'],
        'exercise': (60, 120),
        'activities': ['Turnout in a paddock', 'Riding or lunging session', 'Groundwork / walking in hand'],
        'grooming': [('Groom & pick out hooves', 'daily', 1), ('Muck out stable', 'daily', 1), ('Farrier (trim or shoe)', 'every 6-8 weeks', 1),
                     ('Dental check (float teeth)', 'yearly', 1)],
        'health': ['Vaccinations: tetanus, influenza (as advised by vet)', 'Deworming every 3 months',
                   'Vet check-up every 6 months'],
        'food_price': 15, 'monthly': {'Concentrate & supplements': 2000, 'Bedding': 1200, 'Farrier (averaged)': 1500,
                                      'Vet, vaccines & deworming (averaged)': 1500, 'Tack upkeep': 500},
        'setup': {'Stable or field shelter': 60000, 'Saddle & tack': 20000, 'Grooming kit': 3000},
    },
}
DEFAULT = SPECIES['dog']

LIFESTYLE_EXERCISE = {'quiet': 0.0, 'moderate': 0.5, 'active': 1.0}


def _latest_vet(animal):
    records = getattr(animal, 'vet_records', None) or []
    return max(records, key=lambda v: v.last_updated) if records else None


def _activity(animal):
    vet = _latest_vet(animal)
    value = vet.stats.get('activity_level') if vet and vet.stats else None
    try:
        v = float(value)
    except (TypeError, ValueError):
        return None
    if v > 10:
        return v / 100.0
    if v > 1:
        return v / 10.0
    return v


def _weight(animal, profile):
    vet = _latest_vet(animal)
    try:
        w = float(vet.stats.get('weight')) if vet and vet.stats and vet.stats.get('weight') else None
    except (TypeError, ValueError):
        w = None
    return (w, 'vet record') if w and w > 0 else (profile['weight'], 'typical adult weight for the species')


def _life_stage(age, profile):
    if age is None:
        return 'adult'
    if age < profile['adult_at']:
        return 'young'
    if age >= profile['senior_at']:
        return 'senior'
    return 'adult'


def _round_g(g):
    if g >= 1000:
        return f"{g / 1000:.1f} kg"
    if g >= 20:
        return f"{int(round(g / 5.0) * 5)} g"
    return f"{max(1, round(g))} g"


# ---------------------------------------------------------------------------
# Feeding
# ---------------------------------------------------------------------------
def _feeding(species, profile, weight, stage, activity, lifestyle):
    meals = {'young': 3, 'adult': 2, 'senior': 2}[stage]
    rows = []
    if profile['feeding'] == 'rer':
        rer = 70 * (weight ** 0.75)
        if species == 'cat':
            factor = {'young': 2.5, 'adult': 1.2, 'senior': 1.1}[stage]
        else:
            factor = {'young': 2.5, 'adult': 1.6, 'senior': 1.3}[stage]
            if activity is not None and activity >= 0.75 and stage == 'adult':
                factor = 2.0
            if lifestyle == 'quiet' and stage == 'adult':
                factor = min(factor, 1.4)
        kcal = rer * factor
        grams = kcal / profile['kcal_per_g']
        if species == 'cat':
            meals = {'young': 4, 'adult': 2, 'senior': 3}[stage]
        daily_food_kg = grams / 1000.0
        summary = f"About {int(round(kcal, -1))} kcal/day ≈ {_round_g(grams)} of dry food, split into {meals} meals"
        rows.append({'item': profile['food'], 'amount_per_day': _round_g(grams), 'per_meal': _round_g(grams / meals)})
    elif profile['feeding'] == 'bw':
        grams = weight * 1000 * profile['bw_pct'] / 100.0
        daily_food_kg = grams / 1000.0
        meals = 2
        summary = f"About {profile['bw_pct']}% of body weight in forage per day ≈ {_round_g(grams)}, in {meals} feeds plus grazing"
        rows.append({'item': profile['food'], 'amount_per_day': _round_g(grams), 'per_meal': _round_g(grams / meals)})
    elif profile['feeding'] == 'rabbit':
        greens = weight * 100            # ~1 packed cup (≈100 g) greens per kg
        pellets = weight * 25            # ~25 g pellets per kg
        daily_food_kg = (pellets + greens) / 1000.0 + 0.15
        meals = 2
        summary = "Unlimited hay all day, greens split morning and evening, pellets once a day"
        rows += [{'item': 'Fresh hay (timothy / grass hay)', 'amount_per_day': 'Unlimited (a pile about the size of the rabbit)', 'per_meal': 'Top up twice'},
                 {'item': 'Leafy greens (coriander, mint, spinach in moderation, carrot tops)', 'amount_per_day': _round_g(greens), 'per_meal': _round_g(greens / 2)},
                 {'item': 'Rabbit pellets', 'amount_per_day': _round_g(pellets), 'per_meal': 'Once a day'}]
    elif profile['feeding'] == 'guinea':
        daily_food_kg = 0.15
        meals = 2
        summary = "Unlimited hay, vegetables twice a day, a small portion of pellets"
        rows += [{'item': 'Fresh hay', 'amount_per_day': 'Unlimited', 'per_meal': 'Top up twice'},
                 {'item': 'Vegetables incl. bell pepper for vitamin C', 'amount_per_day': '~1 cup', 'per_meal': '½ cup'},
                 {'item': 'Guinea-pig pellets (with vitamin C)', 'amount_per_day': '~1/8 cup (15 g)', 'per_meal': 'Once a day'}]
    elif profile['feeding'] == 'bird':
        parrot = weight >= 0.1
        mix = 25 if parrot else 8
        daily_food_kg = mix / 1000.0
        meals = 2
        summary = "Seed/pellet bowl in the morning, fresh vegetables and fruit in the afternoon"
        rows += [{'item': 'Seed / pellet mix', 'amount_per_day': f"{mix} g per bird", 'per_meal': 'Morning bowl'},
                 {'item': 'Chopped vegetables & some fruit', 'amount_per_day': '1-2 tablespoons per bird', 'per_meal': 'Afternoon'}]
    else:  # duck
        grams = 170
        daily_food_kg = grams / 1000.0
        meals = 2
        summary = "Feed morning and evening; greens and foraging during the day"
        rows += [{'item': 'Waterfowl / layer feed', 'amount_per_day': f"~{grams} g per duck", 'per_meal': f"~{grams // 2} g"},
                 {'item': 'Greens, peas, chopped lettuce in water', 'amount_per_day': 'A handful', 'per_meal': 'Midday'}]

    times = {2: ['07:30', '18:30'], 3: ['07:30', '13:00', '19:00'], 4: ['07:00', '11:30', '16:00', '20:00']}[min(meals, 4)]
    return {
        'summary': summary,
        'meals_per_day': meals,
        'meal_times': times,
        'items': rows,
        'notes': profile['extras'],
        'daily_food_kg': daily_food_kg,
    }


# ---------------------------------------------------------------------------
# Exercise
# ---------------------------------------------------------------------------
def _exercise(species, profile, stage, activity, lifestyle, home):
    lo, hi = profile['exercise']
    energy = activity if activity is not None else 0.5
    life = LIFESTYLE_EXERCISE.get(lifestyle or 'moderate', 0.5)
    # Pet's own energy matters most; the owner's lifestyle shifts it a little.
    mix = 0.7 * energy + 0.3 * life
    minutes = lo + (hi - lo) * mix
    if stage == 'young':
        minutes *= 0.8
        note = 'Young animal: several short sessions are better than one long one.'
    elif stage == 'senior':
        minutes *= 0.6
        note = 'Senior animal: gentle, low-impact activity; watch for stiffness or tiredness.'
    else:
        note = None
    minutes = int(round(minutes / 5.0) * 5)

    sessions = 2 if minutes <= 120 else 3
    acts = profile['activities']
    week = []
    days = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun']
    for i, d in enumerate(days):
        long_day = d in ('Sat', 'Sun')
        week.append({
            'day': d,
            'minutes': int(minutes * (1.2 if long_day else 1.0)),
            'plan': [acts[(i + j) % len(acts)] for j in range(min(sessions, len(acts)))],
        })
    tips = []
    if note:
        tips.append(note)
    if species == 'dog' and home == 'apartment':
        tips.append('Apartment living: add indoor sniff games and puzzle feeders on rainy or hot days.')
    if lifestyle == 'quiet' and energy >= 0.7:
        tips.append('This pet has more energy than your lifestyle - consider a dog walker or play-group a few days a week.')
    if lifestyle == 'active' and species == 'dog' and energy >= 0.6:
        tips.append('Great jogging or hiking partner once fully grown - build up distance gradually.')
    if species == 'dog':
        tips.append('Avoid walks in peak afternoon heat; early morning and evening are best.')
    return {'minutes_per_day': minutes, 'sessions_per_day': sessions, 'weekly_plan': week, 'tips': tips}


# ---------------------------------------------------------------------------
# Grooming & health
# ---------------------------------------------------------------------------
def _grooming(profile):
    out = []
    for task, freq, times in profile['grooming']:
        if freq == 'weekly':
            label = 'Daily' if times >= 7 else (f"{times}× per week" if times > 1 else 'Once a week')
        elif freq == 'monthly':
            label = f"{times}× per month" if times > 1 else 'Once a month'
        elif freq == 'daily':
            label = 'Daily'
        else:
            label = freq.capitalize()
        out.append({'task': task, 'frequency': label})
    return out


# ---------------------------------------------------------------------------
# Expenses
# ---------------------------------------------------------------------------
def _expenses(profile, daily_food_kg, budget):
    factor = BUDGET_FACTOR.get(budget, 1.0)
    food = daily_food_kg * 30 * profile['food_price'] * factor
    monthly = [{'category': 'Main food', 'amount': int(round(food, -1))}]
    for cat, amt in profile['monthly'].items():
        monthly.append({'category': cat, 'amount': int(round(amt * factor, -1))})
    total = sum(m['amount'] for m in monthly)
    setup = [{'item': k, 'amount': int(round(v * factor, -1))} for k, v in profile['setup'].items()]
    return {
        'budget_tier': budget,
        'currency': 'INR',
        'monthly': monthly,
        'monthly_total': total,
        'yearly_total': total * 12,
        'setup': setup,
        'setup_total': sum(s['amount'] for s in setup),
        'emergency_fund_tip': f"Keep an emergency vet fund of about ₹{int(round(total * 3, -2)):,} (≈3 months of costs).",
    }


# ---------------------------------------------------------------------------
# Daily schedule (combines everything into a timeline)
# ---------------------------------------------------------------------------
def _daily_schedule(species, feeding, exercise, grooming, household):
    items = []
    meal_times = feeding['meal_times']
    def short(name):
        name = name.split(';')[0].split(',')[0].split(' (')[0]
        return name.split(':')[-1].strip()
    for i, t in enumerate(meal_times):
        parts = []
        for it in feeding['items'][:3]:
            pm = it['per_meal']
            if pm in ('Once a day',) and i > 0:
                continue
            if pm.startswith('Top up'):
                parts.append(f"top up {short(it['item']).lower()}")
            elif pm in ('Once a day', 'Morning bowl', 'Afternoon', 'Midday'):
                if (pm == 'Afternoon' and i == 0) or (pm == 'Morning bowl' and i > 0):
                    continue
                parts.append(f"{short(it['item']).lower()} ({it['amount_per_day']})")
            else:
                parts.append(f"{pm} {short(it['item']).lower()}")
        items.append({'time': t, 'task': f"Meal {i + 1}: " + ', '.join(parts), 'type': 'feeding'})
    sessions = exercise['sessions_per_day']
    per = max(5, int(exercise['minutes_per_day'] / sessions))
    ex_times = ['06:45', '17:30', '12:30'][:sessions]
    for i, t in enumerate(ex_times):
        items.append({'time': t, 'task': f"Exercise / play: {per} min ({exercise['weekly_plan'][0]['plan'][i % len(exercise['weekly_plan'][0]['plan'])]})", 'type': 'exercise'})
    daily_groom = [g['task'] for g in grooming if g['frequency'] == 'Daily']
    if daily_groom:
        items.append({'time': '20:00', 'task': 'Care: ' + '; '.join(daily_groom), 'type': 'grooming'})
    items.append({'time': '21:00', 'task': 'Fresh water top-up & quick health check (eyes, appetite, droppings)', 'type': 'health'})
    if household == 'alone':
        items.append({'time': '—', 'task': 'Living alone: consider an automatic feeder / water fountain or a pet sitter on long days', 'type': 'tip'})
    elif household == 'with children':
        items.append({'time': '—', 'task': 'With children: give kids age-appropriate jobs (refilling water, brushing) under supervision', 'type': 'tip'})
    elif household == 'with other pets':
        items.append({'time': '—', 'task': 'With other pets: feed separately and introduce slowly over 1-2 weeks', 'type': 'tip'})
    items.sort(key=lambda x: (x['time'] == '—', x['time']))
    return items


def generate_care_plan(animal, adopter_data=None, budget='standard'):
    """animal: MongoEngine Animal; adopter_data: dict of adopter lifestyle fields (optional)."""
    adopter_data = adopter_data or {}
    species = (getattr(animal, 'species', '') or '').strip().lower()
    profile = SPECIES.get(species, DEFAULT)
    budget = budget if budget in BUDGET_FACTOR else 'standard'

    weight, weight_source = _weight(animal, profile)
    age = getattr(animal, 'age', None)
    stage = _life_stage(age, profile)
    activity = _activity(animal)
    lifestyle = adopter_data.get('lifestyle') or 'moderate'
    home = adopter_data.get('home_environment') or 'house'
    household = adopter_data.get('family_composition') or 'with family'

    feeding = _feeding(species, profile, weight, stage, activity, lifestyle)
    exercise = _exercise(species, profile, stage, activity, lifestyle, home)
    grooming = _grooming(profile)
    expenses = _expenses(profile, feeding.pop('daily_food_kg'), budget)

    return {
        'pet': {
            'id': str(animal.id), 'name': animal.name, 'species': species or 'unknown',
            'breed': getattr(animal, 'breed', None), 'age_months': age, 'life_stage': stage,
            'weight_kg': round(weight, 2), 'weight_source': weight_source,
            'energy_level': None if activity is None else int(round(activity * 100)),
        },
        'based_on': {'lifestyle': lifestyle, 'home_environment': home, 'family_composition': household, 'budget': budget},
        'daily_schedule': _daily_schedule(species, feeding, exercise, grooming, household),
        'feeding': feeding,
        'exercise': exercise,
        'grooming': grooming,
        'health': profile['health'],
        'expenses': expenses,
        'generated_at': datetime.utcnow().isoformat(),
        'disclaimer': 'General guidance only. Portions and costs are estimates - adjust with your vet based on body condition.',
    }
