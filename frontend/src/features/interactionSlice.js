import { createAsyncThunk, createSlice } from "@reduxjs/toolkit";

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || "http://localhost:8000";

const emptyInteraction = {
  hcp_name: null,
  interaction_type: null,
  date: null,
  time: null,
  attendees: [],
  topics_discussed: [],
  materials_shared: [],
  samples_distributed: [],
  hcp_sentiment: null,
  outcomes: [],
  follow_up_actions: [],
  summary: null,
};

async function requestJson(path, options) {
  const response = await fetch(`${API_BASE_URL}${path}`, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });

  if (!response.ok) {
    let detail = "Request failed";
    try {
      const body = await response.json();
      detail = body.detail || detail;
    } catch {
      detail = response.statusText || detail;
    }
    throw new Error(detail);
  }

  return response.json();
}

export const fetchInteraction = createAsyncThunk("interaction/fetch", async () => {
  return requestJson("/interaction");
});

export const sendChatMessage = createAsyncThunk("interaction/chat", async (message) => {
  return requestJson("/chat", {
    method: "POST",
    body: JSON.stringify({ message }),
  });
});

const interactionSlice = createSlice({
  name: "interaction",
  initialState: {
    data: emptyInteraction,
    conversation: [],
    isLoading: false,
    isSending: false,
    error: null,
    lastToolName: null,
  },
  reducers: {},
  extraReducers: (builder) => {
    builder
      .addCase(fetchInteraction.pending, (state) => {
        state.isLoading = true;
        state.error = null;
      })
      .addCase(fetchInteraction.fulfilled, (state, action) => {
        state.isLoading = false;
        state.data = action.payload.interaction || emptyInteraction;
        state.conversation = action.payload.conversation || [];
      })
      .addCase(fetchInteraction.rejected, (state, action) => {
        state.isLoading = false;
        state.error = action.error.message;
      })
      .addCase(sendChatMessage.pending, (state) => {
        state.isSending = true;
        state.error = null;
      })
      .addCase(sendChatMessage.fulfilled, (state, action) => {
        state.isSending = false;
        state.data = action.payload.interaction || emptyInteraction;
        state.conversation = action.payload.conversation || [];
        state.lastToolName = action.payload.tool_name || null;
      })
      .addCase(sendChatMessage.rejected, (state, action) => {
        state.isSending = false;
        state.error = action.error.message;
      });
  },
});

export default interactionSlice.reducer;

