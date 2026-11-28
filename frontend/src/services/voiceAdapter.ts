/**
 * Modular Speech Recognition & Speech Synthesis Adapter.
 * Uses browser-native Web Speech APIs with graceful fallback and an interface
 * allowing future external speech providers without changing UI components.
 */

export interface SpeechLanguageOption {
  code: string;
  speechCode: string;
  label: string;
  nativeLabel: string;
  note: string;
}

export const SUPPORTED_LANGUAGES: SpeechLanguageOption[] = [
  { code: "hi-IN", speechCode: "hi-IN", label: "Hindi", nativeLabel: "हिन्दी", note: "Supported on Chromium/Edge" },
  { code: "en-IN", speechCode: "en-IN", label: "English (India)", nativeLabel: "English", note: "High browser support" },
  { code: "hinglish", speechCode: "en-IN", label: "Hinglish", nativeLabel: "Hinglish", note: "Best with en-IN / hi-IN" },
  { code: "or-IN", speechCode: "or-IN", label: "Odia", nativeLabel: "ଓଡ଼ିଆ", note: "Depends on browser speech pack" },
  { code: "bn-IN", speechCode: "bn-IN", label: "Bengali", nativeLabel: "বাংলা", note: "Depends on browser speech pack" },
  { code: "mr-IN", speechCode: "mr-IN", label: "Marathi", nativeLabel: "मराठी", note: "Depends on browser speech pack" },
  { code: "ta-IN", speechCode: "ta-IN", label: "Tamil", nativeLabel: "தமிழ்", note: "Depends on browser speech pack" },
];

export interface IVoiceRecognitionAdapter {
  isSupported(): boolean;
  startListening(options: {
    lang: string;
    onInterim: (text: string) => void;
    onResult: (finalText: string) => void;
    onError: (errorCode: string, message: string) => void;
    onEnd: () => void;
  }): void;
  stopListening(): void;
  cancelListening(): void;
}

class WebSpeechRecognitionAdapter implements IVoiceRecognitionAdapter {
  private recognition: any = null;
  private timeoutId: number | null = null;
  private cancelled = false;

  private getConstructor(): any {
    if (typeof window === "undefined") return null;
    return (window as any).SpeechRecognition || (window as any).webkitSpeechRecognition || null;
  }

  isSupported(): boolean {
    return Boolean(this.getConstructor());
  }

  startListening({
    lang,
    onInterim,
    onResult,
    onError,
    onEnd,
  }: {
    lang: string;
    onInterim: (text: string) => void;
    onResult: (finalText: string) => void;
    onError: (errorCode: string, message: string) => void;
    onEnd: () => void;
  }): void {
    const Ctor = this.getConstructor();
    if (!Ctor) {
      onError(
        "unsupported",
        "Browser speech recognition is unavailable here. Please use the text input fallback below."
      );
      return;
    }

    this.cancelListening();
    this.cancelled = false;

    const rec = new Ctor();
    this.recognition = rec;
    const mapped = SUPPORTED_LANGUAGES.find((l) => l.code === lang)?.speechCode || "en-IN";
    rec.lang = mapped;
    rec.interimResults = true;
    rec.maxAlternatives = 1;
    rec.continuous = false;

    let finalTranscript = "";

    // Safety timeout in case browser recognition hangs silently
    this.timeoutId = window.setTimeout(() => {
      if (this.recognition) {
        try {
          this.recognition.stop();
        } catch {
          // ignore
        }
        if (!finalTranscript) {
          onError("timeout", "Listening timed out with no speech detected. You can retry or type your command.");
        }
      }
    }, 15000);

    rec.onresult = (event: any) => {
      let interim = "";
      for (let i = event.resultIndex; i < event.results.length; i += 1) {
        const piece = event.results[i][0]?.transcript || "";
        if (event.results[i].isFinal) {
          finalTranscript += piece;
        } else {
          interim += piece;
        }
      }
      if (interim) onInterim(interim.trim());
      if (finalTranscript.trim()) {
        this.clearTimer();
        onResult(finalTranscript.trim());
      }
    };

    rec.onerror = (event: any) => {
      this.clearTimer();
      if (this.cancelled) return;
      const err = event?.error || "unknown";
      if (err === "not-allowed" || err === "service-not-allowed") {
        onError(
          "permission-denied",
          "Microphone permission was denied. Please allow microphone access in your browser or use text input."
        );
      } else if (err === "network") {
        onError(
          "network",
          "Browser speech service encountered a network issue. Please use text input or retry."
        );
      } else if (err === "no-speech") {
        onError("no-speech", "No speech was heard. Tap the microphone again or type your request.");
      } else if (err === "aborted") {
        onError("aborted", "Listening was cancelled.");
      } else {
        onError(err, `Speech recognition error (${err}). Please edit or type your command.`);
      }
    };

    rec.onend = () => {
      this.clearTimer();
      this.recognition = null;
      if (!this.cancelled) {
        onEnd();
      }
    };

    try {
      rec.start();
    } catch {
      this.clearTimer();
      onError("start-failed", "Could not start microphone listening. Use text input below.");
    }
  }

  stopListening(): void {
    this.clearTimer();
    if (this.recognition) {
      try {
        this.recognition.stop();
      } catch {
        // ignore
      }
    }
  }

