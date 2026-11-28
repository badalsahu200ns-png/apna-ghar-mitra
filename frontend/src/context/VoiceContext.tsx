import React, { createContext, useCallback, useContext, useEffect, useRef, useState } from "react";
import { api } from "../services/api";
import { speakNeuralText, stopSpeaking, voiceRecognitionAdapter } from "../services/voiceAdapter";
import type { AssistantResponse, VoiceState } from "../types";
import { useAuth } from "./AuthContext";
import { useToast } from "./ToastContext";

export interface ConversationMessage {
  id: string;
  role: "user" | "assistant";
  text: string;
  spokenText?: string;
  timestamp: string;
  response?: AssistantResponse;
}

interface VoiceContextValue {
  voiceState: VoiceState;
  language: string;
  setLanguage: (lang: string) => void;
  speechEnabled: boolean;
  setSpeechEnabled: (val: boolean) => void;
  speechSpeed: number;
  setSpeechSpeed: (val: number) => void;
  preferredEnVoice: string;
  setPreferredEnVoice: (voice: string) => void;
  preferredHiVoice: string;
  setPreferredHiVoice: (voice: string) => void;
  isGeneratingVoice: boolean;
  isSpeaking: boolean;
  lastSpokenReply: string;
  ttsStatusNotice: string | null;
  clearTtsNotice: () => void;
  speakReply: (text: string, voiceOverride?: string, langOverride?: string) => Promise<void>;
  stopVoicePlayback: () => void;
  replayLastReply: () => Promise<void>;
  transcript: string;
  setTranscript: (text: string) => void;
  lastCommand: string;
  recognizedLanguage: string;
  errorMessage: string | null;
  micLevel: number;
  speechSupported: boolean;
  messages: ConversationMessage[];
  activeConfirmation: AssistantResponse | null;
  startListening: () => void;
  stopListening: () => void;
  cancelListening: () => void;
  submitCommand: (text?: string) => Promise<void>;
  repeatLastCommand: () => Promise<void>;
  confirmAction: (approved: boolean, selectedSlot?: string) => Promise<AssistantResponse | null>;
  clearError: () => void;
  resetConversation: () => void;
}

const WELCOME_MSG =
  "Namaste! Main Apna Ghar Mitra hoon. Aaj aapke real estate business mein kya help karun?";

const VoiceContext = createContext<VoiceContextValue | undefined>(undefined);

const safeGetStorage = (key: string, fallback: string): string => {
  try {
    return typeof window !== "undefined" && window.localStorage ? window.localStorage.getItem(key) ?? fallback : fallback;
  } catch {
    return fallback;
  }
};

const safeSetStorage = (key: string, val: string): void => {
  try {
    if (typeof window !== "undefined" && window.localStorage) {
      window.localStorage.setItem(key, val);
    }
  } catch {
    // ignore storage errors
  }
};

