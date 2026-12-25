# FWMS frontend

React 19 and TypeScript client for the [Faculty Workload Management System](../README.md), built with Vite.

```bash
npm ci
npm run dev       # http://localhost:5173
npm run build     # type-check and production build
npm run lint
```

Set `VITE_API_URL` to the backend address. It is read at build time, so rebuild after changing it.

| Folder | Contents |
|---|---|
| `src/pages/` | One file per screen: preferences, allocation, review, final approval, reports, staff and so on |
| `src/components/` | Navigation, dialogs, notices and the window status banner |
| `src/context/` | The signed-in user |
| `src/api/` | HTTP client, including the login token |
