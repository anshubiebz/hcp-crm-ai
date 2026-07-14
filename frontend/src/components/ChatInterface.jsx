import React, { useEffect, useRef, useState } from 'react';
import { useDispatch, useSelector } from 'react-redux';
import { sendMessage } from '../store/chatSlice';
import { fetchInteractionsForHcp } from '../store/interactionsSlice';

export default function ChatInterface() {
  const dispatch = useDispatch();
  const { sessionId, messages, lastToolCalls, status } = useSelector((s) => s.chat);
  const selectedHcpId = useSelector((s) => s.hcps.selectedHcpId);
  const [input, setInput] = useState('');
  const scrollRef = useRef(null);

  useEffect(() => {
    scrollRef.current?.scrollTo({ top: scrollRef.current.scrollHeight });
  }, [messages]);

  const handleSend = async () => {
    if (!input.trim()) return;
    const text = input;
    setInput('');
    await dispatch(sendMessage({ sessionId, message: text, hcpId: selectedHcpId }));
    if (selectedHcpId) dispatch(fetchInteractionsForHcp(selectedHcpId));
  };

  const handleKeyDown = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  };

  return (
    <div>
      <div className="chat-window" ref={scrollRef}>
        {messages.map((m, idx) => (
          <div key={idx} className={`chat-bubble ${m.role === 'user' ? 'user' : 'assistant'}`}>
            {m.content}
          </div>
        ))}
        {status === 'loading' && <div className="chat-bubble assistant">Thinking...</div>}
      </div>

      {lastToolCalls.length > 0 && (
        <div style={{ marginBottom: 8 }}>
          {lastToolCalls.map((t) => (
            <span key={t} className="tool-tag">
              🔧 {t}
            </span>
          ))}
        </div>
      )}

      <div className="chat-input-row">
        <textarea
          placeholder="Describe the interaction, ask for history, or request talking points..."
          value={input}
          onChange={(e) => setInput(e.target.value)}
          onKeyDown={handleKeyDown}
        />
        <button className="primary" onClick={handleSend} disabled={status === 'loading'}>
          Send
        </button>
      </div>
      <p className="helper-text">
        Try: "Met Dr. Rao today, discussed CardioX, she was very positive and wants samples" or "What's Dr. Rao's
        history?" or "Suggest talking points for Dr. Rao".
      </p>
    </div>
  );
}
