import { useCallback, useEffect, useState } from 'react';
import { api } from '../api.js';

const TITLE = {
  SWIPE_IN_AUTHORIZED: 'Authorized check-in',
  SWIPE_IN_UNAUTHORIZED: 'Unauthorized check-in',
  SWIPE_OUT: 'Signed out',
  AUTO_CLOSED: 'Session auto-closed',
};
const TONE = {
  AUTHORIZED: 'ok',
  UNAUTHORIZED: 'warn',
  SIGNED_OUT: 'free',
  INFO: 'off',
};

export default function MyCheckIns() {
  const [items, setItems] = useState(null);
  const [error, setError] = useState('');
  const [refreshing, setRefreshing] = useState(false);

  const load = useCallback(async () => {
    setRefreshing(true);
    try {
      setItems(await api('/me/activity?limit=50'));
      setError('');
    } catch (e) {
      setError(e.message);
    } finally {
      setRefreshing(false);
    }
  }, []);

  useEffect(() => { load(); }, [load]);

  return (
    <section className="panel">
      <div className="chead">
        <div>
          <h2>My recent check-ins</h2>
          <p className="muted small">Your card activity from the last 7 days.</p>
        </div>
        <button type="button" className="btn ghost small" onClick={load} disabled={refreshing}>
          {refreshing ? 'Refreshing…' : 'Refresh'}
        </button>
      </div>
      {error && <div className="msg err" role="alert">{error}</div>}
      {!items && !error ? <div className="empty">Loading check-in history…</div>
        : items && items.length === 0 ? <div className="empty">No check-ins recorded in the last 7 days.</div>
          : items && (
            <ul className="my-events">
              {items.map((event) => (
                <li key={event.id}>
                  <div>
                    <b>{TITLE[event.event_type] || event.event_type.replace(/_/g, ' ')}</b>
                    <span className="muted small">
                      {event.room || 'Room unavailable'}
                      {event.details ? ` · ${event.details}` : ''}
                      {event.synced_late ? ' · uploaded later' : ''}
                    </span>
                  </div>
                  <span className="my-event-right">
                    <span className={`pill ${TONE[event.result] || 'off'}`}>{event.result.toLowerCase()}</span>
                    <time>{new Date(event.event_time).toLocaleString()}</time>
                  </span>
                </li>
              ))}
            </ul>
          )}
    </section>
  );
}
