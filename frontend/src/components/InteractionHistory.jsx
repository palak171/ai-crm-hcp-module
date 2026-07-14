import { useDispatch, useSelector } from "react-redux";

import { startEditing } from "../store/interactionsSlice";

export default function InteractionHistory() {
  const dispatch = useDispatch();
  const { items, status } = useSelector((s) => s.interactions);
  const selectedHcpId = useSelector((s) => s.hcps.selectedId);

  const hcpInteractions = items.filter((i) => i.hcp_id === selectedHcpId);

  return (
    <div className="card">
      <h2>Interaction History</h2>
      {status === "loading" && <div className="empty-state">Loading…</div>}
      {status !== "loading" && hcpInteractions.length === 0 && (
        <div className="empty-state">No interactions logged yet for this HCP.</div>
      )}
      <div className="history-list">
        {hcpInteractions.map((interaction) => (
          <div className="history-item" key={interaction.id}>
            <div className="history-item__head">
              <span className="history-item__date">
                {interaction.interaction_date}
              </span>
              <span className={`badge ${interaction.sentiment}`}>
                {interaction.sentiment}
              </span>
            </div>
            <div className="tag">{interaction.channel.replace("_", " ")}</div>
            <p className="history-item__summary">
              {interaction.summary || interaction.topics_discussed}
            </p>
            {interaction.products_discussed?.length > 0 && (
              <div className="history-item__tags">
                {interaction.products_discussed.map((p) => (
                  <span className="tag" key={p}>
                    {p}
                  </span>
                ))}
              </div>
            )}
            {interaction.follow_up_date && (
              <div className="tag">Follow-up: {interaction.follow_up_date}</div>
            )}
            <button
              type="button"
              className="history-item__edit"
              onClick={() => dispatch(startEditing(interaction.id))}
            >
              Edit
            </button>
          </div>
        ))}
      </div>
    </div>
  );
}