export function VoiceProvider({ children }: { children: React.ReactNode }) {
  const { notify } = useToast();
  const { isAuthenticated } = useAuth();
  const [voiceState, setVoiceState] = useState<VoiceState>("Idle");
  const [language, setLanguage] = useState<string>(() => safeGetStorage("agm_lang", "hi-IN"));
  const [speechEnabled, setSpeechEnabledState] = useState<boolean>(() => safeGetStorage("agm_tts", "true") !== "false");
  const [speechSpeed, setSpeechSpeed] = useState<number>(1.0);
  const [preferredEnVoice, setPreferredEnVoice] = useState<string>(() => safeGetStorage("agm_en_voice", "af_heart"));
  const [preferredHiVoice, setPreferredHiVoice] = useState<string>(() => safeGetStorage("agm_hi_voice", "hf_alpha"));
  const [isGeneratingVoice, setIsGeneratingVoice] = useState<boolean>(false);
  const [isSpeaking, setIsSpeaking] = useState<boolean>(false);
  const [lastSpokenReply, setLastSpokenReply] = useState<string>("");
  const [ttsStatusNotice, setTtsStatusNotice] = useState<string | null>(null);
  const [transcript, setTranscript] = useState<string>("");
  const [lastCommand, setLastCommand] = useState<string>("");
  const [recognizedLanguage, setRecognizedLanguage] = useState<string>("Hindi / Hinglish");
  const [errorMessage, setErrorMessage] = useState<string | null>(null);
  const [micLevel, setMicLevel] = useState<number>(0);
  const [activeConfirmation, setActiveConfirmation] = useState<AssistantResponse | null>(null);
  const [messages, setMessages] = useState<ConversationMessage[]>([
    {
      id: "welcome-1",
      role: "assistant",
      text: WELCOME_MSG,
      spokenText: WELCOME_MSG,
      timestamp: new Date().toLocaleTimeString("en-IN", { hour: "2-digit", minute: "2-digit" }),
    },
  ]);

  const sessionIdRef = useRef<string>(`session-${Date.now()}`);
  const submittingRef = useRef<boolean>(false);
  const lastSubmittedRef = useRef<{ text: string; time: number } | null>(null);
  const audioCtxRef = useRef<AudioContext | null>(null);
  const mediaStreamRef = useRef<MediaStream | null>(null);
  const animFrameRef = useRef<number | null>(null);

  const speechSupported = voiceRecognitionAdapter.isSupported();

  useEffect(() => {
    safeSetStorage("agm_lang", language);
  }, [language]);

  useEffect(() => {
    safeSetStorage("agm_tts", String(speechEnabled));
  }, [speechEnabled]);

  useEffect(() => {
    safeSetStorage("agm_en_voice", preferredEnVoice);
  }, [preferredEnVoice]);

  useEffect(() => {
    safeSetStorage("agm_hi_voice", preferredHiVoice);
  }, [preferredHiVoice]);

  useEffect(() => {
    if (!isAuthenticated) return;
    let active = true;
    api
      .getProfile()
      .then((profile) => {
        if (!active || !profile) return;
        if (profile.preferred_language) setLanguage(profile.preferred_language);
        if (typeof profile.speech_speed === "number") setSpeechSpeed(profile.speech_speed);
        if (profile.preferred_en_voice) setPreferredEnVoice(profile.preferred_en_voice);
        if (profile.preferred_hi_voice) setPreferredHiVoice(profile.preferred_hi_voice);
      })
      .catch(() => {
        // ignore if profile endpoint not mocked or unavailable
      });
    return () => {
      active = false;
    };
  }, [isAuthenticated]);

  const stopVoicePlayback = useCallback(() => {
    stopSpeaking();
    setIsGeneratingVoice(false);
    setIsSpeaking(false);
  }, []);

  const setSpeechEnabled = useCallback(
    (val: boolean) => {
      setSpeechEnabledState(val);
      if (!val) {
        stopVoicePlayback();
      }
    },
    [stopVoicePlayback]
  );

  const clearTtsNotice = useCallback(() => {
    setTtsStatusNotice(null);
  }, []);

  const speakReply = useCallback(
    async (text: string, voiceOverride?: string, langOverride?: string) => {
      const cleaned = (text || "").trim();
      if (!cleaned) return;
      setLastSpokenReply(cleaned);
      setTtsStatusNotice(null);

      const hasDevanagari = /[\u0900-\u097F]/.test(cleaned);
      const chosenVoice = voiceOverride || (hasDevanagari ? preferredHiVoice : preferredEnVoice);
      const chosenLang = langOverride || (hasDevanagari ? "hi-IN" : language);

      await speakNeuralText({
        text: cleaned,
        language: chosenLang,
        voice: chosenVoice,
        speed: speechSpeed,
        fetchAudio: (payload, signal) => api.synthesizeSpeech(payload, signal),
        onGenerating: () => {
          setIsGeneratingVoice(true);
          setIsSpeaking(false);
        },
        onStart: () => {
          setIsGeneratingVoice(false);
          setIsSpeaking(true);
        },
        onEnd: () => {
          setIsGeneratingVoice(false);
          setIsSpeaking(false);
        },
        onFallback: (reason) => {
          setIsGeneratingVoice(false);
          setIsSpeaking(false);
          setTtsStatusNotice(`Voice audio fallback to text mode: ${reason}`);
        },
      });
    },
    [language, preferredEnVoice, preferredHiVoice, speechSpeed]
  );

  const replayLastReply = useCallback(async () => {
    if (!lastSpokenReply) return;
    await speakReply(lastSpokenReply);
  }, [lastSpokenReply, speakReply]);

  const stopAudioMeter = useCallback(() => {
    if (animFrameRef.current) {
      cancelAnimationFrame(animFrameRef.current);
      animFrameRef.current = null;
    }
    if (mediaStreamRef.current) {
      mediaStreamRef.current.getTracks().forEach((t) => t.stop());
      mediaStreamRef.current = null;
    }
    if (audioCtxRef.current) {
      audioCtxRef.current.close().catch(() => {});
      audioCtxRef.current = null;
    }
    setMicLevel(0);
  }, []);

  const startAudioMeter = useCallback(async () => {
    if (typeof navigator === "undefined" || !navigator.mediaDevices?.getUserMedia) return;
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      mediaStreamRef.current = stream;
      const AudioCtx = window.AudioContext || (window as any).webkitAudioContext;
      if (!AudioCtx) return;
      const ctx = new AudioCtx();
      audioCtxRef.current = ctx;
      const source = ctx.createMediaStreamSource(stream);
      const analyser = ctx.createAnalyser();
      analyser.fftSize = 256;
      source.connect(analyser);
      const dataArray = new Uint8Array(analyser.frequencyBinCount);

      const tick = () => {
        analyser.getByteFrequencyData(dataArray);
        const avg = dataArray.reduce((a, b) => a + b, 0) / dataArray.length;
        setMicLevel(Math.min(100, Math.round((avg / 128) * 100)));
        animFrameRef.current = requestAnimationFrame(tick);
      };
      tick();
    } catch {
      // ignore if meter fails; recognition adapter handles permission error
    }
  }, []);

  const submitCommand = useCallback(
    async (explicitText?: string) => {
      const cmd = (explicitText ?? transcript).trim();
      if (!cmd) return;

      // Duplicate submission guard within 2.5 seconds
      const nowMs = Date.now();
      if (
        submittingRef.current ||
        (lastSubmittedRef.current &&
          lastSubmittedRef.current.text === cmd &&
          nowMs - lastSubmittedRef.current.time < 2500)
      ) {
        return;
      }

      submittingRef.current = true;
      lastSubmittedRef.current = { text: cmd, time: nowMs };
      setErrorMessage(null);
      setLastCommand(cmd);
      setVoiceState("Processing");

      const userMsg: ConversationMessage = {
        id: `u-${nowMs}`,
        role: "user",
        text: cmd,
        timestamp: new Date().toLocaleTimeString("en-IN", { hour: "2-digit", minute: "2-digit" }),
      };
      setMessages((prev) => [...prev, userMsg]);
      setTranscript("");

      try {
        const res = await api.sendAssistantMessage({
          message: cmd,
          language,
          session_id: sessionIdRef.current,
        });
        setRecognizedLanguage(res.recognized_language);

        const assistantMsg: ConversationMessage = {
          id: `a-${Date.now()}`,
          role: "assistant",
          text: res.reply,
          spokenText: res.spoken_reply || res.reply,
          timestamp: new Date().toLocaleTimeString("en-IN", { hour: "2-digit", minute: "2-digit" }),
          response: res,
        };
        setMessages((prev) => [...prev, assistantMsg]);

        if (res.requires_confirmation && res.confirmation_token) {
          setActiveConfirmation(res);
          setVoiceState("Awaiting confirmation");
        } else {
          setActiveConfirmation(null);
          setVoiceState("Completed");
        }

        const spoken = res.spoken_reply || res.reply;
        if (spoken) {
          setLastSpokenReply(spoken);
        }
        if (speechEnabled && spoken) {
          void speakReply(spoken);
        }
      } catch (err: any) {
        const msg = err?.message || "Failed to process command.";
        setErrorMessage(msg);
        setVoiceState("Failed");
        notify("Assistant Error", "error", msg);
      } finally {
        submittingRef.current = false;
      }
    },
    [language, notify, speakReply, speechEnabled, transcript]
  );

  const startListening = useCallback(() => {
    stopSpeaking();
    setErrorMessage(null);

    if (!speechSupported) {
      setVoiceState("Failed");
      setErrorMessage(
        "Web Speech Recognition is not supported in this browser. Please type your command in the text box below."
      );
      return;
    }

    setVoiceState("Listening");
    startAudioMeter();

    voiceRecognitionAdapter.startListening({
      lang: language,
      onInterim: (interimText) => {
        setVoiceState("Transcribing");
        setTranscript(interimText);
      },
      onResult: (finalText) => {
        stopAudioMeter();
        setTranscript(finalText);
        // Submit automatically after transcription
        void submitCommand(finalText);
      },
      onError: (code, msg) => {
        stopAudioMeter();
        if (code === "permission-denied") {
          setVoiceState("Microphone permission required");
        } else if (code === "aborted") {
          setVoiceState("Idle");
        } else {
          setVoiceState("Failed");
        }
        setErrorMessage(msg);
      },
      onEnd: () => {
        stopAudioMeter();
        setVoiceState((prev) => (prev === "Listening" || prev === "Transcribing" ? "Idle" : prev));
      },
    });
  }, [language, speechSupported, startAudioMeter, stopAudioMeter, submitCommand]);

  const stopListening = useCallback(() => {
    voiceRecognitionAdapter.stopListening();
    stopAudioMeter();
  }, [stopAudioMeter]);

  const cancelListening = useCallback(() => {
    voiceRecognitionAdapter.cancelListening();
    stopAudioMeter();
    setVoiceState("Idle");
    setErrorMessage(null);
  }, [stopAudioMeter]);

  const repeatLastCommand = useCallback(async () => {
    if (!lastCommand) return;
    await submitCommand(lastCommand);
  }, [lastCommand, submitCommand]);

  const confirmAction = useCallback(
    async (approved: boolean, selectedSlot?: string): Promise<AssistantResponse | null> => {
      if (!activeConfirmation?.confirmation_token) return null;
      setVoiceState("Executing");
      try {
        const res = await api.confirmAssistantAction({
          confirmation_token: activeConfirmation.confirmation_token,
          approved,
          selected_slot: selectedSlot,
        });
        setActiveConfirmation(null);
        setVoiceState(approved ? "Completed" : "Idle");
        setMessages((prev) => [
          ...prev,
          {
            id: `a-cnf-${Date.now()}`,
            role: "assistant",
            text: res.reply,
            spokenText: res.spoken_reply || res.reply,
            timestamp: new Date().toLocaleTimeString("en-IN", { hour: "2-digit", minute: "2-digit" }),
            response: res,
          },
        ]);
        if (approved) {
          notify("Action Confirmed", "success", res.reply);
        } else {
          notify("Action Cancelled", "info", "No database changes made.");
        }
        const spoken = res.spoken_reply || res.reply;
        if (spoken) {
          setLastSpokenReply(spoken);
        }
        if (speechEnabled && spoken) {
          void speakReply(spoken);
        }
        return res;
      } catch (err: any) {
        const msg = err?.message || "Confirmation failed";
        setErrorMessage(msg);
        setVoiceState("Failed");
        notify("Confirmation Error", "error", msg);
        return null;
      }
    },
    [activeConfirmation, notify, speakReply, speechEnabled]
  );

  const clearError = useCallback(() => {
    setErrorMessage(null);
    setVoiceState("Idle");
  }, []);

  const resetConversation = useCallback(() => {
    stopVoicePlayback();
    sessionIdRef.current = `session-${Date.now()}`;
    setActiveConfirmation(null);
    setTranscript("");
    setErrorMessage(null);
    setTtsStatusNotice(null);
    setLastSpokenReply("");
    setVoiceState("Idle");
    setMessages([
      {
        id: `welcome-${Date.now()}`,
        role: "assistant",
        text: WELCOME_MSG,
        spokenText: WELCOME_MSG,
        timestamp: new Date().toLocaleTimeString("en-IN", { hour: "2-digit", minute: "2-digit" }),
      },
    ]);
  }, [stopVoicePlayback]);

  return (
    <VoiceContext.Provider
      value={{
        voiceState,
        language,
        setLanguage,
        speechEnabled,
        setSpeechEnabled,
        speechSpeed,
        setSpeechSpeed,
        preferredEnVoice,
        setPreferredEnVoice,
        preferredHiVoice,
        setPreferredHiVoice,
        isGeneratingVoice,
        isSpeaking,
        lastSpokenReply,
        ttsStatusNotice,
        clearTtsNotice,
        speakReply,
        stopVoicePlayback,
        replayLastReply,
        transcript,
        setTranscript,
        lastCommand,
        recognizedLanguage,
        errorMessage,
        micLevel,
        speechSupported,
        messages,
        activeConfirmation,
        startListening,
        stopListening,
        cancelListening,
        submitCommand,
        repeatLastCommand,
        confirmAction,
        clearError,
        resetConversation,
      }}
    >
      {children}
    </VoiceContext.Provider>
  );
}

export function useVoice() {
  const ctx = useContext(VoiceContext);
  if (!ctx) throw new Error("useVoice must be used within VoiceProvider");
  return ctx;
}
