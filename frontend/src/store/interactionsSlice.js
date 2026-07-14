import { createSlice, createAsyncThunk } from '@reduxjs/toolkit';
import { getHCPInteractions, createInteraction, updateInteraction } from '../api/api';

export const fetchInteractionsForHcp = createAsyncThunk(
  'interactions/fetchForHcp',
  async (hcpId) => {
    const data = await getHCPInteractions(hcpId);
    return { hcpId, data };
  }
);

export const submitInteraction = createAsyncThunk(
  'interactions/submit',
  async (payload) => {
    return await createInteraction(payload);
  }
);

export const editInteraction = createAsyncThunk(
  'interactions/edit',
  async ({ id, payload }) => {
    return await updateInteraction(id, payload);
  }
);

const interactionsSlice = createSlice({
  name: 'interactions',
  initialState: {
    byHcp: {},        // { [hcpId]: Interaction[] }
    status: 'idle',
    lastCreated: null,
    submitError: null,
  },
  reducers: {},
  extraReducers: (builder) => {
    builder
      .addCase(fetchInteractionsForHcp.fulfilled, (state, action) => {
        state.byHcp[action.payload.hcpId] = action.payload.data;
      })
      .addCase(submitInteraction.pending, (state) => {
        state.status = 'submitting';
        state.submitError = null;
      })
      .addCase(submitInteraction.fulfilled, (state, action) => {
        state.status = 'succeeded';
        state.lastCreated = action.payload;
        const hcpId = action.payload.hcp_id;
        if (!state.byHcp[hcpId]) state.byHcp[hcpId] = [];
        state.byHcp[hcpId].unshift(action.payload);
      })
      .addCase(submitInteraction.rejected, (state, action) => {
        state.status = 'failed';
        state.submitError = action.error.message;
      })
      .addCase(editInteraction.fulfilled, (state, action) => {
        const hcpId = action.payload.hcp_id;
        const list = state.byHcp[hcpId] || [];
        const idx = list.findIndex((i) => i.id === action.payload.id);
        if (idx !== -1) list[idx] = action.payload;
      });
  },
});

export default interactionsSlice.reducer;
