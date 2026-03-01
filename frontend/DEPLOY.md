# Deploy FilmID to Vercel

## Prerequisites

1. **Backend on Render** – Your backend must be running at `https://what-kind-of-movie-is-this.onrender.com`.  
   If you use a different URL, update `vercel.json` and change the `destination` in the rewrites.

2. **Vercel account** – Sign up at [vercel.com](https://vercel.com).

## Deploy via Vercel Dashboard

1. Go to [vercel.com/new](https://vercel.com/new).
2. Import your Git repo (or upload the project).
3. Set **Root Directory** to `film-id-app/frontend`.
4. Vercel will auto-detect Vite:
   - Build Command: `npm run build`
   - Output Directory: `dist`
5. Click **Deploy**.

## Deploy via Vercel CLI

```bash
cd film-id-app/frontend
npx vercel
```

Follow the prompts. For production:

```bash
npx vercel --prod
```

## Environment Variables

The frontend does not need env vars. The backend (on Render) needs:

- `GEMINI_API_KEY` – For AI movie identification.

## After Deployment

Your app will be available at `https://your-project.vercel.app`.  
Share this link to use FilmID from anywhere.

## API Proxy

`vercel.json` rewrites `/api/*` to your Render backend, so the frontend can call the API without CORS issues.
