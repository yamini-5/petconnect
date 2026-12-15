"""
Post-adoption wellbeing monitoring.

* Check-in schedule: day 7, 14, 30, 60, 90, 180, 365, then every 6 months.
* Wellbeing score (0-100) from the adopter's ratings, minus penalties for
  behaviour problems and health issues.
* Change detection: compares each check-in with the previous one and with the
  first (baseline) check-in, and raises alerts for drops in score, sudden weight
  change, new behaviour problems, poor appetite and health issues.
"""
from datetime import datetime, timedelta

CHECKIN_DAYS = [7, 14, 30, 60, 90, 180, 365]
CHECKIN_WINDOW_DAYS = 5        # a check-in counts for a milestone if done within ±5 days

RATING_WEIGHTS = {'appetite': 0.22, 'energy': 0.18, 'mood': 0.25, 'sleep': 0.15, 'social': 0.20}

BEHAVIOUR_FLAGS = {
    'aggression': ('Aggression (growling, biting, kicking)', 12),
    'anxiety': ('Fear or anxiety (hiding, trembling)', 8),
    'destructive': ('Destructive behaviour (chewing, digging)', 5),
    'house_soiling': ('Toileting in the wrong place', 5),
    'excessive_noise': ('Excessive barking / vocalising', 4),
    'withdrawn': ('Withdrawn or unusually quiet', 8),
    'separation': ('Distress when left alone', 6),
}
HEALTH_ISSUES = {
    'not_eating': ('Not eating / refusing food', 15),
    'vomiting': ('Vomiting', 10),
    'diarrhoea': ('Diarrhoea', 8),
    'limping': ('Limping or stiffness', 8),
    'skin': ('Skin problems, itching or hair loss', 5),
    'breathing': ('Coughing, sneezing or breathing trouble', 10),
    'eyes_ears': ('Eye or ear discharge', 5),
    'lethargy': ('Unusual tiredness / lethargy', 10),
}

URGENT_ISSUES = {'not_eating', 'breathing', 'vomiting', 'lethargy'}


def milestone_days(approval_date, now=None):
    """All milestone day numbers up to (and slightly past) now."""
    now = now or datetime.utcnow()
    days_since = (now - approval_date).days
    days = list(CHECKIN_DAYS)
    d = 365
    while d < days_since + 200:
        d += 182
        days.append(d)
    return days, days_since


def schedule_status(approval_date, checkins, now=None):
    """
    Check-in schedule with a state per milestone:
      done     - a check-in was made between (milestone - 5 days) and the next milestone's window
      due      - we are inside that window and no check-in yet
      missed   - the window has passed with no check-in
      upcoming - not yet due
    """
    if not approval_date:
        return {'milestones': [], 'next_due': None, 'overdue_count': 0, 'days_since_adoption': None}
    now = now or datetime.utcnow()
    days, days_since = milestone_days(approval_date, now)
    done_days = sorted(c.day_number for c in checkins if c.day_number is not None)
    milestones, next_due, overdue = [], None, 0
    for i, d in enumerate(days):
        start = d - CHECKIN_WINDOW_DAYS
        end = days[i + 1] - CHECKIN_WINDOW_DAYS if i + 1 < len(days) else d + 182
        due_date = approval_date + timedelta(days=d)
        if any(start <= x < end for x in done_days):
            state = 'done'
        elif days_since >= end:
            state = 'missed'
            overdue += 1
        elif days_since >= start:
            state = 'due'
        else:
            state = 'upcoming'
        if state in ('due', 'upcoming') and next_due is None:
            next_due = {'day': d, 'date': due_date.date().isoformat(), 'state': state}
        if d <= max(days_since + 200, 365):
            milestones.append({'day': d, 'date': due_date.date().isoformat(), 'state': state})
    return {'milestones': milestones, 'next_due': next_due, 'overdue_count': overdue,
            'days_since_adoption': days_since}


