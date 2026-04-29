# Frontend (React)

Production MVP UI is implemented with:

- React + TypeScript + Vite
- Pages: Upload, Jobs, Settings, Logs
- Token auth against backend `/api/v1/auth/token`

## Run

```bash
cd frontend
npm install
npm run dev
```

Default API base URL is `http://localhost:8080/api/v1`.
Override with:

```bash
VITE_API_BASE_URL=http://localhost:8080/api/v1 npm run dev
```
