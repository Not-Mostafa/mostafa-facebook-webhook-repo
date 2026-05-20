import React, { useEffect, useState } from "react";
import { Activity, Database, RefreshCcw, Send, Server } from "lucide-react";
import { createRoot } from "react-dom/client";
import "./style.css";

const API_BASE = import.meta.env.VITE_API_BASE_URL || "http://localhost:8000";

function Card({ title, icon, children }) {
  return (
    <div className="card">
      <div className="card-title">{icon}{title}</div>
      {children}
    </div>
  );
}

function App() {
  const [events, setEvents] = useState([]);
  const [selected, setSelected] = useState(null);
  const [status, setStatus] = useState("Ready");
  const [pageId, setPageId] = useState("");
  const [feed, setFeed] = useState(null);

  async function loadEvents() {
    setStatus("Loading events...");
    const res = await fetch(`${API_BASE}/api/events?limit=50`);
    const data = await res.json();
    setEvents(data);
    setStatus("Events loaded");
  }

  async function openEvent(id) {
    setStatus(`Opening event ${id}...`);
    const res = await fetch(`${API_BASE}/api/events/${id}`);
    const data = await res.json();
    setSelected(data);
    setStatus(`Event ${id} opened`);
  }

  async function createTestEvent() {
    setStatus("Creating test webhook event...");
    const res = await fetch(`${API_BASE}/api/test-webhook`, { method: "POST" });
    const data = await res.json();
    setStatus(`Test event saved: ${data.event_id}`);
    await loadEvents();
  }

  async function forwardAgain(id) {
    setStatus(`Forwarding event ${id} again...`);
    const res = await fetch(`${API_BASE}/api/events/${id}/forward-again`, { method: "POST" });
    const data = await res.json();
    setStatus(`Forward result: ${JSON.stringify(data).slice(0, 120)}`);
    await loadEvents();
  }

  async function loadPageFeed() {
    if (!pageId) return setStatus("Write Page ID first.");
    setStatus("Calling Graph API page feed...");
    const res = await fetch(`${API_BASE}/api/graph/pages/${pageId}/feed?limit=10`);
    const data = await res.json();
    setFeed(data);
    setStatus("Graph API response received");
  }

  useEffect(() => { loadEvents(); }, []);

  return (
    <main className="page">
      <header className="hero">
        <div>
          <h1>Mostafa Facebook Webhook Dashboard</h1>
          <p>Live local database viewer, forwarding tester, and Graph API helper.</p>
        </div>
        <button onClick={loadEvents}><RefreshCcw size={18}/> Refresh</button>
      </header>

      <div className="status">Status: {status}</div>

      <section className="grid">
        <Card title="Webhook Events" icon={<Database size={20}/> }>
          <button className="secondary" onClick={createTestEvent}><Activity size={16}/> Create Local Test Event</button>
          <div className="table-wrap">
            <table>
              <thead><tr><th>ID</th><th>Time</th><th>Field</th><th>Type</th><th>Forwarded</th><th>Action</th></tr></thead>
              <tbody>
                {events.map(e => (
                  <tr key={e.id}>
                    <td>{e.id}</td>
                    <td>{e.received_at}</td>
                    <td>{e.field_name || "-"}</td>
                    <td>{e.event_type || "-"}</td>
                    <td>{e.forwarded ? "Yes" : "No"}</td>
                    <td><button onClick={() => openEvent(e.id)}>Open</button></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Card>

        <Card title="Selected Event Raw JSON" icon={<Server size={20}/> }>
          {selected ? (
            <>
              <button className="secondary" onClick={() => forwardAgain(selected.id)}><Send size={16}/> Forward Again</button>
              <pre>{JSON.stringify(selected.raw_json, null, 2)}</pre>
            </>
          ) : <p>Select an event to view full webhook JSON.</p>}
        </Card>
      </section>

      <section className="grid single">
        <Card title="Graph API Helper" icon={<Activity size={20}/> }>
          <p>Use this after adding a valid Page Access Token in the backend .env.</p>
          <div className="form-row">
            <input placeholder="Facebook Page ID" value={pageId} onChange={e => setPageId(e.target.value)} />
            <button onClick={loadPageFeed}>Get Page Feed</button>
          </div>
          {feed && <pre>{JSON.stringify(feed, null, 2)}</pre>}
        </Card>
      </section>
    </main>
  );
}

createRoot(document.getElementById("root")).render(<App />);
