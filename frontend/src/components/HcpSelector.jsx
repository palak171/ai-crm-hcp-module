import { useDispatch, useSelector } from "react-redux";

import { selectHcp } from "../store/hcpsSlice";

export default function HcpSelector() {
  const dispatch = useDispatch();
  const { items, selectedId, status } = useSelector((s) => s.hcps);

  return (
    <div className="card">
      <h2>Healthcare Professionals</h2>
      {status === "loading" && <div className="empty-state">Loading HCPs…</div>}
      {status === "failed" && (
        <div className="empty-state">Could not load HCPs. Is the backend running?</div>
      )}
      <ul className="hcp-list">
        {items.map((hcp) => (
          <li key={hcp.id}>
            <button
              type="button"
              className={hcp.id === selectedId ? "active" : ""}
              onClick={() => dispatch(selectHcp(hcp.id))}
            >
              <span className="hcp-name">{hcp.name}</span>
              <span className="hcp-meta">
                {hcp.specialty} · {hcp.institution}
              </span>
            </button>
          </li>
        ))}
      </ul>
    </div>
  );
}
