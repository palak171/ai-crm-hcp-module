import { useEffect, useState } from "react";
import { useDispatch, useSelector } from "react-redux";

import {
  createInteraction,
  stopEditing,
  updateInteraction,
} from "../store/interactionsSlice";

const CHANNELS = ["visit", "call", "email", "conference", "virtual_meeting"];
const SENTIMENTS = ["positive", "neutral", "negative"];

const emptyForm = {
  interaction_date: new Date().toISOString().slice(0, 10),
  channel: "visit",
  topics_discussed: "",
  products_discussed: "",
  samples_dropped: "",
  materials_shared: "",
  sentiment: "neutral",
  next_best_action: "",
  follow_up_date: "",
};

function toCsv(list) {
  return (list || []).join(", ");
}

function fromCsv(value) {
  return value
    .split(",")
    .map((v) => v.trim())
    .filter(Boolean);
}

export default function InteractionForm() {
  const dispatch = useDispatch();
  const selectedHcpId = useSelector((s) => s.hcps.selectedId);
  const { editingId, items } = useSelector((s) => s.interactions);
  const [form, setForm] = useState(emptyForm);
  const [submitting, setSubmitting] = useState(false);

  const editingInteraction = items.find((i) => i.id === editingId);

  useEffect(() => {
    if (editingInteraction) {
      setForm({
        interaction_date: editingInteraction.interaction_date,
        channel: editingInteraction.channel,
        topics_discussed: editingInteraction.topics_discussed || "",
        products_discussed: toCsv(editingInteraction.products_discussed),
        samples_dropped: toCsv(editingInteraction.samples_dropped),
        materials_shared: toCsv(editingInteraction.materials_shared),
        sentiment: editingInteraction.sentiment,
        next_best_action: editingInteraction.next_best_action || "",
        follow_up_date: editingInteraction.follow_up_date || "",
      });
    } else {
      setForm(emptyForm);
    }
  }, [editingId]); // eslint-disable-line react-hooks/exhaustive-deps

  function update(field, value) {
    setForm((f) => ({ ...f, [field]: value }));
  }

  async function handleSubmit(e) {
    e.preventDefault();
    if (!selectedHcpId) return;
    setSubmitting(true);
    const payload = {
      hcp_id: selectedHcpId,
      interaction_date: form.interaction_date,
      channel: form.channel,
      topics_discussed: form.topics_discussed || null,
      products_discussed: fromCsv(form.products_discussed),
      samples_dropped: fromCsv(form.samples_dropped),
      materials_shared: fromCsv(form.materials_shared),
      sentiment: form.sentiment,
      next_best_action: form.next_best_action || null,
      follow_up_date: form.follow_up_date || null,
    };
    try {
      if (editingId) {
        await dispatch(updateInteraction({ id: editingId, payload })).unwrap();
      } else {
        await dispatch(createInteraction(payload)).unwrap();
        setForm(emptyForm);
      }
    } finally {
      setSubmitting(false);
    }
  }

  function handleCancelEdit() {
    dispatch(stopEditing());
  }

  if (!selectedHcpId) {
    return (
      <div className="card">
        <h2>Log Interaction</h2>
        <div className="empty-state">Select an HCP to log an interaction.</div>
      </div>
    );
  }

  return (
    <div className="card">
      <h2>{editingId ? "Edit Interaction" : "Log Interaction — Structured Form"}</h2>
      <form onSubmit={handleSubmit}>
        <div className="form-grid">
          <label>
            Date
            <input
              type="date"
              value={form.interaction_date}
              onChange={(e) => update("interaction_date", e.target.value)}
              required
            />
          </label>
          <label>
            Channel
            <select
              value={form.channel}
              onChange={(e) => update("channel", e.target.value)}
            >
              {CHANNELS.map((c) => (
                <option key={c} value={c}>
                  {c.replace("_", " ")}
                </option>
              ))}
            </select>
          </label>

          <label className="full">
            Topics discussed
            <textarea
              value={form.topics_discussed}
              onChange={(e) => update("topics_discussed", e.target.value)}
              placeholder="What was discussed during this interaction?"
            />
          </label>

          <label>
            Products discussed (comma-separated)
            <input
              type="text"
              value={form.products_discussed}
              onChange={(e) => update("products_discussed", e.target.value)}
              placeholder="Product A, Product B"
            />
          </label>
          <label>
            Samples dropped (comma-separated)
            <input
              type="text"
              value={form.samples_dropped}
              onChange={(e) => update("samples_dropped", e.target.value)}
              placeholder="Product A x2"
            />
          </label>

          <label>
            Materials shared (comma-separated)
            <input
              type="text"
              value={form.materials_shared}
              onChange={(e) => update("materials_shared", e.target.value)}
              placeholder="Brochure, Clinical study reprint"
            />
          </label>
          <label>
            Sentiment
            <select
              value={form.sentiment}
              onChange={(e) => update("sentiment", e.target.value)}
            >
              {SENTIMENTS.map((s) => (
                <option key={s} value={s}>
                  {s}
                </option>
              ))}
            </select>
          </label>

          <label>
            Next best action
            <input
              type="text"
              value={form.next_best_action}
              onChange={(e) => update("next_best_action", e.target.value)}
              placeholder="e.g. Follow up with dosing study"
            />
          </label>
          <label>
            Follow-up date
            <input
              type="date"
              value={form.follow_up_date}
              onChange={(e) => update("follow_up_date", e.target.value)}
            />
          </label>
        </div>

        <div className="form-actions">
          <button type="submit" className="btn" disabled={submitting}>
            {editingId ? "Save changes" : "Log interaction"}
          </button>
          {editingId && (
            <button type="button" className="btn secondary" onClick={handleCancelEdit}>
              Cancel
            </button>
          )}
        </div>
      </form>
    </div>
  );
}
