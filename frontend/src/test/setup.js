/** The test setup every suite shares: jsdom and one jest-dom matcher set. */
import '@testing-library/jest-dom/vitest';

// A deterministic console: a test that logs is a test that forgot an assertion.
global.fetch = global.fetch || (() => Promise.reject(new Error('fetch is stubbed per test')));
