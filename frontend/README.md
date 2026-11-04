# React + Vite

For an isolated API preview, set `GENOMEFLOW_DEV_API_TARGET` before starting
Vite. PowerShell example:

```powershell
$env:GENOMEFLOW_DEV_API_TARGET = 'http://127.0.0.1:8002'
npm run dev -- --host 127.0.0.1 --port 5181 --strictPort
```

The backend must be running on that address. Without this variable the proxy
uses `http://localhost:8000`. This setting affects the local development proxy.

This template provides a minimal setup to get React working in Vite with HMR and some Oxlint rules.

Currently, two official plugins are available:

- [@vitejs/plugin-react](https://github.com/vitejs/vite-plugin-react/blob/main/packages/plugin-react) uses [Oxc](https://oxc.rs)
- [@vitejs/plugin-react-swc](https://github.com/vitejs/vite-plugin-react/blob/main/packages/plugin-react-swc) uses [SWC](https://swc.rs/)

## React Compiler

The React Compiler is not enabled on this template because of its impact on dev & build performances. To add it, see [this documentation](https://react.dev/learn/react-compiler/installation).

## Expanding the Oxlint configuration

If you are developing a production application, we recommend using TypeScript with type-aware lint rules enabled. Check out the [TS template](https://github.com/vitejs/vite/tree/main/packages/create-vite/template-react-ts) for information on how to integrate TypeScript and Oxlint's TypeScript related rules in your project.
