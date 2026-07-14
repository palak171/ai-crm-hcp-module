import { createAsyncThunk, createSlice } from "@reduxjs/toolkit";

import { api } from "../api/client";

export const fetchHcps = createAsyncThunk("hcps/fetchAll", async () => {
  return api.listHcps();
});

const hcpsSlice = createSlice({
  name: "hcps",
  initialState: {
    items: [],
    selectedId: null,
    status: "idle",
    error: null,
  },
  reducers: {
    selectHcp(state, action) {
      state.selectedId = action.payload;
    },
  },
  extraReducers: (builder) => {
    builder
      .addCase(fetchHcps.pending, (state) => {
        state.status = "loading";
      })
      .addCase(fetchHcps.fulfilled, (state, action) => {
        state.status = "succeeded";
        state.items = action.payload;
        if (!state.selectedId && action.payload.length > 0) {
          state.selectedId = action.payload[0].id;
        }
      })
      .addCase(fetchHcps.rejected, (state, action) => {
        state.status = "failed";
        state.error = action.error.message;
      });
  },
});

export const { selectHcp } = hcpsSlice.actions;
export default hcpsSlice.reducer;
