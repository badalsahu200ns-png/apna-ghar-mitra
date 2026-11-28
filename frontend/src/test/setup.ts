import "@testing-library/jest-dom";
import { vi } from "vitest";

// Provide safe in-memory localStorage for Node 26 + JSDOM
const store: Record<string, string> = {};
const memoryStorage = {
  getItem: (key: string) => (key in store ? store[key] : null),
  setItem: (key: string, value: string) => {
    store[key] = String(value);
  },
  removeItem: (key: string) => {
    delete store[key];
  },
  clear: () => {
    Object.keys(store).forEach((k) => delete store[k]);
  },
};

Object.defineProperty(window, "localStorage", { value: memoryStorage, writable: true });
Object.defineProperty(globalThis, "localStorage", { value: memoryStorage, writable: true });

// Mock ResizeObserver for Recharts in JSDOM
class ResizeObserverMock {
  observe() {}
  unobserve() {}
  disconnect() {}
}
(globalThis as any).ResizeObserver = ResizeObserverMock;

// Mock scrollTo
window.scrollTo = vi.fn();
