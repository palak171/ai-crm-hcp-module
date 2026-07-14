import { useEffect, useRef, useState } from "react";
import { useDispatch, useSelector } from "react-redux";

import { resetThread, sendMessage } from "../store/chatSlice";
import { fetchInteractions } from "../store/interactionsSlice";

export default function ChatPanel() {
  const dispatch = useDispatch();
  const { messages, status } = useSelector((s) => s.chat);
  const selectedHcpId = useSelector((s) => s.hcps.selectedId);
  const [draft, setDraft] = useState("");
  const scrollRef = useRef(null);
  const prevStatus = useRef(status);

  useEffect(() => {
    scrollRef.current?.scrollTo({ top: scrollRef.current.scrollHeight });
  }, [messages]);

  useEffect(() => {
    if (prevStatus.current === "loading" && status === "succeeded" && selectedHcpId) {
      dispatch(fetchInteractions(selectedHcpId));
    }
    prevStatus.current = status;
  }, [status, selectedHcpId, dispatch]);

  function handleSend(e) {
    e.preventDefault();
    const text = draft.trim();
    if (!text || status === "loading") return;
    setDraft("");
    dispatch(sendMessage(text));
  }

  return (
    <div className="card chat-panel">
      <h2>Log Interaction — Chat with AI</h2>
      <div className="chat-messages" ref={scrollRef}>
        {messages.length === 0 && (
          <div className="empty-state">
            Try: "Just met with Dr. Sarah Chen, discussed our new cardiology drug,
            she was positive and I dropped 2 samples."
          </div>
        )}
        {messages.map((m, idx) => (
          <div
            key={idx}
            className={`chat-bubble ${m.role}${m.isError ? " error" : ""}`}
          >
            {m.content}
            {m.toolCalls && m.toolCalls.length > 0 && (
              <div className="tool-trace">
                {m.toolCalls.map((tc, i) => (
                  <div className="tool-trace-item" key={i}>
                    tool: <code>{tc.tool}</code>
                    <pre>{JSON.stringify(tc.args)}</pre>
                    <pre>{tc.result}</pre>
                  </div>
                ))}
              </div>
            )}
          </div>
        ))}
        {status === "loading" && (
          <div className="chat-bubble assistant">Thinking…</div>
        )}
      </div>
      <form className="chat-input-row" onSubmit={handleSend}>
        <textarea
          value={draft}
          onChange={(e) => setDraft(e.target.value)}
          placeholder="Describe the interaction, or ask to edit/search/follow-up…"
          onKeyDown={(e) => {
            if (e.key === "Enter" && !e.shiftKey) {
              handleSend(e);
            }
          }}
        />
        <button type="submit" className="btn" disabled={status === "loading"}>
          Send
        </button>
      </form>
      <div className="chat-hint">
        <button
          type="button"
          className="history-item__edit"
          onClick={() => dispatch(resetThread())}
        >
          Start new conversation
        </button>
      </div>
    </div>
  );
}