def compute_score(data):
    base = sum(RATING_WEIGHTS[k] * (int(data[k]) - 1) / 4.0 for k in RATING_WEIGHTS) * 100
    penalty = sum(BEHAVIOUR_FLAGS[f][1] for f in data.get('behaviour_flags', []) if f in BEHAVIOUR_FLAGS)
    penalty += sum(HEALTH_ISSUES[h][1] for h in data.get('health_issues', []) if h in HEALTH_ISSUES)
    score = max(0.0, min(100.0, base - min(penalty, 30)))
    return round(score, 1)


def status_for(score):
    if score >= 80:
        return 'thriving'
    if score >= 60:
        return 'good'
    if score >= 40:
        return 'needs attention'
    return 'at risk'


def detect_changes(data, score, previous, baseline):
    """Compare a new check-in (dict) against the previous and baseline check-ins."""
    alerts = []
    if previous is not None and previous.wellbeing_score is not None:
        drop = previous.wellbeing_score - score
        if drop >= 15:
            alerts.append(f"Wellbeing score dropped by {drop:.0f} points since the last check-in")
    if baseline is not None and previous is not baseline and baseline.wellbeing_score is not None:
        if baseline.wellbeing_score - score >= 20:
            alerts.append("Wellbeing is well below the first check-in")

    w = data.get('weight_kg')
    ref = next((c.weight_kg for c in [previous, baseline] if c is not None and c.weight_kg), None)
    if w and ref:
        change = (w - ref) / ref * 100
        if abs(change) >= 10:
            alerts.append(f"Weight {'gain' if change > 0 else 'loss'} of {abs(change):.0f}% ({ref:g} → {w:g} kg) - check diet and health with a vet")

    prev_flags = set(previous.behaviour_flags or []) if previous is not None else set()
    new_flags = [f for f in data.get('behaviour_flags', []) if f not in prev_flags and f in BEHAVIOUR_FLAGS]
    for f in new_flags:
        alerts.append(f"New behaviour concern: {BEHAVIOUR_FLAGS[f][0]}")

    if int(data['appetite']) <= 2:
        alerts.append("Poor appetite reported")
    for h in data.get('health_issues', []):
        if h in URGENT_ISSUES:
            alerts.append(f"Health concern: {HEALTH_ISSUES[h][0]} - contact a vet if it lasts more than 24 hours")
        elif h in HEALTH_ISSUES:
            alerts.append(f"Health concern: {HEALTH_ISSUES[h][0]}")
    if score < 40:
        alerts.append("Overall wellbeing is low - the adoption centre may follow up")
    return alerts


def trend(checkins):
    scores = [c.wellbeing_score for c in checkins if c.wellbeing_score is not None]
    if len(scores) < 2:
        return 'not enough data'
    recent = scores[-1] - scores[-2]
    overall = scores[-1] - scores[0]
    if recent <= -10 or overall <= -15:
        return 'declining'
    if recent >= 10 or overall >= 15:
        return 'improving'
    return 'stable'


def summarise(checkins, approval_date=None):
    """Summary used by both the adopter and centre dashboards."""
    latest = checkins[-1] if checkins else None
    sched = schedule_status(approval_date, checkins)
    improvements = []
    if len(checkins) >= 2:
        prev, last = checkins[-2], checkins[-1]
        for f in set(prev.behaviour_flags or []) - set(last.behaviour_flags or []):
            if f in BEHAVIOUR_FLAGS:
                improvements.append(f"Resolved: {BEHAVIOUR_FLAGS[f][0]}")
        for k in RATING_WEIGHTS:
            if getattr(last, k) - getattr(prev, k) >= 2:
                improvements.append(f"{k.capitalize()} improved noticeably")
    return {
        'checkin_count': len(checkins),
        'latest_score': latest.wellbeing_score if latest else None,
        'latest_status': latest.status if latest else None,
        'latest_date': latest.checkin_date.isoformat() if latest else None,
        'latest_alerts': list(latest.alerts or []) if latest else [],
        'trend': trend(checkins),
        'improvements': improvements,
        'schedule': sched,
    }


def options():
    return {
        'behaviour_flags': [{'key': k, 'label': v[0]} for k, v in BEHAVIOUR_FLAGS.items()],
        'health_issues': [{'key': k, 'label': v[0]} for k, v in HEALTH_ISSUES.items()],
        'checkin_days': CHECKIN_DAYS,
    }
