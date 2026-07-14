import { useEffect, useState } from "react";
import { useDispatch, useSelector } from "react-redux";

import ChatPanel from "../components/ChatPanel";
import HcpSelector from "../components/HcpSelector";
import InteractionForm from "../components/InteractionForm";
import InteractionHistory from "../components/InteractionHistory";
import { fetchHcps } from "../store/hcpsSlice";
import { fetchInteractions, stopEditing } from "../store/interactionsSlice";

export default function LogInteractionScreen() {
  const dispatch = useDispatch();
  const selectedHcpId = useSelector((s) => s.hcps.selectedId);
  const [mode, setMode] = useState("form");

  useEffect(() => {
    dispatch(fetchHcps());
  }, [dispatch]);

  useEffect(() => {
    if (selectedHcpId) {
      dispatch(fetchInteractions(selectedHcpId));
      dispatch(stopEditing());
    }
  }, [selectedHcpId, dispatch]);

  return (
    <div>
      <div className="mode-toggle">
        <button
          type="button"
          className={mode === "form" ? "active" : ""}
          onClick={() => setMode("form")}
        >
          Structured Form
        </button>
        <button
          type="button"
          className={mode === "chat" ? "active" : ""}
          onClick={() => setMode("chat")}
        >
          Chat with AI
        </button>
      </div>
      <div className="screen-layout">
        <HcpSelector />
        {mode === "form" ? <InteractionForm /> : <ChatPanel />}
        <InteractionHistory />
      </div>
    </div>
  );
}
