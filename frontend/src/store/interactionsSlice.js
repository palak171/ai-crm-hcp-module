import { createAsyncThunk, createSlice } from "@reduxjs/toolkit";

import { api } from "../api/client";

export const fetchInteractions = createAsyncThunk(
  "interactions/fetchForHcp",
  async (hcpId) => {
    return api.listInteractions(hcpId);
  }
);

export const createInteraction = createAsyncThunk(
  "interactions/create",
  async (payload) => {
    return api.createInteraction(payload);
  }
);

export const updateInteraction = createAsyncThunk(
  "interactions/update",
  async ({ id, payload }) => {
    return api.updateInteraction(id, payload);
  }
);

const interactionsSlice = createSlice({
  name: "interactions",
  initialState: {
    items: [],
    status: "idle",
    error: null,
    editingId: null,
  },
  reducers: {
    startEditing(state, action) {
      state.editingId = action.payload;
    },
    stopEditing(state) {
      state.editingId = null;
    },
  },
  extraReducers: (builder) => {
    builder
      .addCase(fetchInteractions.pending, (state) => {
        state.status = "loading";
      })
      .addCase(fetchInteractions.fulfilled, (state, action) => {
        state.status = "succeeded";
        state.items = action.payload;
      })
      .addCase(fetchInteractions.rejected, (state, action) => {
        state.status = "failed";
        state.error = action.error.message;
      })
      .addCase(createInteraction.fulfilled, (state, action) => {
        state.items.unshift(action.payload);
      })
      .addCase(updateInteraction.fulfilled, (state, action) => {
        const idx = state.items.findIndex((i) => i.id === action.payload.id);
        if (idx !== -1) state.items[idx] = action.payload;
        state.editingId = null;
      });
  },
});

export const { startEditing, stopEditing } = interactionsSlice.actions;
export default interactionsSlice.reducer;
