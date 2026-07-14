import { createSlice, createAsyncThunk } from '@reduxjs/toolkit';
import { getHCPs } from '../api/api';

export const fetchHCPs = createAsyncThunk('hcps/fetchHCPs', async () => {
  return await getHCPs();
});

const hcpsSlice = createSlice({
  name: 'hcps',
  initialState: {
    list: [],
    selectedHcpId: null,
    status: 'idle',
  },
  reducers: {
    setSelectedHcp: (state, action) => {
      state.selectedHcpId = action.payload;
    },
  },
  extraReducers: (builder) => {
    builder
      .addCase(fetchHCPs.pending, (state) => {
        state.status = 'loading';
      })
      .addCase(fetchHCPs.fulfilled, (state, action) => {
        state.status = 'succeeded';
        state.list = action.payload;
        if (!state.selectedHcpId && action.payload.length > 0) {
          state.selectedHcpId = action.payload[0].id;
        }
      })
      .addCase(fetchHCPs.rejected, (state) => {
        state.status = 'failed';
      });
  },
});

export const { setSelectedHcp } = hcpsSlice.actions;
export default hcpsSlice.reducer;
