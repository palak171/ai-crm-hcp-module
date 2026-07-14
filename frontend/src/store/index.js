import { configureStore } from "@reduxjs/toolkit";

import chatReducer from "./chatSlice";
import hcpsReducer from "./hcpsSlice";
import interactionsReducer from "./interactionsSlice";

export const store = configureStore({
  reducer: {
    hcps: hcpsReducer,
    interactions: interactionsReducer,
    chat: chatReducer,
  },
});
