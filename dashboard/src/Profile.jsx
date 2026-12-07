import { useEffect, useState } from 'react';
import { api } from './api.js';
import { Icon } from './icons.jsx';

/** Edit the signed-in user's contact details and password. */
export default function Profile({ user, onClose, onUpdated }) {
  const [name, setName] = useState(user.name);
  const [email, setEmail] = useState(user.email);
  const [contactMsg, setContactMsg] = useState(null);
  const [contactBusy, setContactBusy] = useState(false);
  const [cur, setCur] = useState('');
  const [nw, setNw] = useState('');
  const [again, setAgain] = useState('');
  const [msg, setMsg] = useState(null);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    const key = (e) => e.key === 'Escape' && onClose();
    window.addEventListener('keydown', key);
    return () => window.removeEventListener('keydown', key);
  }, [onClose]);

  async function saveContact(e) {
    e.preventDefault();
    setContactBusy(true);
    setContactMsg(null);
    try {
      const result = await api('/auth/profile', { method: 'PATCH', body: { name, email } });
      onUpdated(result.user);
      setName(result.user.name);
      setEmail(result.user.email);
      setContactMsg({ text: 'Your contact information has been updated.', good: true });
    } catch (err) {
      setContactMsg({ text: err.message });
    } finally {
      setContactBusy(false);
    }
  }

  async function submit(e) {
    e.preventDefault();
    if (nw !== again) { setMsg({ text: 'The two new passwords do not match.' }); return; }
    setBusy(true); setMsg(null);
    try {
      await api('/auth/change-password', { method: 'POST', body: { current_password: cur, new_password: nw } });
      setMsg({ text: 'Password changed. Use the new one next time you log in.', good: true });
      setCur(''); setNw(''); setAgain('');
    } catch (err) { setMsg({ text: err.message }); }
    finally { setBusy(false); }
  }

  return (
    <div className="overlay" onClick={onClose}>
      <div className="card modal profile-modal" role="dialog" aria-modal="true" aria-label="Update contact information" onClick={(e) => e.stopPropagation()}>
        <div className="chead"><h2><Icon name="userEdit" /> Update contact info</h2><button className="btn ghost small" onClick={onClose}>Close</button></div>
        <div className="profile-layout">
          <section className="profile-summary" aria-label="Account summary">
            <span className="profile-avatar">{user.name.trim().charAt(0).toUpperCase()}</span>
            <h3>{user.name}</h3>
            <p>{user.role === 'HOD' ? 'Head of Department' : 'Lecturer'}</p>
            <div className="profile-summary-email">{user.email}</div>
          </section>
          <div className="profile-forms">
            <section className="profile-section">
              <h3><span className="profile-section-icon"><Icon name="card" /></span>Contact details</h3>
              <form className="panelform" onSubmit={saveContact}>
                <label className="field">Full name<input value={name} onChange={(e) => setName(e.target.value)} required maxLength={120} autoComplete="name" /></label>
                <label className="field">Email address<input type="email" value={email} onChange={(e) => setEmail(e.target.value)} required maxLength={254} autoComplete="email" /></label>
                {contactMsg && <div className={`msg ${contactMsg.good ? 'good' : 'err'}`} role="status">{contactMsg.text}</div>}
                <div className="row"><button className="btn" disabled={contactBusy}>{contactBusy ? 'Saving\u2026' : 'Save contact info'}</button></div>
              </form>
            </section>
            <section className="profile-section">
              <h3><span className="profile-section-icon"><Icon name="sliders" /></span>Change password</h3>
              <form className="panelform" onSubmit={submit}>
                <label className="field">Current password<input type="password" value={cur} onChange={(e) => setCur(e.target.value)} required autoComplete="current-password" /></label>
                <label className="field">New password (8 or more characters)<input type="password" value={nw} onChange={(e) => setNw(e.target.value)} required minLength={8} autoComplete="new-password" /></label>
                <label className="field">Repeat the new password<input type="password" value={again} onChange={(e) => setAgain(e.target.value)} required minLength={8} autoComplete="new-password" /></label>
                {msg && <div className={`msg ${msg.good ? 'good' : 'err'}`} role="status">{msg.text}</div>}
                <div className="row"><button className="btn" disabled={busy}>{busy ? 'Saving\u2026' : 'Change password'}</button></div>
              </form>
            </section>
          </div>
        </div>
      </div>
    </div>
  );
}
