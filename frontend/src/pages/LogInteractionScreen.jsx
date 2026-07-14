import { useEffect } from "react";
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
    <div className="screen-layout">
      <HcpSelector />
      <div className="split-panel">
        <div className="split-panel__pane">
          <InteractionForm />
        </div>
        <div className="split-panel__pane">
          <ChatPanel />
        </div>
      </div>
      <InteractionHistory />
    </div>
  );
}