  cancelListening(): void {
    this.cancelled = true;
    this.clearTimer();
    if (this.recognition) {
      try {
        this.recognition.abort();
      } catch {
        // ignore
      }
      this.recognition = null;
    }
  }

  private clearTimer() {
    if (this.timeoutId !== null) {
      window.clearTimeout(this.timeoutId);
      this.timeoutId = null;
    }
  }
}

export const voiceRecognitionAdapter: IVoiceRecognitionAdapter = new WebSpeechRecognitionAdapter();

export interface VoiceChoice {
  id: string;
  label: string;
  language: "en" | "hi";
  accentNote: string;
}

export const KOKORO_EN_VOICES: VoiceChoice[] = [
  { id: "af_heart", label: "af_heart — Heart (Female)", language: "en", accentNote: "American English (Kokoro-82M)" },
  { id: "af_bella", label: "af_bella — Bella (Female)", language: "en", accentNote: "American English (Kokoro-82M)" },
  { id: "am_michael", label: "am_michael — Michael (Male)", language: "en", accentNote: "American English (Kokoro-82M)" },
];

export const KOKORO_HI_VOICES: VoiceChoice[] = [
  { id: "hf_alpha", label: "hf_alpha — Alpha (Female)", language: "hi", accentNote: "Hindi (Kokoro-82M)" },
  { id: "hf_beta", label: "hf_beta — Beta (Female)", language: "hi", accentNote: "Hindi (Kokoro-82M)" },
  { id: "hm_omega", label: "hm_omega — Omega (Male)", language: "hi", accentNote: "Hindi (Kokoro-82M)" },
];

let activeAudio: HTMLAudioElement | null = null;
let activeAudioUrl: string | null = null;
let activeAbortController: AbortController | null = null;
let activePlaybackGeneration = 0;

export function stopSpeaking(): void {
  activePlaybackGeneration += 1;
  if (activeAbortController) {
    try {
      activeAbortController.abort();
    } catch {
      // ignore
    }
    activeAbortController = null;
  }
  if (activeAudio) {
    try {
      activeAudio.pause();
      activeAudio.currentTime = 0;
      activeAudio.onended = null;
      activeAudio.onerror = null;
    } catch {
      // ignore
    }
    activeAudio = null;
  }
  if (activeAudioUrl) {
    try {
      URL.revokeObjectURL(activeAudioUrl);
    } catch {
      // ignore
    }
    activeAudioUrl = null;
  }
  if (typeof window !== "undefined" && "speechSynthesis" in window) {
    try {
      window.speechSynthesis.cancel();
    } catch {
      // ignore
    }
  }
}

export async function speakNeuralText(options: {
  text: string;
  language?: string;
  voice?: string;
  speed?: number;
  fetchAudio: (
    payload: { text: string; language?: string; voice?: string; speed?: number },
    signal: AbortSignal
  ) => Promise<{ blob: Blob; voiceUsed: string | null; detectedLang: string | null }>;
  onGenerating?: () => void;
  onStart?: () => void;
  onEnd?: () => void;
  onFallback?: (reason: string) => void;
}): Promise<void> {
  const { text, language, voice, speed = 1.0, fetchAudio, onGenerating, onStart, onEnd, onFallback } = options;
  const trimmed = (text || "").trim();
  stopSpeaking();
  if (!trimmed) {
    onEnd?.();
    return;
  }

  const genId = activePlaybackGeneration;
  const controller = new AbortController();
  activeAbortController = controller;
  onGenerating?.();

  try {
    const { blob } = await fetchAudio({ text: trimmed, language, voice, speed }, controller.signal);
    if (genId !== activePlaybackGeneration || controller.signal.aborted) {
      return;
    }
    activeAbortController = null;
    const url = URL.createObjectURL(blob);
    activeAudioUrl = url;
    const audio = new Audio(url);
    activeAudio = audio;

    audio.onended = () => {
      if (genId === activePlaybackGeneration) {
        stopSpeaking();
        onEnd?.();
      }
    };
    audio.onerror = () => {
      if (genId === activePlaybackGeneration) {
        stopSpeaking();
        onFallback?.("Audio playback failed; text response remains available.");
        onEnd?.();
      }
    };

    onStart?.();
    await audio.play();
  } catch (err: any) {
    if (controller.signal.aborted || err?.name === "AbortError" || genId !== activePlaybackGeneration) {
      return;
    }
    stopSpeaking();
    onFallback?.(err?.message || "Neural TTS unavailable; text response remains active.");
    onEnd?.();
  }
}

export function speakText(text: string, langCode = "hi-IN", rate = 1.0): void {
  if (typeof window === "undefined" || !("speechSynthesis" in window)) return;
  try {
    window.speechSynthesis.cancel();
    const utterance = new SpeechSynthesisUtterance(text);
    const speechLang = SUPPORTED_LANGUAGES.find((l) => l.code === langCode)?.speechCode || "en-IN";
    utterance.lang = speechLang;
    utterance.rate = Math.min(2.0, Math.max(0.6, rate));
    window.speechSynthesis.speak(utterance);
  } catch {
    // non-fatal if browser blocks synthesis without user gesture
  }
}
