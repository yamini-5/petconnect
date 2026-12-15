// Shared rendering for the care planner and wellbeing monitoring (adopter + centre dashboards)

export function esc(value) {
  return String(value ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
}

const inr = n => '₹' + Number(n || 0).toLocaleString('en-IN');

export function renderCarePlan(plan) {
  const p = plan.pet;
  const b = plan.based_on;
  const f = plan.feeding;
  const ex = plan.exercise;
  const e = plan.expenses;
  return `
    <div class="care-meta">
      <span class="care-chip">${esc(p.species)}</span>
      <span class="care-chip">${esc(p.life_stage)}${p.age_months ? ` · ${p.age_months} months` : ''}</span>
      <span class="care-chip">${p.weight_kg} kg (${esc(p.weight_source)})</span>
      ${p.energy_level !== null ? `<span class="care-chip">energy ${p.energy_level}%</span>` : ''}
    </div>
    <p class="muted">Tailored to your <strong>${esc(b.lifestyle)}</strong> lifestyle, <strong>${esc(b.home_environment)}</strong>,
      living <strong>${esc(b.family_composition)}</strong> · <strong>${esc(b.budget)}</strong> budget.</p>

    <div class="care-section">
      <h4>🕒 Daily schedule</h4>
      <table class="care-table"><tbody>
        ${plan.daily_schedule.map(s => `<tr><td style="width:70px"><strong>${esc(s.time)}</strong></td>
          <td class="type-${esc(s.type)}">${esc(s.task)}</td></tr>`).join('')}
      </tbody></table>
    </div>

    <div class="care-section">
      <h4>🍽️ Feeding</h4>
      <p>${esc(f.summary)} · meal times: ${f.meal_times.map(esc).join(', ')}</p>
      <table class="care-table">
        <thead><tr><th>Food</th><th>Per day</th><th>Per meal</th></tr></thead>
        <tbody>${f.items.map(i => `<tr><td>${esc(i.item)}</td><td>${esc(i.amount_per_day)}</td><td>${esc(i.per_meal)}</td></tr>`).join('')}</tbody>
      </table>
      <ul class="care-list">${f.notes.map(n => `<li>${esc(n)}</li>`).join('')}</ul>
    </div>

    <div class="care-section">
      <h4>🏃 Exercise · ${ex.minutes_per_day} min/day in ${ex.sessions_per_day} sessions</h4>
      <div class="care-week">
        ${ex.weekly_plan.map(d => `<div class="care-day"><strong>${esc(d.day)} · ${d.minutes} min</strong>${d.plan.map(esc).join('<br>')}</div>`).join('')}
      </div>
      ${ex.tips.length ? `<ul class="care-list">${ex.tips.map(t => `<li>${esc(t)}</li>`).join('')}</ul>` : ''}
    </div>

    <div class="care-section">
      <h4>✂️ Grooming & hygiene</h4>
      <table class="care-table"><thead><tr><th>Task</th><th>How often</th></tr></thead>
        <tbody>${plan.grooming.map(g => `<tr><td>${esc(g.task)}</td><td>${esc(g.frequency)}</td></tr>`).join('')}</tbody></table>
    </div>

    <div class="care-section">
      <h4>🩺 Health</h4>
      <ul class="care-list">${plan.health.map(h => `<li>${esc(h)}</li>`).join('')}</ul>
    </div>

    <div class="care-section">
      <h4>💰 Expenses (estimate, ${esc(e.budget_tier)} budget)</h4>
      <table class="care-table">
        <thead><tr><th>Monthly</th><th class="num">Amount</th></tr></thead>
        <tbody>
          ${e.monthly.map(m => `<tr><td>${esc(m.category)}</td><td class="num">${inr(m.amount)}</td></tr>`).join('')}
          <tr class="total"><td>Total per month</td><td class="num">${inr(e.monthly_total)}</td></tr>
          <tr class="total"><td>Total per year</td><td class="num">${inr(e.yearly_total)}</td></tr>
        </tbody>
      </table>
      <table class="care-table" style="margin-top:10px">
        <thead><tr><th>One-time setup</th><th class="num">Amount</th></tr></thead>
        <tbody>
          ${e.setup.map(s => `<tr><td>${esc(s.item)}</td><td class="num">${inr(s.amount)}</td></tr>`).join('')}
          <tr class="total"><td>Setup total</td><td class="num">${inr(e.setup_total)}</td></tr>
        </tbody>
      </table>
      <p class="muted">${esc(e.emergency_fund_tip)}</p>
    </div>
    <p class="care-note">${esc(plan.disclaimer)}</p>`;
}

export function statusClass(status) {
  return 'wb-' + (status || 'none').replace(/\s+/g, '-');
}

export function scoreBadge(monitoring) {
  if (!monitoring || monitoring.latest_score === null || monitoring.latest_score === undefined) {
    return '<span class="wb-badge wb-none">No check-ins yet</span>';
  }
  return `<span class="wb-badge ${statusClass(monitoring.latest_status)}">${Math.round(monitoring.latest_score)}/100 · ${esc(monitoring.latest_status)}</span>`;
}

export function trendLabel(trend) {
  return { improving: '📈 Improving', declining: '📉 Declining', stable: '➖ Stable' }[trend] || '';
}

export function nextDueHtml(schedule) {
  if (!schedule) return '';
  const parts = [];
  if (schedule.next_due) {
    const n = schedule.next_due;
    parts.push(n.state === 'due'
      ? `<span class="wb-due">Check-in due now (day ${n.day})</span>`
      : `Next check-in: day ${n.day} (${new Date(n.date).toLocaleDateString()})`);
  }
  if (schedule.overdue_count) parts.push(`<span class="wb-missed">${schedule.overdue_count} missed</span>`);
  return parts.join(' · ');
}

export function milestonesHtml(schedule) {
  if (!schedule?.milestones?.length) return '';
  return `<div class="wb-milestones">${schedule.milestones.map(m =>
    `<span class="wb-ms ${m.state}" title="${esc(m.date)}">Day ${m.day}: ${m.state}</span>`).join('')}</div>`;
}

function lineChart(checkins) {
  const pts = checkins.filter(c => c.wellbeing_score !== null);
  if (!pts.length) return '';
  const W = 640, H = 220, L = 40, R = 30, T = 15, B = 35;
  const n = pts.length;
  const x = i => n === 1 ? L + (W - L - R) / 2 : L + i * (W - L - R) / (n - 1);
  const y = v => T + (100 - v) * (H - T - B) / 100;
  const bands = [[80, 100, '#dcfce7'], [60, 80, '#e0f2fe'], [40, 60, '#fef3c7'], [0, 40, '#fee2e2']]
    .map(([a, b, c]) => `<rect x="${L}" y="${y(b)}" width="${W - L - R}" height="${y(a) - y(b)}" fill="${c}" opacity="0.5"/>`).join('');
  const grid = [0, 20, 40, 60, 80, 100].map(v =>
    `<text x="${L - 6}" y="${y(v) + 4}" font-size="10" text-anchor="end" fill="#888">${v}</text>`).join('');
  const series = (key, color, scale) => {
    const d = pts.map((c, i) => `${i ? 'L' : 'M'}${x(i)},${y(scale(c[key]))}`).join(' ');
    return `<path d="${d}" fill="none" stroke="${color}" stroke-width="${key === 'wellbeing_score' ? 3 : 1.5}" ${key === 'wellbeing_score' ? '' : 'stroke-dasharray="4 3"'}/>`;
  };
  const r = v => (v - 1) * 25;
  const dots = pts.map((c, i) => `<circle cx="${x(i)}" cy="${y(c.wellbeing_score)}" r="5" fill="#ea580c"><title>Day ${c.day_number ?? '?'}: ${c.wellbeing_score}</title></circle>
    <text x="${x(i)}" y="${H - 12}" font-size="10" text-anchor="middle" fill="#666">Day ${c.day_number ?? '?'}</text>`).join('');
  return `<svg class="wb-chart" viewBox="0 0 ${W} ${H}" role="img" aria-label="Wellbeing score over time">
    ${bands}${grid}
    ${series('mood', '#7c3aed', r)}${series('appetite', '#b45309', r)}${series('energy', '#047857', r)}
    ${series('wellbeing_score', '#ea580c', v => v)}${dots}
  </svg>
  <p class="muted" style="font-size:0.8rem">— <span style="color:#ea580c">Wellbeing score</span> ·
    - - <span style="color:#7c3aed">mood</span>, <span style="color:#b45309">appetite</span>, <span style="color:#047857">energy</span> (1-5 scaled to 0-100)</p>`;
}

export function renderHistory(data) {
  const m = data.monitoring;
  const labels = data.labels || {};
  const rows = [...data.checkins].reverse();
  return `
    <p>${scoreBadge(m)} <span class="wb-trend">${trendLabel(m.trend)}</span></p>
    <p>${nextDueHtml(m.schedule)}</p>
    ${milestonesHtml(m.schedule)}
    ${m.latest_alerts.length ? `<h4>⚠️ Latest alerts</h4><ul class="wb-alerts">${m.latest_alerts.map(a => `<li>${esc(a)}</li>`).join('')}</ul>` : ''}
    ${m.improvements.length ? `<ul class="wb-alerts wb-good-news">${m.improvements.map(a => `<li>✅ ${esc(a)}</li>`).join('')}</ul>` : ''}
    ${data.checkins.length ? `<h4>Wellbeing over time</h4>${lineChart(data.checkins)}` : '<p class="muted">No check-ins yet.</p>'}
    ${rows.length ? `
      <h4>Check-in history</h4>
      <table class="care-table">
        <thead><tr><th>Date</th><th class="num">Score</th><th>Ratings (A/E/M/S/So)</th><th>Weight</th><th>Concerns</th><th>Notes</th></tr></thead>
        <tbody>${rows.map(c => `<tr>
          <td>${new Date(c.checkin_date).toLocaleDateString()}<br><span class="muted">day ${c.day_number ?? '?'}</span></td>
          <td class="num"><span class="wb-badge ${statusClass(c.status)}">${Math.round(c.wellbeing_score)}</span></td>
          <td>${c.appetite}/${c.energy}/${c.mood}/${c.sleep}/${c.social}</td>
          <td>${c.weight_kg ? c.weight_kg + ' kg' : '—'}</td>
          <td>${[...c.behaviour_flags, ...c.health_issues].map(k => esc(labels[k] || k)).join('<br>') || '—'}${c.vet_visit ? '<br>🩺 Vet visit' : ''}</td>
          <td>${esc(c.notes || '')}</td></tr>`).join('')}
        </tbody>
      </table>
      <p class="care-note">A = appetite, E = energy, M = mood, S = sleep, So = social (1 poor – 5 excellent)</p>` : ''}`;
}
