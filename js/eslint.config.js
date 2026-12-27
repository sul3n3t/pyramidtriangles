import js from '@eslint/js';
import { defineConfig } from 'eslint/config';
import svelte from 'eslint-plugin-svelte';
import globals from 'globals';

// Only the recommended rules, which look for likely bugs. Prettier takes care of the style.
export default defineConfig({ ignores: ['build/'] }, js.configs.recommended, svelte.configs.recommended, {
  languageOptions: { globals: globals.browser },
});
