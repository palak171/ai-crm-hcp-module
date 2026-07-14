import { createAsyncThunk, createSlice } from "@reduxjs/toolkit";

import { api } from "../api/client";

function makeThreadId() {
  return `thread-${Math.random().toString(36).slice(2)}-${Date.now()}`;
}

export const sendMessage = createAsyncThunk(
  "chat/sendMessage",
  async (message, { getState }) => {
    const { threadId } = getState().chat;
    const response = await api.sendChatMessage(threadId, message);
    return response;
  }
);

const chatSlice = createSlice({
  name: "chat",
  initialState: {
    threadId: makeThreadId(),
    messages: [],
    status: "idle",
    error: null,
  },
  reducers: {
    resetThread(state) {
      state.threadId = makeThreadId();
      state.messages = [];
      state.status = "idle";
      state.error = null;
    },
  },
  extraReducers: (builder) => {
    builder
      .addCase(sendMessage.pending, (state, action) => {
        state.status = "loading";
        state.messages.push({ role: "user", content: action.meta.arg });
      })
      .addCase(sendMessage.fulfilled, (state, action) => {
        state.status = "succeeded";
        state.messages.push({
          role: "assistant",
          content: action.payload.reply,
          toolCalls: action.payload.tool_calls,
        });
      })
      .addCase(sendMessage.rejected, (state, action) => {
        state.status = "failed";
        state.error = action.error.message;
        state.messages.push({
          role: "assistant",
          content: `Something went wrong: ${action.error.message}`,
          toolCalls: [],
          isError: true,
        });
      });
  },
});

export const { resetThread } = chatSlice.actions;
export default chatSlice.reducer;
