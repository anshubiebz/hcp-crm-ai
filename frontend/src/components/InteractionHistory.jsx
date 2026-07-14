import React, { useEffect } from 'react';
import { useDispatch, useSelector } from 'react-redux';
import { fetchInteractionsForHcp } from '../store/interactionsSlice';

export default function InteractionHistory() {
  const dispatch = useDispatch();
  const selectedHcpId = useSelector((s) => s.hcps.selectedHcpId);
  const byHcp = useSelector((s) => s.interactions.byHcp);
  const interactions = byHcp[selectedHcpId] || [];

  useEffect(() => {
    if (selectedHcpId) dispatch(fetchInteractionsForHcp(selectedHcpId));
  }, [selectedHcpId, dispatch]);

  if (!selectedHcpId) return null;

  return (
    <div className="card">
      <div className="section-title">Interaction History</div>
      {interactions.length === 0 && <p className="helper-text">No interactions logged yet for this HCP.</p>}
      {interactions.map((i) => (
        <div className="interaction-item" key={i.id}>
          <div className="interaction-meta">
            {new Date(i.interaction_date).toLocaleString()} &middot; {i.interaction_type} &middot; via {i.source}
            {i.sentiment && <span className={`badge ${i.sentiment}`} style={{ marginLeft: 8 }}>{i.sentiment}</span>}
          </div>
          <div>
            <strong>{i.ai_summary || i.topics || 'No summary'}</strong>
          </div>
          {i.products_discussed && <div className="helper-text">Products: {i.products_discussed}</div>}
          {i.next_steps && <div className="helper-text">Next steps: {i.next_steps}</div>}
        </div>
      ))}
    </div>
  );
}
