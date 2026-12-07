import { useCallback, useEffect, useState } from 'react';
import { api } from '../api.js';

const DAY_MS = 86400000;
const startOf = (slot) => new Date(`${slot.slot_date}T${slot.start_time}`);
const endOf = (slot) => new Date(`${slot.slot_date}T${slot.end_time}`);

function dayLabel(isoDate) {
  const date = new Date(`${isoDate}T00:00:00`);
  const today = new Date();
  today.setHours(0, 0, 0, 0);
  const diff = Math.round((date - today) / DAY_MS);
  if (diff === 0) return 'Today';
  if (diff === 1) return 'Tomorrow';
  if (diff === -1) return 'Yesterday';
  return date.toLocaleDateString([], { weekday: 'long', day: 'numeric', month: 'short' });
}

function weekLabel() {
  const today = new Date();
  const monday = new Date(today);
  monday.setDate(today.getDate() - ((today.getDay() + 6) % 7));
  const sunday = new Date(monday);
  sunday.setDate(monday.getDate() + 6);
  const format = (date) => date.toLocaleDateString([], { day: 'numeric', month: 'short' });
  return `${format(monday)} – ${format(sunday)}`;
}

function statusOf(slot, now) {
  const verified = slot.verification_status === 'VERIFIED';
  const started = startOf(slot) <= now;
  const ended = endOf(slot) <= now;

  if (verified) {
    return { label: ended ? 'Completed · checked in' : started ? 'Checked in · in progress' : 'Verified', tone: 'ok' };
  }
  if (ended) return { label: 'Completed · not verified', tone: 'warn' };
  if (started) return { label: 'In progress · check-in pending', tone: 'warn' };
  return { label: 'Upcoming', tone: 'free' };
}

export default function MyLectures() {
  const [slots, setSlots] = useState(null);
  const [error, setError] = useState('');
  const [refreshing, setRefreshing] = useState(false);

  const load = useCallback(async () => {
    setRefreshing(true);
    try {
      setSlots(await api('/me/lectures'));
      setError('');
    } catch (e) {
      setError(e.message);
    } finally {
      setRefreshing(false);
    }
  }, []);

  useEffect(() => {
    load();
    const timer = setInterval(load, 60000);
    return () => clearInterval(timer);
  }, [load]);

  const now = new Date();
  const groups = [];
  (slots || []).forEach((slot) => {
    const group = groups[groups.length - 1];
    if (group && group.date === slot.slot_date) group.slots.push(slot);
    else groups.push({ date: slot.slot_date, slots: [slot] });
  });
  const verifiedCount = (slots || []).filter((slot) => slot.verification_status === 'VERIFIED').length;
  const completedCount = (slots || []).filter((slot) => endOf(slot) <= now).length;

  return (
    <section className="panel">
      <div className="chead">
        <div>
          <h2>My lectures this week</h2>
          <p className="muted small">{weekLabel()} · All scheduled lectures, including completed ones.</p>
        </div>
        <button type="button" className="btn ghost small" onClick={load} disabled={refreshing}>
          {refreshing ? 'Refreshing…' : 'Refresh'}
        </button>
      </div>
      {slots && slots.length > 0 && (
        <div className="lecture-summary muted small">
          {slots.length} scheduled · {verifiedCount} checked in · {completedCount} completed
        </div>
      )}
      {error && <div className="msg err" role="alert">{error}</div>}
      {!slots && !error ? <div className="empty">Loading your lectures…</div>
        : slots && slots.length === 0 ? <div className="empty">No lectures are booked for you this week.</div>
          : slots && (
            <div className="mine">
              {groups.map((group) => (
                <div key={group.date} className="mday">
                  <div className="mdate">{dayLabel(group.date)}</div>
                  {group.slots.map((slot) => {
                    const status = statusOf(slot, now);
                    return (
                      <div key={slot.id} className={`mrow${status.label.includes('in progress') ? ' live' : ''}${status.label.startsWith('Completed') ? ' completed' : ''}`}>
                        <span className="mtime">{slot.start_time.slice(0, 5)}<i>{slot.end_time.slice(0, 5)}</i></span>
                        <div className="mmain">
                          <b>{slot.course_label || 'Lecture'}</b>
                          <span className="muted small">
                            {slot.room_code}{slot.room_name && slot.room_name !== slot.room_code ? ` · ${slot.room_name}` : ''}
                          </span>
                        </div>
                        <span className="mpills">
                          <span className={`pill ${status.tone}`}>{status.label}</span>
                        </span>
                      </div>
                    );
                  })}
                </div>
              ))}
            </div>
          )}
    </section>
  );
}
