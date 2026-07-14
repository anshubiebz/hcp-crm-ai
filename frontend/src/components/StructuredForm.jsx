import React, { useState } from 'react';
import { useDispatch, useSelector } from 'react-redux';
import { submitInteraction } from '../store/interactionsSlice';

const emptyForm = {
  interaction_type: 'Visit',
  products_discussed: '',
  topics: '',
  sentiment: 'Neutral',
  samples_distributed: '',
  materials_shared: '',
  next_steps: '',
  raw_notes: '',
};

export default function StructuredForm() {
  const dispatch = useDispatch();
  const selectedHcpId = useSelector((s) => s.hcps.selectedHcpId);
  const status = useSelector((s) => s.interactions.status);
  const [form, setForm] = useState(emptyForm);
  const [useAiAssist, setUseAiAssist] = useState(true);

  const handleChange = (field) => (e) => setForm({ ...form, [field]: e.target.value });

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!selectedHcpId) return;
    const payload = { hcp_id: selectedHcpId, ...form, source: 'form' };
    if (!useAiAssist) delete payload.raw_notes; // pure manual entry, skip AI extraction
    await dispatch(submitInteraction(payload));
    setForm(emptyForm);
  };

  return (
    <form onSubmit={handleSubmit}>
      <label>
        <input
          type="checkbox"
          checked={useAiAssist}
          onChange={(e) => setUseAiAssist(e.target.checked)}
          style={{ width: 'auto', marginRight: 6 }}
        />
        Let AI auto-fill fields from free-text notes below
      </label>

      {useAiAssist && (
        <>
          <label htmlFor="raw_notes">Quick notes (AI will extract structured fields)</label>
          <textarea
            id="raw_notes"
            placeholder="e.g. Met Dr. Rao, discussed CardioX 10mg, she seemed positive and wants samples next visit..."
            value={form.raw_notes}
            onChange={handleChange('raw_notes')}
          />
        </>
      )}

      <div className="form-row">
        <div>
          <label htmlFor="interaction_type">Interaction Type</label>
          <select id="interaction_type" value={form.interaction_type} onChange={handleChange('interaction_type')}>
            <option>Visit</option>
            <option>Call</option>
            <option>Email</option>
            <option>Conference</option>
          </select>
        </div>
        <div>
          <label htmlFor="sentiment">HCP Sentiment</label>
          <select id="sentiment" value={form.sentiment} onChange={handleChange('sentiment')}>
            <option>Positive</option>
            <option>Neutral</option>
            <option>Negative</option>
          </select>
        </div>
      </div>

      <label htmlFor="products_discussed">Products Discussed</label>
      <input
        id="products_discussed"
        placeholder="e.g. CardioX 10mg, CardioX XR"
        value={form.products_discussed}
        onChange={handleChange('products_discussed')}
      />

      <label htmlFor="topics">Topics / Notes</label>
      <textarea id="topics" value={form.topics} onChange={handleChange('topics')} />

      <div className="form-row">
        <div>
          <label htmlFor="samples_distributed">Samples Distributed</label>
          <input
            id="samples_distributed"
            value={form.samples_distributed}
            onChange={handleChange('samples_distributed')}
          />
        </div>
        <div>
          <label htmlFor="materials_shared">Materials Shared</label>
          <input id="materials_shared" value={form.materials_shared} onChange={handleChange('materials_shared')} />
        </div>
      </div>

      <label htmlFor="next_steps">Next Steps</label>
      <textarea id="next_steps" value={form.next_steps} onChange={handleChange('next_steps')} />

      <button className="primary" type="submit" disabled={status === 'submitting' || !selectedHcpId}>
        {status === 'submitting' ? 'Saving...' : 'Log Interaction'}
      </button>
    </form>
  );
}
