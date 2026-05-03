/// <reference types="vite/client" />

interface ImportMetaEnv {
  readonly VITE_API_URL: string
  readonly VITE_API_AUTH_URL: string
  readonly VITE_API_ML_URL: string
}

interface ImportMeta {
  readonly env: ImportMetaEnv
}

// Made with Bob
