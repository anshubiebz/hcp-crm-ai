import { createSlice, createAsyncThunk } from '@reduxjs/toolkit';
import { sendChatMessage } from '../api/api';

export const sendMessage = createAsyncThunk(
  'chat/sendMessage',
  async ({ sessionId, message, hcpId }) => {
    return await sendChatMessage({ session_id: sessionId, message, hcp_id: hcpId });
  }
);

const sessionId = `session-${Math.random().toString(36).slice(2)}-${Date.now()}`;

const chatSlice = createSlice({
  name: 'chat',
  initialState: {
    sessionId,
    messages: [
      {
        role: 'assistant',
        content:
          "Hi! Tell me about a visit, call, or email you just had with an HCP and I'll log it. " +
          'You can also ask me for their history or talking points for next time.',
      },
    ],
    lastToolCalls: [],
    status: 'idle',
  },
  reducers: {},
  extraReducers: (builder) => {
    builder
      .addCase(sendMessage.pending, (state, action) => {
        state.status = 'loading';
        state.messages.push({ role: 'user', content: action.meta.arg.message });
      })
      .addCase(sendMessage.fulfilled, (state, action) => {
        state.status = 'succeeded';
        state.messages.push({ role: 'assistant', content: action.payload.reply });
        state.lastToolCalls = action.payload.tool_calls || [];
      })
      .addCase(sendMessage.rejected, (state) => {
        state.status = 'failed';
        state.messages.push({
          role: 'assistant',
          content: 'Sorry, something went wrong reaching the agent. Please try again.',
        });
      });
  },
});

export default chatSlice.reducer;
